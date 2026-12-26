"""Which paragraph does a chat question get? (a decision model with prepared answers)"""

from types import SimpleNamespace

import pytest

from labpilot.api import chat_situation
from labpilot.api.chat_situation import chat_situations
from labpilot.llm import AllFreeTiersExhausted
from labpilot.llm.decisions import Answer
from labpilot.llm.decisions.walk import Decided
from labpilot.prompts import (
    FALSE_CLAIM,
    MAY_HAVE_CHANGED,
    MISSING_FILE,
    NOBODY_KNOWS,
    SITUATIONS,
    TASTE,
    UNCLEAR,
    build_chat_prompt,
)


@pytest.fixture
def says(monkeypatch):
    """The chances that the model gives (0.1 for the others); it keeps the text."""
    asked = []

    def given(model=0, **chances):
        def decide_with(models, text, questions, *, total_seconds):
            asked.append(text)
            answers = {n: Answer("noul", chances.get(n, 0.1)) for n in questions}
            return Decided(models[model], answers)

        monkeypatch.setattr(chat_situation, "decide_with", decide_with)
        return asked

    return given


def test_a_normal_question_gets_no_paragraph(says):
    says()
    assert chat_situations("What is dropout?") == ()
    prompt = build_chat_prompt("What is dropout?")
    assert not any(s.write in prompt for s in SITUATIONS.values())


def test_the_paragraph_of_the_situation_stands_in_the_instruction(says):
    says(**{TASTE: 0.95, MAY_HAVE_CHANGED: 0.8})
    found = chat_situations("Which framework is better?")
    assert found == (TASTE, MAY_HAVE_CHANGED)
    prompt = build_chat_prompt("Which framework is better?", situations=found)
    assert SITUATIONS[TASTE].write in prompt
    assert SITUATIONS[UNCLEAR].write not in prompt


@pytest.mark.parametrize("alone", [MISSING_FILE, UNCLEAR])
def test_without_the_file_or_the_wish_nothing_else_is_told(says, alone):
    says(**{alone: 0.99, FALSE_CLAIM: 0.99, NOBODY_KNOWS: 0.99})
    assert chat_situations("Is my config right?") == (alone,)


def test_a_missing_file_wins_over_an_unclear_wish(says):
    says(**{MISSING_FILE: 0.99, UNCLEAR: 0.99})
    assert chat_situations("Please check my notebook") == (MISSING_FILE,)


def test_beside_open_files_no_file_is_asked_for(says):
    asked = says(**{MISSING_FILE: 0.99})
    assert chat_situations("What is Adam?", files_open=True) == ()
    assert "No file is given" not in asked[0]


def test_each_model_has_its_own_limits(says, monkeypatch):
    """Two models of this test: the weekly job changes the real ones and their order."""
    easy, strict = SimpleNamespace(name="easy"), SimpleNamespace(name="strict")
    needs = {"easy": 0.4, "strict": 0.8}
    monkeypatch.setattr(chat_situation, "models_for", lambda job: (easy, strict))
    monkeypatch.setattr(
        chat_situation,
        "limits",
        lambda job, model: dict.fromkeys(SITUATIONS, needs[model.name]),
    )
    says(model=0, **{UNCLEAR: 0.6})
    assert chat_situations("it does not work") == (UNCLEAR,)
    says(model=1, **{UNCLEAR: 0.6})
    assert chat_situations("it does not work") == ()


def test_the_small_question_sees_what_a_second_question_points_to(says):
    asked = says()
    chat_situations("and the second one?", ["eval() or no_grad()?"], "Use both.")
    assert "eval() or no_grad()?" in asked[0] and "Use both." in asked[0]


def test_when_no_model_decides_the_answer_is_written_all_the_same(monkeypatch):
    def nobody(*args, **given):
        raise AllFreeTiersExhausted(())

    monkeypatch.setattr(chat_situation, "decide_with", nobody)
    assert chat_situations("What is dropout?") == ()
