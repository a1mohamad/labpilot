"""The calls a day that a provider states for each model (D241)."""

from __future__ import annotations

import json

import pytest

from labpilot.llm.registry import CHAIN
from scripts.routing import daily_limits as D
from scripts.routing import free_lists, history
from scripts.routing.calls import provider_key
from scripts.routing.free_lists import Facts, listing
from scripts.routing.write_ratings import per_day, rows
from tests.unit.routing.fakes import empty, report, tier

LITE = {"key": "LITEROUTER_API_KEY", "model": "zeta-9:free"}


@pytest.mark.parametrize(
    ("item", "calls"),
    [
        ({"limit": 100}, 100),
        ({"limit": None}, D.NO_LIMIT),  # LiteRouter writes null for "no limit"
        ({"limit": 10**9}, D.NO_LIMIT),
        ({}, None),  # not stated is not the same as no limit
        ({"limit": 0}, None),
        ({"limit": "100 a day"}, None),
        ({"limit": True}, None),
    ],
)
def test_the_field_of_the_list_is_read_and_never_guessed(item, calls):
    assert D.read(item, "limit") == calls


def test_a_provider_without_such_a_field_states_nothing():
    """ "limit" can mean something else in the list of another provider."""
    assert D.read({"limit": 100}, "") is None
    stating = [s.provider for s in free_lists.SOURCES if s.daily]
    assert stating == ["LITEROUTER"]


def test_the_number_stands_beside_the_other_facts_of_the_list():
    body = {"data": [{"id": "a:free", "limit": 100, "context_window": 5}]}
    facts = listing(body, free_lists.free_ids, "limit").facts["a:free"]
    assert (facts.calls_a_day, facts.context) == (100, 5)
    assert listing(body, free_lists.free_ids).facts["a:free"].calls_a_day is None


def lists(calls):
    facts = {"zeta-9:free": Facts(calls_a_day=calls)}
    return [report("LITEROUTER", facts, facts=facts)]


OURS = [("LITEROUTER", "zeta-9:free")]


def test_the_last_known_number_stays_when_the_list_is_silent():
    data, changed = D.remember(empty(), lists(100), OURS)
    assert data["daily"] == {"LITEROUTER zeta-9:free": 100}
    assert list(changed) == [("LITEROUTER", "our own number to 100")]
    for silent in (lists(None), [report("LITEROUTER", None)], []):
        assert D.remember(data, silent, OURS) == (data, {})


def test_a_new_number_replaces_the_old_one_and_is_said_once():
    data, _ = D.remember(empty(), lists(100), OURS)
    data, changed = D.remember(data, lists(D.NO_LIMIT), OURS)
    assert changed == {("LITEROUTER", "100 to no limit"): ["zeta-9:free"]}
    assert D.remember(data, lists(D.NO_LIMIT), OURS)[1] == {}


def test_only_models_that_we_use_are_kept():
    assert D.remember(empty(), lists(100), [])[0]["daily"] == {}


def test_the_stated_number_wins_over_our_own():
    t = tier("Zeta (LiteRouter)", **LITE)
    assert per_day("literouter", t) == 100
    known = {"daily": {"LITEROUTER zeta-9:free": 700}}
    assert per_day("literouter", t, known) == 700
    other = tier("Zeta (Kilo)", key="KILO_API_KEY", model="zeta-9:free")
    assert per_day("kilo", other, known) == per_day("kilo", other)


def test_the_number_reaches_the_table_of_the_routes():
    lite = next(t for t in CHAIN if provider_key(t) == "LITEROUTER")
    data = {**empty(), "daily": {D.key("LITEROUTER", lite.model): 777}}
    assert rows([lite], set(), data, {})[lite.name].per_day == 777


def test_the_memory_file_keeps_the_numbers(tmp_path):
    data = {**empty(), "daily": {"LITEROUTER a:free": 100, "LITEROUTER b:free": 3000}}
    text = history.as_text(data)
    assert json.loads(text)["daily"] == data["daily"]
    (tmp_path / "h.json").write_text(text, encoding="utf-8")
    assert history.load(tmp_path / "h.json") == data
    assert history.load(tmp_path / "missing.json")["daily"] == {}
