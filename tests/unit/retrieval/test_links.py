from labpilot.retrieval import SideLinks, find_unit, link_line, units_of

FILES = {
    "pkg/train.py": (
        "from pkg.base import BaseTrainer\n"
        "from pkg.gone import lost\n"
        "from torch.nn import Module\n"
        "from pkg import config\n"
        "\n"
        "class Trainer(BaseTrainer, Module):\n"
        "    def fit(self):\n"
        "        lost()\n"
        "        return helper(config.BATCH_SIZE, self.rate)\n"
        "\n"
        "def helper(size, rate):\n"
        "    return size\n"
    ),
    "pkg/base.py": (
        "class BaseTrainer:\n    rate = 0.5\n\n"
        "    def loop(self):\n        self.fit()\n"
    ),
    "pkg/config.py": "BATCH_SIZE = 32\n",
    "conf/run.yaml": "train:\n  warmup-steps: 500  # slow start\n",
    "main.py": (
        "from pkg.train import Trainer\n\n"
        "def main(warmup_steps):\n    Trainer().fit()\n"
    ),
}


def links(source, name):
    side = SideLinks(FILES)
    unit = find_unit(units_of(source, FILES[source]), name)
    return [link_line(link) for link in side.of(source, unit.start, unit.end)]


def test_a_setting_of_another_file_comes_with_its_value():
    assert "BATCH_SIZE = 32 (pkg/config.py)" in links("pkg/train.py", "Trainer")


def test_a_yaml_config_is_followed_too():
    assert "warmup-steps = 500 (conf/run.yaml)" in links("main.py", "main")


def test_the_parent_class_and_the_functions_it_uses_are_named_with_their_place():
    found = links("pkg/train.py", "Trainer")
    assert "parent class: BaseTrainer (pkg/base.py)" in found
    assert "uses: helper (pkg/train.py)" in found


def test_who_uses_it_is_named():
    assert "used by: main (main.py)" in links("pkg/train.py", "Trainer.fit")


def test_a_name_of_this_work_that_is_gone_says_not_found_and_a_library_says_nothing():
    found = links("pkg/train.py", "Trainer")
    assert "lost: not found in this work" in found
    assert not any("Module" in line for line in found)


def test_a_value_the_piece_shows_itself_is_not_repeated():
    files = {"a.py": "RATE = 1\n\ndef f(rate=2):\n    return rate\n"}
    unit = find_unit(units_of("a.py", files["a.py"]), "f")
    assert SideLinks(files).of("a.py", unit.start, unit.end) == ()
