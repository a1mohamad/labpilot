"""What a check found, with its proof and with what it changes (D199).

Two rules of the honest investigator live here, in code and not in a prompt:
- a finding without a proof in the real code is never "proven", and neither is a
  difference that the two quoted lines do not show;
- a finding without a named effect is small.
"""

from dataclasses import dataclass, replace

from labpilot.agent.place import Place

DIFFERENCE = "difference"
BUG = "bug"
RESULT = "result"

# What it does to the result of the work.
CHANGES = "changes"
MAY_CHANGE = "may change"
NOTHING = "changes nothing"
EFFECTS = (CHANGES, MAY_CHANGE, NOTHING)

# How sure we are. LabPilot runs no code, so "proven" means: read in the code.
PROVEN = "proven in the code"
PROBABLE = "probable"
NOT_KNOWN = "not known"
# So many readers of one model must report a mistake on their own before it may be
# called proven. In two good works 39 claims were reported, none by three readers; in
# five works with real mistakes 15 were (2026-12-31).
READERS_WHO_PROVE = 3


@dataclass(frozen=True, slots=True)
class Proof:
    """One line of a file, copied, and where it stands."""

    place: Place
    quote: str


@dataclass(frozen=True, slots=True)
class Finding:
    """`what` is the fact, `how` is how it changes the result ("" when nobody could
    say it). `a` and `b` are the proofs; a side that does NOT do something has none,
    and `missing` names that side ("A" or "B"). `readers`: how many readers reported it
    on their own."""

    kind: str
    what: str
    effect: str = MAY_CHANGE
    how: str = ""
    a: Proof | None = None
    b: Proof | None = None
    missing: str = ""
    sure: str = PROBABLE
    found_by: str = ""
    readers: int = 1

    @property
    def proofs(self) -> tuple[Proof, ...]:
        return tuple(p for p in (self.a, self.b) if p is not None)

    @property
    def places(self) -> tuple[Place, ...]:
        return tuple(proof.place for proof in self.proofs)

    @property
    def small(self) -> bool:
        return self.effect == NOTHING or not self.how.strip()


def honest(finding: Finding) -> Finding:
    """The finding with the claims it may make: no proof, not proven; no named
    effect, no "changes the result"."""
    sure = finding.sure
    if not finding.proofs:
        sure = NOT_KNOWN
    elif finding.kind == DIFFERENCE and not finding.missing:
        # A difference is proven only when both sides are shown, and the same line on
        # both sides does not show it.
        lines = {" ".join(proof.quote.split()).casefold() for proof in finding.proofs}
        sure = sure if len(lines) == 2 else PROBABLE
    effect = finding.effect
    if effect == CHANGES and not finding.how.strip():
        effect = MAY_CHANGE
    return replace(finding, sure=sure, effect=effect)


_EFFECT_ORDER = {CHANGES: 0, MAY_CHANGE: 1, NOTHING: 2}
_SURE_ORDER = {PROVEN: 0, PROBABLE: 1, NOT_KNOWN: 2}


def weight(finding: Finding) -> tuple[bool, int, int]:
    """The sort key: what matters most first, the small ones last."""
    return (
        finding.small,
        _EFFECT_ORDER.get(finding.effect, 1),
        _SURE_ORDER.get(finding.sure, 2),
    )
