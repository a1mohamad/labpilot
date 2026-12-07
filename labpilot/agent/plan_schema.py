from labpilot.agent.errors import PlanError
from labpilot.agent.plan import Plan, Query
from labpilot.agent.plan_check import allowed_steps
from labpilot.ingest import SIDES, Side

PLAN_TOOL_NAME = "make_plan"

# D155: at most this many focus lines are kept (the prompt asks for 1 to 4; up
# to three parts of a vague question, and a parent file beside them).
MAX_FOCUS = 6


def plan_schema(sides: tuple[Side, ...]) -> dict[str, object]:
    # "focus" comes first: the model plans before it writes the queries (v7+).
    return {
        "type": "object",
        "properties": {
            "focus": {"type": "array", "items": {"type": "string"}},
            "steps": {
                "type": "array",
                "items": {"type": "string", "enum": list(allowed_steps(sides))},
            },
            "queries": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "side": {"type": "string", "enum": list(sides)},
                        "text": {"type": "string"},
                        "file": {"type": "string"},
                    },
                    "required": ["side", "text"],
                },
            },
            "ask": {"type": "string"},
            "about": {"type": "string", "enum": [*SIDES, "both"]},
            "files": {"type": "boolean"},
            "fresh": {"type": "boolean"},
        },
        "required": ["focus", "steps", "queries"],
    }


def _text_or_empty(arguments: dict[str, object], name: str) -> str:
    value = arguments.get(name, "")
    if value is None:
        return ""
    if not isinstance(value, str):
        raise PlanError(f"'{name}' must be text, got {type(value).__name__}")
    return value


def _focus(arguments: dict[str, object]) -> tuple[str, ...]:
    """The focus lines; a missing focus is (), as in a plan before v7."""
    value = arguments.get("focus")
    if value is None:
        return ()
    if not isinstance(value, list) or not all(isinstance(x, str) for x in value):
        raise PlanError(f"'focus' must be a list of text, got {type(value).__name__}")
    lines = [" ".join(line.split()) for line in value]
    return tuple(line for line in lines if line)[:MAX_FOCUS]


def read_plan(arguments: dict[str, object]) -> Plan:
    steps = arguments.get("steps")
    queries = arguments.get("queries")
    if not isinstance(steps, list) or not all(isinstance(s, str) for s in steps):
        raise PlanError(f"'steps' must be a list of text, got {type(steps).__name__}")
    if not isinstance(queries, list):
        raise PlanError(f"'queries' must be a list, got {type(queries).__name__}")

    made: list[Query] = []
    for item in queries:
        if not (
            isinstance(item, dict)
            and isinstance(item.get("side"), str)
            and isinstance(item.get("text"), str)
        ):
            raise PlanError("every query needs a 'side' and a 'text', both text")
        file = item.get("file") or ""
        if not isinstance(file, str):
            raise PlanError(f"a query's 'file' must be text, got {type(file).__name__}")
        made.append(Query(item["side"], item["text"], file.strip()))

    ask = _text_or_empty(arguments, "ask")

    about = arguments.get("about", "both")
    if about is None:
        about = "both"
    if not isinstance(about, str):
        raise PlanError(f"'about' must be text, got {type(about).__name__}")

    flags: list[bool] = []
    for name, default in (("files", True), ("fresh", False)):
        flag = arguments.get(name, default)
        if flag is None:
            flag = default
        if not isinstance(flag, bool):
            raise PlanError(f"'{name!r}' must be a boolean, got {type(flag).__name__}")
        flags.append(flag)

    return Plan(
        steps=tuple(steps),
        queries=tuple(made),
        ask=" ".join(ask.split()),
        about=about,
        files=flags[0],
        fresh=flags[1],
        focus=_focus(arguments),
    )
