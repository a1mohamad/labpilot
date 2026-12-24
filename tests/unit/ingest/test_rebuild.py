"""The files of a side, rebuilt from their stored chunks (D155)."""

import ast

from labpilot.ingest import (
    CODE_SUFFIXES,
    Chunk,
    chunk_bytes,
    file_texts,
    is_code,
    readable_outputs,
    without_outputs,
)


def chunk(source: str, start: int, text: str, index: int = 0) -> Chunk:
    end = start + text.count("\n")
    return Chunk(
        text=text,
        source=source,
        start_line=start,
        end_line=end,
        side="B",
        artifact_id="B-1",
        chunk_index=index,
    )


def test_overlapping_chunks_give_each_line_once_at_its_number():
    parts = [
        chunk("a.py", 1, "line 1\nline 2\nline 3"),
        chunk("a.py", 3, "line 3\nline 4", 1),
    ]

    assert file_texts(parts) == {"a.py": "line 1\nline 2\nline 3\nline 4"}


def test_a_line_no_chunk_holds_stays_empty_so_the_numbers_keep():
    parts = [chunk("a.py", 1, "one"), chunk("a.py", 3, "three", 1)]

    text = file_texts(parts)["a.py"]

    assert text.split("\n") == ["one", "", "three"]


def test_each_file_is_kept_apart_in_first_seen_order():
    parts = [chunk("b.py", 1, "bee"), chunk("a.py", 1, "ay", 1)]

    assert list(file_texts(parts)) == ["b.py", "a.py"]


def test_a_chunk_never_writes_past_its_last_line():
    # A chunk text with more lines than its range: the extra lines are dropped.
    odd = Chunk(
        text="x\ny\nz",
        source="a.py",
        start_line=1,
        end_line=2,
        side="B",
        artifact_id="B-1",
        chunk_index=0,
    )

    assert file_texts([odd]) == {"a.py": "x\ny"}


NOTEBOOK = "\n".join(
    [
        "# %% cell 1 [code] run 1",
        "x = 1",
        "# --- output ---",
        "1",
        "a long table",
        "# %% cell 2 [markdown]",
        "Some text",
    ]
)


def test_the_outputs_of_a_notebook_are_emptied_and_the_lines_keep_their_numbers():
    kept = without_outputs(NOTEBOOK).split("\n")

    assert len(kept) == len(NOTEBOOK.split("\n"))
    assert kept[1] == "x = 1"
    assert kept[2:5] == ["", "", ""]
    assert kept[6] == "Some text"


def test_a_text_with_no_outputs_is_unchanged_and_running_twice_changes_nothing():
    plain = "def f():\n    return 1"

    assert without_outputs(plain) == plain
    assert without_outputs(without_outputs(NOTEBOOK)) == without_outputs(NOTEBOOK)


def test_code_is_known_by_its_suffix_in_any_case():
    assert all(is_code(f"x{suffix.upper()}") for suffix in CODE_SUFFIXES)
    assert not is_code("paper.md")
    assert not is_code("notes.txt")


LONG = """\
class Router:
    \"\"\"Two long methods, so the splitter cuts inside each of them.\"\"\"

    @property
    def names(self):
        return [name for name in self.held]

    def choose(
        self, asked, *, limit=10
    ):
        found = []
{body}
        return found

    def order(self, asked):
        found = {{}}
{body}
        return found
"""


def test_a_long_python_file_that_was_cut_into_pieces_reads_as_it_was():
    # The splitter cuts the indentation off the first line of a piece. 25 of the 58
    # files of one repository did not parse after that (2026-12-25).
    body = "\n\n".join(
        f"        if asked == {n}:\n            found = self.add({n}, asked, {n * 7})"
        for n in range(90)
    )
    code = LONG.format(body=body)
    chunks = chunk_bytes(code.encode(), source="r.py", side="B", artifact_id="B-1")
    assert len(chunks) > 4 and any(c.text.startswith("def ") for c in chunks)
    rebuilt = file_texts(chunks)["r.py"]
    ast.parse(rebuilt)
    assert rebuilt.split("\n") == code.rstrip("\n").split("\n")


def test_a_file_that_starts_at_the_first_column_stays_there():
    code = "import os\n\n\ndef f(\n    a,\n):\n    return a\n"
    chunks = chunk_bytes(code.encode(), source="r.py", side="B", artifact_id="B-1")
    assert file_texts(chunks)["r.py"] == code.rstrip("\n")


def test_the_outputs_of_a_notebook_lose_their_bars_and_colours_and_keep_their_lines():
    text = (
        "# %% cell 1 [code] run 1\nprint('[==>...] stays')\n# --- output ---\n"
        "\x1b[1m24/24\x1b[0m \u2501\u2501\u2501\u2501 \x1b[1m2s\x1b[0m - auc: 0.9\n"
        "10/10 [====>...] - loss: 0.5\n# %% cell 2 [markdown]\n\u2501\u2501 a title"
    )
    lines = readable_outputs(text).split("\n")
    assert lines[3:5] == ["24/24 2s - auc: 0.9", "10/10 - loss: 0.5"]
    assert lines[1] == "print('[==>...] stays')" and lines[6] == "\u2501\u2501 a title"
    assert len(lines) == len(text.split("\n"))
