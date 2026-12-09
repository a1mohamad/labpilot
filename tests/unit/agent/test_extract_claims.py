import logging

import pytest

from labpilot.agent import Claim, ClaimsError, Plan, Query, allowed_steps, build_graph
from labpilot.agent.extract_claims import make_claims_node
from labpilot.ingest import Chunk

CLAIMS = (
    Claim(
        "the time step is 0.01 s",
        "[paper.md · 4 Setup · lines 10-19]",
        "time step is 0.01 s",
    ),
)
WANTS = Plan(steps=("find_differences",), queries=(Query("B", "time step"),))
NOT_WANTED = Plan(steps=("summarize",), queries=(Query("B", "time step"),))
FOUND = Chunk(
    text="dt = 0.01",
    source="solver.py",
    start_line=1,
    end_line=1,
    side="B",
    artifact_id="B-1",
    chunk_index=0,
)


SIDES = {"A": "stored A", "B": "stored B"}


class Boom(Exception):
    pass


def run(plan, *, fits_value, extract="default", order=None, a="A-1"):
    order = [] if order is None else order
    if extract == "default":

        def extract(a):
            order.append(("claims", a))
            return CLAIMS

    def stuff(sides, question):
        order.append("stuff")
        return (FOUND,), None

    def rank_side(question, pile):
        order.append("rank")
        return pile

    def generate(prompt):
        order.append("generate")
        return "the result"

    graph = build_graph(
        measure=lambda a, b: SIDES,
        fits=lambda sides, question, last_answer: fits_value,
        stuff=stuff,
        search_one=lambda sides, query: (FOUND,),
        totals_of=lambda sides: {"A": 1, "B": 1},
        rank_side=rank_side,
        plan=lambda question, a, b: order.append("plan") or plan,
        make_prompt=lambda chunks, **_: ("the prompt", chunks),
        generate=generate,
        extract_claims=extract,
    )
    final = graph.invoke({"question": "why?", "a": a, "b": "B-1"})
    return final, order


def test_the_claims_are_no_step_of_their_own_they_come_with_the_differences():
    # The claims give the differences A's facts, so they run when the
    # differences run, and the planner cannot choose them alone.
    assert "extract_claims" not in allowed_steps(("A", "B"))
    assert "find_differences" in allowed_steps(("A", "B"))
    assert "find_differences" not in allowed_steps(("B",))


def test_the_node_reads_the_reference_and_returns_the_claims():
    seen = []

    def extract(a):
        seen.append(a)
        return CLAIMS

    result = make_claims_node(extract)({"question": "why?", "a": "A-1"})

    assert result == {"claims": CLAIMS}
    assert seen == ["A-1"]


def test_when_no_claims_can_be_made_the_node_gives_none_and_logs_why(caplog):
    def extract(a):
        raise ClaimsError("the reference is too big")

    with caplog.at_level(logging.WARNING):
        result = make_claims_node(extract)({"question": "why?", "a": "A-1"})

    assert result == {"claims": ()}
    assert "the reference is too big" in caplog.text


def test_any_other_error_reaches_the_caller_unchanged():
    def extract(a):
        raise Boom("a bug")

    with pytest.raises(Boom):
        make_claims_node(extract)({"question": "why?", "a": "A-1"})


def test_the_claims_step_runs_before_the_planner():
    # D165: the planner reads A's claims, so they come first (stored at upload,
    # so this step normally only reads them).
    _, order = run(WANTS, fits_value=False)

    assert order == [("claims", "A-1"), "plan", "rank", "generate"]


@pytest.mark.parametrize("plan", [WANTS, NOT_WANTED])
@pytest.mark.parametrize("fits_value", [True, False])
def test_the_claims_are_read_whatever_the_plan_and_the_size(plan, fits_value):
    # The claims run before the planner, so no plan and no size can skip them;
    # nothing after the planner asks for them again.
    _, order = run(plan, fits_value=fits_value)

    assert order[:2] == [("claims", "A-1"), "plan"]
    assert order.count(("claims", "A-1")) == 1
    assert order[-1] == "generate"


def test_a_question_with_no_reference_asks_for_no_claims():
    final, order = run(WANTS, fits_value=False, a=None)

    assert final["claims"] == ()
    assert not any(isinstance(item, tuple) for item in order)


def test_without_a_function_there_is_no_claims_step_even_with_differences_planned():
    graph = build_graph(
        measure=lambda a, b: SIDES,
        fits=lambda sides, question, last_answer: True,
        stuff=lambda sides, question: ((FOUND,), None),
        search_one=lambda sides, query: (FOUND,),
        totals_of=lambda sides: {"A": 1},
        rank_side=lambda question, pile: pile,
        plan=lambda question, a, b: WANTS,
        make_prompt=lambda chunks, **_: ("the prompt", chunks),
        generate=lambda prompt: "the result",
    )

    final = graph.invoke({"question": "why?", "a": "A-1", "b": "B-1"})

    assert "extract_claims" not in graph.get_graph().nodes
    assert final["result"] == "the result"
    assert "claims" not in final


def test_a_failed_extraction_does_not_stop_the_answer():
    def extract(a):
        raise ClaimsError("no tier answered")

    final, order = run(WANTS, fits_value=False, extract=extract)

    assert final["claims"] == ()
    assert order[-1] == "generate"
