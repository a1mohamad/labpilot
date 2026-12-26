"""Whole weeks, one after the other, with fakes: what a person deletes stays deleted."""

from __future__ import annotations

import dataclasses
import json
import runpy

import pytest

from labpilot.llm.ratings import ALL
from labpilot.llm.registry import CHAIN, added, order, state
from scripts.routing import (
    compare_routes,
    daily_limits,
    decision_check,
    decisions,
    job_files,
    names,
    new_models,
    refused,
    report,
    scores,
    weekly,
    write_ratings,
)
from scripts.routing.calls import EMPTY, OK, provider_key
from scripts.routing.free_lists import SOURCES, Facts, Report
from tests.unit.routing.fakes import empty, result, tier

FIRST, SECOND, THIRD = "2026-12-26", "2027-01-02", "2027-01-09"


def lists(**new) -> list[Report]:
    """Every provider lists what we have, and these new ids too."""
    out = []
    for source in SOURCES:
        ours = {t.model for t in CHAIN if provider_key(t) == source.provider}
        ids = tuple(new.get(source.provider, ()))
        out.append(
            Report(
                source.provider,
                frozenset(ours | set(ids)),
                new=ids,
                facts=dict.fromkeys(ids, Facts(200_000, 60_000)),
                decisions=frozenset(new.get("DECISION", ()))
                if source.provider == "GOOGLE"
                else frozenset(),
            )
        )
    return out


def answers(bad=()):
    def ask(jobs):
        return {
            j.tier.name: [
                result(j.tier.name, EMPTY if j.tier.model in bad else OK, size)
                for size in j.sizes
            ]
            for j in jobs
        }

    return ask


def good_decisions(models, turn):
    kinds = [f"case {i + 1}" for i in range(len(decision_check.CASES))]
    return {m.name: [result(m.name, OK, k) for k in kinds] for m in models}


def run(files, reports, day=FIRST, bad=(), found=None):
    here = dataclasses.replace(files, refused=set(files.refused))
    gone = job_files.remember_deleted(here, None)
    return weekly.run_week(
        reports,
        here,
        day,
        ask=answers(bad),
        ask_decisions=good_decisions,
        found_scores=found,
        refused_now=gone,
    )


@pytest.fixture
def nothing(monkeypatch) -> job_files.Files:
    """No added model, no memory and a false key: nothing here depends on the files of
    this week or on the keys of this machine."""
    monkeypatch.setenv("GOOGLE_API_KEY", "test")
    monkeypatch.setattr(names, "load_strengths", lambda path=None: {})
    return job_files.Files(empty())


NEW = {"KILO": ("x/zeta-9:free",), "GOOGLE": ("gemini-zeta",)}


def ids(files):
    return {m.model for m in files.added}


def test_a_new_model_is_added_and_the_next_week_is_quiet(nothing):
    week = run(nothing, lists(**NEW))
    assert ids(week.files) == {"x/zeta-9:free", "gemini-zeta"}
    # In the next week the lists hold no NEW id: both are ours now.
    again = run(week.files, lists(), SECOND)
    assert ids(again.files) == ids(week.files)
    assert not again.news.added and not again.refused_now


@pytest.mark.parametrize("victim", ["x/zeta-9:free", "gemini-zeta"])
def test_a_deleted_model_is_remembered_until_a_person_allows_it(nothing, victim):
    files = run(nothing, lists(**NEW)).files
    provider = next(m.provider for m in files.added if m.model == victim)
    files.added = tuple(m for m in files.added if m.model != victim)  # the person

    for day in (SECOND, THIRD):  # offered again every week, never added
        week = run(files, lists(**{provider: (victim,)}), day)
        files = week.files
        assert victim not in ids(files)
        assert refused.model_key(provider, victim) in files.refused
    assert not week.refused_now, "said once"

    files.refused.clear()  # the person takes the line out of refused_models.txt
    week = run(files, lists(**{provider: (victim,)}), "2027-01-16")
    assert victim in ids(week.files)


def test_a_line_deleted_on_the_branch_counts_also_when_it_was_never_merged(nothing):
    branch = run(nothing, lists(**NEW)).files
    branch.added = ()
    main = job_files.Files(empty())
    gone = job_files.remember_deleted(main, branch)
    assert "KILO x/zeta-9:free" in gone and "GOOGLE gemini-zeta" in main.refused


def test_an_unmerged_pull_request_refuses_nothing(nothing):
    branch = run(nothing, lists(**NEW)).files
    main = job_files.Files(empty())
    assert job_files.remember_deleted(main, branch) == []


def test_a_model_that_is_on_main_is_not_refused_by_an_old_branch(nothing):
    main = run(nothing, lists(**NEW)).files
    branch = dataclasses.replace(main, added=())
    assert job_files.remember_deleted(main, branch) == []


def test_a_new_decision_model_is_added_and_a_deleted_one_stays_away(nothing):
    week = run(nothing, lists(DECISION=("zeta-decision",)))
    assert [d.model for d in week.files.decisions] == ["zeta-decision"]
    assert not week.news.added, "it is never a chat model"
    files = dataclasses.replace(week.files, decisions=())
    week = run(files, lists(DECISION=("zeta-decision",)), SECOND)
    assert not week.files.decisions
    assert "DECISION GOOGLE zeta-decision" in week.files.refused


# ------------------------------------------------------------ strengths


class Everyone(scores.Scores):
    """Says 5 for every model."""

    def __init__(self, version=scores.BORDERS_FOR):
        super().__init__(version)

    def strength_of(self, model_id, effort="high"):
        return 5 if self.usable else None


def test_a_guessed_strength_is_corrected_and_a_known_one_is_not(nothing):
    week = run(nothing, lists(), found=Everyone())
    low = {f for _, f, s, c in names.FAMILY if c == "low" and s != 5}
    corrected = {f for f in week.files.strengths if not f.startswith("Gemma 26B ")}
    assert corrected and corrected <= low
    assert week.strengths_changed
    again = run(week.files, lists(), SECOND, found=Everyone())
    assert not again.strengths_changed


def test_a_deleted_strength_stays_deleted_and_a_changed_one_stays_changed(nothing):
    files = run(nothing, lists(), found=Everyone()).files
    deleted, changed = list(files.strengths)[:2]
    del files.strengths[deleted]
    files.strengths[changed]["strength"] = 1
    week = run(files, lists(), SECOND, found=Everyone())
    assert deleted not in week.files.strengths
    assert refused.strength_key(deleted) in week.files.refused
    assert week.files.strengths[changed]["strength"] == 1


def test_a_new_version_of_the_index_moves_nothing_and_warns(nothing):
    week = run(nothing, lists(**NEW), found=Everyone("9.9"))
    assert not week.files.strengths
    assert any("new version" in w for w in week.decision.warnings)
    assert {a.model.strength for a in week.news.added} == {3}


def test_no_key_is_no_warning_and_a_broken_list_is_one():
    assert not weekly.score_warning(None, f"{scores.KEY} is not set")
    assert weekly.score_warning(None, "HTTP 500")


# ------------------------------------------------------------ the text


def test_an_added_model_is_one_row_with_everything_a_person_needs(nothing):
    week = run(nothing, lists(**NEW), found=Everyone())
    text = report.pull_request_text(week, [], [], FIRST)
    row = next(x for x in text.splitlines() if x.startswith("| x/zeta-9:free"))
    for part in ("Kilo", "5: based on Artificial Analysis", "200,000 in", "stated"):
        assert part in row
    assert "5 of 5" in row
    assert "added_models.jsonl" in text and "delete its line" in text
    assert "https://artificialanalysis.ai" in text and "did not make or endorse" in text


def test_the_credit_stands_only_where_their_data_was_used(nothing):
    text = report.pull_request_text(run(nothing, lists(**NEW)), [], [], FIRST)
    assert "endorse" not in text


def test_weak_and_failed_models_are_one_line_each(nothing):
    many = tuple(f"x/zeta-{i}" for i in range(6))
    weak = ("x/llama-3.3-70b-instruct", "x/qwen3-32b")
    week = run(nothing, lists(KILO=(*many, *weak)), bad=many)
    text = report.pull_request_text(week, [], [], FIRST)
    (too_weak,) = [x for x in text.splitlines() if x.startswith("| **TOO WEAK**")]
    assert "llama" in too_weak and "qwen3" in too_weak
    (failed,) = [x for x in text.splitlines() if "tested again next week" in x]
    assert all(m in failed for m in many)


def test_what_a_person_deleted_is_said_with_the_way_back(nothing):
    files = run(nothing, lists(**NEW)).files
    files.added = ()
    text = report.pull_request_text(run(files, lists(), SECOND), [], [], SECOND)
    assert "You deleted these" in text and "refused_models.txt" in text


# ------------------------------------------- the files that a week leaves


def test_the_files_of_a_big_week_fit_together(nothing, tmp_path, monkeypatch):
    """14 new models and a strength for every guess: every file can be read again, every
    tier has a rating, and deleting any added line leaves no broken route."""
    monkeypatch.setattr(weekly, "OUT", tmp_path)
    many = tuple(f"x/zeta-{i}:free" for i in range(12))
    week = run(nothing, lists(**{**NEW, "ROUTEWAY": many}), found=Everyone())
    result_ = weekly.write_out(week, FIRST)
    assert result_["change"]

    models = added.load(tmp_path / "added_models.jsonl")
    assert len(models) == 10 and models == week.files.added
    data = json.loads((tmp_path / "model_history.json").read_text(encoding="utf-8"))
    assert len([k for k in data["offered"] if "zeta" in k]) == 10

    for left in (models, models[:-1], models[1:], ()):
        chain, flaky, dead = order.chain_of(left, state.NOT_TRUSTED, state.DEAD)
        monkeypatch.setattr(order, "CHAIN", chain)
        scope = runpy.run_path(str(tmp_path / "ratings.py"))
        assert set(scope["ALL"]) == {t.name for t in chain}


def test_an_added_model_can_enter_a_route(nothing):
    week = run(nothing, lists(KILO=("x/zeta-9:free",)), found=Everyone())
    chain, flaky, dead = order.chain_of(week.files.added, state.NOT_TRUSTED, state.DEAD)
    table = write_ratings.rows(
        chain, set(dead), week.files.data, ALL, added=week.files.added, corrected={}
    )
    row = table["x/zeta-9:free (Kilo)"]
    assert (row.strength, row.seconds, row.scarce) == (5, 2.0, False)
    google = run(nothing, lists(GOOGLE=("gemini-zeta",))).files
    chain, _, dead = order.chain_of(google.added, state.NOT_TRUSTED, state.DEAD)
    table = write_ratings.rows(
        chain, set(dead), google.data, ALL, added=google.added, corrected={}
    )
    assert table["gemini-zeta (Google)"].scarce, "20 calls a day until we know more"
    before = compare_routes.first_models()
    compare_routes.changes(table, set(dead), set(state.NOT_TRUSTED), chain)
    assert compare_routes.first_models() == before


# -------------------------------------------- found in the review of pull request 4


def next_week(branch, reports, day):
    """A run from a main that knows nothing: no pull request was merged."""
    main = job_files.Files(empty())
    gone = job_files.remember_deleted(main, branch)
    return weekly.run_week(
        reports,
        main,
        day,
        ask=answers(),
        ask_decisions=good_decisions,
        refused_now=gone,
    )


def test_a_model_deleted_in_a_closed_pull_request_never_comes_back(nothing):
    branch = run(nothing, lists(**NEW)).files
    branch.added = ()  # the person deletes the lines and closes the pull request
    for day in (SECOND, THIRD, "2027-01-16"):
        week = next_week(branch, lists(**NEW), day)
        assert not week.files.added
        branch = week.files


def test_a_model_allowed_again_on_main_is_not_refused_by_the_branch(nothing):
    files = run(nothing, lists(**NEW)).files
    files.added = ()
    merged = run(files, lists(), SECOND).files  # refused, and this one was merged
    branch = dataclasses.replace(merged, refused=set(merged.refused))
    merged.refused.discard("KILO x/zeta-9:free")  # the person allows one
    gone = job_files.remember_deleted(merged, branch)
    assert not gone and merged.refused == {"GOOGLE gemini-zeta"}
    assert "x/zeta-9:free" in ids(run(merged, lists(**NEW), THIRD).files)


@pytest.mark.parametrize("table", ["DEAD", "NOT_TRUSTED"])
def test_a_model_added_again_is_not_dead_because_of_an_old_line(
    nothing, monkeypatch, tmp_path, table
):
    name = "x/zeta-9:free (Kilo)"
    monkeypatch.setitem(getattr(state, table), name, "2026-01-01: not listed")
    week = run(nothing, lists(KILO=("x/zeta-9:free",)))
    dead, flaky = weekly.states_after(week.decision)
    chain, not_trusted, known_dead = order.chain_of(week.files.added, flaky, dead)
    assert name in {t.name for t in chain}
    assert name not in (*not_trusted, *known_dead)

    text = job_files.STATE.read_text(encoding="utf-8")
    line = f'    "{name}": "2026-01-01: not listed",\n'
    head = f"{table}: dict[str, str] = {{\n"
    old = text.replace(head, head + line)
    assert name in old and name not in decisions.new_state(old, week.decision)


def test_a_family_gets_one_number_also_when_its_tiers_differ(nothing):
    class Two(Everyone):
        def strength_of(self, model_id, effort="high"):
            return {"zeta-a": 5, "zeta-b": 3}.get(model_id)

    kilo = {"key": "KILO_API_KEY"}
    chain = [
        tier("GLM-5.2 cheap (Kilo)", model="zeta-b", **kilo),
        tier("GLM-5.2 (Kilo)", model="zeta-a", **kilo),
    ]
    week = report.Week(decisions.Decision(), nothing)
    for tiers, rows in ((chain, 1), (chain[::-1], 0)):  # the order of CHAIN can change
        week.decision = decisions.Decision()
        weekly.correct_strengths(week, Two(), tiers, (), FIRST)
        assert len(week.decision.rows) == rows
        assert week.files.strengths["GLM-5.2"]["strength"] == 5


def test_a_guessed_size_is_corrected_in_the_next_week_and_said(nothing):
    """The list of the first week states no size, the one of the second week does."""
    new = "deepseek-flash-latest"
    first = lists(LITEROUTER=(new,))
    first = [dataclasses.replace(r, facts={}) for r in first]
    week = run(nothing, first)
    assert [m.limits for m in week.files.added] == [new_models.SAFE_GUESS]
    assert not week.limits_changed

    relative = {"deepseek-v4.1-flash:free": Facts(900_000, 90_000)}
    second = [
        dataclasses.replace(
            r,
            ids=r.ids | {new},
            facts=relative,
            skipped={"zeta-1b": "too small"},
        )
        if r.provider == "LITEROUTER"
        else r
        for r in lists()
    ]
    again = run(week.files, second, SECOND)
    (line,) = again.files.added
    assert (line.context_window, line.max_output_tokens) == (900_000, 90_000)
    assert weekly.has_change(again, {}, {})
    text = report.pull_request_text(again, [], [], SECOND)
    assert "| **LIMITS** | deepseek-flash-latest (LiteRouter) |" in text
    assert "32,768 to 900,000 tokens in, 8,192 to 90,000 out" in text
    assert "zeta-1b (LiteRouter)" in text

    third = run(again.files, second, THIRD)
    assert not third.limits_changed


def test_the_stated_limits_enter_the_memory_and_the_text(nothing):
    ours = next(t.model for t in CHAIN if provider_key(t) == "LITEROUTER")

    def today(calls):
        facts = {ours: Facts(calls_a_day=calls)}
        return [
            dataclasses.replace(r, facts=facts) if r.provider == "LITEROUTER" else r
            for r in lists()
        ]

    week = run(nothing, today(100))
    assert week.files.data["daily"] == {f"LITEROUTER {ours}": 100}
    again = run(week.files, today(daily_limits.NO_LIMIT), SECOND)
    text = report.pull_request_text(again, [], [], SECOND)
    assert f"calls a day, 100 to no limit: {ours}" in text
    third = run(again.files, today(daily_limits.NO_LIMIT), THIRD)
    assert "calls a day" not in report.pull_request_text(third, [], [], THIRD)
