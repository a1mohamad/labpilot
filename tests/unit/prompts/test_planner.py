import pytest

from labpilot.agent.plan_check import STEPS_BY_FILES
from labpilot.llm import routes
from labpilot.prompts import (
    PLANNER_INPUT_LIMIT,
    STEP_MEANINGS,
    build_planner_pieces,
    build_planner_prompt,
    pieces_budget,
)
from labpilot.prompts.planner import FILE_MAP_NOTE, MATCH_HEADING
from labpilot.tokens import estimate_tokens

ALL_STEPS = sorted({step for steps in STEPS_BY_FILES.values() for step in steps})


def prompt(**changes):
    arguments = {
        "question": "why do the results differ?",
        "pieces": "=== SIDE B: FILE MAP ===\ntrain.py  1.0K tokens",
        "steps": ("summarize", "find_bugs"),
        "max_queries": 12,
    }
    return build_planner_prompt(**{**arguments, **changes})


@pytest.mark.parametrize("step", ALL_STEPS)
def test_every_step_the_rules_allow_has_a_meaning_for_the_model(step):
    assert STEP_MEANINGS[step].strip()
    assert step in prompt(steps=(step,))


def test_only_the_steps_that_are_allowed_are_listed():
    text = prompt(steps=("summarize", "find_bugs"))

    assert "- summarize:" in text
    assert "- find_bugs:" in text
    assert "extract_claims" not in text


def test_a_step_without_a_meaning_is_refused_before_any_model_is_asked():
    with pytest.raises(ValueError, match="fly_to_the_moon"):
        prompt(steps=("fly_to_the_moon",))


def test_the_prompt_holds_the_pieces_the_limit_and_the_question_before_the_close():
    text = prompt(max_queries=7)

    assert "train.py  1.0K tokens" in text
    assert "Write 2 to 7 queries" in text
    assert "The question itself is searched too" in text
    assert text.index("THE QUESTION\nwhy do the results differ?") > text.index(
        "train.py"
    )
    assert text.endswith('"queries", then the rest.')


def test_the_v10_rules_are_in_the_instruction():
    text = prompt()

    assert 'write the result in "focus"' in text
    assert "cover up to THREE parts" in text
    assert "2b. Follow the parents." in text
    assert 'Give each query the "file"' in text
    assert "Good query" in text and "Bad query" in text


def test_a_question_with_braces_is_kept_as_it_is():
    text = prompt(question="why does {x} differ?")

    assert "why does {x} differ?" in text


SUMMARIES = {"A": "A is a DQN library.", "B": "B is a DQN script."}


def test_the_pieces_are_the_table_then_each_side_summary_and_file_map():
    united = {"A": "a.py  1K tokens", "B": "b.py  1K tokens"}

    text = build_planner_pieces(SUMMARIES, united, "lr = 1 | lr = 2", budget=10_000)

    assert text.startswith(f"{MATCH_HEADING}\nlr = 1 | lr = 2")
    assert FILE_MAP_NOTE in text
    order = [
        "=== SIDE A: REFERENCE SUMMARY ===\nA is a DQN library.",
        "=== SIDE A: FILE MAP ===\na.py",
        "=== SIDE B: REFERENCE SUMMARY ===\nB is a DQN script.",
        "=== SIDE B: FILE MAP ===\nb.py",
    ]
    places = [text.index(block) for block in order]
    assert places == sorted(places)


def test_no_table_and_no_summary_are_said_plainly():
    text = build_planner_pieces({"B": ""}, {"B": "b.py"}, "", budget=10_000)

    assert MATCH_HEADING not in text
    assert "=== SIDE B: REFERENCE SUMMARY ===\n(none)" in text


def test_big_file_maps_are_cut_to_fit_and_say_so():
    big = "\n".join(f"src/file_{n}.py  1.0K tokens" for n in range(3_000))

    text = build_planner_pieces(SUMMARIES, {"A": big, "B": big}, "", budget=4_000)

    assert estimate_tokens(text) <= 4_000
    assert text.count("cut here to fit") == 2
    assert "B is a DQN script." in text  # the summaries are always kept


def test_the_pieces_get_what_is_left_and_never_zero():
    assert pieces_budget(1_000) == PLANNER_INPUT_LIMIT - 1_000
    assert pieces_budget(PLANNER_INPUT_LIMIT * 3) == 1


def test_the_plan_route_is_sized_for_the_whole_planner_prompt():
    assert routes.TASKS["plan"].prompt_tokens >= PLANNER_INPUT_LIMIT
