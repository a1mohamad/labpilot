"""D104: the claims, differences and bugs of some files, made once and reused.

They depend on the files and the instruction versions, not on the question
(the claims do not read the question, R3). So the next message, or the next
chat with the same files, reads them from the database instead of running the
audit and the bug hunt again. The key names the step, the files and the
versions, so a new instruction never answers from an old result.

A database error here never stops the answer: a result that cannot be read is
made again, and one that cannot be saved is still used.
"""

from __future__ import annotations

import hashlib
import logging
import threading
from collections.abc import Callable, Sequence
from dataclasses import replace
from typing import Any

import psycopg

from labpilot.agent import (
    METHOD,
    NOTHING_CHOSEN,
    Bug,
    Chosen,
    Claim,
    Correspondence,
    Difference,
    Plan,
    chosen_of,
)
from labpilot.api.checkpoints import SERDE
from labpilot.prompts import (
    AUDIT_VERSION,
    BUGS_VERSION,
    CLAIMS_KEEP,
    CLAIMS_RANK_VERSION,
    CLAIMS_VERSION,
    COMPARE_VERSION,
    FRESH_VERSION,
    GATE_VERSION,
    REVIEW_VERSION,
    SCAN_VERSION,
    SUMMARY_VERSION,
)
from labpilot.store import StoreError, read_saved, write_saved

logger = logging.getLogger(__name__)

CLAIMS = "claims"
DIFFERENCES = "differences"
BUGS = "bugs"
FRESH = "fresh"
SUMMARY = "summary"
PARTS = "summary_parts"
GATE = "gate"


def summary_key(artifact: str) -> str:
    # A summary depends on one file and on the instruction that wrote it.
    return f"{SUMMARY}:{artifact}:v{SUMMARY_VERSION}"


def gate_key(a: str, b: str, summary_a: str, summary_b: str) -> str:
    # The verdict depends on the two files, on the instruction, and on the exact
    # words of the two summaries. A summary written again in other words gives a
    # new key and so a new verdict. The length of the first summary goes in front
    # so that ("ab", "c") and ("a", "bc") are two different pairs.
    texts = f"{len(summary_a)}:{summary_a}{summary_b}"
    digest = hashlib.sha256(texts.encode("utf-8")).hexdigest()[:16]
    return f"{GATE}:{a}:{b}:g{GATE_VERSION}:{digest}"


def claims_key(a: str) -> str:
    # D167: the kept list also depends on the rank wording and on how many are
    # kept, so a new rank prompt or a new CLAIMS_KEEP makes the list again.
    return f"{CLAIMS}:{a}:v{CLAIMS_VERSION}r{CLAIMS_RANK_VERSION}k{CLAIMS_KEEP}"


def parts_key(artifact: str) -> str:
    # D151: the section summaries of one file, written by the same map-reduce.
    return f"{PARTS}:{artifact}:v{SUMMARY_VERSION}"


def differences_key(
    a: str, b: str, facts: Sequence[str], chosen: Chosen = NOTHING_CHOSEN
) -> str:
    # The facts come from the saved claims, so the same files give the same
    # facts and the same key. Other facts (a new claims version) give a new key.
    digest = hashlib.sha256("\n".join(facts).encode("utf-8")).hexdigest()[:16]
    versions = f"a{AUDIT_VERSION}s{SCAN_VERSION}r{REVIEW_VERSION}"
    key = f"{DIFFERENCES}:{a}:{b}:{versions}:{digest}"
    if chosen.empty:
        return key
    # D155: the comparison read the files the plan named, so they are in the
    # key. The question is not: the same files list the same differences, and
    # a follow-up about them reads them again for free.
    named = [f"A:{n}" for n in sorted(chosen.named_a)]
    named += [f"B:{n}" for n in sorted(chosen.named_b)]
    files = hashlib.sha256("\n".join(named).encode("utf-8")).hexdigest()[:16]
    return f"{key}:c{COMPARE_VERSION}:{files}"


def bugs_key(b: str, *, fast: bool = False) -> str:
    # A fast hunt looks for less, so a full one is never answered from it.
    return f"{BUGS}:{b}:v{BUGS_VERSION}{':fast' if fast else ''}"


def fresh_key(b: str, question: str) -> str:
    # The same question about the same file asks the same thing; the audit
    # version and the wording version are in the key like the other steps.
    digest = hashlib.sha256(question.strip().lower().encode("utf-8")).hexdigest()[:16]
    return f"{FRESH}:{b}:a{AUDIT_VERSION}f{FRESH_VERSION}:{digest}"


class SavedResults:
    """The saved results of one message: what was reused and what was made."""

    def __init__(self, conn: psycopg.Connection) -> None:
        self.conn = conn
        self.reused: list[str] = []
        self.made: list[str] = []
        self._lock = threading.Lock()

    def read(self, key: str) -> Any | None:
        try:
            found = read_saved(self.conn, key)
        except (StoreError, psycopg.Error):
            logger.warning("could not read the saved %s", key, exc_info=True)
            return None
        if found is None:
            return None
        try:
            return SERDE.loads_typed(found)
        except Exception:  # noqa: BLE001 - a bad row is made again, never fatal
            logger.warning("could not read back the saved %s", key, exc_info=True)
            return None

    def get_or_make(
        self,
        step: str,
        key: str,
        artifacts: tuple[str, ...],
        make: Callable[[], tuple[Any, ...]],
        *,
        quiet: bool = False,
    ) -> tuple[Any, ...]:
        # `quiet` keeps the step out of `reused` and `made`: a summary is a guide
        # and not analysis, so the page does not list it.
        saved = self.read(key)
        if saved is not None:
            if not quiet:
                with self._lock:
                    self.reused.append(step)
            logger.info("%s read from the saved %s", step, key)
            return tuple(saved)

        value = make()
        try:
            kind, payload = SERDE.dumps_typed(tuple(value))
            write_saved(self.conn, key, kind, payload, artifacts=artifacts)
        except (StoreError, psycopg.Error):
            logger.warning("could not save %s", key, exc_info=True)
        if not quiet:
            with self._lock:
                self.made.append(step)
        return value

    def has(self, key: str) -> bool:
        return self.read(key) is not None


def saved_summary(
    saved: SavedResults, make: Callable[[str], str]
) -> Callable[[str], str]:
    """D110: a summary is made once for a stored file and read again.

    A summary that cannot be made raises, as `make` does, so nothing is saved
    and the next message tries again.
    """

    def summary(artifact: str) -> str:
        found = saved.get_or_make(
            SUMMARY,
            summary_key(artifact),
            (artifact,),
            lambda: (make(artifact),),
            quiet=True,
        )
        return found[0]

    return summary


def saved_gate(
    saved: SavedResults, gate: Callable[[str, str], Correspondence]
) -> Callable[[str, str, str, str], Correspondence]:
    """D110: the verdict on a pair is made once and read again.

    A gate that cannot judge raises, as `gate` does, so nothing is saved and the
    next message tries again.
    """

    def judged(a: str, b: str, summary_a: str, summary_b: str) -> Correspondence:
        found = saved.get_or_make(
            GATE,
            gate_key(a, b, summary_a, summary_b),
            (a, b),
            lambda: (gate(summary_a, summary_b),),
            quiet=True,
        )
        return found[0]

    return judged


def saved_claims(
    saved: SavedResults, extract: Callable[[str], tuple[Claim, ...]]
) -> Callable[[str], tuple[Claim, ...]]:
    # D165: the claims are made at upload and read before the planner on every
    # question, like the summary, so the page does not list them as analysis.
    def claims(a: str) -> tuple[Claim, ...]:
        return saved.get_or_make(
            CLAIMS, claims_key(a), (a,), lambda: extract(a), quiet=True
        )

    return claims


FindDifferences = Callable[[str, str, Sequence[str], Chosen], tuple[Difference, ...]]


def saved_differences(saved: SavedResults, find: FindDifferences) -> FindDifferences:
    def differences(
        a: str, b: str, facts: Sequence[str], chosen: Chosen = NOTHING_CHOSEN
    ) -> tuple[Difference, ...]:
        key = differences_key(a, b, facts, chosen)
        return saved.get_or_make(
            DIFFERENCES, key, (a, b), lambda: find(a, b, facts, chosen)
        )

    return differences


def saved_bugs(
    saved: SavedResults,
    find: Callable[[str, str], tuple[Bug, ...]],
    *,
    fast: bool = False,
) -> Callable[[str, str], tuple[Bug, ...]]:
    def bugs(artifact: str, summary: str) -> tuple[Bug, ...]:
        # A full hunt that is already saved answers a fast question too.
        full = bugs_key(artifact)
        key = full if not fast or saved.has(full) else bugs_key(artifact, fast=True)
        return saved.get_or_make(
            BUGS, key, (artifact,), lambda: find(artifact, summary)
        )

    return bugs


def saved_fresh(
    saved: SavedResults, check: Callable[[str, str], tuple[Difference, ...]]
) -> Callable[[str, str], tuple[Difference, ...]]:
    def fresh(question: str, b: str) -> tuple[Difference, ...]:
        return saved.get_or_make(
            FRESH, fresh_key(b, question), (b,), lambda: check(question, b)
        )

    return fresh


def with_saved_steps(
    saved: SavedResults, plan: Callable[[str, str, str], Plan], *, fast: bool = False
) -> Callable[[str, str, str], Plan]:
    """A step whose result is already saved costs nothing, so it is always run.

    A follow-up such as "explain the second difference" may be planned with no
    step at all; then the answer would not see the saved findings. So a saved
    bug hunt adds `find_bugs`, and saved differences add `find_differences`.
    """

    def planned(question: str, a: str, b: str) -> Plan:
        made = plan(question, a, b)
        steps = list(made.steps)
        keys = [bugs_key(b), bugs_key(b, fast=True)] if fast else [bugs_key(b)]
        if b and "find_bugs" not in steps and any(saved.has(key) for key in keys):
            steps.append("find_bugs")
        if a and b and "find_differences" not in steps:
            claims = saved.read(claims_key(a))
            if claims is not None:
                facts = [c.text for c in claims if c.kind == METHOD]
                chosen = chosen_of(question, made)
                if saved.has(differences_key(a, b, facts, chosen)):
                    steps.append("find_differences")
        if steps == list(made.steps):
            return made
        return replace(made, steps=tuple(steps))

    return planned
