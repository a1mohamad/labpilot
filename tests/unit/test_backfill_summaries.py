from contextlib import nullcontext

import pytest

from labpilot.api import saved
from scripts.setup import backfill_summaries as script


@pytest.fixture
def made(monkeypatch) -> list[str]:
    """The script with a store that holds the summary of A-1 only, and no model."""
    done: list[str] = []
    stored = {saved.summary_key("A-1"): ("a summary",)}
    monkeypatch.setattr(saved.SavedResults, "read", lambda self, key: stored.get(key))
    monkeypatch.setattr(script, "connect", lambda **given: nullcontext())
    monkeypatch.setattr(script, "LLMClient", lambda: None)
    monkeypatch.setattr(
        script, "store_summary", lambda conn, client, one: done.append(one) or True
    )
    return done


def test_only_the_missing_summaries_are_made(made, capsys):
    script.main(["A-1", "B-2"])

    assert made == ["B-2"]
    assert "A-1: already stored" in capsys.readouterr().out
