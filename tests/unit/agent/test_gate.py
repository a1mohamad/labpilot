import logging

import pytest

from labpilot.agent import Correspondence, GateError
from labpilot.agent.gate import make_gate_node
from labpilot.agent.halt import make_halt_node
from labpilot.agent.route import after_gate

NONE = Correspondence("NONE", "different things")


def test_the_two_summaries_go_to_the_function_in_order_and_the_verdict_is_kept():
    seen = []

    def gate(a_id, b_id, summary_a, summary_b):
        seen.append((a_id, b_id, summary_a, summary_b))
        return NONE

    node = make_gate_node(gate)

    out = node(
        {
            "a": "A-1",
            "b": "B-1",
            "summary_a": " about memory ",
            "summary_b": "about images\n",
        }
    )

    assert out == {"correspondence": NONE}
    assert seen == [("A-1", "B-1", "about memory", "about images")]


@pytest.mark.parametrize(
    "state",
    [
        {"summary_a": "", "summary_b": "about images"},
        {"summary_a": "about memory", "summary_b": ""},
        {"summary_a": "   ", "summary_b": "about images"},
        {"summary_a": "about memory"},
        {},
    ],
)
def test_with_a_summary_missing_nothing_is_asked_and_the_key_is_still_written(state):
    def gate(a_id, b_id, summary_a, summary_b):
        raise AssertionError("no call is wanted")

    assert make_gate_node(gate)(state) == {"correspondence": None}


def test_a_gate_that_cannot_judge_lets_the_run_go_on_and_says_so(caplog):
    def gate(a_id, b_id, summary_a, summary_b):
        raise GateError("every tier failed")

    with caplog.at_level(logging.WARNING):
        out = make_gate_node(gate)(
            {"a": "A-1", "b": "B-1", "summary_a": "a", "summary_b": "b"}
        )

    assert out == {"correspondence": None}
    assert "every tier failed" in caplog.text


def test_a_bug_in_the_gate_is_not_hidden():
    def gate(a_id, b_id, summary_a, summary_b):
        raise RuntimeError("a bug of ours")

    with pytest.raises(RuntimeError):
        make_gate_node(gate)(
            {"a": "A-1", "b": "B-1", "summary_a": "a", "summary_b": "b"}
        )


@pytest.mark.parametrize(
    ("found", "following"),
    [
        (Correspondence("NONE", "x"), "halt"),
        (Correspondence("PARTIAL", "x"), "start"),
        (Correspondence("FULL", "x"), "start"),
        (None, "start"),
    ],
)
def test_only_a_clear_none_halts(found, following):
    assert after_gate({"correspondence": found}) == following


def test_a_state_with_no_verdict_does_not_halt():
    assert after_gate({}) == "start"


def test_the_halt_answers_from_the_summaries_and_the_reason():
    seen = []

    def halt_answer(summary_a, summary_b, reason):
        seen.append((summary_a, summary_b, reason))
        return "the halt answer"

    state = {
        "summary_a": "about memory",
        "summary_b": "about images",
        "correspondence": NONE,
    }

    assert make_halt_node(halt_answer)(state) == {"result": "the halt answer"}
    assert seen == [("about memory", "about images", "different things")]
