"""What a person deleted from the work of the job, so that it never comes back.

The job writes one line for a model in a data file and notes it as `offered`
(model_history.json). When the line is gone later, a person has deleted it: then the
model goes to refused_models.txt. Take its line out of THAT file to allow it again.

A key names one line:

    LITEROUTER glm-5.5:free          a line of added_models.jsonl
    STRENGTH Kimi K3.2 Flash         a line of strengths.jsonl
    DECISION GOOGLE gemini-decision-3    a line of decision_models.jsonl
    JOB gate NETLIFY jev-1.13.0      a line of decision_jobs.jsonl
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from pathlib import Path

FILE = Path(__file__).with_name("refused_models.txt")
HEAD = """\
# Models that you deleted from a pull request of the weekly job. It never adds them
# again. To allow one again, delete its line here. One line for each: the provider and
# the id, or STRENGTH and a family, or DECISION, the provider and the id, or JOB, the
# job, the provider and the id.
"""


def model_key(provider: str, model_id: str) -> str:
    return f"{provider} {model_id}"


def strength_key(family: str) -> str:
    return f"STRENGTH {family}"


def decision_key(provider: str, model_id: str) -> str:
    return f"DECISION {provider} {model_id}"


def seat_key(job: str, provider: str, model_id: str) -> str:
    return f"JOB {job} {provider} {model_id}"


def read(text: str) -> set[str]:
    lines = (line.split("#")[0].strip() for line in text.splitlines())
    return {" ".join(line.split()) for line in lines if line}


def load(path: Path = FILE) -> set[str]:
    return read(path.read_text(encoding="utf-8")) if path.exists() else set()


def as_text(keys: Iterable[str]) -> str:
    return HEAD + "".join(f"{key}\n" for key in sorted(keys))


def deleted(offered: Mapping[str, object], present: Iterable[str]) -> set[str]:
    """What the job wrote and what is not there any more."""
    return set(offered) - set(present)


def after(
    refused: Iterable[str], offered: Mapping[str, object], gone: Iterable[str]
) -> tuple[set[str], dict]:
    """(the refused ones, what is still offered). A refused line is not offered any
    more, or it would be refused again on the day you allow it."""
    gone = set(gone)
    return {*refused, *gone}, {k: v for k, v in offered.items() if k not in gone}
