"""The claims of a big paper in order of importance; only the top ones are kept.

D167. A paper of 20K tokens gave about 110 to 140 claims, and one of 30K to 60K
gave 150 to 270 (M54). Every claim kept costs audit work later, so a paper keeps
at most CLAIMS_KEEP of them. One call reads the paper's final summary (D144) and
every claim, numbered, and gives the order; the code keeps the top CLAIMS_KEEP.
"""

from __future__ import annotations

from collections.abc import Sequence

# The wording below is FIXED. Change it only together with this number: it is in
# the key of the saved claims, so a new wording never answers from an old list.
CLAIMS_RANK_VERSION = 1

# The most claims a paper keeps. 100 is the user's first guess (2026-12-09); slice
# 13 tunes it on many pairs.
CLAIMS_KEEP = 100

# The answer is a list of numbers, but a tier that thinks spends tokens first.
CLAIMS_RANK_MAX_TOKENS = 12_000

# The text measured in M55, line for line (the lines are only split for the
# 88-column rule; the words and the line breaks are the same).
HEADER = "\n".join(
    [
        (
            "You are helping to check another piece of work against a reference: a "
            "paper, a standard or a report."
        ),
        (
            "The facts of the reference were taken out of it as claims, one fact "
            "each. Later, every claim is checked"
        ),
        (
            "against the other work, and each check costs time, so only the claims "
            "at the top of your order are checked."
        ),
        ("Your job: put the claims in order of how much it matters to check them."),
        "",
        (
            "A claim matters MORE when a different value or a different step in the"
            " other work would change what that"
        ),
        "work does or what it gets:",
        (
            "- the steps of the method and their order: the update rule, the loss, "
            "the structure of the model, how"
        ),
        "  something is chosen, when something starts or stops;",
        (
            "- settings with their values: sizes, rates, counts, limits, "
            "thresholds, starting values;"
        ),
        (
            "- rules the reference says must or must not be followed, and the "
            "limits and special cases it names;"
        ),
        "- the parts that the summary below names as the core of the work.",
        "",
        "A claim matters LESS when:",
        (
            "- it is a result the work reports (a score, a speed, a number in a "
            "table), unless it is the main number"
        ),
        "  that the work is known for;",
        "- it is about other work, history, background, or an opinion;",
        (
            "- it only describes the reference's own tests (a data set, a compared "
            "method, the hardware), unless the"
        ),
        "  method itself depends on it;",
        (
            "- it says the same thing as a claim you already placed higher: keep "
            "the clearer one higher and put the"
        ),
        "  repeat near the end.",
        "",
        (
            'An example from another field. For a paper about a bridge, "the steel '
            'beams are 40 cm thick" and "the'
        ),
        (
            'bolts are tightened before the deck is laid" matter more than "our '
            "bridge carried 20% more load than the"
        ),
        (
            'old one", and both matter more than "the first iron bridge was built '
            'in 1779".'
        ),
        "",
        (
            "Judge each claim by its own words; do not change or join claims. Use "
            "every claim number exactly once."
        ),
    ]
)

SUMMARY_TITLE = (
    "THE SUMMARY OF THE REFERENCE (what the work is, how it works, its key settings)"
)

CLOSING = "Give the order of ALL the claim numbers, the most important first."


def build_rank_prompt(claims: Sequence[str], summary: str) -> str:
    """The rank prompt: the header, the summary (when there is one), the claims."""
    if not claims:
        raise ValueError("ranking needs at least one claim")
    numbered = "\n".join(f"[{number}] {text}" for number, text in enumerate(claims))
    blocks = [HEADER]
    if summary.strip():
        blocks += [SUMMARY_TITLE, summary.strip()]
    blocks += [f"THE CLAIMS ({len(claims)})", numbered, CLOSING]
    return "\n\n".join(blocks)
