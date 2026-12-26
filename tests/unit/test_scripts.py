"""The scripts are code nobody runs on every push, so they rot quietly.

D45 split `api/services.py` and renamed several functions, and slice 5 removed the
one-shot search. A script that still names a removed function fails only the day
somebody runs it - often in the middle of a measurement, hours in. Reading the
imports costs nothing and runs on every push.
"""

from __future__ import annotations

import ast
import importlib
import importlib.util
import inspect
import pathlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
SCRIPTS = sorted((ROOT / "scripts").rglob("*.py"))


def _missing_imports(path: pathlib.Path) -> list[str]:
    missing = []
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    for node in ast.walk(tree):
        if not (
            isinstance(node, ast.ImportFrom)
            and node.module
            and node.module.split(".")[0] == "labpilot"
        ):
            continue
        try:
            module = importlib.import_module(node.module)
        except ImportError:
            missing.append(f"module {node.module}")
            continue
        for alias in node.names:
            if hasattr(module, alias.name):
                continue
            try:
                importlib.import_module(f"{node.module}.{alias.name}")
            except ImportError:
                missing.append(f"{node.module}.{alias.name}")
    return missing


@pytest.mark.parametrize(
    "path", SCRIPTS, ids=lambda p: p.relative_to(ROOT / "scripts").as_posix()
)
def test_every_name_a_script_takes_from_labpilot_still_exists(path):
    missing = _missing_imports(path)

    assert not missing, (
        f"{path.relative_to(ROOT).as_posix()} imports {missing}, which no longer "
        f"exist in labpilot/. Update the script, or delete it if it is finished."
    )


def _missing_methods(path: pathlib.Path) -> list[str]:
    """`saved = SavedResults(conn)`, later `saved.has(...)`: does the class have it?"""
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    classes = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and (node.module or "").startswith(
            "labpilot"
        ):
            module = importlib.import_module(node.module)
            for alias in node.names:
                found = getattr(module, alias.name, None)
                if inspect.isclass(found):
                    classes[alias.asname or alias.name] = found
    made = {
        node.targets[0].id: classes[node.value.func.id]
        for node in ast.walk(tree)
        if isinstance(node, ast.Assign)
        and isinstance(node.targets[0], ast.Name)
        and isinstance(node.value, ast.Call)
        and isinstance(node.value.func, ast.Name)
        and node.value.func.id in classes
    }
    return [
        f"{made[node.value.id].__name__}.{node.attr}"
        for node in ast.walk(tree)
        if isinstance(node, ast.Attribute)
        and isinstance(node.value, ast.Name)
        and node.value.id in made
        and not hasattr(made[node.value.id], node.attr)
        and f"self.{node.attr}" not in inspect.getsource(made[node.value.id])
    ]


@pytest.mark.parametrize(
    "path", SCRIPTS, ids=lambda p: p.relative_to(ROOT / "scripts").as_posix()
)
def test_every_method_a_script_calls_on_our_objects_still_exists(path):
    """`backfill_summaries` called `SavedResults.has` for two days after it was removed:
    the import was fine, so nothing said it (2026-12-26)."""
    missing = _missing_methods(path)

    assert not missing, (
        f"{path.relative_to(ROOT).as_posix()} calls {missing}, which no longer exist"
    )
