import pytest

from labpilot.agent import (
    CHANGES,
    DIFFERENCE,
    MAY_CHANGE,
    NOTHING,
    PROVEN,
    Finding,
    Guess,
    Notes,
    Place,
    Proof,
    honest,
)
from labpilot.agent.action import COMPARE, READ, Action
from labpilot.agent.finding import BUG, NOT_KNOWN, PROBABLE
from labpilot.agent.guess import SUPPORTED
from labpilot.agent.notes import FINDINGS_KEPT, GUESSES_KEPT
from labpilot.agent.run_actions import noted
from labpilot.agent.stop_rules import (
    ACTIONS_SECONDS,
    DONE,
    MAX_TURNS,
    NO_ACTIONS,
    TIME_LIMIT,
    TURN_LIMIT,
    why_stop,
)
from labpilot.agent.tools import Look


def proof(side="B", quote="x = 1", start=1):
    return Proof(Place(side, "a.py", start, start + 5, f"f{start}"), quote)


def difference(what="batch size", **given):
    fields = {"effect": CHANGES, "how": "it learns slower", "sure": PROVEN}
    return Finding(DIFFERENCE, what, **{**fields, **given})


def test_a_finding_without_a_proof_is_never_proven():
    assert honest(difference()).sure == NOT_KNOWN


def test_a_difference_shown_on_one_side_only_is_not_proven():
    assert honest(difference(b=proof())).sure == PROBABLE
    both = difference(a=proof("A", quote="x = 2"), b=proof())
    assert honest(both).sure == PROVEN


def test_a_missing_side_needs_no_proof_there():
    assert honest(difference(a=proof("A"), missing="B")).sure == PROVEN


def test_without_a_named_effect_nothing_changes_the_result_for_sure():
    found = honest(difference(a=proof("A"), b=proof(), how=" "))
    assert found.effect == MAY_CHANGE and found.small


def test_the_notes_make_every_finding_honest():
    assert Notes().with_findings([difference()]).findings[0].sure == NOT_KNOWN


def test_a_repeat_is_left_out_and_the_numbers_do_not_move():
    notes = Notes().with_findings([difference(b=proof())])
    notes = notes.with_findings(
        [
            difference("Batch-size!"),
            difference("the same line", b=proof()),
            difference("loss"),
        ]
    )
    assert [f.what for f in notes.findings] == ["batch size", "loss"]


def test_a_repeat_brings_the_effect_that_the_first_one_did_not_name():
    # Two readings found the same cause, and only the second said what it changes.
    silent = difference(how="", effect=CHANGES)
    notes = Notes().with_findings([silent, difference(how="it learns faster")])
    (kept,) = notes.findings
    assert (kept.how, kept.effect) == ("it learns faster", CHANGES)
    again = notes.with_findings([difference(how="another reason", effect=NOTHING)])
    assert again == notes


def test_what_supports_a_guess_comes_first_and_the_small_things_last():
    found = [
        difference("small", effect=NOTHING, a=proof("A"), b=proof(quote="a")),
        difference("big", a=proof("A"), b=proof(quote="b")),
        difference("the cause", effect=MAY_CHANGE, a=proof("A"), b=proof(quote="c")),
    ]
    notes = Notes(guesses=(Guess("g", SUPPORTED, findings=(2,)),)).with_findings(found)
    assert [f.what for _, f in notes.ordered] == ["the cause", "big", "small"]


def test_a_place_inside_an_open_place_is_not_opened_again():
    outer, inner = Place("B", "a.py", 1, 50), Place("B", "a.py", 5, 9)
    assert Notes().with_open([inner, outer]).open == (outer,)
    assert Notes().with_open([outer]).with_open([inner]).open == (outer,)


def test_a_place_that_the_agent_asked_for_is_kept_also_inside_an_open_file():
    outer, inner = Place("B", "a.py", 1, 50), Place("B", "a.py", 5, 9)
    other = Place("B", "a.py", 20, 30)
    notes = Notes(open=(outer,)).with_asked([inner, inner]).with_asked([other])
    assert notes.asked == (inner, other)
    assert notes.with_asked([inner]).asked == (other, inner)  # the newest is last


def test_the_same_check_of_the_same_code_has_one_key_whatever_the_words():
    one = Action(COMPARE, a=("x.py", "y.py"), b=("z.py",), text="loss")
    two = Action(COMPARE, a=("y.py", "x.py"), b=("z.py",), text="settings")
    assert one.key == two.key
    assert Action(READ, a=("x.py",)).key != Action(READ, b=("x.py",)).key


@pytest.mark.parametrize(
    ("given", "reason"),
    [
        ({"turn": MAX_TURNS}, TURN_LIMIT),
        ({"left": ACTIONS_SECONDS - 1}, TIME_LIMIT),
        ({"done": True}, DONE),
        ({"actions": 0}, NO_ACTIONS),
        ({}, ""),
    ],
)
def test_the_loop_stops_for_a_named_reason(given, reason):
    state = {"turn": 1, "left": 99.0, "done": False, "actions": 1, **given}
    assert why_stop(Notes(checked=True), **state) == reason


def test_the_agent_may_not_be_done_before_the_first_round():
    state = {"turn": 1, "left": 99.0, "done": True, "actions": 1}
    assert why_stop(Notes(checked=False), **state) == ""


def test_a_bug_needs_its_own_side_only():
    bug = Finding(BUG, "b", CHANGES, "crash", b=proof(), sure=PROVEN)
    assert honest(bug).sure == PROVEN


def test_a_guess_that_a_turn_leaves_out_stays_open():
    # One of the seven that got lost was a true cause.
    old = (Guess("the exploration schedule differs"), Guess("the batch size differs"))
    settled = Guess("The batch size of B differs from A", SUPPORTED, "seen", (0,))
    notes = Notes(guesses=old).with_guesses((settled,))
    assert notes.guesses == (settled, old[0])
    assert Notes(guesses=old).with_guesses(()).guesses == old


def test_the_list_of_guesses_stays_short_and_the_new_ones_win():
    names = "alpha beta gamma delta kappa sigma omega theta lambda".split()
    old = tuple(Guess(name) for name in names)
    notes = Notes(guesses=old).with_guesses((Guess("the new one"),))
    assert len(notes.guesses) == GUESSES_KEPT and notes.guesses[0].text == "the new one"


def test_the_same_line_on_both_sides_does_not_prove_a_difference():
    same_line = difference(
        a=proof("A", quote="x = step(x)"), b=proof(quote="X = step(x)")
    )
    assert honest(same_line).sure == PROBABLE


def test_findings_that_have_no_room_are_told_and_the_small_ones_go_first():
    # 60 findings became 40 without a word, the ones that came first (2026-12-25).
    small = [
        difference(f"small {n}", b=proof(quote=f"x = {n}"), how="") for n in range(50)
    ]
    big = [difference(f"big {n}", b=proof(quote=f"y = {n}")) for n in range(10)]
    looks = [
        (Action(COMPARE, b=("x",)), Look("one", findings=tuple(small))),
        (Action(COMPARE, b=("y",)), Look("two", findings=tuple(big))),
    ]
    notes = noted(Notes(), looks)
    kept = [finding.what for finding in notes.findings]
    assert len(kept) == FINDINGS_KEPT and all(f"big {n}" in kept for n in range(10))
    (line,) = notes.failed
    assert "20 more" in line and "not complete" in line
