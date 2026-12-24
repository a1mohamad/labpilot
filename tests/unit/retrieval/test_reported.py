from labpilot.retrieval import reported_numbers
from labpilot.retrieval.reported import LINES_SHOWN


def lines(files):
    return [one.text for one in reported_numbers(files)]


def test_a_report_in_a_text_is_found_with_its_file():
    files = {"README.md": "# Results\n| test accuracy | 0.98 |\nWe like cats.\n"}
    (one,) = reported_numbers(files)
    assert (one.source, one.line) == ("README.md", 2)
    assert one.text == "| test accuracy | 0.98 |"


def test_a_docstring_and_a_comment_report_and_a_setting_does_not():
    code = '"""My run. Test accuracy: 0.91."""\nloss_weight = 0.5\n# val loss 0.34\n'
    assert lines({"a.py": code}) == [
        '"""My run. Test accuracy: 0.91."""',
        "# val loss 0.34",
    ]


def test_the_outputs_of_a_notebook_report():
    text = (
        "# %% cell 1 [code]\nf1 = 0.5\n# --- output ---\nepoch 1 val f1 0.81\n"
        "# %% cell 2 [code]\nacc = 0.1"
    )
    assert lines({"n.ipynb": text}) == ["epoch 1 val f1 0.81"]


def test_a_long_log_keeps_its_first_and_its_last_lines():
    log = "\n".join(f"epoch {n} loss {n}.5" for n in range(100))
    found = lines({"log.txt": log})
    assert len(found) == LINES_SHOWN
    assert found[0].startswith("epoch 0 ") and found[-1].startswith("epoch 99 ")


def test_a_work_without_numbers_reports_nothing():
    assert lines({"a.py": "x = 1.5\nprint(x)\n", "b.md": "We measured accuracy."}) == []
