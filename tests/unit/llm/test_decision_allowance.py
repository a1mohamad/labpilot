"""The free allowances of a day and of a month (Cloudflare, Jev)."""

import pytest

from labpilot.llm.decisions import allowance, walk, yes_no
from labpilot.llm.decisions.allowance import ALLOWANCES, InMemory, spend, why_not
from labpilot.llm.decisions.client import Answer, DecisionModel

GOOGLE = DecisionModel("GOOGLE", "gemini-decision-2")
CLEF = DecisionModel("CLOUDFLARE", "@cf/cloudflare/clef-2")
FLASH = DecisionModel("CLOUDFLARE", "@cf/cloudflare/clef-flash")
JEV = DecisionModel("NETLIFY", "jev-1.13.0")
ASK = {"ok": yes_no("Is it so?")}


@pytest.fixture(autouse=True)
def ledger(monkeypatch):
    mine = InMemory()
    monkeypatch.setattr(allowance, "_ledger", mine)
    return mine


def test_a_model_is_not_asked_when_our_share_is_used_up(ledger):
    assert why_not(CLEF, 1_000) is None
    spend(CLEF, 182_000)  # 3,971 of our 4,000 neurons
    assert why_not(CLEF, 1_000) is None
    assert "used up" in why_not(CLEF, 5_000)


def test_the_share_of_the_others_is_never_touched():
    for one in ALLOWANCES.values():
        assert 0 < one.share <= 0.5


def test_two_models_of_one_provider_share_the_allowance_by_their_price(ledger):
    spend(CLEF, 1_000)
    spend(FLASH, 1_000)
    (used,) = ledger.totals.values()
    assert used == pytest.approx(21.818 + 3.455)


def test_a_day_and_a_month_begin_again(ledger):
    spend(CLEF, 10)
    spend(JEV, 10)
    assert [len(period) for _, period in ledger.totals] == [10, 7]


def test_google_counts_by_the_minute_and_not_here(ledger):
    spend(GOOGLE, 9_000_000)
    assert ledger.totals == {} and why_not(GOOGLE, 100_000) is None


@pytest.mark.parametrize(("model", "tokens"), [(CLEF, 65_537), (FLASH, 24_577)])
def test_a_text_that_the_model_would_cut_is_not_sent(model, tokens):
    assert "too long" in why_not(model, tokens)
    assert why_not(model, tokens - 1) is None


def test_the_walk_passes_over_a_model_without_room_and_counts_the_other(
    ledger, monkeypatch
):
    asked = []

    def decide(model, text, questions, *, timeout):
        asked.append(model.model)
        return {"ok": Answer("noul", 0.9)}

    monkeypatch.setattr(walk, "decide", decide)
    spend(CLEF, 183_000)
    got = walk.decide_with([CLEF, JEV], "word " * 2_000, ASK)
    assert got.model == JEV and asked == [JEV.model]
    assert ledger.totals[("netlify credits", allowance._period(ALLOWANCES["NETLIFY"]))]
