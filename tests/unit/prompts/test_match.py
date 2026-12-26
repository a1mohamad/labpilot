"""The match table and the one-side lists of a pair, made by code (D153, D155)."""

import pytest

from labpilot.prompts import match_table, one_side_lists
from labpilot.retrieval import settings_of

A_DQN = """\
class DQN:
    def __init__(self, learning_rate=0.0001, gamma=0.99, train_freq=4):
        pass

    def learn(self, total_timesteps=1000):
        pass

    def save_replay_buffer(self, path):
        pass
"""

B_DQN = """\
class DQN:
    def __init__(self, learning_rate=0.00025, gamma=0.99, train_frequency=4):
        pass

    def learn(self, total_timesteps=1000):
        pass
"""


def test_a_setting_with_the_same_name_and_another_value_is_in_the_table():
    table = match_table({"rl/dqn.py": A_DQN}, {"algos/dqn.py": B_DQN})

    assert "A rl/dqn.py  <->  B algos/dqn.py" in table
    assert "learning_rate = 0.0001 (A L2) | learning_rate = 0.00025 (B L2)" in table
    assert "gamma = 0.99" not in table  # the same value on both sides


def test_a_name_that_starts_a_longer_name_matches_it():
    # train_freq and train_frequency hold the same value: no line, one "same".
    table = match_table({"rl/dqn.py": A_DQN}, {"algos/dqn.py": B_DQN})

    assert "train_freq" not in table
    assert "3 same value" in table  # gamma, train_freq and total_timesteps


def test_two_numbers_written_differently_are_the_same_value():
    a = {"cfg.py": "EPOCHS = 10\n"}
    b = {"cfg.py": "EPOCHS = 10.0\n"}

    assert match_table(a, b) == ""


def test_a_name_found_on_one_side_only_is_listed():
    lists = one_side_lists({"rl/dqn.py": A_DQN}, {"algos/dqn.py": B_DQN})

    assert "only in A: save_replay_buffer" in lists
    assert "only in B" not in lists


def test_a_file_that_pairs_with_nothing_is_named():
    a = {"rl/dqn.py": A_DQN, "web/server.py": "def serve_forever(port=80):\n    pass\n"}

    lists = one_side_lists(a, {"algos/dqn.py": B_DQN})

    assert "Files of A that pair with no file of B: web/server.py" in lists


def test_argparse_defaults_and_class_settings_are_settings():
    code = (
        "import argparse\n"
        "p = argparse.ArgumentParser()\n"
        "p.add_argument('--batch-size', type=int, default=32)\n"
        "class Config:\n"
        "    epochs: int = 10\n"
    )

    found = {
        (owner, name, value) for owner, name, value, _ in settings_of("t.py", code)
    }

    assert ("argparse", "batch-size", "32") in found
    assert ("Config", "epochs", "10") in found


def test_a_name_or_a_call_is_not_a_setting_value():
    code = "SIZE = other_size\nNET = build()\nRATE = -0.5\n"

    found = [(name, value) for _, name, value, _ in settings_of("t.py", code)]

    assert found == [("RATE", "-0.5")]


def test_the_settings_of_a_notebook_keep_their_stored_line_numbers():
    text = "\n".join(
        [
            "# %% cell 1 [code] run 1",
            "%matplotlib inline",
            "lr = 0.1",
            "# --- output ---",
            "batch = 999",
        ]
    )

    found = settings_of("nb.ipynb", text)

    assert found == [("module", "lr", "0.1", 3)]


def test_go_constants_are_settings_too():
    text = "package x\n\nconst Digits = 6\n\nconst (\n\tPeriod = 30\n)\n"

    found = {(name, value) for _, name, value, _ in settings_of("otp.go", text)}

    assert found == {("Digits", "6"), ("Period", "30")}


def test_the_table_can_show_the_real_line_of_each_setting():
    a = {"train.py": "p.add_argument('--epochs', default=90, type=int)\nlr = 0.1\n"}
    b = {"train.py": "g.add_argument('--epochs', type=int, default=300)\nlr = 0.1\n"}
    table = match_table(a, b, quoted=True)
    assert "(A: `p.add_argument('--epochs', default=90, type=int)`)" in table
    assert "(B: `g.add_argument('--epochs', type=int, default=300)`)" in table
    assert "lr" not in table.split("\n")[-1] and "(A L1)" not in table


def test_the_shown_line_of_a_setting_is_the_line_that_sets_it():
    # Its value stands some lines below "def": a model can only quote what it is shown.
    code = "class Net:\n    def __init__(\n        self,\n        lr={},\n    ): ...\n"
    table = match_table(
        {"n.py": code.format(0.1)}, {"n.py": code.format(0.2)}, quoted=True
    )
    assert "(A: `lr=0.1,`)" in table and "(B: `lr=0.2,`)" in table


def test_the_line_of_an_option_is_the_one_with_its_default():
    code = "p.add_argument(\n    '--epochs',\n    default={},\n)\n"
    table = match_table(
        {"t.py": code.format(90)}, {"t.py": code.format(300)}, quoted=True
    )
    assert "default=90," in table and "default=300," in table


# ---- values that are set while the code runs (2026-12-26): the table of two small GPT
# projects was empty, although batch size, learning rate and dropout differed


@pytest.mark.parametrize(
    "way",
    [
        "def config():\n    C = Node()\n    C.batch_size = {}\n    return C\n",
        "def main():\n    batch_size = {}\n    run(batch_size)\n",
        "loader = DataLoader(data, batch_size={})\n",
        "CONFIG = {{'batch_size': {}}}\n",
    ],
)
def test_every_common_way_to_set_a_value_is_in_the_table(way):
    table = match_table({"train.py": way.format(64)}, {"train.py": way.format(12)})
    assert "batch_size = 64 (A" in table and "batch_size = 12 (B" in table


def test_a_value_inside_a_call_meets_the_option_of_the_other_side():
    a = {"train.py": "opt = SGD(net.parameters(), weight_decay=5e-4)\n"}
    b = {"train.py": "p.add_argument('--weight-decay', '--wd', default=1e-4)\n"}
    table = match_table(a, b, quoted=True)
    assert "weight_decay = 0.0005" in table and "weight-decay = 0.0001" in table


def test_an_option_with_two_names_is_one_setting():
    code = "p.add_argument('--learning-rate', '--lr', default={})\n"
    table = match_table({"t.py": code.format(0.1)}, {"t.py": code.format(0.2)})
    assert len([line for line in table.split("\n") if line.startswith("  - ")]) == 1


def test_a_name_that_gets_two_values_is_no_setting():
    a = {"t.py": "def f():\n    size = 1\n    size = 2\n    rate = 5\n"}
    b = {"t.py": "def f():\n    size = 3\n    rate = 6\n"}
    table = match_table(a, b)
    assert "rate = 5" in table and "size" not in table


def test_a_longer_name_with_more_words_is_another_setting():
    a = {"t.py": "model_ema_decay = 0.99\nworkers = 16\ntrain_freq = 4\n"}
    b = {"t.py": "model = 'resnet50'\nworker_seeding = 'all'\ntrain_frequency = 10\n"}
    table = match_table(a, b)
    assert "train_freq = 4" in table
    assert "resnet50" not in table and "worker_seeding" not in table


def test_the_exact_name_wins_over_a_similar_one():
    a = {"t.py": "train_freq = 4\nbatch = 1\nlimit = 2\n"}
    b = {"t.py": "train_frequency = 9\ntrain_freq = 7\nbatch = 1\nlimit = 2\n"}
    assert "train_freq = 7 (B L2)" in match_table(a, b)


def test_how_something_is_printed_or_shaped_is_no_setting():
    a = {"t.py": "x = f(dim=1, end=' ', rate=1)\n"}
    b = {"t.py": "x = f(dim=2, end='', rate=2)\n"}
    table = match_table(a, b)
    assert "rate" in table and "dim" not in table and "end" not in table


def test_the_names_that_only_one_side_has_stay_the_public_ones():
    """A local name or an argument of a call is not something that A "has"."""
    a = {"t.py": "def f():\n    temperature_scale = 3\n    g(warmup_rounds=5)\n"}
    b = {"t.py": "def f():\n    return 1\n"}
    lists = one_side_lists(a, b)
    assert "temperature" not in lists and "warmup" not in lists
