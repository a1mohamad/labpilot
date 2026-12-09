"""U2, the file map of one side, made by code (D151, D153, D155)."""

from labpilot.prompts import build_united
from labpilot.prompts.united import headings

TRAIN = """\
import torch

LR = 0.0003
BATCH = 64


class Trainer(BaseTrainer):
    gamma = 0.99

    def __init__(self, model, lr=0.001, *, clip=1.0):
        self.model = model

    def fit(self, steps=100):
        return steps


def evaluate(model, episodes=10):
    return 0
"""


def test_every_file_line_starts_with_its_full_path_under_its_folders():
    text = build_united({"src/rl/train.py": TRAIN, "src/rl/net.py": "X = 1\n"})
    lines = text.split("\n")

    assert lines[0].startswith("src/  (2 files")
    assert lines[1].startswith("  rl/  (2 files")
    assert any(line.strip().startswith("src/rl/train.py  ") for line in lines)
    assert any(line.strip().startswith("src/rl/net.py  ") for line in lines)


def test_a_python_file_shows_its_classes_methods_defaults_and_settings_with_lines():
    text = build_united({"train.py": TRAIN})

    assert "class Trainer(BaseTrainer)" in text
    assert "def __init__(lr=0.001, clip=1.0)" in text
    assert "def fit(steps=100)" in text
    assert "def evaluate(episodes=10)" in text
    assert "Trainer.gamma=0.99" in text
    assert "LR=0.0003" in text and "BATCH=64" in text
    assert "L7-" in text  # the class starts on line 7


NOTEBOOK = "\n".join(
    [
        "# %% cell 1 [code] run 1",
        "!pip install torch",
        "lr = 0.01",
        "# --- output ---",
        "huge = 'output that is not code'",
        "# %% cell 2 [markdown]",
        "## Training",
        "# %% cell 3 [code] run 2",
        "def train(epochs=5):",
        "    return epochs",
    ]
)


def test_a_notebook_is_read_cell_by_cell_without_magic_lines_or_outputs():
    text = build_united({"nb.ipynb": NOTEBOOK})

    assert "cell 1" in text and "lr=0.01" in text
    assert "cell 3" in text and "def train(epochs=5)" in text
    assert "huge" not in text
    assert "pip" not in text


GO = """\
package otp

const Digits = 6

type Key struct {
\tSecret string
}

func (k *Key) Code(t int) string {
\treturn ""
}
"""


def test_a_go_file_shows_its_types_functions_and_constants():
    text = build_united({"otp.go": GO})

    assert "type Key struct" in text
    assert "func Key.Code" in text
    assert "Digits=6" in text


PAPER = """\
# Method

We use a learning rate of 0.001.

# Results

The score is 0.85.
"""


def test_a_paper_shows_its_sections_and_the_claims_under_each_section():
    claims = [
        ("the learning rate is 0.001", "paper.md", 3, 3),
        ("the score is 0.85", "paper.md", 7, 7),
    ]

    text = build_united({"paper.md": PAPER}, claims)
    lines = text.split("\n")

    method = lines.index("  L1-4 Method")
    results = lines.index("  L5-8 Results")  # the last line is empty
    assert lines[method + 1] == "    - the learning rate is 0.001 (L3-3)"
    assert lines[results + 1] == "    - the score is 0.85 (L7-7)"


def test_a_side_mostly_code_gets_the_code_map_and_no_side_gets_nothing():
    # D166: a small README beside the code does not make it a paper.
    mixed = build_united({"README.md": "# Title\n", "a.py": "X = 1\n" * 20})

    assert "README.md" in mixed and "X=1" in mixed
    assert build_united({}) == ""


def test_a_paper_with_a_small_script_beside_it_is_still_a_paper_with_its_claims():
    # D166: before, any code file turned the side into a code map, and the
    # claims of the paper never reached the planner.
    paper = (
        "# 1 Method\n" + "We train with a learning rate of 0.1 for ten epochs.\n" * 40
    )
    files = {"paper.md": paper, "plot.py": "import matplotlib\n"}
    claims = [("the learning rate is 0.1", "paper.md", 2, 2)]

    united = build_united(files, claims)

    assert "- the learning rate is 0.1 (L2-2)" in united


def test_a_table_of_contents_line_or_a_sentence_is_not_a_section_title():
    text = "1. Introduction ........ 3\n2. Method\n3. We train it for long.\n"

    assert [title for _, title in headings(text)] == ["2. Method"]
