"""What the weekly job may change, and what it must leave alone."""

from __future__ import annotations

import runpy

import pytest

from labpilot.llm.registry import CHAIN, GOOGLE_KEYS, KNOWN_DEAD
from scripts.routing import decisions as D
from scripts.routing.calls import (
    ACCOUNT,
    BROKEN,
    EMPTY,
    FULL,
    OK,
    QUOTA,
    REFUSED,
    SLOW,
    UNKNOWN,
)
from scripts.routing.speed_check import SCARCE, is_scarce
from scripts.routing.weekly import STATE
from tests.unit.routing.fakes import empty, report, result, tier

DAY = "2026-12-23"
# names that family_of knows
SIX = [
    tier(f"{name} (Kilo)")
    for name in (
        "Nemotron 3 Ultra",
        "North Mini Code",
        "GLM-5.2",
        "Laguna S 2.1",
        "Inkling Small",
        "Step 3.7 Flash",
    )
]
FIRST, SECOND, THIRD = (t.name for t in SIX[:3])


def decide(reports, results, dead=(), not_trusted=(), data=None, chain=SIX):
    return D.decide(reports, results, chain, dead, not_trusted, data or empty(), DAY)


def labels(decision):
    return [(r.label, r.model) for r in decision.rows]


def test_a_model_is_removed_when_it_is_not_listed_and_a_call_is_refused():
    out = decide([report(gone=(FIRST,))], {FIRST: [result(FIRST, REFUSED)]})
    assert list(out.to_dead) == [FIRST]
    assert labels(out) == [(D.REMOVED, FIRST)]


@pytest.mark.parametrize("kind", [OK, BROKEN, QUOTA, ACCOUNT, UNKNOWN, SLOW, EMPTY])
def test_not_listed_alone_removes_nothing(kind):
    out = decide([report(gone=(FIRST,))], {FIRST: [result(FIRST, kind)]})
    assert not out.to_dead
    assert (D.NOT_KNOWN, FIRST) in labels(out)


def test_a_refused_call_alone_removes_nothing():
    out = decide([report()], {FIRST: [result(FIRST, REFUSED)]})
    assert not out.to_dead


def test_an_unknown_list_is_not_gone():
    results = {t.name: [result(t.name, REFUSED)] for t in SIX}
    out = decide([report(ids=None, why="no connection")], results)

    assert not out.changes_state and not out.new_ids
    assert [r.label for r in out.rows] == [D.NOT_KNOWN]


def test_more_than_a_third_at_once_changes_nothing_and_warns():
    gone = (FIRST, SECOND, THIRD)
    out = decide([report(gone=gone)], {n: [result(n, REFUSED)] for n in gone})

    assert not out.to_dead
    assert len(out.warnings) == 1 and "more than a third" in out.warnings[0]


def test_a_third_is_not_too_many():
    gone = (FIRST, SECOND)  # 2 of 6
    out = decide([report(gone=gone)], {n: [result(n, REFUSED)] for n in gone})
    assert set(out.to_dead) == set(gone)


def test_a_provider_with_one_model_can_lose_it():
    out = decide(
        [report(gone=(FIRST,))], {FIRST: [result(FIRST, REFUSED)]}, chain=SIX[:1]
    )
    assert list(out.to_dead) == [FIRST]


def test_a_refused_account_warns_and_removes_nothing():
    found = {FIRST: [result(FIRST, ACCOUNT, why="Account verification required")]}
    out = decide([report(gone=(FIRST,))], found)

    assert not out.to_dead
    assert "Account verification required" in out.warnings[0]


def test_a_dead_or_new_model_is_trusted_at_once_after_four_good_calls_of_five():
    good = [result(FIRST, OK, size) for size in FULL[:4]]
    out = decide(
        [report(back=(FIRST,))], {FIRST: [*good, result(FIRST, EMPTY)]}, dead=(FIRST,)
    )
    assert out.to_live == [FIRST] and not out.to_not_trusted
    assert out.changes_state
    assert labels(out) == [(D.BACK, FIRST)]


def test_three_good_calls_of_five_are_not_enough():
    found = [result(FIRST, OK, s) for s in FULL[:3]]
    found += [result(FIRST, SLOW, s) for s in FULL[3:]]
    out = decide([report(back=(FIRST,))], {FIRST: found}, dead=(FIRST,))
    assert not out.changes_state


def test_a_dead_model_that_fails_its_test_stays_dead():
    out = decide(
        [report(back=(FIRST,))],
        {FIRST: [result(FIRST), result(FIRST, EMPTY)]},
        (FIRST,),
    )
    assert not out.changes_state


def test_dead_models_that_could_not_be_tested_are_one_line():
    names = (FIRST, SECOND, THIRD)
    out = decide(
        [report(back=names)], {n: [result(n, UNKNOWN)] for n in names}, dead=names
    )
    assert not out.changes_state
    assert [r.model for r in out.rows] == ["3 dead models"]


def test_one_bad_week_never_moves_an_old_model():
    bad = {FIRST: [result(FIRST, SLOW, "100"), result(FIRST, SLOW, "200")]}
    out = decide([report()], bad)
    assert not out.changes_state


def test_a_second_bad_week_makes_it_not_trusted():
    week = {"day": "2026-12-16", "calls": {"100": None, "200": None}}
    data = {"sittings": {FIRST: [week]}, "seen": {}}
    twice = [result(FIRST, SLOW), result(FIRST, SLOW, "200")]
    out = decide([report()], {FIRST: twice}, data=data)
    assert list(out.to_not_trusted) == [FIRST]

    # one bad call alone (the others were lost) says nothing (D194)
    out = decide([report()], {FIRST: [result(FIRST, SLOW)]}, data=data)
    assert not out.to_not_trusted


def test_the_job_gives_a_strong_gemini_model_one_more_bad_week():
    chain = [tier("Gemini Helium", key="GOOGLE_API_KEY", model="gemini-helium")]
    bad = {"calls": {"100": None, "200": None}}

    def after(*days):
        weeks = {"Gemini Helium": [{"day": d, **bad} for d in days]}
        data = {"sittings": weeks, "seen": {}}
        found = {"Gemini Helium": [result("Gemini Helium", SLOW, s) for s in FULL]}
        return D.decide([], found, chain, (), (), data, DAY, is_scarce=is_scarce)

    assert not after("2026-12-16").to_not_trusted
    assert list(after("2026-12-09", "2026-12-16").to_not_trusted) == ["Gemini Helium"]


def test_a_second_good_sitting_makes_a_new_model_trusted():
    week = {"day": "2026-12-16", "calls": dict.fromkeys(FULL, 2.0)}
    data = {"sittings": {FIRST: [week]}, "seen": {}}
    found = {FIRST: [result(FIRST, OK, size) for size in FULL]}
    out = decide([report()], found, not_trusted=(FIRST,), data=data)
    assert out.to_trusted == [FIRST]


def test_a_new_id_is_only_shown_once_and_never_added():
    out = decide([report(new=("zeta-9:free",))], {})
    row = out.rows[0]

    assert row.label == D.NEW and "artificialanalysis.ai" in row.reason
    assert "unknown name" in row.reason
    assert not out.changes_state and out.new_ids

    again = decide([report(new=("zeta-9:free",))], {}, data=out.data)
    assert not again.rows and not again.new_ids


def test_an_unknown_name_is_shown_and_tested_before_the_known_ones():
    known = tuple(f"x/{n}" for n in ("glm-5", "glm-5.1", "glm-5.2", "hy3", "hy4"))
    reports = [report("KILO", new=(*known, "zeta-9"))]
    jobs = [j.tier.model for j in planned(reports, SIX, ()) if "new:" in j.tier.name]

    assert jobs[0] == "zeta-9" and len(jobs) == D.NEW_PER_PROVIDER
    assert decide(reports, {}).rows[0].model == "zeta-9"


def test_the_same_new_id_at_two_providers_has_two_tests():
    chain = [tier("A"), tier("B", key="OPENROUTER_API_KEY")]
    reports = [report("KILO", new=("z:free",)), report("OPENROUTER", new=("z:free",))]
    jobs = planned(reports, chain, ())
    names = [j.tier.name for j in jobs if j.tier.model == "z:free"]
    assert len(set(names)) == 2

    found = {names[0]: [result(names[0])], names[1]: [result(names[1], QUOTA)]}
    rows = decide(reports, found, chain=chain).rows
    assert ["good" in r.test for r in rows] == [True, False]


def test_a_quiet_week_says_nothing():
    out = decide([report()], {t.name: [result(t.name)] for t in SIX})
    assert not (out.rows or out.warnings or out.changes_state or out.new_ids)


# --------------------------------------------------------------- what is called


def planned(reports, chain=CHAIN, dead=KNOWN_DEAD, not_trusted=(), data=None):
    return D.plan(
        reports, chain, dead, not_trusted, data or empty(), is_scarce=is_scarce
    )


def google_jobs(turn=0):
    jobs = D.plan([], CHAIN, KNOWN_DEAD, (), empty(), is_scarce=is_scarce, turn=turn)
    return [j for j in jobs if j.tier.api_key_env.startswith("GOOGLE")]


def test_a_strong_gemini_model_gets_five_calls_on_five_different_keys():
    """D192: 20 calls a day for each key, so the test takes at most one of them."""
    strong = [j for j in google_jobs() if is_scarce(j.tier)]

    assert {j.tier.model for j in strong} == set(SCARCE)
    for job in strong:
        asked = [job.on(call).api_key_env for call in range(len(job.sizes))]
        assert len(job.sizes) == len(FULL) == 5
        assert len(set(asked)) == 5, asked
        assert {job.on(call).model for call in range(5)} == {job.tier.model}
        assert job.patient


def test_every_google_key_is_asked_by_the_job_of_one_week():
    asked = {
        job.on(call).api_key_env
        for job in google_jobs(turn=3)
        for call in range(len(job.sizes))
    }
    assert asked == set(GOOGLE_KEYS)


def test_the_key_that_is_left_out_is_another_one_next_week():
    def left_out(turn):
        job = next(j for j in google_jobs(turn) if j.tier.model == "gemini-helium")
        return set(GOOGLE_KEYS) - {job.on(call).api_key_env for call in range(5)}

    assert len(set().union(*(left_out(week) for week in range(6)))) == 6


def test_a_provider_with_one_account_spreads_nothing():
    jobs = D.plan([], CHAIN, KNOWN_DEAD, (), empty(), is_scarce=is_scarce)
    others = [j for j in jobs if not j.tier.api_key_env.startswith("GOOGLE")]
    assert others and not any(j.keys for j in others)


def test_one_refused_google_key_is_a_warning_and_removes_nothing():
    chain = [tier("Gemini Helium", key="GOOGLE_API_KEY")]
    bad = result("Gemini Helium", ACCOUNT, why="Gemini Helium (key 5) HTTP 403")
    found = {"Gemini Helium": [result("Gemini Helium"), bad]}
    out = decide([report("GOOGLE")], found, chain=chain)

    assert "one of our keys" in out.warnings[0] and "(key 5)" in out.warnings[0]
    assert not out.changes_state


def test_the_other_google_keys_have_no_job_of_their_own():
    assert not [j for j in planned([]) if " (key " in j.tier.name]


def test_bazaarlink_gets_one_short_call_for_a_model():
    jobs = [j for j in planned([]) if j.tier.api_key_env.startswith("BAZAAR")]
    assert jobs and all(len(j.sizes) == 1 and not j.if_bad for j in jobs)


def test_the_dead_are_called_only_when_they_are_listed_again():
    dead = (FIRST, SECOND)
    jobs = planned([report(back=(FIRST,))], SIX, dead)
    names = [j.tier.name for j in jobs]
    assert FIRST in names and SECOND not in names


def test_the_model_that_waits_longest_comes_first():
    data = empty()
    data["sittings"] = {
        t.name: [{"day": f"2026-12-0{9 - i}", "calls": {}}] for i, t in enumerate(SIX)
    }
    names = [j.tier.name for j in planned([], SIX, (), data=data)]
    assert names == [t.name for t in reversed(SIX)]


def test_a_new_id_without_a_price_gets_no_test_call():
    jobs = planned([report("KILO", new=("zeta:free",), priced=False)], SIX, ())
    assert not [j for j in jobs if j.tier.name.startswith("new:")]


# -------------------------------------------------------------------- state.py


def tables(text, tmp_path):
    (tmp_path / "state.py").write_text(text, encoding="utf-8")
    found = runpy.run_path(str(tmp_path / "state.py"))
    return found["DEAD"], found["NOT_TRUSTED"]


def test_the_new_state_file_moves_only_the_named_models(tmp_path):
    text = STATE.read_text(encoding="utf-8")
    dead, flaky = tables(text, tmp_path)
    (back, live), trusted = list(dead)[:2], next(iter(flaky))
    decision = D.Decision(
        to_dead={"New Dead": "why"},
        to_not_trusted={back: "back"},
        to_trusted=[trusted],
        to_live=[live],
    )
    dead_now, flaky_now = tables(D.new_state(text, decision), tmp_path)

    assert dead_now == {k: v for k, v in dead.items() if k not in (back, live)} | {
        "New Dead": "why"
    }
    assert flaky_now == {k: v for k, v in flaky.items() if k != trusted} | {
        back: "back"
    }


@pytest.mark.parametrize("bad", ['a", "b": "c', "two\nlines", "back\\slash"])
def test_no_strange_text_is_written_into_python_code(bad):
    with pytest.raises(ValueError):
        D.new_state(STATE.read_text(encoding="utf-8"), D.Decision(to_dead={"A": bad}))
