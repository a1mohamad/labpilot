"""Answer v2: the comparison prompt and the reading of its lines (D155)."""

import pytest

from labpilot.prompts import build_compare_prompt, compare_lines, reading_text

FILES = {
    "train.py": "line 1\nline 2\nline 3\nline 4",
    "base.py": "b1\nb2\nb3",
}


def test_the_named_files_are_sent_whole_then_the_slices():
    text, left_out = reading_text(FILES, ["train.py"], [("base.py", 2, 3)])

    assert text == (
        "--- file train.py ---\nline 1\nline 2\nline 3\nline 4\n\n"
        "--- from base.py, lines 2-3 ---\nb2\nb3"
    )
    assert left_out == ()


def test_a_named_file_that_does_not_fit_is_left_out_and_named():
    text, left_out = reading_text(FILES, ["train.py", "base.py"], limit=12)

    assert left_out == ("train.py",)
    assert "--- file base.py ---" in text
    assert "(too big to send, not read: train.py)" in text


def test_a_name_that_is_not_a_stored_file_is_skipped_and_nothing_is_said_plainly():
    text, _ = reading_text(FILES, ["ghost.py"])

    assert text == "(nothing chosen)"


def test_the_prompt_holds_the_question_the_candidates_and_both_sides_in_order():
    prompt = build_compare_prompt("Why lower?", "AAA-CODE", "BBB-CODE", "lr 1 | 2")

    assert "The user asks: Why lower?" in prompt
    places = [prompt.index(x) for x in ("lr 1 | 2", "AAA-CODE", "BBB-CODE")]
    assert places == sorted(places)
    assert "Go file by file." in prompt
    assert "Check every CANDIDATE" in prompt
    assert prompt.endswith("Write the list now.")


def test_no_candidates_and_an_empty_side_are_said_plainly():
    prompt = build_compare_prompt("q", "", "BBB-CODE", "")

    assert "check each one) ===\n(none)" in prompt
    assert "=== CODE OF A ===\n(nothing chosen)" in prompt


def test_a_comparison_needs_the_question():
    with pytest.raises(ValueError):
        build_compare_prompt(" ", "a", "b", "")


ANSWER = """\
Here are the differences:
1. Learning rate | A: 1e-4 in dqn.py | B: 2.5e-4 in train.py
- **Target update** | A: every 1000 steps (dqn.py) | B: never (train.py)
| what | A | B |
|---|---|---|
| Huber loss | A: smooth_l1 (dqn.py) | B: mse (train.py) |
A sentence with one | bar only.
"""


def test_each_difference_line_is_read_and_everything_else_is_skipped():
    found = compare_lines(ANSWER)

    assert found == [
        ("Learning rate", "1e-4 in dqn.py", "2.5e-4 in train.py"),
        ("Target update", "every 1000 steps (dqn.py)", "never (train.py)"),
        ("Huber loss", "smooth_l1 (dqn.py)", "mse (train.py)"),
    ]


def test_a_bar_inside_a_side_stays_in_that_side():
    (found,) = compare_lines("Mask | A: x | y (a.py) | B: z (b.py)")

    assert found == ("Mask", "x | y (a.py)", "z (b.py)")
