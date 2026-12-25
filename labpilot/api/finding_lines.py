"""The notes of an investigation as text, for the agent's turns and for the answer."""

from __future__ import annotations

from labpilot.agent import DIFFERENCE, RESULT, Finding, Notes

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


def notes_text(notes: Notes) -> str:
    """Guesses, findings (the ones that matter first, with their fixed numbers), what
    was already done, and what did not work."""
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
    if notes.checked or found:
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
