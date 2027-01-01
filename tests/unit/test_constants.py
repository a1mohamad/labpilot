"""A module-level constant must be declared once.

`VECTOR_TOP_N` was declared TWICE in `api/services.py`, identically, about 270
lines apart. The second shadowed the first, so editing the first one would have
changed nothing at run time and nothing would have said so - the same silent
class as a hardcoded registry: the file looks like it holds the decision and
one of the two copies is decoration.

Found 2026-09-18 while shipping slice 8 v3's measured value.
"""

from __future__ import annotations

import ast
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "labpilot"


def constants(tree: ast.Module) -> list[str]:
    """Names assigned at MODULE level, in CONSTANT_CASE."""
    names: list[str] = []
    for node in tree.body:
        targets: list[ast.expr] = []
        if isinstance(node, ast.Assign):
            targets = list(node.targets)
        elif isinstance(node, ast.AnnAssign):
            targets = [node.target]

        for target in targets:
            if isinstance(target, ast.Name) and target.id.isupper():
                names.append(target.id)
    return names


def test_no_module_level_constant_is_declared_twice():
    duplicated: dict[str, list[str]] = {}

    for path in sorted(PACKAGE.rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        repeated = [
            name for name, count in Counter(constants(tree)).items() if count > 1
        ]
        if repeated:
            duplicated[str(path.relative_to(ROOT))] = repeated

    assert not duplicated, (
        f"a second declaration silently shadows the first: {duplicated}"
    )


def test_no_search_keeps_more_than_it_found():
    """A cut that is larger than the window is not a cut, and nothing would say so. The
    numbers live in different packages, so no single module can check them."""
    from labpilot.api.asking import FIRST_CHUNKS
    from labpilot.api.tools.search import CHUNKS
    from labpilot.store.defaults import SEARCH_LIMIT

    assert 0 < CHUNKS <= SEARCH_LIMIT and 0 < FIRST_CHUNKS <= SEARCH_LIMIT


def test_the_limits_of_the_agent_keep_their_order():
    """The strong model reads less than the quick one (M131, M132). A reader of the
    loop has one job and more code than a check (M128). The answer reads the most: as
    much of a very big work as of one that it reads whole (M119)."""
    from labpilot.agent import BEST_TOKENS
    from labpilot.agent.first_round import READ_WHOLE_TOKENS, WHOLE_TOKENS
    from labpilot.api.answering import ANSWER_CODE_TOKENS
    from labpilot.api.job_code import JOB_TOKENS
    from labpilot.api.tools.compare import SIDE_TOKENS
    from labpilot.llm.routes import TASKS

    assert 2 * BEST_TOKENS < WHOLE_TOKENS <= 2 * SIDE_TOKENS
    assert 2 * SIDE_TOKENS < TASKS["compare"].prompt_tokens <= READ_WHOLE_TOKENS
    assert WHOLE_TOKENS < JOB_TOKENS < READ_WHOLE_TOKENS
    assert WHOLE_TOKENS < ANSWER_CODE_TOKENS == READ_WHOLE_TOKENS


def test_a_notebook_checkpoint_directory_is_never_walked():
    """Jupyter writes a stale near-copy of every notebook it saves.

    `.ipynb_checkpoints/<name>-checkpoint.ipynb` is not a build artifact, so no
    other skip rule catches it - and LabPilot is a notebook-first tool, so this
    is the duplicate its own users will have.

    MEASURED on the user's `titanic` repository: a real walk stored 463 chunks
    of which 181 (39.1%) were duplicate TEXT, almost all of it the checkpoint
    and two earlier versions of one notebook. Retrieval then picks between
    copies of one answer and the prompt can be handed the STALE one.
    """
    from labpilot.sources.defaults import SKIP_DIRECTORIES

    assert ".ipynb_checkpoints" in SKIP_DIRECTORIES
