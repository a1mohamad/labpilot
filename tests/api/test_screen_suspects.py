"""The small question before the judges: does the code do it at all? (M107)"""

import pytest

from labpilot.agent import BUG_CHECK, Action, Case
from labpilot.api.tools import BugCheckTool, screen_suspects
from labpilot.api.tools import bug_check as bug_check_module
from labpilot.llm import AllFreeTiersExhausted
from labpilot.llm.decisions import Answer
from labpilot.llm.decisions.walk import Decided
from tests.fakes import FakeModel, work

SUSPECT = {"kind": "logic", "piece": 1, "how": "wrong", "effect": "changes"}


def many(count: int, body: str = "    return x / {n}"):
    code = "\n\n".join(f"def f{n}(x):\n{body.format(n=n)}" for n in range(count))
    lines = [
        {**SUSPECT, "line": body.format(n=n).strip(), "what": f"w{n}"}
        for n in range(count)
    ]
    return work("B", {"b.py": code}), {"suspects": lines}


def says_real(prompt: str) -> dict:
    count = prompt.split("=== THE SUSPECTS ===")[1].count(" It changes: ")
    one = {"example": "e", "reason": "r", "verdict": "real"}
    return {"verdicts": [{"n": n + 1, **one} for n in range(count)]}


@pytest.fixture
def chances(monkeypatch):
    asked = []

    def given(*values):
        def decide_with(models, text, questions, *, total_seconds):
            asked.append((text, len(questions)))
            answers = {n: Answer("noul", values[int(n)]) for n in questions}
            return Decided(models[0], answers)

        monkeypatch.setattr(screen_suspects, "decide_with", decide_with)
        return asked

    return given


def check(model, b):
    action = Action(BUG_CHECK, places=b.whole())
    return BugCheckTool((model,), (model, model)).run(action, Case("ok?", {"B": b}))


def test_a_suspect_that_misreads_the_code_never_reaches_a_judge(chances):
    b, found = many(3)
    asked = chances(0.9, 0.05, 0.31)
    model = FakeModel(list_suspects=found, judge_suspects=says_real)
    look = check(model, b)
    assert [f.what for f in look.findings] == ["w0", "w2"]
    assert all("w1" not in p for p in model.prompts_of("judge_suspects"))
    assert "return x / 1" in asked[0][0] and asked[0][1] == 3


def test_when_every_suspect_misreads_the_code_no_judge_is_asked(chances):
    b, found = many(2)
    chances(0.01, 0.02)
    model = FakeModel(list_suspects=found, judge_suspects=says_real)
    look = check(model, b)
    assert model.prompts_of("judge_suspects") == []
    assert look.findings == () and not look.failed
    assert "no suspect was right" in look.line


def test_a_suspect_whose_code_had_no_room_is_kept(chances, monkeypatch):
    """The small model says "no" about lines that it does not see."""
    monkeypatch.setattr(bug_check_module, "JUDGE_TOKENS", 60)
    b, found = many(6, "    return x / {n}  # some longer words to fill the line")
    asked = chances(*[0.01] * 6)
    model = FakeModel(list_suspects=found, judge_suspects=says_real)
    look = check(model, b)
    assert 0 < asked[0][1] < 6
    assert len(look.findings) == 6 - asked[0][1]


def test_without_the_small_model_the_judges_read_everything(monkeypatch):
    def nobody(*args, **given):
        raise AllFreeTiersExhausted(())

    monkeypatch.setattr(screen_suspects, "decide_with", nobody)
    b, found = many(2)
    model = FakeModel(list_suspects=found, judge_suspects=says_real)
    assert len(check(model, b).findings) == 2


def test_what_two_readers_named_goes_to_the_judges_whatever_the_small_model_says(
    chances,
):
    """Both readers put a real bug first, and the small model threw it out."""
    b, found = many(3)
    asked = chances(0.01, 0.01)
    both = FakeModel(list_suspects=found, judge_suspects=says_real)
    alone = {"suspects": [found["suspects"][1]]}
    other = FakeModel(list_suspects=alone, judge_suspects=says_real)
    action = Action(BUG_CHECK, places=b.whole())
    tool = BugCheckTool((both, other), (both, other))
    look = tool.run(action, Case("ok?", {"B": b}))
    assert [f.what for f in look.findings] == ["w1"]
    assert asked[0][1] == 2  # and it is not even asked about that one
