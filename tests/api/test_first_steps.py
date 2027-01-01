"""CLEAR? and DECIDE with a decision model that is sure, unsure or silent (D182)."""

import pytest

from labpilot.agent import DecideError, Need, Notes
from labpilot.api import clearing, deciding
from labpilot.api.clearing import make_clearer
from labpilot.api.deciding import make_decider
from labpilot.api.pieces import QuestionPieces
from labpilot.llm import AllFreeTiersExhausted, Answer, Decided
from tests.fakes import A_CODE, B_CODE, FakeModel, work

GIVEN = {
    "wish": "w",
    "subject": "s",
    "missing": [],
    "clear_question": "Why is B worse?",
}
STATE = {
    "question": "worse?",
    "a": "A-1",
    "b": "B-1",
    "summary_a": "The reference.",
    "summary_b": "My work.",
}


class Works:
    def of(self, a, b):
        return {"A": work("A", {"a.py": A_CODE}), "B": work("B", {"b.py": B_CODE})}


def chance(value):
    return Answer("noul", value)


def pick(value, sure=0.9):
    return Answer("choice", value, {value: sure})


SURE = {
    "files": chance(0.99),
    "about": pick("AB"),
    "wants": pick("differ"),
    "everything": chance(0.1),
}


@pytest.fixture
def decisions(monkeypatch):
    """Prepared answers of the decision model; without them no model answers."""
    prepared, asked = [], []

    def decide_with(models, text, questions):
        asked.append((text, set(questions)))
        if not prepared:
            raise AllFreeTiersExhausted(())
        return Decided(models[0], prepared.pop(0))

    monkeypatch.setattr(clearing, "decide_with", decide_with)
    monkeypatch.setattr(deciding, "decide_with", decide_with)
    return prepared, asked


# ---- is it clear?


def clear(model, **state):
    return make_clearer(model, QuestionPieces(Works()))({**STATE, **state})


def test_a_clear_question_is_kept_and_costs_no_rewrite(decisions):
    decisions[0].append({"clear": chance(0.95)})
    model = FakeModel(write_question=GIVEN)
    assert clear(model).question == "worse?" and model.prompts == []


@pytest.mark.parametrize("answers", [[{"clear": chance(0.4)}], []])
def test_a_vague_question_or_an_unknown_one_is_written_again(decisions, answers):
    decisions[0].extend(answers)
    model = FakeModel(write_question=GIVEN)
    assert clear(model).question == "Why is B worse?"
    (prompt,) = model.prompts_of("write_question")
    assert "The reference." in prompt and "RATE" in prompt


def test_a_general_question_is_not_made_one_about_the_open_work(decisions):
    decisions[0].extend([{"clear": chance(0.1)}, {"files": chance(0.02)}])
    model = FakeModel(write_question=GIVEN)
    assert clear(model).question == "worse?" and model.prompts == []
    text, asked = decisions[1][-1]
    assert asked == {"files"} and "My work." in text


def test_a_doubt_whether_files_are_needed_means_the_rewrite(decisions):
    decisions[0].extend([{"clear": chance(0.1)}, {"files": chance(0.5)}])
    assert clear(FakeModel(write_question=GIVEN)).question == "Why is B worse?"


LATER = {"history": ["Why is mine slow?"], "last_answer": "1. the rate"}


# "worse?" would be clear enough as a first question: the chat alone decides here.
POINTS_BACK = [{"alone": chance(0.05)}, {"clear": chance(0.99)}]


@pytest.mark.parametrize("answers", [POINTS_BACK, []])
def test_a_question_that_may_point_back_is_read_with_the_chat(decisions, answers):
    decisions[0].extend(answers)
    model = FakeModel(write_question=GIVEN)
    clear(model, **LATER)
    (prompt,) = model.prompts_of("write_question")
    assert "Why is mine slow?" in prompt and "1. the rate" in prompt
    assert "Why is mine slow?" in decisions[1][0][0]


def test_a_later_question_that_stands_alone_and_is_clear_costs_no_rewrite(decisions):
    decisions[0].extend([{"alone": chance(0.9)}, {"clear": chance(0.95)}])
    model = FakeModel(write_question=GIVEN)
    assert clear(model, **LATER).question == "worse?" and model.prompts == []


def test_a_later_question_that_stands_alone_may_still_be_vague(decisions):
    decisions[0].extend([{"alone": chance(0.9)}, {"clear": chance(0.2)}])
    model = FakeModel(write_question=GIVEN)
    assert clear(model, **LATER).question == "Why is B worse?"


def test_a_first_question_is_not_asked_whether_it_points_back(decisions):
    clear(FakeModel(write_question=GIVEN))
    assert [asked for _, asked in decisions[1]] == [{"clear"}, {"files"}]


# ---- what does it need?


def decide(model=None, **state):
    return make_decider(model or FakeModel())({**STATE, **state})


def test_a_sure_decision_is_taken_without_a_normal_model(decisions):
    decisions[0].append(SURE)
    model = FakeModel()
    assert decide(model) == Need(True, ("A", "B"), "differ")
    assert model.prompts == [] and "A is: The reference." in decisions[1][0][0]


def test_a_general_question_reads_no_file(decisions):
    decisions[0].append({**SURE, "files": chance(0.05)})
    assert decide().files is False


def test_a_doubt_about_the_files_means_read_them(decisions):
    decisions[0].append({**SURE, "files": chance(0.4)})
    assert decide().files is True


def test_a_doubt_about_the_side_means_both(decisions):
    decisions[0].append({**SURE, "about": pick("B", 0.4)})
    assert decide().sides == ("A", "B")


def test_everything_must_be_asked_for_clearly(decisions):
    decisions[0].append({**SURE, "everything": chance(0.7)})
    assert decide().everything is False
    decisions[0].append({**SURE, "everything": chance(0.95)})
    assert decide().everything is True


NORMAL = {"files": True, "about": "B", "wants": "bugs", "everything": False}


@pytest.mark.parametrize("answers", [[{**SURE, "wants": pick("differ", 0.3)}], []])
def test_an_unsure_or_silent_decision_model_is_replaced_by_a_normal_one(
    decisions, answers
):
    decisions[0].extend(answers)
    assert decide(FakeModel(decide_need=NORMAL)) == Need(True, ("B",), "bugs")


def test_when_nobody_decides_the_node_hears_it(decisions):
    with pytest.raises(DecideError):
        decide()


def test_with_one_work_nobody_is_asked_which_one(decisions):
    decisions[0].append({k: v for k, v in SURE.items() if k != "about"})
    assert decide(a="").sides == ("B",)
    assert "about" not in decisions[1][0][1]


# ---- do the notes answer it?


CHAT = {"history": ["why?"], "last_answer": "1. the rate", "notes": Notes()}


def test_a_follow_up_that_the_last_answer_holds_looks_at_nothing_new(decisions):
    decisions[0].extend([SURE, {"saved": chance(0.95)}])
    assert decide(**CHAT).saved is True
    assert "1. the rate" in decisions[1][1][0]


def test_a_doubt_about_the_notes_means_a_new_look(decisions):
    decisions[0].extend([SURE, {"saved": chance(0.6)}])
    assert decide(**CHAT).saved is False


def test_the_first_question_of_a_chat_has_no_notes_to_ask_about(decisions):
    decisions[0].append(SURE)
    decide()
    assert len(decisions[1]) == 1


def test_a_side_without_its_own_chance_means_both(decisions):
    about = {"about": Answer("choice", "B", {"A": 0.2})}
    decisions[0].append({**SURE, **about})
    assert decide().sides == ("A", "B")
