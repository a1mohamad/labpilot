"""Show how the routes would change with the PROPOSED tables.

    python -m scripts.routing.compare_routes          the first 3 models of each task
    python -m scripts.routing.compare_routes --top 5

Calls no model. It computes every route twice: with the tables in labpilot/llm/
(today) and with the tables in artifacts/routing-bench/proposed/ (what
write_ratings.py and analyze_bench.py wrote). A task whose first models change is
printed with both lists. Review those before you run the scripts with --apply.
weekly.py uses `changes` for the same question about its own proposal.

Why the first 3: a call almost always ends on one of them, so a change lower in
a route seldom changes what the person waits for.
"""

from __future__ import annotations

import argparse
import runpy
from contextlib import contextmanager

from labpilot.llm import routes
from scripts.routing._common import PROPOSED


def _models(names, top):
    seen = []
    for name in names:
        model = name.split(" (key")[0]
        if model not in seen:
            seen.append(model)
        if len(seen) == top:
            break
    return seen


@contextmanager
def _other_tables(**tables):
    """The routes, computed with other tables for a moment (the formula stays)."""
    before = {name: getattr(routes, name) for name in tables}
    for name, value in tables.items():
        setattr(routes, name, value)
    try:
        yield
    finally:
        for name, value in before.items():
            setattr(routes, name, value)


def first_models(top: int = 3) -> dict[str, list[str]]:
    return {task: _models(routes.route(task), top) for task in routes.TASKS}


def difference(before: dict, after: dict) -> list[str]:
    lines = []
    for task, was in before.items():
        if was != after[task]:
            lines += [
                f"- `{task}`",
                f"  - today: {' | '.join(was)}",
                f"  - new: {' | '.join(after[task])}",
            ]
    return lines


def changes(
    table: dict, dead: set[str], not_trusted: set[str], chain: tuple = ()
) -> list[str]:
    """The tasks whose first 3 models change. `table`: rows without the other keys.
    `chain`: the tiers of tomorrow, when models are added; else those of today."""
    chain = chain or routes.CHAIN
    rows = dict(table)
    for t in chain:  # the other Google keys copy the row of the first
        rows.setdefault(t.name, table.get(t.name.split(" (key ")[0]))
    live = {name: row for name, row in rows.items() if row and name not in dead}
    before = first_models()
    with _other_tables(
        RATINGS=live, KNOWN_DEAD=dead, NOT_TRUSTED=not_trusted, CHAIN=chain
    ):
        after = first_models()
    return difference(before, after)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--top", type=int, default=3)
    args = ap.parse_args()

    tables = {}
    for name in ("RATINGS", "ACCURACY"):
        path = PROPOSED / f"{name.lower()}.py"
        if path.exists():
            tables[name] = runpy.run_path(str(path))[name]
    if not tables:
        print(
            f"nothing proposed in {PROPOSED}: "
            "run write_ratings.py or analyze_bench.py write"
        )
        return
    before = first_models(args.top)
    with _other_tables(**tables):
        after = first_models(args.top)
    print("\n".join(difference(before, after)))
    moved = sum(before[task] != after[task] for task in before)
    print(f"\n{moved} of {len(before)} tasks change in their first {args.top} models")


if __name__ == "__main__":
    main()
