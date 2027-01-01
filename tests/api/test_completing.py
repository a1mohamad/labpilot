"""Every proven finding that matters is told, also when the writer forgets it."""

import pytest

from labpilot.agent import (
    BUGS,
    CHANGES,
    DIFFER,
    DIFFERENCE,
    EXPLAIN,
    IMPROVE,
    NOTHING,
    PROBABLE,
    PROVEN,
    Finding,
    Notes,
    Proof,
)
from labpilot.api.completing import HEAD, MOST_ADDED, completed, left_out
from tests.fakes import work

CODE = "learning_rate = 0.1\nbatch_of_images = 32\nweight_decay = 0.01\n"
B = work("B", {"b.py": CODE})
CHUNKS = B.parts_at(B.whole())
(PLACE,) = B.whole()


def found(what, quote="learning_rate = 0.1", **given):
    fields = {"effect": CHANGES, "how": "it learns faster", "sure": PROVEN, **given}
    return Finding(DIFFERENCE, what, b=Proof(PLACE, quote), a=None, **fields)


def notes(*findings):
    # `with_findings` would lower a difference with one line to "probable".
    return Notes(findings=findings)


def test_a_proven_finding_that_the_writer_forgot_is_added_with_its_line():
    text = completed("The batch.", notes(found("another rate")), DIFFER, CHUNKS)
    assert text.startswith("The batch.\n\n" + HEAD)
    assert text.endswith('it learns faster. [B-0 "learning_rate = 0.1"]')


@pytest.mark.parametrize(
    "answer",
    [
        'It is this line: [B-0 "learning_rate = 0.1"].',
        'It is a part of it: [B-0 "learning_rate"].',
        "The optimizer uses another learning schedule there.",
    ],
)
def test_what_the_answer_quotes_or_tells_is_not_added(answer):
    one = found("the optimizer uses another learning schedule")
    assert completed(answer, notes(one), DIFFER, CHUNKS) == answer


@pytest.mark.parametrize(
    "one", [found("a", sure=PROBABLE), found("a", effect=NOTHING), found("a", how="")]
)
def test_only_what_is_proven_and_matters_is_added(one):
    assert left_out("nothing", notes(one)) == []


@pytest.mark.parametrize("wants", [EXPLAIN, IMPROVE])
def test_an_answer_that_is_no_list_of_findings_stays_as_it_is(wants):
    assert completed("x", notes(found("another rate")), wants, CHUNKS) == "x"


def test_the_list_stays_short_and_a_line_that_is_not_in_the_parts_is_plain_code():
    many = notes(*(found(f"thing {n} {n}", f"line_{n}_x = 1") for n in range(30)))
    text = completed("x", many, BUGS, CHUNKS)
    assert text.count("\n- ") == MOST_ADDED and "`line_0_x = 1`" in text
