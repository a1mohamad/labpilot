"""Every test case lives in `test_cases/`, and every case there is sound."""

import json
import subprocess
from collections import Counter
from pathlib import Path

import pytest

from scripts.cases.cases import QUESTIONS, Case, load_cases, seal, unseal
from scripts.cases.check import faults, languages, lonely_chats
from scripts.cases.score import question_points, rules, score
from scripts.timing.time_one_question import PAIRS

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
    cases = [case for case in CASES if case.group == group and not case.is_chat]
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
    assert sum(languages(case) == "notebook" for case in cases) >= 1
    assert any(case.key.get("clean") for case in cases), "a bug in every case"


@pytest.mark.parametrize("group", CLOSED)
def test_a_closed_group_has_five_kinds_of_chat_questions(group):
    asks = [c.about["asks"] for c in CASES if c.group == group and c.is_chat]

    assert len(asks) == len(set(asks)) == 5


def test_the_case_beside_a_chat_question_is_in_the_same_group():
    assert not lonely_chats(CASES)


def chat_question(name: str, right: str, **more) -> dict:
    asked = {"id": f"CH0-{name}", "sides": "", "text": "lr?", "right": right}
    return asked | {"source": {"made": "by us"}} | more


def chat_case(folder: Path, **about):
    told = {"id": "CH0", "folder": folder.name, "title": "x", "kind": "chat"}
    told |= {"family": "x", "origin": "written", "asks": "a normal question"}
    told |= {
        "questions": [chat_question("ask", "answer"), chat_question("twin", "ask")]
    }
    told |= about
    answers = {q["id"]: {"say": ["the size of a step"]} for q in told["questions"]}
    key = {"items": [], "answers": answers}
    folder.mkdir(parents=True)
    for name, data in (("case", told), ("key", key)):
        (folder / f"{name}.json").write_text(json.dumps(data), encoding="utf-8")
    return Case(folder)


def test_the_checker_accepts_a_chat_question_and_wants_no_files_in_it(tmp_path):
    side = {"what": "x", "source": "x", "licence": "MIT", "language": "Python"}

    assert faults(chat_case(tmp_path / "one")) == []
    assert "has no A and no B" in " ".join(faults(chat_case(tmp_path / "two", B=side)))
    assert "no 'asks'" in " ".join(faults(chat_case(tmp_path / "three", asks="")))


@pytest.mark.parametrize(
    ("questions", "said"),
    [
        ([chat_question("ask", "answer")], "is a pair"),
        ([chat_question("a", "ask"), chat_question("b", "ask")], "is a pair"),
        ([chat_question("a", "ask"), chat_question("b", "guess")], "no known 'right'"),
        (
            [chat_question("a", "ask"), chat_question("b", "answer", source={})],
            "where it comes from",
        ),
        (
            [chat_question("a", "answer"), chat_question("b", "use the files")],
            "no case beside it",
        ),
    ],
)
def test_the_checker_wants_a_pair_that_needs_two_reactions(tmp_path, questions, said):
    found = " ".join(faults(chat_case(tmp_path / "one", questions=questions)))

    assert said in found


def test_the_checker_finds_a_rule_that_nobody_can_judge_alone(tmp_path):
    answers = {"X1-why": {"main": ["K1"], "never": "Yes"}}
    found = faults(broken_case(tmp_path / "X1_case", key={"answers": answers}))

    assert len(found) == 1 and "only yes or no" in found[0]


def test_the_checker_finds_a_chat_question_beside_another_group(tmp_path, monkeypatch):
    """Its files would open a case of a group that is still closed."""
    monkeypatch.setattr("scripts.cases.cases.QUESTIONS", tmp_path)
    work = broken_case(tmp_path / "development" / "X1_case")
    near = chat_case(tmp_path / "development" / "near", beside="X1")
    far = chat_case(tmp_path / "closed" / "group_1" / "far", beside="X1")

    found = lonely_chats([work, near, far])

    assert len(found) == 1 and found[0].startswith("far")


def test_the_checker_finds_a_bug_hunt_in_the_source(tmp_path):
    """A alone is the source that the user learns from, so it has no bug list."""
    case = broken_case(tmp_path / "X1_case", about={"kind": "only A"})

    assert any("A is the source" in fault for fault in faults(case))


def test_a_family_counts_once_and_chat_has_its_own_number(tmp_path):
    def work(name: str, family: str) -> Case:
        ask = {"id": f"{name}-why", "sides": "B", "text": "Why?"}
        about = {"id": name, "family": family, "questions": [ask]}
        return broken_case(tmp_path / name, about=about)

    cases = [work("a", "one"), work("b", "one"), work("c", "one"), work("d", "two")]
    cases.append(chat_case(tmp_path / "chat"))
    points = {"a-why": 1.0, "b-why": 1.0, "c-why": 1.0, "d-why": 0.0}
    chat = {"CH0-ask": 1.0, "CH0-twin": -1.0}

    assert score(cases, points) == {"works": 0.5, "only B": 0.5}
    assert score(cases, {"d-why": 1.0} | chat) == {
        "works": 1.0,
        "only B": 1.0,
        "chat": 0.0,
        "chat: answer": 1.0,
        "chat: ask": 0.0,
    }


def test_a_case_that_we_wrote_ourselves_never_counts(tmp_path):
    real = broken_case(tmp_path / "development" / "real")
    ours = broken_case(tmp_path / "handmade" / "ours")

    assert score([real], {"X1-why": 1.0})["works"] == 1.0
    assert score([ours], {"X1-why": 1.0}) == {}


def test_every_path_of_the_timing_script_exists_in_the_cases():
    """OTP1 became a folder in the move, and the script read it as one file."""
    named = {case.name: case for case in CASES}
    for pair in PAIRS.values():
        *_, name, side, file = f"{pair['a']}".split("/")
        assert side == "A" and file, "A is read as one file"
        assert name in named
        held = named[name].files("A")
        assert not held or file in held


def test_a_false_claim_costs_points_and_an_extra_truth_costs_nothing(tmp_path):
    items = [{"id": n, "kind": "fact", "what": f"names {n}"} for n in ("K1", "K2")]
    answer = {"main": ["K1"], "also": ["K2"], "say": ["says no"], "never": "says yes"}
    key = {"items": items, "answers": {"X1-why": answer}}
    told = rules(broken_case(tmp_path / "X1_case", key=key), "X1-why")

    assert told == [(1, "names K1"), (1, "says no"), (0, "names K2"), (-1, "says yes")]
    assert question_points([(1, True), (1, True), (0, False), (-1, False)]) == 1
    assert question_points([(1, True), (1, False), (0, True), (-1, False)]) == 0.5
    assert question_points([(1, False), (1, False), (0, False), (-1, True)]) == -0.5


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
