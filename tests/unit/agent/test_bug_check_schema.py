import pytest

from labpilot.agent.bug_check_schema import (
    ON_PURPOSE,
    judged,
    read_suspects,
    read_verdicts,
)
from labpilot.agent.errors import BugsError
from labpilot.agent.finding import CHANGES, MAY_CHANGE, NOTHING, PROBABLE, PROVEN
from tests.fakes import work

B = work("B", {"b.py": "def mean(x):\n    return sum(x) / len(x)\n"})


def suspect(**given):
    base = {"kind": "code", "piece": 1, "line": "return sum(x) / len(x)"}
    more = {"what": "an empty list", "how": "it crashes", "effect": "changes"}
    return {**base, **more, **given}


def read(*items):
    given = {"suspects": list(items)}
    return read_suspects(given, work=B, pieces=B.whole(), found_by="bug check")


def test_a_suspect_is_placed_in_its_function():
    (found,) = read(suspect())
    assert found.b.place.name == "mean" and found.a is None


def test_a_good_work_has_no_suspects():
    assert read() == ()


def test_a_suspect_whose_line_is_made_up_is_dropped():
    assert len(read(suspect(), suspect(line="return 0"))) == 1
    with pytest.raises(BugsError):
        read(suspect(line="return 0"))


ONE = read(suspect())[0]


def vote(verdict, how=""):
    return (verdict, "a reason", how)


@pytest.mark.parametrize(
    ("votes", "sure"),
    [
        ([vote("real"), vote("real")], PROVEN),
        ([vote("real"), vote("unclear")], PROBABLE),
        ([vote("real"), None], PROBABLE),
    ],
)
def test_a_suspect_that_the_judge_confirms_is_shown(votes, sure):
    found = judged(ONE, votes)
    assert found.sure == sure
    assert found.effect == (CHANGES if sure == PROVEN else MAY_CHANGE)


@pytest.mark.parametrize(
    "votes",
    [
        [vote("real"), vote("false")],
        [vote("intended"), vote("intended")],
        [vote("intended"), None],
        [vote("false"), vote("false")],
        [vote("unclear"), vote("unclear")],
        [vote("minor"), vote("false")],
        [None, None],
        [],
    ],
    ids=[
        "split",
        "intended",
        "one voice",
        "false",
        "unclear",
        "minor and false",
        "lost",
        "none",
    ],
)
def test_a_suspect_is_never_shown_as_a_bug(votes):
    assert judged(ONE, votes) is None


def test_on_purpose_is_a_doubt_and_no_proof_that_the_code_does_not_do_it():
    """Both judges read the same lines; one thinks that the author wanted it so. The
    person asks why the numbers differ, and there the fact counts (2026-12-31)."""
    found = judged(ONE, [vote("intended"), vote("real", "it is slower")])
    assert (found.sure, found.effect) == (PROBABLE, MAY_CHANGE)
    assert found.how == f"it is slower ({ON_PURPOSE} a reason)"


def test_a_true_thing_that_moves_no_result_stays_as_a_small_one():
    found = judged(ONE, [vote("minor"), vote("minor")])
    assert found.effect == NOTHING and found.small


def test_the_judge_may_say_better_how_the_result_changes():
    assert judged(ONE, [vote("real", "it divides by zero")]).how == "it divides by zero"


def test_the_votes_are_read_by_the_number_of_the_suspect():
    given = {"verdicts": [{"n": 2, "verdict": "real"}, {"n": 9, "verdict": "real"}]}
    assert set(read_verdicts(given, 2)) == {1}


def test_votes_without_their_numbers_are_in_the_order_of_the_suspects():
    # Flash-Lite and MiniMax leave the number out or write it as a text.
    given = {"verdicts": [{"verdict": "false"}, {"n": "2", "verdict": "real"}]}
    votes = read_verdicts(given, 2)
    assert {place: vote[0] for place, vote in votes.items()} == {0: "false", 1: "real"}
    assert set(read_verdicts(given, 3)) == {1}  # one is missing: which one?


def test_a_judge_that_says_nothing_is_not_a_judge_that_agrees():
    with pytest.raises(BugsError):
        read_verdicts({"verdicts": []}, 2)


@pytest.mark.parametrize("said", ["real", "minor"])
def test_one_voice_alone_proves_nothing(said):
    """In the loop only the quick judge speaks; the second reader comes at the end."""
    found = judged(ONE, [vote(said)])
    assert found.sure == PROBABLE and found.effect == (
        CHANGES if said == "real" else NOTHING
    )


def test_a_small_thing_that_only_one_judge_saw_is_not_proven():
    both, alone = [vote("minor"), vote("minor")], [vote("minor"), None]
    assert judged(ONE, both).sure == PROVEN
    assert (judged(ONE, alone).sure, judged(ONE, alone).effect) == (PROBABLE, NOTHING)
