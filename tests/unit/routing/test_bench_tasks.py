"""The scores of the direct test of one model on one task (D184)."""

import json

import pytest

from scripts.routing import bench_tasks
from scripts.routing.bench_tasks import read_runs, report, score

PROMPT = "lr = 0.1\nclip   = 5\nThe paper uses Adam."


def compare(*items, want=(), never=()):
    case = {"prompt": PROMPT, "tool": "list_differences", "want": want, "never": never}
    return score(case, "", {"differences": list(items)})


def test_a_point_counts_only_with_a_line_that_is_in_the_prompt():
    real = {"a_line": "lr = 0.1", "what": "the learning rate"}
    made_up = {"a_line": "lr = 0.7", "what": "the clip"}
    assert compare(real, made_up, want=[["learning rate"], ["clip"]]) == (0.5, 0)


def test_an_invented_finding_costs_and_is_counted():
    item = {"b_line": "clip = 5", "what": "the seed changes it", "effect": "changes"}
    assert compare(item, never=['"effect": "changes"']) == (0.75, 1)
    assert compare(never=['"effect": "changes"']) == (1.0, 0)


@pytest.mark.parametrize(
    ("said", "expected"),
    [
        (["real", "false"], (1.0, 0)),
        (["real", "real"], (0.5, 1)),
        (["minor", "intended"], (0.5, 0)),
        (["real"], (1.0, 0)),
    ],
)
def test_a_judge_is_right_when_it_keeps_the_true_and_drops_the_false(said, expected):
    verdicts = [{"n": n, "verdict": v} for n, v in enumerate(said, start=1)]
    case = {"prompt": PROMPT, "tool": "judge_suspects", "truth": ["real", "not"]}
    assert score(case, "", {"verdicts": verdicts}) == expected


def test_an_answer_needs_the_points_and_citations_that_are_real():
    case = {"prompt": PROMPT, "want": [["adam"]], "never": [], "cites": True}
    assert score(case, 'It is Adam [A-0 "The paper uses Adam."].', {}) == (1.0, 0)
    assert score(case, 'It is Adam [A-0 "We use Adam."].', {}) == (0.7, 0)
    assert score(case, "It is Adam.", {}) == (0.7, 0)


def test_a_failed_call_is_no_result_and_not_a_zero(tmp_path, capsys):
    case = {"case": "one", "prompt": "", "tool": "judge_suspects", "truth": ["not"]}
    (tmp_path / "judge.json").write_text(json.dumps([case]), encoding="utf-8")
    row = '{{"task": "judge", "case": "{}", "tier": "Gemini 3.5 Flash-Lite", {}}}\n'
    said = '{"verdicts": [{"n": 1, "verdict": "real"}]}'
    good = f'"ok": true, "accuracy": 1.0, "seconds": 4.0, "arguments": {said}'
    log = row.format("one", good) + row.format("two", '"ok": false, "seconds": 60.0')
    (tmp_path / "runs.jsonl").write_text(log, encoding="utf-8")
    assert len(read_runs(tmp_path)) == 2
    report(tmp_path)
    # The saved answer is scored again: the 1.0 of the log was a wrong pattern.
    printed = capsys.readouterr().out
    assert '"Gemini 3.5 Flash-Lite": (0.00, 4.0, 1),  # invented 1' in printed


def test_a_tier_that_our_client_skips_is_asked_again_and_not_counted(monkeypatch):
    said = [
        {"ok": False, "seconds": 0.0, "error": "skipped: resting for 20s"},
        {"ok": False, "seconds": 9.0, "error": "no answer piece after 10s"},
        {"ok": True, "seconds": 3.0},
    ]
    waits = []
    monkeypatch.setattr(bench_tasks, "ask", lambda *given: said.pop(0))
    monkeypatch.setattr(bench_tasks.time, "sleep", waits.append)
    # The rest is waited for; the real failure after it is one failure.
    assert "no answer" in bench_tasks.ask_when_free(None, "judge", {})["error"]
    assert waits == [bench_tasks.SKIP_WAIT]
