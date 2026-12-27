"""Fakes that several test folders share: a work in memory, a graph of fakes, and a
model whose answers are prepared by the name of the tool it is offered."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from labpilot.agent import Notes, Parts, TurnError, Work, need
from labpilot.agent.clear_schema import ClearQuestion
from labpilot.agent.correspondence import Correspondence
from labpilot.agent.start import Copied
from labpilot.agent.tools import FollowLinksTool, Look, ReadTool, TextSearchTool
from labpilot.agent.turn_schema import Choice, Turn
from labpilot.ingest import Chunk
from labpilot.llm import AllFreeTiersExhausted, LLMResult

A_CODE = "RATE = 0.1\n\n\ndef train(x):\n    return x * RATE\n"
B_CODE = "RATE = 0.5\n\n\ndef train(x):\n    return x * RATE\n"


def work(side: str, files: dict[str, str]) -> Work:
    """One chunk for each file; the ids start at 100, so an id is never a position."""
    chunks = [
        Chunk(text, source, 1, text.count("\n") + 1, side, f"{side}-1", 100 + n)
        for n, (source, text) in enumerate(files.items())
    ]
    return Work(side, f"{side}-1", chunks, files)


class FakeTool:
    """Gives prepared looks, one for each call, and remembers what it was asked."""

    def __init__(self, name: str, *looks: Look) -> None:
        self.name = name
        self.looks = list(looks) or [Look(f"{name}: nothing was found")]
        self.actions: list = []

    def run(self, action, case) -> Look:
        self.actions.append(action)
        return self.looks.pop(0) if len(self.looks) > 1 else self.looks[0]


DONE = Turn(guesses=(), seen=(), actions=(), done=True)


class Graph:
    """The parts of a graph made of fakes. `calls` names what ran, in order."""

    def __init__(self, *, a: Work | None = None, b: Work | None = None) -> None:
        self.calls: list[Any] = []
        self.works = {
            "A": a or work("A", {"a.py": A_CODE}),
            "B": b or work("B", {"b.py": B_CODE}),
        }
        self.need = need.Need(True, ("A", "B"), need.DIFFER)
        self.verdict: Any = Correspondence("FULL", "the same work")
        self.clear: Any = None
        self.copied = Copied()
        # The best places of each side; without them a normal model chooses.
        self.best: Any = TurnError("no decision model")
        self.choice: Any = Choice(("a.py",), ("b.py",), (), ())
        self.turns: list[Any] = [DONE]
        self.found = ()
        self.known: Notes | None = None
        self.compare = FakeTool("compare")
        self.bug_check = FakeTool("bug_check")
        self.analyze = FakeTool("analyze_results")
        self.states: list[dict] = []

    def _say(self, name: str, value: Any) -> Any:
        self.calls.append(name)
        if isinstance(value, Exception):
            raise value
        return value

    def _turn(self, state, case) -> Turn:
        self.states.append(dict(state))
        turn = self.turns.pop(0) if len(self.turns) > 1 else self.turns[0]
        return self._say("turn", turn)

    def _answer(self, state) -> str:
        self.states.append(dict(state))
        return self._say("answer", f"answer to {state['question']}")

    def parts(self, **over: Any) -> Parts:
        works = self.works
        tools = [ReadTool(), TextSearchTool(), FollowLinksTool()]
        given: dict[str, Any] = {
            "load": lambda a, b: {s: works[s] for s, i in (("A", a), ("B", b)) if i},
            "summarize": lambda i: self._say(f"summarize {i}", f"summary of {i}"),
            "extract_claims": lambda i: self._say("claims", ()),
            "clear": lambda state: self._say(
                "clear", self.clear or ClearQuestion(state["question"])
            ),
            "decide": lambda state: self._say("decide", self.need),
            "gate": lambda a, b, sa, sb: self._say("gate", self.verdict),
            "halt_answer": lambda sa, sb, why: self._say("halt", f"halt: {why}"),
            "check_copies": lambda works: self._say("copies", self.copied),
            "best_places": lambda case: self._say("best", self.best),
            "choose": lambda state, case: self._say("choose", self.choice),
            "search": lambda work, queries, files: tuple(
                chunk
                for chunk in self._say("search", self.found)
                if chunk.side == work.side
            ),
            "tools": {
                t.name: t for t in (*tools, self.compare, self.bug_check, self.analyze)
            },
            "take_turn": self._turn,
            "answer": self._answer,
            "answer_text": str,
            "known": (lambda state: self.known) if self.known else None,
        }
        return Parts(**{**given, **over})


class FakeModel:
    """A client of `llm/` with prepared answers.

    `tools` maps the name of an offered tool to its arguments (a dict, a list of dicts
    for one call after the other, or a function of the prompt); `text` answers a call
    without a tool. A tool with no answer means that no tier answered.
    """

    def __init__(self, text: Any = "the answer", **tools: Any) -> None:
        self.text = text
        self.tools = tools
        self.prompts: list[tuple[str, str]] = []

    def prompts_of(self, name: str) -> list[str]:
        return [prompt for tool, prompt in self.prompts if tool == name]

    def generate(
        self,
        prompt: str,
        *,
        max_tokens: int = 0,
        tool: Any = None,
        problem_with: Callable[[LLMResult], str | None] | None = None,
    ) -> LLMResult:
        name = tool.name if tool is not None else ""
        self.prompts.append((name, prompt))
        given = self.tools.get(name) if name else self.text
        if isinstance(given, list):
            given = given.pop(0) if len(given) > 1 else given[0]
        if callable(given):
            given = given(prompt)
        if given is None or isinstance(given, Exception):
            raise AllFreeTiersExhausted(())
        result = LLMResult(
            text=given if isinstance(given, str) else "",
            model="fake",
            tier=1,
            finish_reason="stop",
            arguments=given if isinstance(given, dict) else None,
        )
        if problem_with is not None and problem_with(result) is not None:
            raise AllFreeTiersExhausted(())
        return result


# ---- one whole question: a small pair with one difference, and a model that finds it

TRAIN = (
    'RATE = {}\n\n\ndef train(x):\n    """Test accuracy: {}."""\n    return x * RATE\n'
)
TRAIN_A, TRAIN_B = TRAIN.format(0.1, 0.91), TRAIN.format(0.5, 0.72)

NEED = {"files": True, "about": "AB", "wants": "differ", "everything": False}
CLEAR = {
    "wish": "w",
    "subject": "s",
    "missing": [],
    "clear_question": "Why is B worse?",
}
RATE = {
    "a_piece": 1,
    "a_line": "RATE = 0.1",
    "b_piece": 1,
    "b_line": "RATE = 0.5",
    "what": "the rate",
    "how": "it overshoots",
    "effect": "changes",
}
SUPPORTED = {"text": "the rate", "why": "w", "status": "supported", "findings": [1]}
LAST_TURN = {"guesses": [SUPPORTED], "actions": [], "done": True}


def investigator(**given: Any) -> FakeModel:
    """A model that finds the one difference of TRAIN_A and TRAIN_B, supports it in its
    last turn and writes a short answer. A keyword replaces the answer of one tool."""
    answers = {
        "text": 'The rate is higher [B-0 "RATE = 0.5"].',
        "write_question": CLEAR,
        "decide_need": NEED,
        "judge_correspondence": {"verdict": "FULL", "reason": "the same"},
        "list_differences": {"differences": [RATE]},
        "list_suspects": {"suspects": []},
        "take_turn": LAST_TURN,
    }
    return FakeModel(**{**answers, **given})


def one_reading_fails(difference: dict = RATE) -> list[dict | None]:
    """For `list_differences`: one of the two readings gets no answer. So the first
    check leaves something open, and the agent takes a turn."""
    return [{"differences": [difference]}, None]
