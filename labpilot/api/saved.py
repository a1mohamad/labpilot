"""D104, D177: the memory of the FILES: what was made for some files, made once.

The summaries, the claims and the verdict of the gate depend on the files and on the
wording that made them, not on the question. So the next question, or the next chat with
the same files, reads them from the database. The key names the step, the files and the
versions, so a new instruction never answers from an old result. What the checks of the
agent found is saved the same way, in saved_looks.py.

A database error here never stops the answer: a result that cannot be read is
made again, and one that cannot be saved is still used.
"""

from __future__ import annotations

import hashlib
import logging
import threading
from collections.abc import Callable
from typing import Any

import psycopg

from labpilot.agent import Claim, Correspondence
from labpilot.api.checkpoints import SERDE
from labpilot.prompts import (
    CLAIMS_KEEP,
    CLAIMS_RANK_VERSION,
    CLAIMS_VERSION,
    GATE_VERSION,
    SUMMARY_VERSION,
)
from labpilot.store import StoreError, read_saved, read_saved_like, write_saved

logger = logging.getLogger(__name__)

CLAIMS = "claims"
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
        worth_saving: Callable[[tuple[Any, ...]], bool] = lambda value: True,
    ) -> tuple[Any, ...]:
        # A result with a failed call is used now and never saved (S12-18).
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
        if worth_saving(value):
            self._write(key, value, artifacts)
        if not quiet:
            with self._lock:
                self.made.append(step)
        return value

    def _write(self, key: str, value: tuple[Any, ...], artifacts: tuple[str, ...]):
        try:
            kind, payload = SERDE.dumps_typed(tuple(value))
            write_saved(self.conn, key, kind, payload, artifacts=artifacts)
        except (StoreError, psycopg.Error):
            logger.warning("could not save %s", key, exc_info=True)

    def read_all(self, prefix: str) -> list[Any]:
        """Every saved value whose key starts with `prefix`, the newest first. A row
        that cannot be read back is left out."""
        try:
            rows = read_saved_like(self.conn, prefix)
        except (StoreError, psycopg.Error):
            logger.warning("could not read the saved %s*", prefix, exc_info=True)
            return []
        values = []
        for found in rows:
            try:
                values.append(SERDE.loads_typed(found))
            except Exception:  # noqa: BLE001 - a bad row is made again, never fatal
                logger.warning("a saved %s* could not be read", prefix, exc_info=True)
        return values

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
