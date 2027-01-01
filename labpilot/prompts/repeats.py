"""The questions for a decision model about something new: does this finding, or this
job, only repeat an earlier one? A finding is marked and never thrown out."""

from __future__ import annotations

from collections.abc import Sequence

# Measured as it stands here: a cutoff and a place in the chain belong to it.
REPEATS_VERSION = 1
REPEATS = "Does finding {n} say the same thing as one of the findings before it?"
REPEATS_YES = (
    "Another finding before it already names the same fact about the same place of the "
    "work, only in other words."
)
REPEATS_NO = (
    "It names a fact, a value, a function or a consequence that no finding before it "
    "names."
)


# The same for the jobs of the investigator.
SAME_JOB_VERSION = 1
SAME_JOB = "Does job {n} send a reader over the same way as one of the jobs before it?"
SAME_JOB_YES = (
    "A job before it already follows the same thing through the same part of the work, "
    "only in other words."
)
SAME_JOB_NO = (
    "It follows another thing, begins at another place, or goes on where a job before "
    "it ended."
)


def _numbered(lines: Sequence[str]) -> str:
    return "\n".join(f"{n}. {text}" for n, text in enumerate(lines, start=1))


def repeats_text(findings: Sequence[str]) -> str:
    head = "Findings about a work, in the order in which they were made:"
    return f"{head}\n{_numbered(findings)}"


def same_job_text(jobs: Sequence[str]) -> str:
    head = "Jobs of an investigation, in the order in which they were given to readers:"
    return f"{head}\n{_numbered(jobs)}"
