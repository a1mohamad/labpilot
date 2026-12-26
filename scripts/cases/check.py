"""Check the test cases: are they complete, are the answers true to the files, and is
every group a good mix?

    python -m scripts.cases.check            # what is wrong, and the table of the mix
    python -m scripts.cases.check --readme   # also write the list into the README

No model and no network. A case whose A and B are not on this computer is checked
without its files. For a sealed key only the number of faults is printed, never a word
of the answer.
"""

from __future__ import annotations

import sys
from collections import Counter

from scripts.cases.cases import QUESTIONS, SIDES, Case, load_cases

README = QUESTIONS.parent / "README.md"
START, END = "<!-- list: start -->", "<!-- list: end -->"
TEXT_ONLY = {".pdf", ".docx"}
NEEDED = ("id", "folder", "title", "kind", "family", "origin", "questions")
SOURCE = ("what", "source", "licence", "language")
# What a good assistant does first with a chat question.
RIGHT = {
    "answer",
    "correct the question",
    "ask",
    "use the files",
    "say that it is not known",
    "give both sides",
    "say that it may have changed",
}


def faults(case: Case) -> list[str]:
    """Everything that is wrong with one case, in plain words."""
    about, key = case.about, case.key
    found = [f"case.json has no {name!r}" for name in NEEDED if name not in about]
    if about.get("folder") != case.name:
        found.append("the folder has another name than case.json says")
    sides = [letter for letter in SIDES if letter in about]
    if case.is_chat:
        found += ["a chat question has no A and no B" for _ in sides]
        found += [] if about.get("asks") else ["case.json has no 'asks'"]
        found += _pair_faults(about)
    elif not sides:
        found.append("there is no A and no B")
    if about.get("kind") == "only A" and any(i["kind"] == "bug" for i in key["items"]):
        found.append("A is the source: nobody looks for bugs in it")
    for letter in sides:
        found += [
            f"{letter} has no {name!r}" for name in SOURCE if name not in about[letter]
        ]
    found += _question_faults(about, key, sides)
    for letter in sides:
        if (case.folder / letter).is_dir():
            found += _quote_faults(case, letter)
    return found


def _question_faults(about: dict, key: dict, sides: list[str]) -> list[str]:
    asked = {q["id"]: q for q in about.get("questions", ())}
    found = []
    if set(asked) != set(key["answers"]):
        found.append("the questions and the answers do not have the same names")
    known = {item["id"] for item in key["items"]}
    for name, answer in key["answers"].items():
        if not (answer.get("main") or answer.get("say")):
            found.append(f"{name}: nothing says what a good answer is")
        rules = [*answer.get("say", ()), answer.get("never", "")]
        if any(rule.strip().lower() in {"yes", "no"} for rule in rules):
            found.append(f"{name}: nobody can judge a rule that is only yes or no")
        for item in (*answer.get("main", ()), *answer.get("also", ())):
            if item not in known:
                found.append(f"{name}: there is no item {item}")
    for name, question in asked.items():
        if not set(question["sides"]) <= set(sides):
            found.append(f"{name}: asks about a side that is not there")
        if question.get("after") and question["after"] not in asked:
            found.append(f"{name}: comes after a question that is not there")
    return found


def _pair_faults(about: dict) -> list[str]:
    """Chat questions come in pairs that look alike and need another reaction. An
    assistant that always asks back, or always answers, gets only one half right."""
    asked = about.get("questions", ())
    right = [question.get("right") for question in asked]
    found = [] if set(right) <= RIGHT else ["a question has no known 'right'"]
    if len(right) != 2 or len(set(right)) != 2:
        found.append("a chat case is a pair with two different right reactions")
    if not all(question.get("source") for question in asked):
        found.append("a chat question does not say where it comes from")
    if "use the files" in right and not about.get("beside"):
        found.append("a question about files has no case beside it")
    return found


def _quote_faults(case: Case, letter: str) -> list[str]:
    """Every line that an answer quotes must stand in the file it names."""
    files, found = case.files(letter), []
    for item in case.key["items"]:
        for place in item.get(letter, ()):
            path = files.get(place["file"])
            if path is None:
                found.append(f"{item['id']}: {letter} has no file {place['file']}")
            elif path.suffix not in TEXT_ONLY:
                text = path.read_text(encoding="utf-8", errors="replace")
                if place["quote"] not in text:
                    found.append(f"{item['id']}: the line is not in {place['file']}")
    return found


def lonely_chats(cases: list[Case]) -> list[str]:
    """A chat question can be asked while files are open: `beside` names their case.
    It must stand in the same group, or the question would open another group."""
    groups = {case.id: case.group for case in cases}
    return [
        f"{case.name}: the case beside it is not in its group"
        for case in cases
        if case.about.get("beside") and groups.get(case.about["beside"]) != case.group
    ]


def languages(case: Case) -> str:
    named = [case.about[s]["language"] for s in SIDES if s in case.about]
    return " and ".join(dict.fromkeys(named))


def mix(cases: list[Case]) -> str:
    kinds = Counter(case.about["kind"] for case in cases)
    spoken = Counter(
        name
        for case in cases
        if not case.is_chat
        for name in set(languages(case).split(" and "))
    )
    clean = sum(bool(case.key.get("clean")) for case in cases)
    show = lambda counts: ", ".join(f"{k} {n}" for k, n in counts.most_common())  # noqa: E731
    return f"{len(cases)} cases | {show(kinds)} | {show(spoken)} | clean {clean}"


def table(cases: list[Case]) -> str:
    """The list for the README. It never tells what a closed case is about."""
    rows = [
        "| group | case | what it is | kind | languages | questions |",
        "|---|---|---|---|---|---|",
    ]
    for case in cases:
        core = " (core)" if case.about.get("core") else ""
        rows.append(
            f"| {case.group}{core} | {case.id} | {case.about['title']} | "
            f"{case.about['kind']} | {languages(case) or '-'} | "
            f"{len(case.about['questions'])} |"
        )
    return "\n".join(rows)


def main(write: bool) -> int:
    cases = load_cases()
    names = Counter(case.id for case in cases)
    bad = [f"the id {name} is used {n} times" for name, n in names.items() if n > 1]
    bad += lonely_chats(cases)
    for case in cases:
        found = faults(case)
        if found and case.sealed:
            bad.append(f"{case.name}: {len(found)} fault(s) in a sealed case")
        else:
            bad += [f"{case.name}: {fault}" for fault in found]
    for group in dict.fromkeys(case.group for case in cases):
        print(f"{group}: {mix([c for c in cases if c.group == group])}")
    core = [c for c in cases if c.about.get("core")]
    print(f"development, only the core: {mix(core)}")
    if write:
        text = README.read_text(encoding="utf-8")
        before, after = text.split(START)[0], text.split(END)[1]
        README.write_text(
            f"{before}{START}\n{table(cases)}\n{END}{after}",
            encoding="utf-8",
            newline="\n",
        )
    print("\n".join(bad) or f"all {len(cases)} cases are sound")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main("--readme" in sys.argv[1:]))
