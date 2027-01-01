"""The graph: a small fixed workflow with the loop of ONE investigator inside (D170).

    summaries, claims -> clear -> [ask the user] -> decide -> [gate] -> start
      -> [choose] -> first look -> think -> act -> think ... -> prove -> respond

`think` reads the notebook and plans jobs, `act` lets readers work on them and opens
what they ask for. Code keeps the list and decides the end (stop_rules.py). The mode
(mode.py) only says how much of this a question may use; Quick goes from the first look
to `prove` and to the answer. This file only connects: every node is a file of its own,
and the choices on the edges are in route.py.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from labpilot.agent import route
from labpilot.agent.act import JudgeSuspects, ReadJob, SecondLook, make_act_node
from labpilot.agent.ask_user import make_ask_user_node
from labpilot.agent.cases import Load
from labpilot.agent.choose import (
    BestPlaces,
    Choose,
    SearchInside,
    make_choose_node,
)
from labpilot.agent.claim import Claim
from labpilot.agent.clear import Clear, make_clear_node
from labpilot.agent.correspondence import Correspondence
from labpilot.agent.decide import Decide, make_decide_node
from labpilot.agent.extract_claims import make_claims_node
from labpilot.agent.first_check import make_first_check_node
from labpilot.agent.full_check import make_full_check_node
from labpilot.agent.gate import make_gate_node
from labpilot.agent.halt import make_halt_node
from labpilot.agent.job import READINGS
from labpilot.agent.mode import MOST_ROUNDS
from labpilot.agent.prove import CheckFindings, make_prove_node
from labpilot.agent.remember import make_remember_node
from labpilot.agent.repeats import FindRepeats
from labpilot.agent.respond import Answer, make_respond_node
from labpilot.agent.run_actions import Tools
from labpilot.agent.start import CheckCopies, Known, make_start_node
from labpilot.agent.state import State
from labpilot.agent.summarize import make_summarize_node
from labpilot.agent.think import StatementJobs, TakeTurn, make_think_node
from labpilot.timing import timed

# LangGraph's own default is about 10,000 steps. A round is one turn of the investigator
# and a few readings, one more turn ends the loop, and about a dozen steps stand around
# it. So a graph that forgets to stop is stopped here.
MAX_STEPS = (MOST_ROUNDS + 1) * (1 + READINGS) + 16


@dataclass(frozen=True, slots=True, kw_only=True)
class Parts:
    """What the graph is made of. `agent/` is core: it may not import a model, a
    database or the prompts, so `api/` hands every function in (D7)."""

    load: Load
    summarize: Callable[[str], str]
    extract_claims: Callable[[str], tuple[Claim, ...]]
    clear: Clear
    decide: Decide
    gate: Callable[[str, str, str, str], Correspondence]
    halt_answer: Callable[[str, str, str], Any]
    check_copies: CheckCopies
    best_places: BestPlaces
    choose: Choose
    search: SearchInside
    tools: Tools
    take_turn: TakeTurn
    statement_jobs: StatementJobs
    read_job: ReadJob
    judge_suspects: JudgeSuspects
    find_repeats: FindRepeats
    check_findings: CheckFindings
    answer: Answer
    answer_text: Callable[[Any], str]
    known: Known | None = None
    second_look: SecondLook | None = None


def build_graph(
    parts: Parts, *, checkpointer: BaseCheckpointSaver | None = None
) -> CompiledStateGraph:
    load, tools = parts.load, parts.tools
    nodes = {
        "summarize_a": make_summarize_node("a", parts.summarize),
        "summarize_b": make_summarize_node("b", parts.summarize),
        "extract_claims": make_claims_node(parts.extract_claims),
        "clear": make_clear_node(parts.clear),
        "ask_user": make_ask_user_node(),
        "decide": make_decide_node(parts.decide),
        "gate": make_gate_node(parts.gate),
        "halt": make_halt_node(parts.halt_answer),
        "start": make_start_node(load, parts.check_copies, parts.known),
        "choose": make_choose_node(load, parts.best_places, parts.choose, parts.search),
        "first_check": make_first_check_node(load, tools, parts.find_repeats),
        "full_check": make_full_check_node(load, tools, parts.find_repeats),
        "think": make_think_node(
            load,
            parts.take_turn,
            parts.statement_jobs,
            second_look=parts.second_look is not None,
        ),
        "act": make_act_node(
            load,
            parts.read_job,
            parts.judge_suspects,
            tools,
            parts.find_repeats,
            parts.second_look,
        ),
        "prove": make_prove_node(load, parts.check_findings),
        "respond": make_respond_node(parts.answer),
        "remember": make_remember_node(parts.answer_text),
    }
    builder = StateGraph(State)
    for name, node in nodes.items():
        # Every node reports its own seconds, and names itself for its model calls.
        builder.add_node(name, timed(name, node))

    # What the upload stored is read first; the three do not need each other.
    stored = ["summarize_a", "summarize_b", "extract_claims"]
    for name in stored:
        builder.add_edge(START, name)
    builder.add_edge(stored, "clear")
    # Without a saved chat nobody can answer a question of ours, so none is asked.
    pause = checkpointer is not None
    if pause:
        builder.add_conditional_edges(
            "clear", route.after_clear, ["ask_user", "decide"]
        )
    else:
        builder.add_edge("clear", "decide")
    builder.add_edge("ask_user", "decide")
    builder.add_conditional_edges(
        "decide", route.after_decide, ["respond", "gate", "start"]
    )
    builder.add_conditional_edges("gate", route.after_gate, ["halt", "start"])
    builder.add_conditional_edges(
        "start", route.after_start, ["respond", "full_check", "first_check", "choose"]
    )
    builder.add_edge("choose", "first_check")
    builder.add_conditional_edges(
        "first_check", route.after_first_check, ["prove", "respond", "think"]
    )
    builder.add_conditional_edges(
        "full_check", route.after_first_check, ["prove", "respond", "think"]
    )
    builder.add_conditional_edges(
        "think", route.after_think, ["act", "prove", "respond"]
    )
    builder.add_conditional_edges("act", route.after_act, ["act", "think"])
    builder.add_edge("prove", "respond")
    builder.add_edge("respond", "remember")
    builder.add_edge("halt", "remember")
    builder.add_edge("remember", END)
    return builder.compile(checkpointer=checkpointer).with_config(
        recursion_limit=MAX_STEPS
    )
