import pytest

from labpilot.agent._quote import has_quote, quote_forms, quoted_lines

PART = "[paper.md · 4 Setup]\nThe time step is 0.01 s, and the mesh has 200 cells."


def test_words_that_are_in_the_part_are_a_quote():
    assert has_quote(PART, "the mesh has 200 cells") is True


def test_words_that_are_not_in_the_part_are_not_a_quote():
    assert has_quote(PART, "the mesh has 400 cells") is False


@pytest.mark.parametrize("quote", ["", "   ", "\n"])
def test_a_blank_quote_is_never_a_quote(quote):
    assert has_quote(PART, quote) is False


def test_capital_letters_and_spaces_do_not_make_a_quote_wrong():
    assert has_quote(PART, "THE TIME STEP  is\n0.01 s") is True


def test_an_escaped_pipe_does_not_make_a_quote_wrong():
    part = "| dropout | 0.5 |"

    assert has_quote(part, r"\| dropout \| 0.5 \|") is True


@pytest.mark.parametrize(
    "part, quote",
    [
        ("We use $K = 4$ heads.", "We use K = 4 heads."),
        ("We use K = 4 heads.", "We use $K = 4$ heads."),
        ("chosen on the **development** set.", "chosen on the development set."),
    ],
)
def test_formula_and_bold_marks_do_not_make_a_quote_wrong(part, quote):
    assert has_quote(part, quote) is True


def test_a_quote_has_to_match_words_in_a_row_and_not_words_far_apart():
    assert has_quote(PART, "time step 200 cells") is False


@pytest.mark.parametrize(
    ("quote", "found"),
    [
        ("two words", (1, 1)),
        ("the end of one and the start", (2, 3)),
        ("one two words the end of one and the start of the next", (0, 3)),
        ("not here", None),
        ("", None),
    ],
)
def test_the_lines_of_a_quote_are_the_first_and_the_last_that_hold_it(quote, found):
    lines = ["one", "  two words", "the end of one", "and the start of the next", "x"]
    assert quoted_lines(lines, quote) == found


def test_a_quote_that_stands_twice_is_placed_where_it_stands_first():
    assert quoted_lines(["a = 1", "b = 2", "a = 1"], "a = 1") == (0, 0)


def test_a_quote_with_a_gap_is_also_tried_by_its_first_real_piece():
    joined = "x = x[order] ... return x, y"
    assert quote_forms(joined) == (joined, "x = x[order]")
    assert quote_forms("a = 1") == ("a = 1",)
    assert quote_forms("ab ... the longer piece") == (
        "ab ... the longer piece",
        "the longer piece",
    )


@pytest.mark.parametrize(
    ("line", "quote"),
    [
        ("gamma = 0.99", "gamma = 0.9"),
        ("lr = 1e-3", "lr = 1"),
        ("steps = 10_000", "steps = 10"),
        ("steps = 1000", "steps = 100"),
        ("eps = 0.05", "05"),
        ("x = 1.5", "x = 1"),
    ],
)
def test_a_number_that_is_cut_in_the_middle_is_not_a_quote(line, quote):
    assert has_quote(line, quote) is False


@pytest.mark.parametrize(
    ("line", "quote"),
    [
        ("We use 0.9. Then", "We use 0.9"),
        ("f(0.9, 1)", "f(0.9"),
        ("a = 0.99 and b = 0.9", "0.9"),
        ("size=(3, 4)", "size=(3"),
    ],
)
def test_a_whole_number_is_a_quote_whatever_stands_behind_it(line, quote):
    assert has_quote(line, quote) is True


TWO_SIGNS, ONE_SIGN = "y\u0302", "\u0177"  # both are read as "y with a hat"


@pytest.mark.parametrize(
    ("held", "written"), [(TWO_SIGNS, ONE_SIGN), (ONE_SIGN, TWO_SIGNS)]
)
def test_a_letter_with_a_hat_is_one_letter_however_it_is_stored(held, written):
    """12 of 19 suspects about a Julia file were lost as "no such line"."""
    lines = ["function f(x)", f"  sum({held} .- x)", "end"]
    assert has_quote("\n".join(lines), f"sum({written} .- x)")
    assert quoted_lines(lines, f"sum({written} .- x)") == (1, 1)
    assert not has_quote("\n".join(lines), "sum(y .- x)")
