"""The notes of an investigation as text, for the agent's turns and for the answer."""

from __future__ import annotations

from collections.abc import Iterable

from labpilot.agent import DIFFERENCE, PROVEN, RESULT, Finding, Notes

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
# When the question is "is it correct?": the two quoted lines prove that A and B are not
# the same, and nobody judged if B is WRONG. In the list above, four options that a user
# has to switch on were told as "4 proven problems" of a correct library (2026-12-27).
DIFFERENT_LIST = "DIFFERENT FROM A (the lines show it; nobody judged if B is wrong)"
PROBABLE_LIST = "ONLY PROBABLE (not proven: never tell one of these as sure)"
SMALL_LIST = "SMALL (no result that matters moves)"
NUMBERS_LIST = "REPORTED NUMBERS"
NOTHING_PROVEN = "(nothing: the checks proved no problem and no cause)"


def in_lists(
    findings: Iterable[tuple[Finding, str]], *, is_it_right: bool = False
) -> str:
    """The lines of the findings, each one in the list that says how it may be told.
    `is_it_right`: the person asks if the work is correct, so a difference is not yet
    an answer."""
    lists: dict[str, list[str]] = {PROVEN_LIST: []}
    for finding, line in findings:
        if finding.kind == RESULT:
            name = NUMBERS_LIST
        elif finding.sure != PROVEN:
            name = PROBABLE_LIST
        elif finding.small:
            name = SMALL_LIST
        else:
            unjudged = is_it_right and finding.kind == DIFFERENCE
            name = DIFFERENT_LIST if unjudged else PROVEN_LIST
        lists.setdefault(name, []).append(line)
    order = (PROVEN_LIST, DIFFERENT_LIST, PROBABLE_LIST, SMALL_LIST, NUMBERS_LIST)
    return "\n\n".join(
        "\n".join([name, *(lists[name] or [NOTHING_PROVEN])])
        for name in order
        if name in lists
    )


def notes_text(notes: Notes, *, lists: bool = False, is_it_right: bool = False) -> str:
    """Guesses, findings (the ones that matter first, with their fixed numbers), what
    was already done, and what did not work. `lists`: the findings as the answer reads
    them, in one list for each way to tell them (`is_it_right`: see in_lists)."""
    blocks = []
    if notes.guesses:
        lines = [
            f"- {guess.status.upper()}: {guess.text}"
            + (f" ({guess.why})" if guess.why else "")
            + (f" [findings {_numbers(guess.findings)}]" if guess.findings else "")
            for guess in notes.guesses
        ]
        blocks.append("\n".join(["GUESSES", *lines]))
    found = [f"{n + 1}. {finding_line(finding)}" for n, finding in notes.ordered]
    if lists and found:
        rows = zip((finding for _, finding in notes.ordered), found, strict=True)
        blocks.append(in_lists(rows, is_it_right=is_it_right))
    elif notes.checked or found:
        blocks.append("\n".join(["FINDINGS", *(found or ["(nothing was found)"])]))
    if notes.looked:
        done = [f"- {line}" for line in notes.looked]
        blocks.append("\n".join(["ALREADY DONE", *done]))
    if notes.failed:
        failed = [f"- {line}" for line in notes.failed]
        blocks.append("\n".join(["DID NOT WORK (so it is NOT checked)", *failed]))
    return "\n\n".join(blocks)


def _numbers(findings: tuple[int, ...]) -> str:
    return ", ".join(str(n + 1) for n in findings)
