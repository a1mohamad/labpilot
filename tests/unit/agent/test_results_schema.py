import pytest

from labpilot.agent.errors import ResultsError
from labpilot.agent.results_schema import (
    MAX_SUMS,
    as_findings,
    calculated,
    read_numbers,
)
from tests.fakes import work

PAPER = "# Results\nThe test F1 is 0.851, the mean of 3 seeds.\n"
LOG = "# %% cell 1 [code]\nfit()\n# --- output ---\ntrain f1 0.9439\nval f1 0.8226"
WORKS = {"A": work("A", {"paper.md": PAPER}), "B": work("B", {"run.ipynb": LOG})}


def number(side, line, value, data, metric="F1", **more):
    base = {"side": side, "line": line, "metric": metric, "value": value}
    return {**base, "data": data, **more}


PAPER_F1 = number("A", "The test F1 is 0.851, the mean of 3 seeds.", "0.851", "test")
TRAIN_F1 = number("B", "train f1 0.9439", "0.9439", "training")
VAL_F1 = number("B", "val f1 0.8226", "0.8226", "validation")


def read(*items):
    return read_numbers({"numbers": list(items)}, works=WORKS)


def test_a_number_is_placed_also_when_it_stands_in_the_output_of_a_notebook():
    (one,) = read(VAL_F1)
    assert (one.value, one.place.source) == (0.8226, "run.ipynb")
    assert "0.8226" in WORKS["B"].text(one.place)


@pytest.mark.parametrize(
    "wrong",
    [
        number("B", "val f1 0.8226", "0.82", "validation"),
        number("B", "val f1 0.8226", "0.9", "validation"),
        number("B", "val f1 0.99", "0.99", "validation"),
        number("C", "val f1 0.8226", "0.8226", "validation"),
        number("B", "val f1 0.8226", "good", "validation"),
    ],
    ids=["a part of it", "another", "no such line", "no such side", "no number"],
)
def test_a_number_that_is_not_really_there_is_dropped(wrong):
    assert [n.written for n in read(TRAIN_F1, wrong)] == ["0.9439"]


def test_no_reported_result_is_an_answer_and_only_made_up_ones_are_not():
    assert read() == ()
    with pytest.raises(ResultsError):
        read(number("B", "val f1 0.99", "0.99", "validation"))


def test_code_calculates_the_gap_inside_one_work():
    (line,) = calculated(read(TRAIN_F1, VAL_F1))
    assert line.startswith("B, F1: training 0.9439 against validation 0.8226")
    assert line.endswith("a gap of 0.1213")


def test_two_numbers_on_different_data_are_never_subtracted():
    (line,) = calculated(read(PAPER_F1, VAL_F1))
    assert "NOT comparable" in line and "difference is" not in line


def test_the_same_metric_on_the_same_data_is_compared_with_a_warning():
    (line,) = calculated(read(PAPER_F1, {**VAL_F1, "data": "test"}))
    assert "the difference is 0.0284, if the data and the way" in line


def test_data_that_is_not_stated_is_not_the_same_data():
    unknown = {"data": "not stated"}
    (line,) = calculated(read({**PAPER_F1, **unknown}, {**VAL_F1, **unknown}))
    assert "NOT comparable" in line


def test_another_metric_is_another_thing():
    assert calculated(read(PAPER_F1, {**VAL_F1, "metric": "accuracy"})) == ()


def test_a_number_is_a_finding_with_its_line_and_its_way():
    (one,) = as_findings(read({**PAPER_F1, "way": "mean of 3 seeds"}))
    assert one.what == "A: F1 = 0.851 on test data, mean of 3 seeds"
    assert one.a.quote.startswith("The test F1")


@pytest.mark.parametrize(
    ("written", "value"),
    [("1e-3", 0.001), ("1,234.5", 1234.5), ("-2.5E+2", -250.0), ("82.3%", 82.3)],
)
def test_a_number_is_read_whole(written, value):
    line = f"test loss {written} at the end"
    works = {"A": work("A", {"r.md": line})}
    given = {"numbers": [number("A", line, written, "test", "loss")]}
    assert read_numbers(given, works=works)[0].value == pytest.approx(value)


@pytest.mark.parametrize("cut", ["1", "1,234"])
def test_a_part_of_a_number_is_not_the_number(cut):
    line = "test loss 1e-3, then 1,234.5"
    works = {"A": work("A", {"r.md": line})}
    with pytest.raises(ResultsError):
        read_numbers({"numbers": [number("A", line, cut, "test")]}, works=works)


def reported(side, written, data="test"):
    line = f"{data} f1 {written}"
    works = {side: work(side, {"r.md": line})}
    given = {"numbers": [number(side, line, written.rstrip("%"), data)]}
    return read_numbers(given, works=works)


@pytest.mark.parametrize(("a", "b"), [("82.3%", "0.823"), ("82.3", "0.823")])
def test_a_percent_is_never_subtracted_from_a_share(a, b):
    # "F1: A 82.3% against B 0.823: the difference is 81.48" is an invented gap.
    (line,) = calculated((*reported("A", a), *reported("B", b)))
    assert "81" not in line and "NOT comparable" in line
    (line,) = calculated((*reported("A", "82.3%"), *reported("B", "80.3%")))
    assert "the difference is 2," in line


def test_a_long_log_does_not_fill_the_notes_with_sums():
    many = [reported(side, f"0.{n}1") for side in "AB" for n in range(10, 30)]
    lines = calculated([one for held in many for one in held])
    assert len(lines) <= MAX_SUMS + 1 and "more" in lines[-1]


def test_a_side_that_is_no_text_is_no_side():
    bad = {**PAPER_F1, "side": ["A"]}
    assert [n.side for n in read(bad, TRAIN_F1)] == ["B"]
