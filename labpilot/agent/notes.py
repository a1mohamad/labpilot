"""The NOTES of an investigation: the small part of the evidence pack (D174).

They hold guesses, findings and what was already done, never code. They live in the
state, so a follow-up in the same chat can answer from them.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, replace

from labpilot.agent._saved_value import with_tuples
from labpilot.agent.finding import Finding, honest, weight
from labpilot.agent.guess import SUPPORTED, Guess
from labpilot.agent.place import Place, without_repeats

# The notes stay small: this many findings at most, the ones that matter first.
FINDINGS_KEPT = 40
GUESSES_KEPT = 8


@dataclass(frozen=True, slots=True)
class Notes:
    """`done` = the keys of the actions that ran; `looked` = one line for each, with
    its result; `open` = the places whose code the next turn reads; `asked` = those
    that the agent opened itself, the newest last (D263); `checked` = the first round
    has run (D179); `failed` = checks that no model answered; `earlier` =
    how many of the first findings came from earlier questions."""

    guesses: tuple[Guess, ...] = ()
    findings: tuple[Finding, ...] = ()
    looked: tuple[str, ...] = ()
    done: tuple[str, ...] = ()
    open: tuple[Place, ...] = ()
    asked: tuple[Place, ...] = ()
    checked: bool = False
    failed: tuple[str, ...] = ()
    stopped: str = ""
    earlier: int = 0

    def __post_init__(self) -> None:
        with_tuples(self)

    def with_findings(self, found: Sequence[Finding]) -> Notes:
        """The new findings behind the old ones; the numbers never move, because a
        guess names its findings by number. A repeat is left out, but it may bring the
        effect that the first one did not name. What has no room is told."""
        kept, no_room = list(self.findings), 0
        for finding in map(honest, found):
            at = next((n for n, k in enumerate(kept) if same(finding, k)), None)
            if at is not None:
                if not kept[at].how.strip():
                    kept[at] = replace(kept[at], how=finding.how, effect=finding.effect)
            elif len(kept) < FINDINGS_KEPT:
                kept.append(finding)
            else:
                no_room += 1
        failed = self.failed
        if no_room:
            line = f"{no_room} more finding(s) had no room here: the list is"
            failed = (*failed, f"{line} not complete")
        return replace(self, findings=tuple(kept), failed=failed)

    def with_guesses(self, settled: Sequence[Guess]) -> Notes:
        """The guesses of a turn, and behind them the earlier ones that it left out: a
        guess ends with an answer, not in silence (7 of 64 turns lost one)."""
        left_out = [
            guess
            for guess in self.guesses
            if not any(_alike(guess.text, other.text) for other in settled)
        ]
        return replace(self, guesses=(*settled, *left_out)[:GUESSES_KEPT])

    def with_open(self, places: Sequence[Place]) -> Notes:
        return replace(self, open=without_repeats((*self.open, *places)))

    def with_asked(self, places: Sequence[Place]) -> Notes:
        """`open` drops a function whose file is open already, and a file that is too
        big for the prompt then hides it. Asked again, a place is the newest again."""
        earlier = tuple(place for place in self.asked if place not in places)
        return replace(self, asked=(*earlier, *dict.fromkeys(places)))

    def with_look(self, key: str, line: str, *, failed: bool = False) -> Notes:
        """A check that did not work may start ONCE more: its models were busy, and the
        question is still open. A second failure ends it."""
        again = f"{key} (failed once)"
        if failed and again not in self.done:
            key = again
        return replace(self, done=(*self.done, key), looked=(*self.looked, line))

    @property
    def supported(self) -> tuple[Guess, ...]:
        return tuple(g for g in self.guesses if g.status == SUPPORTED)

    @property
    def ordered(self) -> tuple[tuple[int, Finding], ...]:
        """The findings with their numbers, what matters most first: those behind a
        supported guess, then by their effect."""
        behind = {n for guess in self.supported for n in guess.findings}
        numbered = enumerate(self.findings)
        return tuple(sorted(numbered, key=lambda f: (f[0] not in behind, weight(f[1]))))


def _words(text: str) -> str:
    return " ".join(re.findall(r"[a-z0-9]+", text.lower()))


def _alike(one: str, other: str) -> bool:
    """The same guess in other words: they share half of the telling words of the
    shorter one. Every guess says that something differs, so that word tells nothing."""

    def telling(text: str) -> set[str]:
        words = _words(text).split()
        return {w for w in words if len(w) > 3 and not w.startswith("differ")}

    first, second = telling(one), telling(other)
    if not first or not second:
        return _words(one) == _words(other)
    return 2 * len(first & second) >= min(len(first), len(second))


def same(one: Finding, other: Finding) -> bool:
    """The same words, or the same quoted lines on the same sides."""
    if one.kind != other.kind:
        return False
    if _words(one.what) == _words(other.what):
        return True
    quotes = [tuple(_words(p.quote) for p in f.proofs) for f in (one, other)]
    sides = [tuple(p.place.side for p in f.proofs) for f in (one, other)]
    return bool(quotes[0]) and quotes[0] == quotes[1] and sides[0] == sides[1]


def without_same(findings: Iterable[Finding]) -> list[Finding]:
    """Each finding once: of two that say the same the first one stays."""
    kept: list[Finding] = []
    for finding in findings:
        if not any(same(finding, other) for other in kept):
            kept.append(finding)
    return kept
