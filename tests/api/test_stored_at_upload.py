import logging
import threading

import pytest

from labpilot.agent import Claim, ClaimsError
from labpilot.api import saved as saved_module
from labpilot.api import stored_at_upload
from labpilot.api.saved import claims_key, summary_key
from labpilot.api.stored_at_upload import store_at_upload
from labpilot.llm import CHAIN, LLMClient, routes

CLAIMS = (Claim("the time step is 0.01 s", "paper.md", "time step is 0.01 s"),)


def a_database(monkeypatch):
    rows = {}
    lock = threading.Lock()

    def write(conn, key, kind, payload, *, artifacts):
        with lock:
            rows[key] = (kind, payload, artifacts)

    monkeypatch.setattr(
        saved_module,
        "read_saved",
        lambda conn, key: rows[key][:2] if key in rows else None,
    )
    monkeypatch.setattr(saved_module, "write_saved", write)
    return rows


def a_summary(monkeypatch, text="THE SUMMARY", started=None, release=None):
    """store_summary saves `text`; it can wait for `release` before it does."""

    def store(conn, client, artifact_id):
        if started is not None:
            started.set()
        if release is not None:
            assert release.wait(5)
        saved_module.SavedResults(conn).get_or_make(
            saved_module.SUMMARY,
            summary_key(artifact_id),
            (artifact_id,),
            lambda: (text,),
            quiet=True,
        )
        return True

    monkeypatch.setattr(stored_at_upload, "store_summary", store)


def an_extractor(monkeypatch, make):
    seen = {}

    def fake(conn, client, *, rank, summary):
        seen.update(client=client, rank=rank, summary=summary)
        return lambda artifact_id: make(artifact_id, summary)

    monkeypatch.setattr(stored_at_upload, "make_claims_extractor", fake)
    return seen


def test_a_reference_gets_its_summary_and_its_claims(monkeypatch):
    rows = a_database(monkeypatch)
    a_summary(monkeypatch)
    an_extractor(monkeypatch, lambda artifact_id, summary: CLAIMS)

    store_at_upload("conn", LLMClient(chain=CHAIN), "A-1", "A")

    assert summary_key("A-1") in rows
    assert rows[claims_key("A-1")][2] == ("A-1",)


def test_side_b_gets_its_summary_and_no_claims(monkeypatch):
    rows = a_database(monkeypatch)
    a_summary(monkeypatch)
    made = []
    an_extractor(monkeypatch, lambda artifact_id, summary: made.append(1) or CLAIMS)

    store_at_upload("conn", LLMClient(chain=CHAIN), "B-1", "B")

    assert summary_key("B-1") in rows
    assert claims_key("B-1") not in rows
    assert made == []


def test_the_claims_start_before_the_summary_is_done_and_the_rank_reads_it(
    monkeypatch,
):
    # D165: the claim groups never wait for the summary; only the rank does,
    # and it reads the summary the upload saved.
    a_database(monkeypatch)
    started, release = threading.Event(), threading.Event()
    a_summary(monkeypatch, "SAVED SUMMARY", started=started, release=release)
    order = []

    def make(artifact_id, summary):
        assert started.wait(5)
        order.append("claim groups")  # the summary is still running
        release.set()
        order.append(summary(artifact_id))
        return CLAIMS

    an_extractor(monkeypatch, make)

    store_at_upload("conn", LLMClient(chain=CHAIN), "A-1", "A")

    assert order == ["claim groups", "SAVED SUMMARY"]


def test_claims_that_cannot_all_be_made_save_nothing_and_never_stop_the_upload(
    monkeypatch, caplog
):
    rows = a_database(monkeypatch)
    a_summary(monkeypatch)

    def make(artifact_id, summary):
        raise ClaimsError("no tier gave claims for 1 of 3 groups")

    an_extractor(monkeypatch, make)

    with caplog.at_level(logging.WARNING):
        store_at_upload("conn", LLMClient(chain=CHAIN), "A-1", "A")

    assert claims_key("A-1") not in rows
    assert summary_key("A-1") in rows
    assert "no claims of A-1 after the upload" in caplog.text


def test_an_unexpected_claims_error_reaches_the_upload(monkeypatch):
    a_database(monkeypatch)
    a_summary(monkeypatch)

    def make(artifact_id, summary):
        raise RuntimeError("a bug")

    an_extractor(monkeypatch, make)

    with pytest.raises(RuntimeError, match="a bug"):
        store_at_upload("conn", LLMClient(chain=CHAIN), "A-1", "A")


def test_an_unexpected_summary_error_reaches_the_upload(monkeypatch):
    def store(conn, client, artifact_id):
        raise RuntimeError("a summary bug")

    monkeypatch.setattr(stored_at_upload, "store_summary", store)
    with pytest.raises(RuntimeError, match="a summary bug"):
        store_at_upload("conn", LLMClient(chain=CHAIN), "B-1", "B")


def test_the_claims_and_the_rank_walk_their_own_routes(monkeypatch):
    a_database(monkeypatch)
    a_summary(monkeypatch)
    seen = an_extractor(monkeypatch, lambda artifact_id, summary: CLAIMS)

    store_at_upload("conn", LLMClient(chain=CHAIN), "A-1", "A")

    def route(task):
        return [p.name for p in routes.resolve(task, CHAIN)]

    assert [p.name for p in seen["client"].chain] == route("claims")
    assert [p.name for p in seen["rank"].chain] == route("claims_rank")
