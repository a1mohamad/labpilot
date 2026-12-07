"""The files of a side, rebuilt from their stored chunks (D155)."""

from labpilot.ingest import CODE_SUFFIXES, Chunk, file_texts, is_code, without_outputs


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
