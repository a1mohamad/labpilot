import re

import pytest

from labpilot.ingest import Chunk
from labpilot.prompts import find_citations, instructions_for, repaired, resolve
from labpilot.prompts.citations import unescape

BODY = "def fit():\n    loss.backward()\n    step()"


def _chunks(text: str = BODY, start_line: int = 100) -> tuple[Chunk, ...]:
    return (
        Chunk(
            text=text,
            source="train.py",
            start_line=start_line,
            end_line=start_line + text.count("\n"),
            side="B",
            artifact_id="a",
            chunk_index=0,
        ),
    )


def test_a_quote_resolves_to_its_real_line_and_our_own_text():
    found = resolve("B-0", "loss.backward()", _chunks())

    assert found.source == "train.py"
    assert found.line == 101
    assert found.text == "    loss.backward()"
    assert found.unique


def test_an_id_that_does_not_exist_is_rejected():
    assert resolve("B-9", "loss.backward()", _chunks()) is None


def test_a_quote_that_is_not_in_the_part_is_rejected():
    assert resolve("B-0", "optimizer.zero_grad()", _chunks()) is None


def test_an_empty_quote_is_rejected():
    assert resolve("B-0", "   ", _chunks()) is None


def test_a_quote_inside_a_longer_line_still_resolves():
    chunks = _chunks("a = 1\nloss.backward()  # step here")

    found = resolve("B-0", "loss.backward()", chunks)

    assert found.line == 101
    assert found.text == "loss.backward()  # step here"


def test_a_line_that_appears_twice_is_marked_not_unique():
    chunks = _chunks("return None\nx = 1\nreturn None")

    found = resolve("B-0", "return None", chunks)

    assert found.line == 100
    assert not found.unique


def test_citations_are_pulled_out_of_an_answer():
    answer = 'D1 the step is missing [B-17 "loss.backward()"] and [A-3 "print("x")"]'

    assert find_citations(answer) == [
        ("B-17", "loss.backward()"),
        ("A-3", 'print("x")'),
    ]


def test_several_citations_inside_one_bracket_are_all_found():
    answer = '[B-2 "class SystemConfig:", B-3 "class PathConfig:"]'

    assert find_citations(answer) == [
        ("B-2", "class SystemConfig:"),
        ("B-3", "class PathConfig:"),
    ]


def test_a_quote_that_spans_a_wrapped_line_still_resolves():
    chunks = _chunks("On the Quora benchmark the model\nreaches 0.878 accuracy.")

    found = resolve("B-0", "the model reaches 0.878 accuracy.", chunks)

    assert found.line == 100


def test_our_own_example_citation_can_be_parsed():
    assert find_citations(instructions_for("AB", "differ", everything=False)) == [
        ("B-17", "one line copied exactly from that part"),
    ]


def test_a_quote_escaped_for_a_markdown_table_still_resolves():
    chunks = _chunks('        SCHEDULER_TYPE = "ReduceLROnPlateau"')
    found = resolve("B-0", '        SCHEDULER_TYPE = \\"ReduceLROnPlateau\\"', chunks)

    assert found is not None
    assert found.text == '        SCHEDULER_TYPE = "ReduceLROnPlateau"'


def test_an_escaped_pipe_inside_a_quoted_row_still_resolves():
    chunks = _chunks("| acc 0.8649 | P 0.7869 | F1 0.8262 |")

    assert resolve("B-0", r"\| acc 0.8649 \| P 0.7869 \| F1 0.8262 \|", chunks)


def test_a_backslash_that_is_part_of_the_code_is_not_removed():
    assert (
        unescape(r'text = re.sub(r"\n", " ", text)')
        == r'text = re.sub(r"\n", " ", text)'
    )


def test_unescaping_never_rescues_a_quote_that_is_simply_wrong():
    chunks = _chunks("        LEARNING_RATE = 3e-4")

    assert resolve("B-0", "        LEARNING_RATE = 1e-3", chunks) is None


def test_the_citation_shape_each_template_teaches_is_the_shape_we_parse():
    """A prompt that teaches a format our regex cannot read gives 0% citations.

    That is not hypothetical: cutting this rule to one line on 2026-08-17 made a
    whole run unresolvable, because the model wrote the id without the quote.
    """
    for sides in ("A", "B", "AB"):
        taught = find_citations(instructions_for(sides, "explain", everything=False))

        assert taught, f"{sides} teaches a shape we cannot parse"
        for chunk_id, quote in taught:
            assert re.fullmatch(r"[AB]-\d+", chunk_id) and quote.strip()


def test_two_citations_joined_by_and_in_one_bracket_are_both_found():
    # Seen in a real answer on 2026-12-25: 0 of 2 citations resolved.
    answer = (
        'the same [A-2 "return total / len(relevant)" and B-7 "return x / len(good)"].'
    )
    assert find_citations(answer) == [
        ("A-2", "return total / len(relevant)"),
        ("B-7", "return x / len(good)"),
    ]


@pytest.mark.parametrize(
    "written",
    [
        "B calls `loss.backward()` [B-0].",
        "B calls `loss.backward()` (B-0).",
        "B calls [B-0 loss.backward()].",
        "B calls [B-0 `loss.backward()`].",
        "B calls [B-0: loss.backward()].",
    ],
)
def test_a_citation_in_another_form_is_put_right(written):
    # Seen in real answers on 2026-12-25: 0 citations of a whole answer resolved.
    assert repaired(written, _chunks()) == 'B calls [B-0 "loss.backward()"].'


@pytest.mark.parametrize(
    "written",
    [
        'B calls [B-0 "loss.backward()"].',
        "B calls `loss.sum()` [B-0].",
        "B calls `loss.backward()` [A-7].",
        "See [B-0] and the list [1, 2].",
    ],
    ids=["right already", "no such line", "the other side", "no line"],
)
def test_a_citation_that_is_right_or_wrong_stays_as_it_is(written):
    assert repaired(written, _chunks()) == written


def test_a_real_line_with_a_wrong_part_number_gets_the_right_one():
    # Seen on 2026-12-25: [B-36 "..."] where only three parts exist.
    wrong = 'B calls [B-36 "loss.backward()"] and `loss.backward()` [B-7].'
    right = 'B calls [B-0 "loss.backward()"] and [B-0 "loss.backward()"].'
    assert repaired(wrong, _chunks()) == right


def test_a_line_that_stands_in_two_parts_keeps_its_wrong_number():
    # Which of the two did the model mean? Nobody knows, so nothing is changed.
    twice = (*_chunks(), *_chunks())
    wrong = 'B calls [B-36 "loss.backward()"].'
    assert repaired(wrong, twice) == wrong


@pytest.mark.parametrize("word", ["vs", "vs.", "versus", "and", "but", ",", ";"])
def test_two_citations_in_one_bracket_are_two(word):
    # One answer wrote six of them with "vs", and none could be opened.
    answer = f'[B-8 "x = \\"a\\"" {word} A-6 "y = 2"]'
    assert [chunk_id for chunk_id, _ in find_citations(answer)] == ["B-8", "A-6"]


def test_a_letter_that_the_file_stores_in_two_signs_still_resolves():
    """The page shows the line of the file, letter by letter as it stands there."""
    chunks = _chunks("a = 1\nloss = y\u0302 - y")
    found = resolve("B-0", "loss = \u0177 - y", chunks)
    assert found.line == 101 and found.text == "loss = y\u0302 - y"
