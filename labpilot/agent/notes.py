"""The NOTES of an investigation: the small part of the evidence pack (D174).

It is the NOTEBOOK of the investigator, and code keeps it: the jobs, what was found,
what was followed and is right, what nobody could see. It never holds code. It lives in
the state, so a follow-up in the same chat can answer from it.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, replace

from labpilot.agent._saved_value import with_tuples
from labpilot.agent.finding import Finding, honest, weight
from labpilot.agent.guess import Guess
from labpilot.agent.job import NOT_CHECKED, OPEN, RUNNING, Fine, Job
from labpilot.agent.place import Place, without_repeats

# The notes stay small: this many findings at most, the ones that matter first.
FINDINGS_KEPT = 40
# Lines that are right: enough to say what was checked, and no second report.
FINE_KEPT = 60
# How many places the line about unread code names.
NAMED = 10
REJECTED_KEPT = 30


@dataclass(frozen=True, slots=True)
class Chain:
    """How some findings (by their numbers) lead to what the person asks about."""

    text: str
    findings: tuple[int, ...] = ()

    def __post_init__(self) -> None:
        with_tuples(self)


@dataclass(frozen=True, slots=True)
class Notes:
    """`jobs`: the list of the investigator; `fine`: steps that are right; `absent`:
    names that a reader asked for and that no file has; `chains`: what explains the
    question; `read`: every place that stood in front of a reader; `rejected`: suspects
    that the judges threw out, so nobody reports them again; `missing`: what the person
    asked and nothing here answers; `repeats`: the numbers of findings that only say
    again what another one says (repeats.py). `done` = the keys of the checks that ran;
    `looked` = one line for each, with its result; `open` = places whose code belongs to
    the answer; `checked` = the first look has run (D179);
    `failed` = what did not work, so it is NOT checked; `stopped`: why the loop ended;
    `earlier` = how many of the first findings came from earlier questions.

    `guesses` and `asked` belong to chats that were saved before there were jobs. They
    are only here so that such a chat still opens."""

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
    jobs: tuple[Job, ...] = ()
    fine: tuple[Fine, ...] = ()
    absent: tuple[str, ...] = ()
    chains: tuple[Chain, ...] = ()
    read: tuple[Place, ...] = ()
    rejected: tuple[Finding, ...] = ()
    missing: str = ""
    repeats: tuple[int, ...] = ()

    def __post_init__(self) -> None:
        with_tuples(self)

    def with_findings(self, found: Sequence[Finding]) -> Notes:
        """The new findings behind the old ones; the numbers never move, because a
        guess names its findings by number. A repeat is left out, but it counts
        as one more reader, and it may bring the effect that the first one did not name.
        What has no room is told."""
        kept, no_room = list(self.findings), 0
        for finding in map(honest, found):
            at = next((n for n, k in enumerate(kept) if same(finding, k)), None)
            if at is not None:
                known = kept[at]
                kept[at] = replace(known, readers=known.readers + finding.readers)
                if not known.how.strip():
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

    def with_open(self, places: Sequence[Place]) -> Notes:
        return replace(self, open=without_repeats((*self.open, *places)))

    def with_read(self, places: Sequence[Place]) -> Notes:
        return replace(self, read=without_repeats((*self.read, *places)))

    def with_jobs(self, new: Sequence[Job]) -> Notes:
        return replace(self, jobs=(*self.jobs, *new))

    def with_job(self, number: int, job: Job) -> Notes:
        jobs = (*self.jobs[:number], job, *self.jobs[number + 1 :])
        return replace(self, jobs=jobs)

    def with_fine(self, steps: Sequence[Fine]) -> Notes:
        """Each line once: a line is right or it is not, whoever read it."""
        held = {(one.proof.place.source, _words(one.proof.quote)) for one in self.fine}
        new = []
        for one in steps:
            key = (one.proof.place.source, _words(one.proof.quote))
            if key not in held:
                held.add(key)
                new.append(one)
        return replace(self, fine=(*self.fine, *new)[:FINE_KEPT])

    def with_rejected(self, suspects: Sequence[Finding]) -> Notes:
        return replace(self, rejected=(*self.rejected, *suspects)[-REJECTED_KEPT:])

    def with_absent(self, names: Sequence[str]) -> Notes:
        return replace(self, absent=tuple(dict.fromkeys((*self.absent, *names))))

    def closed(self, reason: str, unread: Sequence[Place] = ()) -> Notes:
        """The end of the loop. A job that is still open was NOT checked, and chosen
        code that no reader saw is named."""
        jobs = tuple(
            replace(job, status=NOT_CHECKED) if job.status in (OPEN, RUNNING) else job
            for job in self.jobs
        )
        failed = self.failed
        if unread:
            names = ", ".join(place.label for place in unread[:NAMED])
            more = f" and {len(unread) - NAMED} more" if len(unread) > NAMED else ""
            failed = (*failed, f"code that no reader saw: {names}{more}")
        return replace(self, jobs=jobs, stopped=reason, failed=failed)

    @property
    def open_jobs(self) -> tuple[int, ...]:
        """The numbers of the jobs that a reader must work on."""
        return tuple(n for n, job in enumerate(self.jobs) if job.is_open)

    @property
    def running_job(self) -> int | None:
        """The number of the job in the background, while it is not finished."""
        jobs = enumerate(self.jobs)
        return next((n for n, job in jobs if job.status == RUNNING), None)

    def number_of(self, finding: Finding) -> int | None:
        """The number of this finding, or of the one that says the same."""
        return next((n for n, k in enumerate(self.findings) if same(finding, k)), None)

    def with_look(self, key: str, line: str, *, failed: bool = False) -> Notes:
        """A check that did not work may start ONCE more: its models were busy, and the
        question is still open. A second failure ends it."""
        again = f"{key} (failed once)"
        if failed and again not in self.done:
            key = again
        return replace(self, done=(*self.done, key), looked=(*self.looked, line))

    @property
    def ordered(self) -> tuple[tuple[int, Finding], ...]:
        """The findings with their numbers, what matters most first: those that explain
        the question, then by their effect. What was said before stands last."""
        behind = {n for chain in self.chains for n in chain.findings}

        def order(one: tuple[int, Finding]) -> tuple[bool, bool, tuple[bool, int, int]]:
            number, finding = one
            return number not in behind, number in self.repeats, weight(finding)

        return tuple(sorted(enumerate(self.findings), key=order))


def _words(text: str) -> str:
    return " ".join(re.findall(r"[a-z0-9]+", text.lower()))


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
