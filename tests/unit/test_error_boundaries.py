"""Every error the entry layer can meet must be handled, or named as an exception.

Same family as test_packaging and test_architecture: it crosses every package,
it reads source rather than calling it, and nothing else notices when the rule
it holds is broken.

The rule exists because this project has been bitten by the same shape three
times, and CLAUDE.md predicts a fourth:

    slice 3  a malformed notebook raised LoaderError, which was not an
             ApiError, so it reached the 500 handler - reported as OUR bug
             rather than as the user's file.
    slice 3  the same error inside chunk_source silently truncated an entire
             repository walk, because a generator stops at the first raise.
    slice 4  the closing review predicted that wiring store/ would send
             UnknownArtifact, ModelMismatch, ConnectionFailed, NotConfigured
             and EmbeddingError straight to the 500 handler.

A new exception does not appear in an old `except` clause, and the failure it
causes is a 500 or a silent truncation - never a message naming the real cause.
So the boundary is checked by a test instead of by remembering.
"""

from __future__ import annotations

import ast
import importlib
import pathlib

API = pathlib.Path(__file__).resolve().parents[2] / "labpilot" / "api"

# Errors the entry layer genuinely may leave alone, each with the reason it is
# safe. This is the "pin the exceptions by name" pattern used for
# OUTPUT_TOO_SMALL: a deliberate gap is documented, and an accidental one
# breaks the build.
ALLOWED_TO_ESCAPE: dict[str, str] = {
    # LLMClient's own loop catches this per tier and moves to the next one, so
    # it cannot reach api/. AllFreeTiersExhausted is the one that does escape,
    # and asking.py and summaries.py catch it.
    "LLMError": "the fallback chain swallows it inside LLMClient",
    # rerank() catches this PER TIER and walks to the next one, ending in
    # skip() rather than an exception - so it cannot reach api/ at all. Exactly
    # the LLMError case: a chain that degrades on purpose swallows its own
    # failures, and the degradation is visible as Ranking.model == SKIP.
    "RerankError": "the rerank chain swallows it and ends in skip()",
    # Slice 7 wired the repository door, so every concrete source failure is
    # now mapped: SourceTooLarge -> 413, UnsafeArchive -> 422, and the three
    # ways a source will not open -> 422. Only the base class is left, and
    # nothing raises it.
    "SourceError": (
        "never raised directly - only its subclasses are, and all are caught"
    ),
    "StoreError": (
        "never raised directly - only its subclasses are, and both are caught"
    ),
    # Raised in api/ when no model gives a usable answer, and caught by the node of the
    # graph that asked: the run goes on in a safe way, so ask() never lets them out.
    "ClearError": "the clear node goes on with the person's own words",
    "DecideError": "the decide node takes the safe default",
    "TurnError": "the choose node searches instead, the think node ends the loop",
    "ClaimsError": "the claims node goes on without claims",
    "GateError": "the gate node lets the run go on",
    # Raised by the readers and caught by ask_tool, which asks the next model.
    "DifferencesError": "ask_tool catches it and asks the next model",
    "BugsError": "ask_tool catches it and asks the next model",
    "StillReading": "the act node goes on and asks again after the next round",
    "ResultsError": "ask_tool catches it and asks the next model",
}


def _api_source() -> list[ast.Module]:
    return [
        ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for path in sorted(API.rglob("*.py"))
    ]


def _packages_the_api_imports(trees) -> set[str]:
    found = set()
    for tree in trees:
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module:
                parts = node.module.split(".")
                if parts[0] == "labpilot" and len(parts) > 1 and parts[1] != "api":
                    found.add(parts[1])
    return found


def _names_the_api_catches(trees) -> set[str]:
    caught = set()
    for tree in trees:
        for node in ast.walk(tree):
            if isinstance(node, ast.ExceptHandler) and node.type is not None:
                raised = (
                    node.type.elts if isinstance(node.type, ast.Tuple) else [node.type]
                )
                caught.update(ast.unparse(name).split(".")[-1] for name in raised)
    return caught


def _errors_exported_by(package: str) -> set[str]:
    module = importlib.import_module(f"labpilot.{package}")
    return {
        name
        for name in getattr(module, "__all__", ())
        if isinstance(getattr(module, name, None), type)
        and issubclass(getattr(module, name), Exception)
    }


def test_every_error_the_api_can_meet_is_caught_or_named():
    trees = _api_source()
    caught = _names_the_api_catches(trees)

    unhandled: dict[str, set[str]] = {}
    for package in sorted(_packages_the_api_imports(trees)):
        missing = _errors_exported_by(package) - caught - set(ALLOWED_TO_ESCAPE)
        if missing:
            unhandled[package] = missing

    assert not unhandled, (
        f"the API imports {sorted(unhandled)} and would let "
        f"{sorted(n for names in unhandled.values() for n in names)} reach the "
        f"500 handler, which reports the user's input as OUR bug. Catch each "
        f"one in a module of api/ and map it to an ApiError, or add it to "
        f"ALLOWED_TO_ESCAPE with the reason it is safe."
    )


def test_the_escape_list_does_not_outlive_its_reason():
    """An allowlist that names errors nobody imports any more is a lie.

    It would also hide a real gap: a name left behind here silences the check
    for that name for ever, including on a package that later starts using it.
    """
    trees = _api_source()
    reachable = set()
    for package in _packages_the_api_imports(trees):
        reachable |= _errors_exported_by(package)

    stale = sorted(set(ALLOWED_TO_ESCAPE) - reachable)

    assert not stale, (
        f"{stale} are listed as deliberately unhandled, but the API no longer "
        f"imports the package that raises them. Delete these entries."
    )
