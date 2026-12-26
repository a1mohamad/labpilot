"""A decision model puts the search results in order (M103)."""

import pytest

from labpilot.api import decision_reranker as module
from labpilot.api.decision_reranker import DecisionReranker
from labpilot.llm import AllFreeTiersExhausted, DecisionModel
from labpilot.llm.decisions import Answer
from labpilot.llm.decisions.walk import Decided
from labpilot.rerank import RerankError

MODEL = DecisionReranker(DecisionModel("GOOGLE", "gemini-decision-2"))


@pytest.fixture
def chances(monkeypatch):
    asked = []

    def given(*values):
        def decide_with(models, text, questions, *, total_seconds):
            asked.append((text, questions))
            answers = {str(n): Answer("noul", v) for n, v in enumerate(values)}
            return Decided(models[0], answers)

        monkeypatch.setattr(module, "decide_with", decide_with)
        return asked

    return given


def test_the_piece_with_the_highest_chance_comes_first(chances):
    asked = chances(0.1, 0.9, 0.5)
    ranking = MODEL.rank("which clip norm?", ["one", "two", "three"])
    assert ranking.order == (1, 2, 0) and ranking.scores == (0.9, 0.5, 0.1)
    assert ranking.model == "gemini-decision-2"
    text, questions = asked[0]
    assert "which clip norm?" in text and "=== PIECE 2 ===\nthree" in text
    assert len(questions) == 3


def test_equal_chances_keep_the_order_of_the_search(chances):
    chances(0.5, 0.5, 0.5)
    assert MODEL.rank("q", ["a", "b", "c"]).order == (0, 1, 2)


def test_only_the_wanted_number_comes_back(chances):
    chances(0.1, 0.9, 0.5)
    assert MODEL.rank("q", ["a", "b", "c"], top_n=2).order == (1, 2)


def test_when_no_key_has_room_the_next_reranker_is_asked(monkeypatch):
    def nobody(*args, **given):
        raise AllFreeTiersExhausted(())

    monkeypatch.setattr(module, "decide_with", nobody)
    with pytest.raises(RerankError, match="gemini-decision-2"):
        MODEL.rank("q", ["a"])
