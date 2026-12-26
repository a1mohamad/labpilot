"""One pull request, only when there is something to merge, and never `main`."""

from __future__ import annotations

import json

import pytest
import yaml

from labpilot.llm import routes
from labpilot.llm.decisions import DECISION_MODELS
from labpilot.llm.ratings import ALL
from labpilot.llm.registry import GOOGLE_KEYS, state
from scripts.routing import (
    compare_routes,
    job_check,
    job_files,
    publish,
    report,
    weekly,
)
from scripts.routing._common import REPO
from scripts.routing.decision_check import NEEDS
from scripts.routing.decisions import BACK, NOT_KNOWN, REMOVED, Decision, Row
from scripts.routing.job_files import Files
from scripts.routing.new_models import News
from scripts.routing.report import Week
from tests.unit.routing.fakes import empty

DAY = "2026-12-23"
WORKFLOW = REPO / ".github" / "workflows" / "model-update.yaml"


def week(**decision) -> Week:
    return Week(Decision(**decision), Files(empty()), news=News(data=empty()))


# ------------------------------------------------------------- the text


def test_the_table_comes_first_and_names_each_case():
    rows = [
        Row(NOT_KNOWN, "(all its models)", "GROQ", "its list could not be read"),
        Row(REMOVED, "Hy3 (LiteRouter)", "LITEROUTER", "not listed", "0 of 1"),
        Row(BACK, "GLM-5 (LiteRouter)", "LITEROUTER", "listed again", "5 of 5"),
    ]
    text = report.pull_request_text(week(rows=rows), [], [], DAY)
    found = [x for x in text.splitlines() if x.startswith("| **")]

    assert [x.split("**")[1] for x in found] == [REMOVED, BACK, NOT_KNOWN]
    assert "state.py" in text


def test_a_provider_cannot_write_into_the_pull_request(monkeypatch):
    monkeypatch.setenv("KILO_API_KEY", "sk-very-secret-123")
    text = report.clean(
        "bad key sk-very-secret-123 | x |\n@everyone <img src=x> [a](https://evil.example)"
        " `code` ${{ secrets.X }}"
    )
    assert "sk-very-secret-123" not in text
    for sign in "|@<>[]`$\n{}":
        assert sign not in text
    assert "://" not in text


def test_a_warning_is_on_top_of_the_text():
    text = report.pull_request_text(week(warnings=["KILO: look"]), [], [], DAY)
    assert text.index("WARNING") < text.index("| |")


# ------------------------------------------------------------- is it a change?


def test_sittings_alone_are_not_a_change():
    table = {n: r for n, r in ALL.items() if " (key " not in n}
    quiet = week(data={"sittings": {"A": []}})
    assert not weekly.has_change(quiet, ALL, table)


@pytest.mark.parametrize(
    "decision",
    [
        Decision(to_dead={"A": "x"}),
        Decision(to_not_trusted={"A": "x"}),
        Decision(to_trusted=["A"]),
        Decision(to_live=["A"]),
    ],
)
def test_every_kind_of_change_is_one(decision):
    assert weekly.has_change(Week(decision, Files(empty())), {}, {})


def test_a_corrected_size_alone_is_a_change():
    w = week()
    assert not weekly.has_change(w, {}, {})
    w.limits_changed = True
    assert weekly.has_change(w, {}, {})


def test_a_new_order_of_a_small_job_is_a_change_and_stands_in_the_text():
    week = Week(Decision(), Files(empty()))
    assert not weekly.has_change(week, {}, {})
    week.jobs = job_check.Outcome(notes=["gate: the new order is a, b"], changed=True)
    assert weekly.has_change(week, {}, {})
    text = report.pull_request_text(week, [], [], "2027-01-02")
    assert "Who does which small job" in text and "gate: the new order is a, b" in text


def test_a_dry_run_writes_nothing_in_the_repository(tmp_path, monkeypatch):
    monkeypatch.setattr(weekly, "OUT", tmp_path)
    files = [REPO / f for f in publish.FILES if (REPO / f).exists()]
    before = [f.read_bytes() for f in files]
    victim = next(n for n in state.NOT_TRUSTED)

    here = job_files.files_here()
    result = weekly.write_out(Week(Decision(to_dead={victim: "test"}), here), DAY)

    assert result["change"]
    assert [f.read_bytes() for f in files] == before
    assert f'"{victim}": "test"' in (tmp_path / "state.py").read_text(encoding="utf-8")


def test_a_dead_model_leaves_the_routes_and_the_formula_is_put_back():
    first = compare_routes.first_models()
    leader = first["respond_two"][0]
    table = {n: r for n, r in ALL.items() if " (key " not in n}
    lines = compare_routes.changes(table, {leader, *routes.KNOWN_DEAD}, set())

    new = [x for x in lines if x.startswith("  - new:")]
    assert new and not any(leader in x for x in new)
    assert compare_routes.first_models() == first


# ------------------------------------------------------------- git and GitHub


class Shell:
    """Takes the place of git and gh, and writes down what was asked."""

    def __init__(self, *, branch=False, author="", open_pr=None, dirty=True):
        self.commands: list[str] = []
        self.branch, self.author = branch, author
        self.open_pr, self.dirty = open_pr, dirty

    def __call__(self, *command: str) -> str:
        text = " ".join(command)
        self.commands.append(text)
        if "ls-remote" in text:
            return "abc refs/heads/auto/model-update" if self.branch else ""
        if "--format=%ae" in text:
            return self.author
        if "pr list" in text:
            return json.dumps([{"number": self.open_pr}] if self.open_pr else [])
        if "status --porcelain" in text:
            return " M x" if self.dirty else ""
        return "https://github.com/x/y/pull/1" if "pr create" in text else ""

    def did(self, part: str) -> int:
        return sum(part in c for c in self.commands)


CHANGE = {"change": True, "warnings": []}
QUIET = {"change": False, "warnings": []}


def test_a_change_opens_one_pull_request(tmp_path):
    shell = Shell()
    assert publish.publish(CHANGE, tmp_path, shell).startswith("opened")
    assert shell.did("pr create --base main --head auto/model-update") == 1


def test_an_open_pull_request_is_updated_and_no_second_one_is_opened(tmp_path):
    shell = Shell(branch=True, author=publish.BOT_MAIL, open_pr=7)
    assert publish.publish(CHANGE, tmp_path, shell) == "updated pull request 7"
    assert shell.did("pr edit 7") == 1 and not shell.did("pr create")


def test_no_change_opens_no_pull_request_but_keeps_the_sittings(tmp_path):
    shell = Shell()
    assert "no pull request" in publish.publish(QUIET, tmp_path, shell)
    assert not shell.did("pr create") and shell.did("git push") == 1


def test_a_correction_of_a_person_is_never_overwritten(tmp_path):
    shell = Shell(branch=True, author="someone@example.com", open_pr=7)
    assert "a person" in publish.publish(CHANGE, tmp_path, shell)
    assert not (shell.did("push") or shell.did("pr edit") or shell.did("commit"))


def test_the_branch_of_a_closed_pull_request_is_used_again(tmp_path):
    shell = Shell(branch=True, author="someone@example.com", open_pr=None)
    assert publish.publish(CHANGE, tmp_path, shell).startswith("opened")


@pytest.mark.parametrize("branch", ["main", "master", "feat/x"])
def test_it_never_writes_to_another_branch(branch):
    shell = Shell()
    with pytest.raises(SystemExit):
        publish.push(shell, branch)
    assert not shell.commands


def test_every_push_names_its_own_branch_and_it_never_merges(tmp_path):
    shell = Shell()
    publish.publish(CHANGE, tmp_path, shell)
    pushes = [c for c in shell.commands if c.startswith("git push")]

    assert pushes == ["git push --force origin HEAD:refs/heads/auto/model-update"]
    assert not shell.did("merge")


def test_a_warning_that_no_pull_request_shows_makes_the_job_red():
    warned = {"change": False, "warnings": ["KILO: look"]}
    assert publish.exit_code(warned, "no change: no pull request") == 1
    assert publish.exit_code(warned, "opened x") == 0
    assert publish.exit_code(QUIET, "no change: no pull request") == 0


def test_the_result_of_the_unit_tests_is_in_the_text(tmp_path):
    log = tmp_path / "tests.txt"
    log.write_text("...\n==== 3 failed, 9 passed ====\n", encoding="utf-8")
    bad = publish.tests_text("failure", log)
    assert "FAILED" in bad and "3 failed, 9 passed" in bad
    assert "PASSED" in publish.tests_text("success", log)
    assert "FAILED" in publish.tests_text("", tmp_path / "missing")


# ------------------------------------------------------------- the workflow


def workflow() -> dict:
    return yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))


def test_the_workflow_has_a_hard_end_and_only_two_permissions():
    job = workflow()["jobs"]["update"]
    assert job["timeout-minutes"] == 70
    assert job["permissions"] == {"contents": "write", "pull-requests": "write"}
    assert workflow()["permissions"] == {}


def test_the_job_gets_the_keys_of_every_decision_model():
    """Jev was on the list, and the job skipped it without a word: its two secrets were
    saved on GitHub, but the workflow did not hand them over."""
    steps = workflow()["jobs"]["update"]["steps"]
    given = {name for step in steps for name in step.get("env", {})}
    needed = {name for known in DECISION_MODELS for name in NEEDS[known.provider]}

    assert needed <= given, f"not handed over: {sorted(needed - given)}"


def test_only_one_step_holds_the_keys_and_it_has_no_github_token():
    steps = workflow()["jobs"]["update"]["steps"]
    with_keys = [s for s in steps if "secrets." in str(s)]

    assert len(with_keys) == 1
    assert "GH_TOKEN" not in with_keys[0]["env"]
    assert not [n for n in with_keys[0]["env"] if "DATABASE" in n], "never needed"


def test_the_workflow_gives_the_key_of_every_provider():
    steps = workflow()["jobs"]["update"]["steps"]
    env = next(s for s in steps if "secrets." in str(s))["env"]
    from scripts.routing.free_lists import SOURCES

    assert {f"{s.provider}_API_KEY" for s in SOURCES} <= set(env)
    assert set(GOOGLE_KEYS) <= set(env), "the Gemini calls go to every key"


def test_the_workflow_reads_every_file_in_which_a_person_can_delete_a_line():
    steps = workflow()["jobs"]["update"]["steps"]
    text = next(s["run"] for s in steps if "own branch" in s.get("name", ""))
    data = [f for f in publish.FILES if not f.endswith(".py")]
    assert len(data) == 6
    # The shell reads the list as ONE line: a file without a backslash behind it would
    # end the list, and the next file would be run as a command.
    loop = text.replace("\\\n", " ").split("for file in")[1].split("\n")[0]
    assert set(loop.split()) == set(data)


def test_a_branch_with_a_missing_file_is_not_a_branch_with_deleted_lines(tmp_path):
    names = [f for f in job_files.FILES if not f.endswith(".py")]
    names.remove("model_history.json")
    offered = '{"offered": {"KILO zeta-9": 4}}'
    (tmp_path / "model_history.json").write_text(offered, encoding="utf-8")
    assert job_files.files_of_branch(tmp_path) is None
    for name in names:
        (tmp_path / name).write_text("", encoding="utf-8")
    branch = job_files.files_of_branch(tmp_path)
    main = Files(empty())
    assert job_files.remember_deleted(main, branch) == ["KILO zeta-9"]


def test_every_file_that_the_job_writes_is_committed_and_exists():
    assert len(publish.FILES) == len(job_files.FILES) == 8
    assert all((REPO / f).exists() for f in publish.FILES)


def test_equal_unknown_rows_are_one_line_and_other_rows_stay_alone():
    why = "not listed any more, but no call was refused: it stays"
    rows = [Row(NOT_KNOWN, f"M{i} (Kilo)", "KILO", why, "slow") for i in range(5)]
    rows += [Row(REMOVED, f"R{i} (Kilo)", "KILO", "gone") for i in range(2)]
    rows += [Row(NOT_KNOWN, "X (Groq)", "GROQ", why)]
    found = report.joined(rows)
    assert [r.model for r in found] == [
        "5 models",
        "R0 (Kilo)",
        "R1 (Kilo)",
        "X (Groq)",
    ]
    assert "M0, M1, M2, M3, M4" in found[0].reason and found[0].test == "slow"


def test_no_model_id_of_cloudflare_calls_a_person_on_github():
    text = report.pull_request_text(
        week(rows=[Row(REMOVED, "@cf/x/zeta (Cloudflare)", "CLOUDFLARE", "gone")]),
        ["- @cf/x/zeta (Cloudflare): 1 s -> 2 s"],
        ["  - new: @cf/x/zeta (Cloudflare)"],
        DAY,
    )
    assert "@" not in text and text.count("cf/x/zeta") == 3


def test_the_text_names_every_free_id_that_a_rule_leaves_out():
    """The user saw ten models on LiteRouter that no text of the job had named."""
    w = week()
    w.skipped = {
        "LITEROUTER": {"x-thinking:free": "it thinks as well"},
        "KILO": {"z-thinking": "it thinks as well", "@cf/tiny-1b": "too small"},
    }
    text = report.pull_request_text(w, [], [], DAY)
    assert "leaves out: 3" in text
    assert (
        "- **it thinks as well** (2): z-thinking (Kilo), x-thinking:free (LiteRouter)"
        in text
    )
    assert "@cf" not in text
    assert "leaves out" not in report.pull_request_text(week(), [], [], DAY)
