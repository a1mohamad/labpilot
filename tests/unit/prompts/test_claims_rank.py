import pytest

from labpilot.prompts import CLAIMS_KEEP, CLAIMS_RANK_VERSION, build_rank_prompt
from labpilot.prompts.claims_rank import HEADER, SUMMARY_TITLE


def test_the_claims_are_numbered_from_zero_after_the_summary():
    prompt = build_rank_prompt(["lr is 0.1", "batch is 32"], "A paper about X.")

    assert prompt.index(SUMMARY_TITLE) < prompt.index("THE CLAIMS (2)")
    assert "[0] lr is 0.1\n[1] batch is 32" in prompt
    assert prompt.startswith(HEADER)


@pytest.mark.parametrize("summary", ["", "   \n"])
def test_with_no_summary_there_is_no_summary_block(summary):
    prompt = build_rank_prompt(["lr is 0.1"], summary)

    assert SUMMARY_TITLE not in prompt
    assert "[0] lr is 0.1" in prompt


def test_ranking_nothing_is_refused():
    with pytest.raises(ValueError):
        build_rank_prompt([], "a summary")


def test_the_measured_wording_keeps_its_rules_and_its_example():
    # M55 measured this text; a change needs a new CLAIMS_RANK_VERSION.
    assert CLAIMS_RANK_VERSION == 1
    for words in (
        "A claim matters MORE when",
        "A claim matters LESS when",
        "it is a result the work reports",
        "the parts that the summary below names as the core of the work",
        "the first iron bridge was built in 1779",
        "Use every claim number exactly once.",
    ):
        assert words in HEADER


def test_the_kept_number_is_the_users_first_guess():
    assert CLAIMS_KEEP == 100
