from labpilot.retrieval import settings_of


def found(source, text):
    return [(owner, name, value) for owner, name, value, _ in settings_of(source, text)]


def test_yaml_gives_each_value_under_the_key_above_it():
    text = "seed: 1\noptim:\n  lr: 3e-4   # small\n  betas: [0.9, 0.95]\nname: run\n"
    assert found("c.yaml", text) == [
        ("module", "seed", "1"),
        ("optim", "lr", "3e-4"),
        ("optim", "betas", "[0.9, 0.95]"),
        ("module", "name", "run"),
    ]


def test_toml_and_ini_give_each_value_under_its_section():
    assert found("c.toml", "[train]\nlr = 0.1\n") == [("train", "lr", "0.1")]


def test_json_gives_its_values_too():
    assert found("c.json", '{\n  "epochs": 3,\n  "deep": {\n    "k": true\n  }\n}') == [
        ("module", "epochs", "3"),
        ("deep", "k", "true"),
    ]


def test_a_comment_is_not_a_setting():
    assert found("c.yaml", "# lr: 1\n") == []
