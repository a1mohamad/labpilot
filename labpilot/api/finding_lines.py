"""The notes of an investigation as text, for the agent's turns and for the answer."""

from __future__ import annotations

from collections.abc import Collection, Iterable, Sequence

from labpilot._text import truncate
from labpilot.agent import (
    DIFFERENCE,
    DONE,
    NOT_CHECKED,
    PROVEN,
    RESULT,
    Finding,
    Job,
    Notes,
)

# A line is cut at this length, so forty of them stay near 5,000 tokens.
LINE_CHARS = 520


def finding_line(finding: Finding) -> str:
    """One finding: what, how it changes the result, how sure, and the lines."""
    what = finding.what.rstrip(".")
    if finding.kind == RESULT:  # a number changes nothing: it is what came out
        line = f"[reported number] {what}."
    else:
        line = f"[{finding.kind}; {finding.effect}; {finding.sure}] {what}."
        if finding.how:
            line += f" So: {finding.how.rstrip('.')}."
    for proof in finding.proofs:
        place = proof.place
        where = place.source + (f" · {place.name}" if place.name else "")
        line += f" {place.side}: `{proof.quote}` ({where})."
    if finding.kind == DIFFERENCE and finding.missing:
        line += f" {finding.missing} does not do it."
    return line if len(line) <= LINE_CHARS else line[: LINE_CHARS - 1] + "…"


# The lists that the ANSWER reads (M108). With one list and a small label in each line,
# an answer told six probable findings as "3 real problems. The code shows it", about
# code that is right.
PROVEN_LIST = "PROVEN"
PROBABLE_LIST = "ONLY PROBABLE (not proven: never tell one of these as sure)"
SMALL_LIST = "SMALL (no result that matters moves)"
OTHER_LIST = "NOT WHAT WAS ASKED (one short line for all of them, at the end)"
AGAIN_LIST = "SAID AGAIN (the same facts in other words: never one more problem)"
NUMBERS_LIST = "REPORTED NUMBERS"
AGAIN = "(again) "
NOTHING_PROVEN = "(nothing: the checks proved no problem and no cause)"


def in_lists(
    findings: Iterable[tuple[Finding, str]],
    others: Collection[str] = (),
    again: Collection[str] = (),
) -> str:
    """The lines of the findings, each one in the list that says how it may be told.
    `others`: the lines that are not about the question; `again`: the ones that say what
    another line says."""
    lists: dict[str, list[str]] = {PROVEN_LIST: []}
    for finding, line in findings:
        if finding.kind == RESULT:
            name = NUMBERS_LIST
        elif line in again:
            name = AGAIN_LIST
        elif line in others:
            name = OTHER_LIST
        elif finding.sure != PROVEN:
            name = PROBABLE_LIST
        else:
            name = SMALL_LIST if finding.small else PROVEN_LIST
        lists.setdefault(name, []).append(line)
    order = (
        PROVEN_LIST,
        PROBABLE_LIST,
        SMALL_LIST,
        AGAIN_LIST,
        OTHER_LIST,
        NUMBERS_LIST,
    )
    return "\n\n".join(
        "\n".join([name, *(lists[name] or [NOTHING_PROVEN])])
        for name in order
        if name in lists
    )


def notes_text(
    notes: Notes, *, lists: bool = False, others: Collection[int] = ()
) -> str:
    """The notebook for the answer: what explains the question, the findings (the ones
    that matter first, with their fixed numbers), what is right, what nobody could see,
    and how the investigation ended. `lists`: the findings in one list for each way to
    tell them. `others`: the numbers of the findings that are not about the question."""
    found = numbered(notes)
    blocks = [_chains(notes)]
    if lists and found:
        rows = zip((finding for _, finding in notes.ordered), found, strict=True)
        lines = {n: line for (n, _), line in zip(notes.ordered, found, strict=True)}
        aside, again = (
            {lines[n] for n in numbers} for numbers in (others, notes.repeats)
        )
        blocks.append(in_lists(rows, aside, again))
    elif notes.checked or found:
        blocks.append(_block("FINDINGS", found or ["(nothing was found)"]))
    blocks += [
        _fine(notes),
        _block(ABSENT, [f"- {name}" for name in notes.absent]),
        _block(MISSING, [f"- {notes.missing}"] if notes.missing else []),
        _block("ALREADY DONE", [f"- {line}" for line in notes.looked]),
        _how_it_went(notes),
        _block(NOT_CHECKED_HEAD, [f"- {line}" for line in _not_checked(notes)]),
    ]
    return "\n\n".join(filter(None, blocks))


def notebook_text(notes: Notes) -> str:
    """The same notebook for the investigator, who plans the next jobs from it."""
    found = numbered(notes)
    jobs = [f"- {job.title} [{job.status}]: {_short(job)}" for job in notes.jobs]
    blocks = [
        _block("FINDINGS", found or ["(nothing was found yet)"]),
        _chains(notes),
        _block("JOBS SO FAR", jobs),
        _fine(notes),
        _block(ABSENT, [f"- {name}" for name in notes.absent]),
        _block("THE FIRST LOOK", [f"- {line}" for line in notes.looked]),
        _block(NOT_CHECKED_HEAD, [f"- {line}" for line in notes.failed]),
    ]
    return "\n\n".join(filter(None, blocks))


CHAINS = "WHAT EXPLAINS THE QUESTION (the numbers are findings)"
FINE = "FOLLOWED, AND RIGHT (with the line)"
ABSENT = (
    "ASKED FOR, AND NOT IN THE UPLOADED FILES (a library, or a file that is missing)"
)
MISSING = "STILL WITHOUT AN ANSWER"
NOT_CHECKED_HEAD = "DID NOT WORK (so it is NOT checked)"
# So many steps that are right are shown, and so much of the text of a job.
FINE_SHOWN = 24
JOB_CHARS = 260


def numbered(notes: Notes) -> list[str]:
    return [
        f"{n + 1}. {AGAIN if n in notes.repeats else ''}{finding_line(finding)}"
        for n, finding in notes.ordered
    ]


def _block(head: str, lines: Sequence[str]) -> str:
    return "\n".join([head, *lines]) if lines else ""


def _chains(notes: Notes) -> str:
    lines = [f"- {c.text} [findings {_numbers(c.findings)}]" for c in notes.chains]
    return _block(CHAINS, lines)


def _fine(notes: Notes) -> str:
    lines = [
        f"- {one.step} {one.proof.place.side}: `{one.proof.quote}` "
        f"({one.proof.place.name_for_a_model})"
        for one in notes.fine[-FINE_SHOWN:]
    ]
    return _block(FINE, lines)


def _short(job: Job) -> str:
    text = truncate(" ".join(job.text.split()), JOB_CHARS)
    return f"{text} -> {job.result or 'not begun'}"


def _how_it_went(notes: Notes) -> str:
    """Which ways were followed, and why it ended. Only a loop has this."""
    if not notes.jobs:
        return ""
    done = [f"- followed: {job.title}" for job in notes.jobs if job.status == DONE]
    return _block("HOW IT WAS CHECKED", [*done, f"- it ended because: {notes.stopped}"])


def _not_checked(notes: Notes) -> list[str]:
    left = [job.title for job in notes.jobs if job.status == NOT_CHECKED]
    return [
        *notes.failed,
        *(f"{title}: no time or no model" for title in left),
    ]


def _numbers(findings: tuple[int, ...]) -> str:
    return ", ".join(str(n + 1) for n in findings)
