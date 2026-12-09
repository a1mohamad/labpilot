import pytest

from labpilot.ingest import TEXT_SIDE_SHARE, is_text_side, text_share

CODE = "learning_rate = 0.001\n" * 50
PROSE = "We train the model with a learning rate of 0.001 for ten epochs.\n" * 50


def test_a_repository_with_a_readme_is_code():
    # D166 / M53: real repositories were 73% to 98% code, never 100%.
    side = [("train.py", CODE * 4), ("README.md", PROSE)]

    assert not is_text_side(side)
    assert text_share(side) < TEXT_SIDE_SHARE


def test_a_paper_with_a_script_beside_it_is_text():
    side = [("paper.pdf", PROSE * 4), ("plot.py", CODE)]

    assert is_text_side(side)


def test_a_notebook_side_is_code_never_a_paper():
    assert not is_text_side([("lung.ipynb", PROSE * 3)])


@pytest.mark.parametrize("side", [[], [("empty.md", "")]])
def test_a_side_with_no_tokens_is_not_text(side):
    assert text_share(side) == 0.0
    assert not is_text_side(side)


def test_exactly_half_text_is_not_enough():
    # Text must hold MORE than half of the tokens.
    side = [("a.md", PROSE), ("a.py", PROSE)]

    assert text_share(side) == pytest.approx(0.5)
    assert not is_text_side(side)
