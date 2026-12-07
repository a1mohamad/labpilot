"""The map-reduce summary prompts (D144, D151)."""

import pytest

from labpilot.prompts import (
    SUMMARY_PART_TOKENS,
    build_final_prompt,
    build_part_prompt,
    build_whole_prompt,
    file_block,
    summary_groups,
)
from labpilot.tokens import estimate_tokens


# 3 characters a token: a text of 3 * n characters costs n tokens.
def text_of(tokens: int) -> str:
    return "x" * (3 * tokens)


def test_a_small_side_is_one_group():
    parts = [("a.py", "alpha"), ("b.py", "beta")]

    assert summary_groups(parts) == [[0, 1]]


def test_whole_files_are_packed_into_groups_of_at_most_the_limit():
    parts = [
        ("a.py", text_of(6_000)),
        ("b.py", text_of(5_000)),
        ("c.py", text_of(2_000)),
    ]

    groups = summary_groups(parts, limit=SUMMARY_PART_TOKENS)

    assert groups == [[0, 1], [2]]


def test_a_file_bigger_than_the_limit_is_cut_between_its_parts():
    parts = [("big.py", text_of(7_000)), ("big.py", text_of(7_000)), ("s.py", "s")]

    groups = summary_groups(parts, limit=SUMMARY_PART_TOKENS)

    assert groups == [[0], [1, 2]]


def test_a_single_part_bigger_than_the_limit_is_a_group_of_its_own():
    parts = [("a.py", "a"), ("huge.py", text_of(20_000)), ("b.py", "b")]

    assert summary_groups(parts, limit=SUMMARY_PART_TOKENS) == [[0], [1], [2]]


def test_the_file_block_names_each_file_once_where_it_starts():
    block = file_block([("a.py", "one"), ("a.py", "two"), ("b.py", "three")])

    assert block == "=== FILE a.py ===\none\ntwo\n=== FILE b.py ===\nthree"


def test_a_part_prompt_says_which_group_it_is_and_holds_the_text():
    prompt = build_part_prompt(2, 5, "=== FILE a.py ===\nbody")

    assert "This is group 2 of 5 of the work." in prompt
    assert "=== FILE a.py ===\nbody" in prompt


def test_the_final_prompt_joins_the_sections_and_names_the_failed_groups():
    prompt = build_final_prompt(["first section", " ", "second section"], failed=1)

    assert "Below are 2 section summaries" in prompt
    assert "1 groups FAILED" in prompt
    assert prompt.index("first section") < prompt.index("second section")


def test_too_many_sections_are_each_cut_so_every_group_still_speaks():
    sections = ["\n".join([f"line {n}"] * 400) for n in range(10)]

    prompt = build_final_prompt(sections, budget=1_000)

    assert all(f"line {n}" in prompt for n in range(10))
    assert estimate_tokens(prompt) < 2_500


def test_a_side_that_fits_one_group_gets_the_final_prompt_on_its_text():
    prompt = build_whole_prompt("=== FILE a.py ===\nbody")

    assert "Below is the whole work." in prompt
    assert "WHAT IT IS" in prompt and "KEY SETTINGS AND NUMBERS" in prompt


@pytest.mark.parametrize(
    "build",
    [
        lambda: build_part_prompt(1, 1, " "),
        lambda: build_final_prompt([" ", ""]),
        lambda: build_whole_prompt(""),
    ],
)
def test_a_prompt_with_no_text_is_refused(build):
    with pytest.raises(ValueError):
        build()
