from __future__ import annotations

import os
from collections import Counter
from collections.abc import Iterator
from pathlib import Path

from labpilot.api.source_chunks import chunk_source
from labpilot.prompts._ids import assign_ids
from labpilot.sources import open_folder


def build(root: Path, files: dict[str, str]) -> Path:
    for relpath, text in files.items():
        path = root / relpath
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return root


def test_two_files_with_the_same_name_get_different_sources(tmp_path):
    build(
        tmp_path / "repo",
        {
            "src/utils.py": "def clean(text):\n    return text.strip()\n",
            "tests/utils.py": "def fixture():\n    return 1\n",
        },
    )

    with open_folder(tmp_path / "repo") as source:
        chunks = list(chunk_source(source, side="B"))

    assert {chunk.source for chunk in chunks} == {"src/utils.py", "tests/utils.py"}


def test_every_chunk_carries_the_repository_as_its_artifact_id(tmp_path):
    build(tmp_path / "my-repo", {"a.py": "x = 1", "deep/b.py": "y = 2"})

    with open_folder(tmp_path / "my-repo") as source:
        chunks = list(chunk_source(source, side="B"))

    assert {chunk.artifact_id for chunk in chunks} == {"my-repo"}
    assert {chunk.side for chunk in chunks} == {"B"}


def test_a_file_that_is_not_utf8_is_counted_and_does_not_stop_the_walk(tmp_path):
    repo = build(tmp_path / "repo", {"good.py": "x = 1", "later.py": "z = 3"})
    (repo / "broken.py").write_bytes(b"# caf\xe9 in latin-1\nx = 2\n")

    with open_folder(repo) as source:
        chunks = list(chunk_source(source, side="B"))
        skipped = dict(source.skipped)

    assert {chunk.source for chunk in chunks} == {"good.py", "later.py"}
    assert skipped == {"not utf-8": 1}


def test_chunks_are_streamed_and_never_built_as_one_list(tmp_path):
    build(tmp_path / "repo", {f"f{index}.py": f"x = {index}" for index in range(5)})

    with open_folder(tmp_path / "repo") as source:
        produced = chunk_source(source, side="B")

        assert isinstance(produced, Iterator)
        assert not isinstance(produced, list | tuple)
        assert next(produced).source == "f0.py"


def test_ids_across_a_repository_do_not_collide(tmp_path):
    build(
        tmp_path / "repo",
        {"src/utils.py": "x = 1", "tests/utils.py": "y = 2", "main.py": "z = 3"},
    )

    with open_folder(tmp_path / "repo") as source:
        chunks = tuple(chunk_source(source, side="B"))

    assigned = assign_ids(chunks)

    assert len(assigned) == len(chunks)
    assert sorted(assigned) == sorted(f"B-{index}" for index in range(len(chunks)))


def test_a_file_we_cannot_read_is_counted_and_does_not_stop_the_ingest(
    tmp_path, monkeypatch
):
    build(tmp_path / "repo", {"a.py": "x = 1", "locked.py": "y = 2", "z.py": "z = 3"})
    real_read_bytes = Path.read_bytes

    def refusing_read(self, *args, **kwargs):
        if self.name == "locked.py":
            raise PermissionError(13, "Permission denied", str(self))
        return real_read_bytes(self, *args, **kwargs)

    monkeypatch.setattr(Path, "read_bytes", refusing_read)

    with open_folder(tmp_path / "repo") as source:
        chunks = list(chunk_source(source, side="B"))
        skipped = dict(source.skipped)

    assert {chunk.source for chunk in chunks} == {"a.py", "z.py"}
    assert skipped == {"unreadable file": 1}


def test_one_broken_notebook_does_not_abort_the_whole_ingest(tmp_path):
    # The slice 2 audit fixed this for unreadable FILES. A document whose
    # loader refuses is the same failure through a newer door: without the
    # LoaderError guard, one bad .ipynb in a repository loses every file
    # after it, silently, because chunk_source is a generator.
    build(
        tmp_path / "repo",
        {
            "a_first.py": "def first():\n    return 1\n",
            "b_broken.ipynb": "{ this is not json",
            "c_last.py": "def last():\n    return 2\n",
        },
    )

    with open_folder(tmp_path / "repo") as source:
        chunks = list(chunk_source(source, side="B"))

    sources = {chunk.source for chunk in chunks}
    assert sources == {"a_first.py", "c_last.py"}
    assert source.skipped["unreadable document"] == 1


def test_a_notebook_in_a_repository_becomes_real_cells(tmp_path):
    import json

    notebook = json.dumps(
        {
            "cells": [
                {
                    "cell_type": "markdown",
                    "source": ["## Training\n", "We train for ten epochs.\n"],
                },
                {
                    "cell_type": "code",
                    "source": ["train(epochs=10)\n"],
                    "outputs": [
                        {
                            "output_type": "stream",
                            "name": "stdout",
                            "text": ["final f1 0.8226\n"],
                        }
                    ],
                    "execution_count": 4,
                },
            ],
            "nbformat": 4,
        }
    )
    build(tmp_path / "repo", {"research/train.ipynb": notebook})

    with open_folder(tmp_path / "repo") as source:
        chunks = list(chunk_source(source, side="B"))

    joined = "\n".join(chunk.text for chunk in chunks)
    assert "We train for ten epochs." in joined
    assert "train(epochs=10)" in joined
    assert "final f1 0.8226" in joined
    assert '\n",' not in joined
    assert all(chunk.source == "research/train.ipynb" for chunk in chunks)


def test_a_real_paper_in_a_repository_is_ingested_not_skipped_as_too_big(tmp_path):
    """Real papers are 0.8-2.2MB. If MAX_FILE_BYTES ever falls back to 1MB the
    walk drops them as 'too big' -- and a skip raises nothing, so the corpus
    would quietly lose every paper it was given."""
    repo = build(tmp_path / "repo", {"train.py": "def train():\n    return 1\n"})
    paper = Path("test_cases/files/pdf/one_column.pdf")
    (repo / "docs").mkdir(parents=True, exist_ok=True)
    (repo / "docs" / "paper.pdf").write_bytes(paper.read_bytes())

    with open_folder(repo) as source:
        chunks = list(chunk_source(source, side="A"))
        skipped = dict(source.skipped)

    assert skipped == {}
    assert {chunk.source for chunk in chunks} == {"docs/paper.pdf", "train.py"}
    assert any("page 1" in chunk.header for chunk in chunks)


def test_a_minified_file_is_skipped_and_counted_while_the_rest_is_ingested(tmp_path):
    """The one that matters: a repo full of good code plus one bundle must
    lose the bundle and keep everything else, with the skip counted."""
    repo = build(
        tmp_path / "repo",
        {
            "app.js": "function add(a, b) {\n  return a + b\n}\n",
            "main.go": "package main\n\nfunc main() {\n\tprintln(1)\n}\n",
            "bundle.min.js": "function a(b,c){return b+c};" * 3000,
        },
    )

    with open_folder(repo) as source:
        chunks = list(chunk_source(source, side="B"))
        skipped = dict(source.skipped)

    assert {chunk.source for chunk in chunks} == {"app.js", "main.go"}
    assert skipped == {"generated or minified": 1}


def a_file_of(functions: int, tag: str = "a") -> str:
    """Source long enough to become SEVERAL chunks, not one.

    Per-file numbering with one chunk per file gives [0, 0, 0], which almost
    any assertion catches. The failure that needs a real fixture is a file
    that restarts at 0 in the MIDDLE of a repository, so every file here has
    to cross the chunker's size cap on its own.

    `tag` MAKES EACH FILE DIFFERENT, and it had to be added on 2026-09-18.
    Without it three "different" files held byte-identical source, so once
    ingest began dropping duplicate chunks the repository collapsed to one
    file's worth. The test failed for the RIGHT reason and the fixture was
    what was wrong: a repository of identical files is not a repository.
    """
    body = "\n".join(
        f"    step_{n} = compute_{tag}({n}) * 31 + offset" for n in range(40)
    )
    return "\n\n".join(
        f"def routine_{tag}_{index}(offset):\n{body}\n    return step_0\n"
        for index in range(functions)
    )


def test_chunk_index_never_repeats_across_a_repository(tmp_path):
    """(artifact_id, chunk_index) is the chunks PRIMARY KEY.

    chunk_file numbers what IT produced, so every file starts again at 0. A
    repository stored without a running counter therefore collides on the
    SECOND file - a duplicate-key error at ingest, or, before the database
    existed, two files both claiming B-0 in the prompt and every citation
    after the collision naming the wrong file with full confidence.

    The neighbouring test_ids_across_a_repository_do_not_collide cannot catch
    this: assign_ids numbers chunks by POSITION and never reads chunk_index,
    so it stays green while the stored key is broken.
    """
    build(
        tmp_path / "repo",
        {
            "src/train.py": a_file_of(3, "train"),
            "src/model.py": a_file_of(3, "model"),
            "tests/test_train.py": a_file_of(3, "check"),
        },
    )

    with open_folder(tmp_path / "repo") as source:
        chunks = tuple(chunk_source(source, side="B"))

    per_file = Counter(chunk.source for chunk in chunks)
    assert len(per_file) == 3, "the fixture must span several files"
    assert min(per_file.values()) > 1, "and each must become MORE than one chunk"

    indexes = [chunk.chunk_index for chunk in chunks]
    assert indexes == list(range(len(chunks)))
    assert len(set(indexes)) == len(chunks), "a repeat is a duplicate primary key"


def test_a_duplicated_file_is_stored_once_and_the_NEWEST_copy_wins(tmp_path):
    """A repository really does hold the same content several times.

    Our own fixtures had to exclude the copies BY HAND for the measurement to
    be fair: `lung` was 34.8% duplicate chunks from mlflow artifact copies,
    `pydantic` 6.6% from mypy outputs, and the user's `titanic` folder holds
    three versions of one notebook plus Jupyter's auto-save - 39.1% duplicate
    text. A user cannot be asked to do that by hand.

    NEWEST, not first, and that is the whole point. Sorted-path order would
    keep `analysis.ipynb` over `analysis_v2.ipynb`, so a divergence report
    would compare the paper against code the user replaced months ago -
    confidently, with a citation. For a tool whose job is explaining why two
    things differ, answering from a stale copy is the worst failure it has.
    """
    build(
        tmp_path / "repo",
        {
            # THE NAMES ARE LOAD-BEARING. The newest file must sort LATER
            # than the stale one, or "keep the newest" and "keep the first
            # in path order" agree and the fixture cannot tell them apart.
            # A mutation proved that: with old_copy/new_copy, first-wins
            # passed this test, because new_copy sorts first anyway.
            # This is the real shape - titanic_analysis vs ...V2.
            "analysis.py": a_file_of(2, "shared"),
            "analysis_v2.py": a_file_of(2, "shared"),
            "different.py": a_file_of(2, "other"),
        },
    )
    old = tmp_path / "repo" / "analysis.py"
    new = tmp_path / "repo" / "analysis_v2.py"
    os.utime(old, (1_000_000, 1_000_000))
    os.utime(new, (2_000_000, 2_000_000))

    with open_folder(tmp_path / "repo") as source:
        chunks = tuple(chunk_source(source, side="B"))

    kept = {chunk.source for chunk in chunks}
    assert "analysis_v2.py" in kept, "the NEWEST copy is the one worth keeping"
    assert "analysis.py" not in kept, (
        "a stale copy must never reach the prompt - and note it sorts FIRST, "
        "so path order alone would have kept exactly the wrong one"
    )
    assert "different.py" in kept, "only DUPLICATES are dropped"
    assert source.skipped.get("duplicate of a newer copy"), "a drop must be counted"

    indexes = [chunk.chunk_index for chunk in chunks]
    assert indexes == list(range(len(chunks))), "ids stay a gapless running count"
