import pytest

from labpilot.file_kinds import CODE_SUFFIXES, PROGRAM_SUFFIXES, is_program
from labpilot.sources.defaults import READABLE_SUFFIXES


@pytest.mark.parametrize(
    "path",
    ["train.py", "src/Main.JAVA", "net.cpp", "app.ts", "config.yaml", "lung.ipynb"],
)
def test_code_settings_and_notebooks_are_programs(path):
    assert is_program(path)


@pytest.mark.parametrize(
    "path", ["paper.pdf", "README.md", "notes.txt", "docs/index.rst", "spec.docx"]
)
def test_papers_and_docs_are_text(path):
    assert not is_program(path)


def test_the_walker_reads_every_code_suffix_from_the_one_shared_list():
    # D166: one list for the walker and the claims step; a suffix added for one
    # is added for both.
    assert CODE_SUFFIXES <= READABLE_SUFFIXES
    assert PROGRAM_SUFFIXES == CODE_SUFFIXES | {".ipynb"}
