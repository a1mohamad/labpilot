import logging

import pytest

from labpilot.agent import ClaimsError, rank_schema, read_order


def test_the_order_of_the_model_comes_first_and_the_missing_numbers_follow():
    assert read_order({"order": [3, 1]}, 5) == (3, 1, 0, 2, 4)


def test_repeats_and_numbers_out_of_range_are_skipped(caplog):
    with caplog.at_level(logging.WARNING):
        order = read_order({"order": [2, 2, 9, -1, True, "1", 0]}, 3)

    # True is not a claim number, and neither is the text "1".
    assert order == (2, 0, 1)
    assert "left out 1 of 3" in caplog.text


def test_a_full_order_logs_nothing(caplog):
    with caplog.at_level(logging.WARNING):
        assert read_order({"order": [1, 0]}, 2) == (1, 0)

    assert caplog.text == ""


@pytest.mark.parametrize(
    "arguments", [{"order": []}, {"order": [7]}, {"order": "0, 1"}, {}]
)
def test_an_answer_with_no_usable_number_is_wrong_so_the_next_tier_is_asked(
    arguments,
):
    with pytest.raises(ClaimsError):
        read_order(arguments, 3)


def test_the_tool_asks_for_one_list_of_integers():
    schema = rank_schema()

    assert schema["required"] == ["order"]
    assert schema["properties"]["order"] == {
        "type": "array",
        "items": {"type": "integer"},
    }
