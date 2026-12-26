import logging
from collections.abc import Callable

from labpilot.agent import (
    GATE_TOOL_NAME,
    PARTIAL,
    Correspondence,
    GateError,
    gate_schema,
    read_correspondence,
)
from labpilot.api.tool_calls import ask_tool
from labpilot.llm import (
    AllFreeTiersExhausted,
    DecisionModel,
    LLMClient,
    LLMResult,
    Tool,
    decide_with,
    yes_no,
)
from labpilot.prompts import (
    GATE_MAX_TOKENS,
    GATE_VERSION,
    SAME_WORK,
    SAME_WORK_NO,
    SAME_WORK_YES,
    build_gate_prompt,
    gate_text,
)

logger = logging.getLogger(__name__)

TOOL_DESCRIPTION = "say whether two works correspond."

# Measured on 108 pairs, one run (M102): real pairs and works of one field against works
# of other fields. Right at 0.5: Decision 2 108, Decision 1 107, clef-2 107, in 0.4 s;
# the normal model needs 3 to 15 s.
GATE_MODELS = (
    DecisionModel("GOOGLE", "gemini-decision-2"),
    DecisionModel("GOOGLE", "gemini-decision-1"),
    DecisionModel("CLOUDFLARE", "@cf/cloudflare/clef-2"),
)
SAME_FROM = 0.5
_SAME = {"same": yes_no(SAME_WORK, yes=SAME_WORK_YES, no=SAME_WORK_NO)}

# No model wrote the text of a halt, and the page shows who answered.
HALT_MODEL = "correspondence gate"


def surely_belong(summary_a: str, summary_b: str) -> bool:
    """True when a decision model says so. False is no verdict: a "no" stops the whole
    question, so a normal model has to confirm it and to say why."""
    try:
        got = decide_with(GATE_MODELS, gate_text(summary_a, summary_b), _SAME)
    except AllFreeTiersExhausted:
        return False
    chance = got.answers["same"].value
    logger.info("gate: the same task or method %.2f (%s)", chance, got.model.model)
    return chance >= SAME_FROM


def make_gate(client: LLMClient) -> Callable[[str, str], Correspondence]:
    tool = Tool(
        name=GATE_TOOL_NAME,
        description=TOOL_DESCRIPTION,
        parameters=gate_schema(),
    )

    def gate(summary_a: str, summary_b: str) -> Correspondence:
        if surely_belong(summary_a, summary_b):
            return Correspondence(PARTIAL, "They deal with the same task or method.")
        found = ask_tool(
            client,
            build_gate_prompt(summary_a, summary_b),
            tool=tool,
            max_tokens=GATE_MAX_TOKENS,
            read=read_correspondence,
            errors=(GateError,),
        )
        if found is None:
            raise GateError("no tier could judge it")
        logger.info("gate v%d: %s", GATE_VERSION, found.verdict)
        return found

    return gate


def halt_answer(summary_a: str, summary_b: str, reason: str) -> LLMResult:
    """The answer when the gate says NONE: the two summaries and the reason.

    It is a prepared text and no model is called, so a halt costs nothing more.
    """
    text = "\n\n".join(
        [
            "I did not compare these two, because they do not seem to be about "
            "the same work.",
            f"Why: {reason}",
            f"A: {summary_a}",
            f"B: {summary_b}",
            "To go on, add the file you meant to compare, or ask your question "
            "about one of the files alone.",
        ]
    )
    return LLMResult(
        text=text,
        model=HALT_MODEL,
        tier=0,
        finish_reason="stop",
    )
