import pytest

from labpilot.agent import Work
from labpilot.agent.action import LINKS, READ, TEXT_SEARCH, Action
from labpilot.agent.tools import Case, FollowLinksTool, ReadTool, TextSearchTool
from labpilot.ingest import Chunk

A = "import clip\n\ndef step(g):\n    clip.norm(g)\n    return g\n"
B = "def step(g):\n    return helper(g)\n\n\ndef helper(g):\n    return g\n"
BIG = "class Big:\n" + "".join(
    f"    def part{n}(self):\n        return '{'word ' * 60}'\n" for n in range(60)
)


def work(side, files):
    chunks = [
        Chunk(text, source, 1, text.count("\n") + 1, side, f"{side}-1", n)
        for n, (source, text) in enumerate(files.items())
    ]
    return Work(side, f"{side}-1", chunks)


@pytest.fixture
def case():
    works = {"A": work("A", {"a.py": A}), "B": work("B", {"b.py": B, "big.py": BIG})}
    return Case("why?", works)


def test_read_opens_the_named_function(case):
    look = ReadTool().run(Action(READ, b=("b.py::helper",)), case)
    assert [place.name for place in look.places] == ["helper"]


def test_read_lists_the_names_inside_a_place_that_is_too_big(case):
    look = ReadTool().run(Action(READ, b=("big.py",)), case)
    assert look.places == () and "part0" in look.line and "too big" in look.line


def test_read_says_when_a_place_does_not_exist(case):
    look = ReadTool().run(Action(READ, a=("gone.py",)), case)
    assert look.places == () and "no place called 'gone.py'" in look.line


def test_a_text_search_says_nowhere_only_after_the_whole_side(case):
    look = TextSearchTool().run(Action(TEXT_SEARCH, text="clip"), case)
    assert "nowhere in B (all of it was searched)" in look.line
    assert "A has 2 place(s)" in look.line and look.places


def test_a_text_search_looks_only_at_the_side_that_was_named(case):
    look = TextSearchTool().run(Action(TEXT_SEARCH, b=("b.py",), text="clip"), case)
    assert "A has" not in look.line and "nowhere in B" in look.line


def test_links_open_what_the_piece_uses(case):
    look = FollowLinksTool().run(Action(LINKS, b=("b.py::step",)), case)
    assert "uses: helper" in look.line
    assert [place.name for place in look.places] == ["helper"]


def test_an_action_without_a_place_or_a_text_is_answered_and_not_an_error(case):
    for tool, name in (
        (ReadTool(), READ),
        (TextSearchTool(), TEXT_SEARCH),
        (FollowLinksTool(), LINKS),
    ):
        look = tool.run(Action(name), case)
        assert look.line and not look.places and not look.failed


def test_a_text_search_says_how_many_places_it_does_not_show():
    many = work("A", {"a.py": "rate = 1\n" * 9})
    look = TextSearchTool().run(
        Action(TEXT_SEARCH, text="rate"), Case("?", {"A": many})
    )
    assert "and 6 more not shown" in look.line


def test_a_text_search_never_says_nowhere_when_lines_are_missing():
    pieces = [
        Chunk("x = 1", "b.py", start, start, "B", "B-1", start) for start in (1, 40)
    ]
    case = Case("?", {"B": Work("B", "B-1", pieces)})
    line = TextSearchTool().run(Action("text_search", text="dropout"), case).line
    assert "nowhere" not in line and "missing" in line
