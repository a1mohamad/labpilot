import pytest

from labpilot.retrieval import text_search
from labpilot.retrieval.text_search import FILES_SHOWN, PLACES_A_FILE


def test_it_finds_the_text_with_its_file_and_line():
    found = text_search({"a.py": "x = 1\nclip(g, 0.5)", "b.py": "y = 2"}, "clip(g")
    assert [(hit.source, hit.line) for hit in found.shown] == [("a.py", 2)]
    assert (found.places, found.files, found.not_shown) == (1, 1, 0)


def test_a_plain_name_is_a_whole_word_but_a_part_of_a_longer_name_counts():
    files = {"a.py": "already\nlr = 1\nbase_lr = 2"}
    assert [hit.line for hit in text_search(files, "lr").shown] == [2, 3]


def test_nothing_is_an_answer_of_its_own():
    assert text_search({"a.py": "x"}, "clip_grad_norm").nothing


def test_what_is_not_shown_is_counted():
    files = {f"f{n}.py": "rate\n" * 5 for n in range(FILES_SHOWN + 2)}
    found = text_search(files, "rate")
    assert len(found.shown) == FILES_SHOWN * PLACES_A_FILE
    assert found.places == 35 and found.not_shown == 35 - len(found.shown)


def test_a_blank_text_is_a_caller_bug():
    with pytest.raises(ValueError):
        text_search({"a.py": "x"}, "  ")
