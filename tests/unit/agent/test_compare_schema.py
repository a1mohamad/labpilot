import pytest

from labpilot.agent.compare_schema import (
    MOST_KEPT,
    compare_schema,
    read_differences,
)
from labpilot.agent.errors import DifferencesError
from labpilot.agent.finding import CHANGES, MAY_CHANGE, NOTHING, PROBABLE, PROVEN
from labpilot.agent.work import Work
from labpilot.ingest import Chunk
from tests.fakes import work

A = "RATE = 0.1\n\ndef step(g):\n    clip(g, 10)\n    return g\n"
B = "RATE = 0.5\n\ndef step(g):\n    return g\n"
WORKS = {"A": work("A", {"a.py": A}), "B": work("B", {"b.py": B})}
PIECES = {side: one.whole() for side, one in WORKS.items()}


def read(*items, works=WORKS):
    given = {"differences": list(items)}
    return read_differences(given, works=works, pieces=PIECES, found_by="x")


def item(**given):
    base = {"what": "the rate", "how": "faster", "effect": "changes"}
    return {"a_piece": 1, "a_line": "RATE = 0.1", "b_piece": 1, **base, **given}


def test_a_difference_with_both_lines_is_proven_and_placed():
    (found,) = read(item(b_line="RATE = 0.5"))
    assert (found.sure, found.a.place.source, found.b.quote) == (
        PROVEN,
        "a.py",
        "RATE = 0.5",
    )


def test_an_empty_list_is_a_good_answer():
    assert read() == ()


def test_a_line_that_is_nowhere_in_the_work_is_no_proof():
    (found,) = read(item(b_line="RATE = 0.7"))
    assert found.b is None and found.a is not None


def test_a_difference_with_no_real_line_is_dropped_and_the_others_stay():
    made_up = item(a_line="no", b_line="nothing")
    assert len(read(made_up, item(b_line="RATE = 0.5"))) == 1


def test_a_list_in_which_everything_is_made_up_asks_the_next_model():
    with pytest.raises(DifferencesError):
        read(item(a_line="no", b_line="nothing"))


def test_no_list_at_all_asks_the_next_model():
    with pytest.raises(DifferencesError):
        read_differences({}, works=WORKS, pieces=PIECES, found_by="x")


def lacks(**given):
    line = {"a_line": "clip(g, 10)", "what": "no clipping", "missing_in": "B"}
    return item(**{**line, **given})


def test_a_side_lacks_a_thing_only_after_all_of_it_was_searched():
    (found,) = read(lacks(look_for="clip"))
    assert (found.missing, found.sure) == ("B", PROVEN)


def test_a_thing_that_stands_elsewhere_in_the_side_is_not_proven_missing():
    more = work("B", {"b.py": B, "util.py": "def clip(g, m):\n    return g\n"})
    (found,) = read(lacks(look_for="clip"), works={**WORKS, "B": more})
    assert found.sure == PROBABLE and "util.py" in found.how


def test_nothing_to_search_for_means_nobody_checked():
    (found,) = read(lacks())
    assert found.sure == PROBABLE


def test_a_side_whose_line_is_quoted_does_not_lack_it():
    (found,) = read(lacks(b_line="return g", missing_in="B"))
    assert found.missing == ""


def test_an_unknown_effect_is_not_taken_as_a_change():
    (found,) = read(item(b_line="RATE = 0.5", effect="huge"))
    assert found.effect == MAY_CHANGE


@pytest.mark.parametrize(
    "code", ["loss = ce(p, label_smoothing=0.1)", "crit = LabelSmoothing(0.1)"]
)
def test_a_name_written_in_another_way_is_still_there(code):
    a = work("A", {"a.py": "ce(p, label_smoothing=0.1)\n"})
    works = {"A": a, "B": work("B", {"b.py": code})}
    line = {"a_line": "ce(p, label_smoothing=0.1)", "what": "no smoothing"}
    (found,) = read(lacks(**line, look_for="label smoothing"), works=works)
    assert found.sure == PROBABLE and "b.py" in found.how


def test_words_that_not_even_the_other_side_has_show_nothing():
    (found,) = read(lacks(look_for="gradient limiter"))
    assert found.sure == PROBABLE


def test_a_side_with_missing_lines_is_never_proven_to_lack_a_thing():
    chunks = [
        Chunk(B.strip(), "b.py", start, start + 3, "B", "B-1", start)
        for start in (1, 60)
    ]
    works = {**WORKS, "B": Work("B", "B-1", chunks)}
    assert works["B"].lines_missing
    (found,) = read(lacks(look_for="clip"), works=works)
    assert found.sure == PROBABLE


def test_a_default_that_a_class_below_replaces_is_not_proven():
    """The line is real, but the class of the question does not use this value."""
    parent = "class Base:\n    def __init__(self, batch=256):\n        pass\n"
    child = "class Mine(Base):\n    def __init__(self, batch=32):\n        pass\n"
    works = {**WORKS, "B": work("B", {"b.py": parent, "c.py": child})}
    line = "def __init__(self, batch=256):"
    (found,) = read(item(b_line=line), works=works)
    assert found.sure == PROBABLE
    assert found.how == "faster (but in B, Mine sets batch = 32)"
    (right,) = read(item(b_line="def __init__(self, batch=32):"), works=works)
    assert (right.sure, right.how) == (PROVEN, "faster")


def test_only_the_quoted_line_counts_and_not_its_neighbour():
    head = (
        "    def __init__(\n        self,\n        batch=256,\n        seed=1,\n    ):"
    )
    parent = f"class Base:\n{head}\n        pass\n"
    child = "class Mine(Base):\n    def __init__(self, batch=32):\n        pass\n"
    works = {**WORKS, "B": work("B", {"b.py": parent, "c.py": child})}
    (seed,) = read(item(b_line="seed=1,"), works=works)
    assert (seed.sure, seed.how) == (PROVEN, "faster")
    (batch,) = read(item(b_line="batch=256,"), works=works)
    assert batch.sure == PROBABLE


def long_list(count, **given):
    """A work with `count` settings, and one difference for each of them."""
    code = {s: "".join(f"V{n} = {n}{s}\n" for n in range(count)) for s in ("1", "2")}
    works = {"A": work("A", {"a.py": code["1"]}), "B": work("B", {"b.py": code["2"]})}
    rows = [
        item(a_line=f"V{n} = {n}1", b_line=f"V{n} = {n}2", what=f"setting {n}", **given)
        for n in range(count)
    ]
    return works, rows


def test_of_a_list_that_is_too_long_the_ones_that_matter_most_stay():
    """One of 16 lists had 66 rows, and most of them changed nothing (M137)."""
    works, rows = long_list(MOST_KEPT + 5, effect=MAY_CHANGE)
    rows[-1]["effect"] = CHANGES
    found = read(*rows, works=works)
    assert len(found) == MOST_KEPT
    assert [f.effect for f in found[:2]] == [CHANGES, MAY_CHANGE]


def test_a_difference_that_changes_nothing_by_its_own_words_is_left_out():
    """ "B's alphabet matches A's, this changes nothing": 7 of 15 findings about a
    faithful copy were like that, and in 282 facts none of them held one (M140)."""
    real = item(b_line="RATE = 0.5")
    assert [f.effect for f in read({**real, "effect": NOTHING}, real)] == [CHANGES]


def test_a_list_of_things_that_change_nothing_is_a_good_answer():
    assert read(item(b_line="RATE = 0.5", effect=NOTHING)) == ()


def test_repeats_do_not_use_up_the_room_of_a_long_list():
    works, rows = long_list(MOST_KEPT)
    found = read(*[rows[0]] * 9, *rows, works=works)
    assert len({f.what for f in found}) == MOST_KEPT


def test_a_list_that_is_not_too_long_stays_as_the_model_wrote_it():
    works, rows = long_list(MOST_KEPT)
    rows[0]["effect"] = MAY_CHANGE
    whats = [f.what for f in read(*rows, works=works)]
    assert whats == [row["what"] for row in rows]


def test_the_form_asks_for_the_two_lines():
    """A finding without a line is thrown away. A model that thinks little left them all
    out, because the form did not ask for them (M137)."""
    form = compare_schema()["properties"]["differences"]["items"]
    assert {"a_line", "b_line"} <= set(form["required"])
