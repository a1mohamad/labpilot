"""The prompts of the two checks and of the agent (D173, D199)."""

import pytest

from labpilot.agent.action import TOOLS
from labpilot.agent.bug_check_schema import verdicts_schema
from labpilot.prompts import (
    BUG_READINGS,
    Part,
    build_bug_check_prompt,
    build_choose_prompt,
    build_compare_prompt,
    build_judge_bugs_prompt,
    build_rewrite_prompt,
    build_turn_prompt,
    cut,
    decide_text,
    parts_text,
    readings_for,
    work_pieces,
)
from labpilot.prompts.decide import SIDES, WANTS, WORK_WORDS
from labpilot.prompts.investigate import TOOL_WORDS
from labpilot.tokens import estimate_tokens

A = [Part("A a.py · f", "x = 1", ("RATE = 0.1 (c.py)",))]
B = [Part("B b.py · f", "x = 2")]


def flat(text):
    return " ".join(text.split())


def test_a_part_has_an_id_its_code_and_its_links_and_no_line_number():
    text = parts_text(A, "A")
    assert text == "[A1] A a.py · f\nx = 1\n(links of A1: RATE = 0.1 (c.py))"
    assert parts_text([], "A") == "(nothing)"


def test_the_two_readings_of_a_comparison_have_two_jobs():
    for is_text in (True, False):
        one, two = readings_for(is_text)
        assert one.job != two.job
    assert readings_for(True) != readings_for(False)


def compare(whole=False, hints=""):
    reading = readings_for(False)[0]
    return build_compare_prompt("why?", A, B, reading, whole=whole, found_by_code=hints)


def checks():
    return {
        "compare": compare(),
        "bug check": build_bug_check_prompt("ok?", B, whole=True),
        "the few bugs": build_bug_check_prompt("ok?", B, BUG_READINGS[1], whole=True),
    }


CHECKS = ["compare", "bug check", "the few bugs"]


@pytest.mark.parametrize("name", CHECKS)
def test_an_empty_list_is_called_a_complete_and_good_answer(name):
    assert "empty list" in checks()[name]
    assert "complete and good answer" in flat(checks()[name])


@pytest.mark.parametrize("name", CHECKS)
def test_the_proof_is_asked_before_the_judgment_and_the_effect_always(name):
    text = flat(checks()[name])
    assert text.index("first copy ONE line") < text.index("Then say")
    assert '"changes nothing"' in text


def test_the_question_of_the_person_reaches_every_check():
    assert "why?" in compare()
    assert "ok?" in build_bug_check_prompt("ok?", B, whole=False)
    assert "ok?" in build_judge_bugs_prompt("ok?", B, ["a suspect"])


def test_the_two_readings_of_a_bug_check_ask_in_two_ways_for_the_same_code():
    one, two = (build_bug_check_prompt("ok?", B, r, whole=True) for r in BUG_READINGS)
    assert "REVIEW 1" in one and "REVIEW 1" not in two
    assert "at most 8" in two and "at most 8" not in one
    behind = "=== THE WORK ==="
    assert one[one.index(behind) :] == two[two.index(behind) :]


def test_a_comparison_of_some_pieces_says_that_there_is_more_code():
    assert "more code that you do not see" in flat(compare())
    assert "Below is ALL the code" in compare(whole=True)


def test_what_code_found_is_true_and_the_model_says_if_it_matters():
    assert "FOUND BY CODE" not in compare()
    text = flat(compare(hints="lr = 1 | lr = 2"))
    assert "lr = 1 | lr = 2" in text and "they are true" in text
    assert "can move the result" in text and "may mean different things" in text


def test_the_judge_must_try_to_disprove_and_gets_the_suspects_numbered():
    text = build_judge_bugs_prompt("ok?", B, ["one", "two"])
    assert "try to DISPROVE" in text and "1. one\n2. two" in text


def test_the_judge_works_an_example_before_it_gives_its_verdict():
    # A model that writes the verdict first only defends it afterwards.
    verdict = verdicts_schema()["properties"]["verdicts"]["items"]
    fields = list(verdict["properties"])
    assert fields.index("example") < fields.index("reason") < fields.index("verdict")
    assert "example" in verdict["required"]
    text = build_judge_bugs_prompt("ok?", B, ["one"])
    assert text.index('"example":') < text.index('"verdict": "real" only')


def test_a_check_without_code_or_a_judge_without_a_suspect_is_a_caller_bug():
    with pytest.raises(ValueError):
        build_bug_check_prompt("ok?", [], whole=True)
    with pytest.raises(ValueError):
        build_judge_bugs_prompt("ok?", B, [])


def turn(**given):
    fields = {
        "sides": ("A", "B"),
        "start": "",
        "notes": "",
        "a": A,
        "b": B,
        "tools": ("read", "compare"),
        "turn": 2,
        "turns": 8,
        "actions": 3,
    }
    return build_turn_prompt("why?", "the cause", **{**fields, **given})


def test_every_tool_of_the_agent_has_its_words():
    assert set(TOOL_WORDS) == set(TOOLS)


def test_a_turn_names_only_the_tools_it_may_use():
    text = turn()
    assert "- read: " in text and "- compare: " in text and "- bug_check: " not in text


def test_a_turn_may_end_with_nothing_found():
    assert '"Nothing important found" is a good end' in flat(turn())


def test_a_turn_says_when_no_code_is_open():
    assert "(no code is open)" in turn(a=(), b=())


def test_the_first_turn_pairs_the_places_only_for_two_works():
    two = build_choose_prompt("why?", "w", "PIECES", sides=("A", "B"))
    one = build_choose_prompt("why?", "w", "PIECES", sides=("B",))
    assert "BOTH sides, so that they can be compared" in flat(two)
    assert "so that they can be compared" not in flat(one)
    assert "are hints, not causes" in flat(two)


def test_the_rewrite_gets_the_chat_the_work_and_the_question():
    text = build_rewrite_prompt(
        "and the second?", "WORK", sides=("B",), history=["q1"], last_answer="1. x"
    )
    assert text.index("WORK") < text.index("q1") < text.index("1. x")
    assert text.index("1. x") < text.index("and the second?")
    with pytest.raises(ValueError):
        build_rewrite_prompt(" ", "WORK", sides=("B",))


def test_the_first_words_of_a_summary_tell_a_decision_what_the_work_is():
    text = decide_text("how?", ("B",), {"B": "word " * 90})
    assert text.count("word") == WORK_WORDS and text.endswith("how?")
    assert "B is:" not in decide_text("how?", ("B",))


def test_the_options_of_a_decision_are_the_words_of_the_code():
    from labpilot.agent.decide_schema import ABOUT
    from labpilot.agent.need import WANTS as NAMES

    assert tuple(SIDES) == ABOUT and set(WANTS) == set(NAMES)


def test_the_pieces_keep_the_summaries_and_cut_the_maps_to_the_budget():
    maps = {"A": "file a\n" * 4_000, "B": "file b\n" * 4_000}
    text = work_pieces({"A": "SUM A", "B": "SUM B"}, maps, "lr\n" * 900, budget=5_000)
    assert "SUM A" in text and "SUM B" in text
    assert estimate_tokens(text) <= 5_200
    assert "more lines not shown" in text and "file b" in text


def test_a_text_that_fits_is_not_cut():
    assert cut("one\ntwo", 100) == "one\ntwo"


def test_the_judge_knows_what_is_no_real_bug():
    """On good code both judges called 8 of 79 suspects real, and 1 of 52 with these two
    sentences: another accepted definition is no mistake, and one step more in a long
    run moves no result (M143)."""
    text = flat(build_judge_bugs_prompt("ok?", B, ["a suspect"]))
    assert "several accepted definitions" in text
    assert "one step more or less in a long run" in text


def test_our_own_summary_is_no_promise_of_the_work():
    """A judge called a class wrong because our summary said more than the code."""
    part = Part("b.py · f", "x = 1")
    asked = build_bug_check_prompt(
        "ok?", [part], whole=True, summary="It has a Hasher."
    )
    judged = build_judge_bugs_prompt("ok?", [part], ["s"], summary="It has a Hasher.")
    for text in (asked, judged):
        assert "no promise of the work" in text.split("It has a Hasher.")[0]
    assert "no promise" not in build_bug_check_prompt("ok?", [part], whole=True)
