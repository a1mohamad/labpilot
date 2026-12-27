"""Is a quoted default the one in use? Code only, for Python classes.

A model reads `batch_size: int = 256` in a parent class and reports it, while the class
of the question sets 32; or it quotes the default of `train(batch_size=64)` although the
constructor passes its own 256. Both lines are real, so such a finding was "proven": it
was 9 of 16 wrong differences that were checked by hand (M130).

A script does it too: `batch_size: int = 0` in its settings, and below it
`args.batch_size = int(args.num_envs * args.num_steps)` (M140).
"""

from __future__ import annotations

import ast
from collections.abc import Mapping

from labpilot._text import truncate
from labpilot.retrieval.settings import Setting, all_settings_of

CONSTRUCTOR = "__init__"
# The owner of a value that stands in no class and in no option (settings.py).
MODULE = "module"
# How many of the classes that set another value are named.
NAMED = 3
# A calculated value is shown up to this length.
VALUE_CHARS = 80


class DefaultsInUse:
    """The defaults of one side. A file is read only when somebody asks about a name
    that stands in it."""

    def __init__(self, files: Mapping[str, str]) -> None:
        self._files = {name: t for name, t in files.items() if name.endswith(".py")}
        self._settings: dict[str, list[Setting]] = {}
        self._below: dict[str, set[str]] | None = None

    def replaced(self, source: str, line: int) -> str:
        """Who sets the name on this line to another value ("DQN sets batch_size = 32"),
        or "" when the default is in use as far as code can see."""
        for owner, name, value, at in self._settings_in(source):
            owner_class, _, method = owner.partition(".")
            if at != line:
                continue
            if not method:
                if owner != MODULE and (again := self._set_again(source, name, value)):
                    return again
                continue
            others = [
                (who, other)
                for file, text in self._files.items()
                if name in text
                for who, same, other, _ in self._settings_in(file)
                if same == name and other != value and who.endswith(f".{CONSTRUCTOR}")
            ]
            if method != CONSTRUCTOR:
                # The constructor keeps the value and hands it to the method.
                wanted = {owner_class}
            else:
                wanted = self._classes_below().get(owner_class, set())
            found = [
                f"{who.partition('.')[0]} sets {name} = {other}"
                for who, other in others
                if who.partition(".")[0] in wanted
            ]
            if found:
                return ", ".join(found[:NAMED])
        return ""

    def _set_again(self, source: str, name: str, value: str) -> str:
        """The line of the same file that gives this field or option another value."""
        for target, other in _values_of_objects(self._files[source]):
            if target.rpartition(".")[2] == name and other != value:
                return f"the same file sets {target} = {truncate(other, VALUE_CHARS)}"
        return ""

    def _settings_in(self, source: str) -> list[Setting]:
        if source not in self._settings:
            text = self._files.get(source, "")
            self._settings[source] = all_settings_of(source, text) if text else []
        return self._settings[source]

    def _classes_below(self) -> dict[str, set[str]]:
        """Every class with all classes that inherit from it, also through others."""
        if self._below is None:
            parents: dict[str, set[str]] = {}
            for text in self._files.values():
                for name, bases in _classes(text):
                    parents.setdefault(name, set()).update(bases)
            self._below = {}
            for name in parents:
                for above in _all_above(name, parents):
                    self._below.setdefault(above, set()).add(name)
        return self._below


def _classes(text: str) -> list[tuple[str, set[str]]]:
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return []
    return [
        # `base.Trainer` and `Trainer[int]` both mean Trainer.
        (node.name, {_name(base) for base in node.bases})
        for node in ast.walk(tree)
        if isinstance(node, ast.ClassDef)
    ]


def _values_of_objects(text: str) -> list[tuple[str, str]]:
    """`args.batch = 5` as ("args.batch", "5"). Not `self.batch`: that is the object's
    own value, and not a setting that somebody changes from outside."""
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return []
    return [
        (ast.unparse(target), ast.unparse(node.value))
        for node in ast.walk(tree)
        if isinstance(node, ast.Assign)
        for target in node.targets
        if isinstance(target, ast.Attribute)
        and isinstance(target.value, ast.Name)
        and target.value.id != "self"
    ]


def _name(base: ast.expr) -> str:
    return ast.unparse(base).partition("[")[0].rpartition(".")[2]


def _all_above(name: str, parents: Mapping[str, set[str]]) -> set[str]:
    found: set[str] = set()
    left = [name]
    while left:
        new = parents.get(left.pop(), set()) - found
        found |= new
        left += new
    return found - {name}
