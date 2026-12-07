"""What the planner chose to compare, read from its plan by code (D155)."""

from labpilot.agent import (
    NOTHING_CHOSEN,
    Plan,
    Query,
    chosen_of,
    named_in_plan,
    resolve_names,
)

PLAN = Plan(
    steps=("find_differences",),
    queries=(
        Query("A", "gamma = 0.99", file="rl/dqn.py"),
        Query("B", "gamma 0.99", file="./algos/dqn.py"),
        Query("B", "loss"),
    ),
    focus=(
        "A: rl/dqn.py DQN.train | B: algos/dqn.py train | the loss",
        "A: rl/base.py BaseAlgorithm(nn.Module) | B: algos/common.py | the buffer",
    ),
)


def test_the_files_come_from_the_queries_and_the_focus_lines_each_once():
    # "DQN.train" and "nn.Module" look like paths; resolve_names drops them.
    a_names = ("rl/dqn.py", "DQN.train", "rl/base.py", "nn.Module")
    assert named_in_plan(PLAN, "A") == a_names
    assert named_in_plan(PLAN, "B") == ("algos/dqn.py", "algos/common.py")


def test_a_plan_with_no_file_and_no_focus_chooses_nothing():
    plan = Plan(steps=(), queries=(Query("B", "loss"),))

    assert chosen_of("why?", plan).empty
    assert chosen_of("why?", None).empty
    assert NOTHING_CHOSEN.empty


def test_the_question_travels_with_the_files():
    chosen = chosen_of("why lower?", PLAN)

    assert chosen.question == "why lower?"
    assert chosen.named("A") == chosen.named_a
    assert chosen.named("B") == ("algos/dqn.py", "algos/common.py")


def test_names_are_matched_to_stored_files_and_a_word_that_is_no_file_is_dropped():
    stored = ["src/rl/dqn.py", "src/rl/base.py", "src/rl/ppo.py"]

    found = resolve_names(("rl/dqn.py", "nn.Module", "base.py"), stored)

    assert found == ("src/rl/dqn.py", "src/rl/base.py")


def test_a_name_with_a_folder_the_upload_does_not_have_still_matches():
    assert resolve_names(("project/train.py",), ["train.py"]) == ("train.py",)


def test_a_short_name_may_match_several_files_but_each_file_comes_once():
    stored = ["a/train.py", "b/train.py"]

    assert resolve_names(("train.py", "a/train.py"), stored) == tuple(stored)
