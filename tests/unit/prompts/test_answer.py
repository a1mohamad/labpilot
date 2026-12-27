"""The answer prompts: one base for each situation, one shape for each wish (D180)."""

import pytest

from labpilot.agent.need import WANTS
from labpilot.ingest import Chunk
from labpilot.prompts import (
    REFERENCE_NOTE,
    build_answer_prompt,
    build_chat_prompt,
    instructions_for,
)
from labpilot.prompts.answer import SHAPE_OF

SITUATIONS = ("A", "B", "AB")


def chunk(side, index, text="x = 1"):
    return Chunk(text, "f.py", 1, 1, side, f"{side}-1", index, "[f.py]")


def build(**given):
    fields = {
        "sides": ("A", "B"),
        "wants": "differ",
        "everything": False,
        "notes": "FINDINGS",
        "facts": "",
        "chunks": (chunk("A", 100), chunk("B", 205)),
        "whole": False,
    }
    return build_answer_prompt("why?", **{**fields, **given})


def test_every_wish_has_a_shape():
    assert set(SHAPE_OF) == set(WANTS)


@pytest.mark.parametrize("wants", WANTS)
@pytest.mark.parametrize("sides", SITUATIONS)
def test_nothing_wrong_is_a_full_answer_in_every_situation(sides, wants):
    # D199: the rule stands in every answer prompt, whatever the person wants.
    text = " ".join(instructions_for(sides, wants, everything=False).split())
    assert "Say what is true, also when nothing is wrong" in text
    assert "do not explain a problem that does not exist" in text
    assert "never say that a run proved something" in text


@pytest.mark.parametrize("sides", SITUATIONS)
def test_no_prompt_asks_for_a_number_of_findings(sides):
    import re

    for wants in WANTS:
        for everything in (False, True):
            text = instructions_for(sides, wants, everything=everything)
            assert not re.search(r"(?i)at least (?:one|two|three|\d+)", text)


def test_only_a_reference_alone_is_never_called_wrong_and_ends_with_the_note():
    alone = instructions_for("A", "explain", everything=False)
    assert "never call anything in it a bug" in alone and alone.endswith(REFERENCE_NOTE)
    assert REFERENCE_NOTE not in instructions_for("AB", "explain", everything=False)


def test_the_next_experiment_is_only_for_a_question_about_a_cause():
    assert "Next experiment" in instructions_for("AB", "differ", everything=False)
    for wants in ("explain", "check", "results"):
        assert "experiment**" not in instructions_for("AB", wants, everything=False)


def test_everything_asked_for_gives_a_list_and_says_what_was_not_read():
    text = instructions_for("B", "bugs", everything=True)
    assert "The list" in text and "What was not checked" in text


def test_the_parts_are_numbered_for_each_side_and_not_by_their_stored_id():
    prompt = build()
    assert "A-0  [f.py]" in prompt and "B-0  [f.py]" in prompt and "B-205" not in prompt


def test_the_prompt_ends_with_the_question_and_leaves_empty_blocks_out():
    prompt = build(notes="", facts="")
    assert prompt.endswith("QUESTION: why?")
    assert "=== NOTES" not in prompt and "FOUND BY CODE" not in prompt


def test_the_last_answer_stands_before_the_question():
    prompt = build(last_answer="1. the rate")
    assert prompt.index("1. the rate") < prompt.index("QUESTION:")


def test_a_chat_prompt_holds_the_earlier_questions_and_corrects_a_wrong_idea():
    prompt = build_chat_prompt("and for a CNN?", "Use AdamW.", ["which optimizer?"])
    assert "- which optimizer?" in prompt and "Use AdamW." in prompt
    assert "something that is not true, say so first" in " ".join(prompt.split())


def test_a_blank_question_is_a_caller_bug():
    with pytest.raises(ValueError):
        build_chat_prompt(" ")
    with pytest.raises(ValueError):
        build_answer_prompt(
            " ",
            sides=("B",),
            wants="bugs",
            everything=False,
            notes="",
            facts="",
            chunks=(),
            whole=True,
        )


@pytest.mark.parametrize("wants", ["differ", "bugs"])
def test_what_is_only_probable_has_its_own_part_in_the_answer(wants):
    text = instructions_for("AB", wants, everything=False)
    assert "**Probable**" in text and "never count it as a problem" in text


def test_the_rules_name_the_lists_that_the_notes_really_have():
    """Two files, one contract: a list with another name would have no rule."""
    from labpilot.api.finding_lines import (
        DIFFERENT_LIST,
        PROBABLE_LIST,
        PROVEN_LIST,
        SMALL_LIST,
    )

    text = instructions_for("AB", "differ", everything=False)
    for head in (PROVEN_LIST, DIFFERENT_LIST, PROBABLE_LIST, SMALL_LIST):
        assert f"{head.split(' (')[0]}:" in text
