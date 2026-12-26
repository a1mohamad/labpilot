import pytest

from labpilot.agent import HALT_VERDICT, Correspondence, GateError
from labpilot.api import gate as gate_module
from labpilot.api.gate import HALT_MODEL, halt_answer, make_gate
from labpilot.llm import AllFreeTiersExhausted, Attempt, LLMResult
from labpilot.llm.decisions import Answer
from labpilot.llm.decisions.walk import Decided
from labpilot.prompts import GATE_MAX_TOKENS

GOOD = {"verdict": "NONE", "reason": "one is about memory, one about images"}


class FakeClient:
    def __init__(self, arguments=None, error=None):
        self.arguments = arguments
        self.error = error
        self.calls = []
        self.hooks = []

    def generate(self, prompt, *, max_tokens, tool=None, problem_with=None):
        self.calls.append((prompt, max_tokens, tool))
        self.hooks.append(problem_with)
        if self.error:
            raise self.error
        return LLMResult(
            text="{}", model="fake-model", tier=1, arguments=self.arguments
        )


@pytest.fixture
def says(monkeypatch):
    """What the decision model says: a chance, or None when no model answers."""
    asked = []

    def given(chance):
        def decide_with(models, text, questions):
            asked.append(text)
            if chance is None:
                raise AllFreeTiersExhausted(())
            return Decided(models[0], {"same": Answer("noul", chance)})

        monkeypatch.setattr(gate_module, "decide_with", decide_with)
        return asked

    return given


def test_two_works_that_surely_belong_together_ask_no_normal_model(says):
    asked, client = says(0.9), FakeClient(GOOD)
    long = "## WHAT IT IS\n" + "word " * 500

    assert make_gate(client)(long, "code that routes").verdict != HALT_VERDICT
    assert client.calls == []
    assert "code that routes" in asked[0] and "#" not in asked[0]
    assert len(asked[0].split()) < 100, "only the start of a summary is read"


@pytest.mark.parametrize("chance", [0.0, 0.49, None])
def test_a_decision_model_alone_never_stops_a_question(says, chance):
    """A wrong stop ends the whole analysis, so a normal model must confirm it."""
    says(chance)
    client = FakeClient({"verdict": "PARTIAL", "reason": "one covers a part"})

    assert make_gate(client)("a", "b").verdict == "PARTIAL"
    assert len(client.calls) == 1


def test_the_verdict_comes_back_as_a_correspondence():
    gate = make_gate(FakeClient(GOOD))

    assert gate("about memory", "about images") == Correspondence(
        "NONE", "one is about memory, one about images"
    )


def test_the_model_gets_the_prompt_the_budget_and_the_forced_tool():
    client = FakeClient(GOOD)

    make_gate(client)("about memory", "about images")

    prompt, max_tokens, tool = client.calls[0]
    assert "about memory" in prompt and "about images" in prompt
    assert max_tokens == GATE_MAX_TOKENS
    assert tool.name == "judge_correspondence"
    assert tool.parameters["required"] == ["verdict", "reason"]


def test_a_wrong_answer_is_sent_back_to_the_chain_by_the_problem_hook():
    client = FakeClient(GOOD)
    make_gate(client)("a", "b")
    hook = client.hooks[0]

    def result(arguments):
        return LLMResult(text="", model="m", tier=1, arguments=arguments)

    assert hook(result(GOOD)) is None
    assert "no arguments" in hook(result(None))
    assert "verdict" in hook(result({"verdict": "MAYBE", "reason": "x"}))
    assert "reason" in hook(result({"verdict": "NONE", "reason": " "}))


def test_when_every_tier_fails_the_error_is_the_gates_own():
    error = AllFreeTiersExhausted([Attempt(1, "m", "HTTP 429")])

    with pytest.raises(GateError, match="no tier"):
        make_gate(FakeClient(error=error))("a", "b")


def test_an_answer_with_no_arguments_is_a_gate_error():
    with pytest.raises(GateError, match="no tier"):
        make_gate(FakeClient(None))("a", "b")


def test_the_halt_answer_holds_the_reason_and_both_summaries():
    result = halt_answer("about memory", "about images", "they differ")

    assert "they differ" in result.text
    assert "A: about memory" in result.text
    assert "B: about images" in result.text
    assert result.text.index("A: about memory") < result.text.index("B: about images")


def test_the_halt_answer_says_who_wrote_it_and_that_it_finished():
    result = halt_answer("a", "b", "c")

    assert result.model == "correspondence gate"
    assert result.model == HALT_MODEL
    assert result.tier == 0
    assert result.finish_reason == "stop"
    assert result.attempts == ()
