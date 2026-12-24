from labpilot.retrieval import reported_numbers, tells_nothing
from labpilot.retrieval.reported import CUT, LINE_CHARS, LINES_SHOWN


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


def test_a_long_line_of_a_log_is_never_cut_inside_a_value():
    # "val_AUC: 0.9" was read as the result; the value was 0.9853.
    seen = " - ".join(f"metric{n}: 0.{n}{n}{n}4" for n in range(20))
    log = f"Epoch 7/10 {seen} - val_AUC: 0.9853"
    text = "# %% cell 1 [code]\nfit()\n# --- output ---\n" + log
    (found,) = lines({"n.ipynb": text})
    assert found.startswith("Epoch 7/10 metric0: 0.0004")
    assert found.endswith("- val_AUC: 0.9853") and len(found) <= LINE_CHARS
    assert set(found.split(" ")) <= {*log.split(" "), CUT}


def test_what_stands_between_two_results_of_a_log_tells_nothing():
    warning = (
        "2026-01-22 01:06:39.331904: W external/tsl/bfc.cc:382] Garbage collection"
    )
    assert tells_nothing(warning) and tells_nothing("  ")
    assert tells_nothing("23/24 0s - auc: 0.97")
    assert not tells_nothing("| metric | value |") and not tells_nothing("Epoch 3/10")


def test_the_numbers_of_the_training_are_no_result_beside_those_of_the_validation():
    log = "10/10 - auc: 0.99\n10/10 - auc: 0.99 - val_auc: 0.81\nTest accuracy: 0.80"
    text = f"# %% cell 1 [code]\n# --- output ---\n{log}"
    assert lines({"n.ipynb": text}) == [
        "10/10 - auc: 0.99 - val_auc: 0.81",
        "Test accuracy: 0.80",
    ]


def test_a_log_with_only_training_numbers_still_shows_them():
    text = "# %% cell 1 [code]\n# --- output ---\n10/10 - auc: 0.99"
    assert lines({"n.ipynb": text}) == ["10/10 - auc: 0.99"]
