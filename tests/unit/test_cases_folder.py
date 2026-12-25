"""Every test case lives in `test_cases/`, and every case there is sound."""

import json
import subprocess
from collections import Counter
from pathlib import Path

import pytest

from scripts.cases.cases import QUESTIONS, Case, load_cases, seal, unseal
from scripts.cases.check import faults, languages

HOME = "test_cases/"
CASE_FILES = {"EXPECTED.md", "key.json", "key.sealed", "case.json", "queries.json"}
CASES = load_cases()
CLOSED = sorted({c.group for c in CASES if c.group.startswith("closed/")})


def tracked() -> list[str]:
    found = subprocess.run(["git", "ls-files"], capture_output=True, text=True)
    if found.returncode:
        pytest.skip("this is not a git checkout")
    return found.stdout.splitlines()


def test_no_test_case_stands_outside_its_folder():
    """They stood in seven places until 2026-12-25, and some were forgotten."""
    outside = [
        path
        for path in tracked()
        if Path(path).name in CASE_FILES and not path.startswith(HOME)
    ]

    assert not outside, f"move these to {HOME}: {outside}"


def test_the_code_and_papers_of_other_people_are_never_committed():
    folders = ("questions/development", "questions/closed")
    taken = [
        path
        for path in tracked()
        if path.startswith(tuple(f"{HOME}{folder}/" for folder in folders))
        and Path(path).name not in CASE_FILES
    ]

    assert not taken


@pytest.mark.parametrize("case", CASES, ids=lambda case: case.id)
def test_a_case_is_complete_and_its_quotes_stand_in_the_files(case):
    found = faults(case)

    # A sealed answer must not be told by a failing test.
    assert not found, f"{len(found)} fault(s)" if case.sealed else found


def test_every_case_has_its_own_id():
    twice = [n for n, count in Counter(c.id for c in CASES).items() if count > 1]

    assert not twice


def test_the_answers_of_a_closed_group_are_packed():
    open_keys = list((QUESTIONS / "closed").rglob("key.json"))

    assert not open_keys, "move an opened group to development/"


@pytest.mark.parametrize("group", CLOSED)
def test_a_closed_group_is_a_good_mix(group):
    """Never only Python, never only one kind: such a group would prove nothing."""
    cases = [case for case in CASES if case.group == group]
    kinds = Counter(case.about["kind"] for case in cases)
    others = [
        case
        for case in cases
        if set(languages(case).split(" and ")) - {"Python", "text", "notebook"}
    ]

    assert len(kinds) >= 3, kinds
    assert max(kinds.values()) <= len(cases) / 2, kinds
    assert len(others) >= 2, "too few languages beside Python"
    assert len(others) < len(cases), "Python is missing"


def test_a_packed_answer_comes_back_unchanged_and_cannot_be_read_by_accident():
    key = {"items": [{"id": "A1", "what": "merge() uses the wrong sign é"}]}

    assert unseal(seal(key)) == key
    assert "merge" not in seal(key)


def broken_case(folder: Path, *, about: dict | None = None, key: dict | None = None):
    """A small sound case; the arguments replace parts of it."""
    side = {"what": "x", "source": "x", "licence": "MIT", "language": "Python"}
    question = {"id": "X1-why", "sides": "B", "text": "Is there a bug?"}
    place = {"file": "a.py", "quote": "return 1"}
    item = {"id": "K1", "kind": "bug", "what": "it returns 1", "B": [place]}
    told = {"id": "X1", "folder": folder.name, "title": "x", "kind": "only B"}
    told |= {"family": "x", "origin": "real", "B": side, "questions": [question]}
    answers = {"items": [item], "answers": {"X1-why": {"main": ["K1"]}}}
    (folder / "B").mkdir(parents=True)
    (folder / "B" / "a.py").write_text("def f():\n    return 1\n", encoding="utf-8")
    for name, data in (("case", told | (about or {})), ("key", answers | (key or {}))):
        (folder / f"{name}.json").write_text(json.dumps(data), encoding="utf-8")
    return Case(folder)


def test_the_checker_accepts_a_sound_case(tmp_path):
    assert faults(broken_case(tmp_path / "X1_case")) == []


@pytest.mark.parametrize(
    ("place", "said"),
    [
        ({"file": "a.py", "quote": "return 2"}, "the line is not in a.py"),
        ({"file": "b.py", "quote": "return 1"}, "no file b.py"),
    ],
)
def test_the_checker_finds_a_quote_that_is_not_in_the_file(tmp_path, place, said):
    item = {"id": "K1", "kind": "bug", "what": "x", "B": [place]}
    found = faults(broken_case(tmp_path / "X1_case", key={"items": [item]}))

    assert len(found) == 1 and said in found[0]


@pytest.mark.parametrize(
    ("answers", "said"),
    [
        ({"X1-why": {"main": ["K9"]}}, "there is no item K9"),
        ({"X1-why": {"main": []}}, "nothing says what a good answer is"),
        ({"other": {"main": ["K1"]}}, "do not have the same names"),
    ],
)
def test_the_checker_finds_an_answer_that_does_not_fit(tmp_path, answers, said):
    found = faults(broken_case(tmp_path / "X1_case", key={"answers": answers}))

    assert any(said in fault for fault in found), found


def test_the_checker_finds_a_missing_licence_and_a_wrong_folder_name(tmp_path):
    side = {"what": "x", "source": "x", "language": "Python"}
    about = {"B": side, "folder": "another"}
    found = " ".join(faults(broken_case(tmp_path / "X1_case", about=about)))

    assert "licence" in found and "another name" in found
