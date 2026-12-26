"""One bad evening must not move a model, and one call must not move a speed."""

from __future__ import annotations

import runpy
from dataclasses import replace

import pytest

from labpilot.llm.ratings import ALL, RATINGS, Rating
from labpilot.llm.registry import CHAIN, KNOWN_DEAD
from labpilot.llm.registry.added import AddedModel
from scripts.routing import history as H
from scripts.routing import write_ratings as W
from scripts.routing.calls import ACCOUNT, BROKEN, EMPTY, FULL, QUOTA, UNKNOWN
from tests.unit.routing.fakes import empty, result, tier


def sitting(day: int, good: int, bad: int = 0, seconds: float = 2.0) -> dict:
    sizes = [*FULL][: good + bad]
    values = [seconds] * good + [None] * bad
    return {"day": f"2026-12-{day:02}", "calls": dict(zip(sizes, values, strict=True))}


def past(*sittings) -> dict:
    return {**empty(), "sittings": {"A": list(sittings)}}


def test_one_bad_sitting_never_moves_a_trusted_model():
    assert H.trust(past(sitting(1, 1), sitting(8, 1), sitting(15, 0, 2)), "A", True)


def test_two_bad_sittings_of_three_do():
    data = past(sitting(1, 0, 2), sitting(8, 1), sitting(15, 1, 2))
    assert not H.trust(data, "A", True)


def test_a_strong_gemini_model_loses_its_trust_after_three_bad_sittings_of_four():
    bad = [sitting(d, 1, 4) for d in (1, 8, 15)]
    good = sitting(22, 5)

    assert H.trust(past(*bad[:2], good), "A", True, strong=True)
    assert not H.trust(past(*bad, good), "A", True, strong=True)
    assert not H.trust(past(*bad[:2]), "A", True), "the others: 2 of 3"


def test_a_model_that_lost_its_trust_needs_two_full_good_sittings():
    assert not H.trust(past(sitting(1, 5)), "A", False)
    assert not H.trust(past(sitting(1, 1), sitting(8, 1), sitting(15, 1)), "A", False)
    assert H.trust(past(sitting(1, 5), sitting(8, 4, 1)), "A", False)


@pytest.mark.parametrize(
    "good, bad, says",
    [
        (5, 0, True),
        (4, 1, True),
        (3, 2, False),
        (4, 0, True),
        (3, 1, True),
        (2, 2, False),
        (3, 0, True),
        (2, 1, True),
        (1, 2, False),
        (2, 0, True),
        (1, 1, None),
        (0, 2, False),
        (1, 0, True),
        (0, 1, None),
    ],
)
def test_what_a_sitting_of_every_size_says(good, bad, says):
    """D194: a lost call (quota, connection) must not make one bad call a bad week."""
    assert H.verdict(sitting(1, good, bad)) is says


def test_a_sitting_that_decides_nothing_is_not_one_of_the_three():
    nothing = sitting(15, 1, 1)
    twice = past(sitting(1, 0, 2), sitting(8, 0, 2), nothing, sitting(22, 1, 1))
    assert not H.trust(twice, "A", True)
    assert H.trust(past(sitting(1, 0, 2), nothing), "A", True)
    assert H.trust(past(sitting(1, 5), nothing, sitting(22, 4, 1)), "A", False)


def test_a_model_that_lost_its_trust_still_needs_four_good_calls():
    assert not H.trust(past(sitting(1, 3, 1), sitting(8, 3, 1)), "A", False)
    assert H.trust(past(sitting(1, 4), sitting(8, 4)), "A", False)


def test_calls_that_say_nothing_about_the_model_leave_no_sitting():
    results = [result("A", k) for k in (BROKEN, QUOTA, ACCOUNT, UNKNOWN)]
    assert H.add_sitting(empty(), "A", "2026-12-23", results) == empty()


def test_a_failed_call_is_kept_and_only_four_sittings_stay():
    data = empty()
    for day in ("2026-11-24", "2026-12-01", "2026-12-08", "2026-12-15", "2026-12-22"):
        data = H.add_sitting(data, "A", day, [result("A", EMPTY)])
    assert [s["day"][-2:] for s in data["sittings"]["A"]] == ["01", "08", "15", "22"]
    assert data["sittings"]["A"][0]["calls"] == {"100": None}


def test_the_history_reads_back_what_it_wrote(tmp_path):
    data = {
        **past(sitting(1, 4, 1)),
        "seen": {"kilo": ["a", "b"]},
        "offered": {"KILO a:free": 4, "KILO b": 3},
    }
    H.save(data, tmp_path / "h.json")
    assert H.load(tmp_path / "h.json") == data


def test_the_branch_of_the_job_gives_its_sittings_and_not_what_nobody_read():
    main = {**past(sitting(1, 1)), "seen": {"kilo": ["old"]}}
    branch = {**past(sitting(1, 1), sitting(8, 1)), "seen": {"kilo": ["old", "new"]}}
    both = H.merge(main, branch)

    assert len(both["sittings"]["A"]) == 2
    assert both["seen"] == {"kilo": ["old"]}


OLD = Rating("F", "kilo", 3, "low", 4.0, 5.0, 1.0, 100, False, 0.1)


def test_fewer_than_three_good_calls_do_not_move_a_speed():
    data = past(sitting(1, 1, seconds=50.0), sitting(8, 1, seconds=50.0))
    assert W.measured(data, "A", OLD) == (4.0, 5.0, 1.0)


def test_a_speed_moves_when_it_is_clearly_another_one():
    assert W.measured(past(sitting(1, 5, seconds=9.0)), "A", OLD)[0] == 9.0
    assert W.measured(past(sitting(1, 5, seconds=5.5)), "A", OLD)[0] == 4.0


def test_a_model_without_calls_keeps_its_row():
    assert W.measured(empty(), "A", OLD) == (4.0, 5.0, 1.0)


def test_a_model_that_was_never_measured_takes_the_first_call_it_gets():
    assert W.measured(past(sitting(1, 1, seconds=9.8)), "A", None) == (9.8, 9.8, 1.0)
    assert W.measured(empty(), "A", None) == W.NEVER_MEASURED


def row(seconds, family="F", provider="kilo", valid=1.0) -> Rating:
    return Rating(
        family, provider, 5, "high", seconds, 2 * seconds, valid, 100, False, 0.1
    )


TABLE = {
    "new": row(2.0),
    "a": row(3.0),
    "b": row(4.0),
    "c": row(9.0),
    "another family": row(50.0, family="G"),
    "another provider": row(60.0, provider="groq"),
    "dead": row(70.0),
    "never measured": Rating("F", "kilo", 5, "high", *W.NEVER_MEASURED, 9, False, 0.1),
}


def test_a_new_id_starts_with_the_usual_speed_of_its_model():
    """The middle of its sisters on the same provider: one lucky test is no proof."""
    out = W.not_too_quick(TABLE, {"new"}, {"dead"})
    assert (out["new"].seconds, out["new"].big_seconds) == (4.0, 8.0)
    assert {n: r for n, r in out.items() if n != "new"} == {
        n: r for n, r in TABLE.items() if n != "new"
    }


def test_a_new_id_that_is_slower_or_alone_keeps_its_own_speed():
    slow = {**TABLE, "new": row(20.0)}
    assert W.not_too_quick(slow, {"new"}, {"dead"}) == slow
    alone = {"new": row(2.0), "another family": TABLE["another family"]}
    assert W.not_too_quick(alone, {"new"}, set()) == alone
    # Two new ids of one model prove nothing for each other.
    pair = {"new": row(2.0), "new too": row(5.0)}
    assert W.not_too_quick(pair, set(pair), set()) == pair


def test_after_three_weekly_tests_the_own_speed_counts():
    model = AddedModel(
        "KILO", "f-2:free", "F", 5, "high", "x", 9_000, 900, "stated", "2026-12-26"
    )
    old = tier("GLM-5 (Kilo)", model="glm-5")
    family = W.rows([old], set(), empty(), {})[old.name].family
    model = replace(model, family=family)
    chain = [tier(model.name, model=model.model), old]
    known = {old.name: replace(row(6.0), family=family)}

    def seconds(weeks: int) -> float:
        tests = [sitting(d, 5, seconds=2.0) for d in range(1, weeks + 1)]
        data = {**empty(), "sittings": {model.name: tests}}
        return W.rows(chain, set(), data, known, added=[model])[model.name].seconds

    assert [seconds(n) for n in (1, 2, 3)] == [6.0, 6.0, 2.0]


def test_two_accounts_without_a_pool_name_do_not_share_their_calls():
    """Groq and Cloudflare name no pool: they were counted as one until 2026-12-23."""
    names = {
        "GPT-OSS 120B (Groq)": "GROQ_API_KEY",
        "GPT-OSS 120B": "CLOUDFLARE_API_KEY",
    }
    chain = [tier(name, key=key) for name, key in names.items()]
    table = W.rows(chain, set(), empty(), {})
    assert [row.per_day for row in table.values()] == [1000, 40]


def test_every_tier_has_a_row_and_only_the_live_ones_are_in_the_routes():
    assert set(ALL) == {t.name for t in CHAIN}
    assert set(RATINGS) == set(ALL) - set(KNOWN_DEAD)


def test_the_file_that_the_script_writes_is_the_table_it_computed(tmp_path):
    table = {name: row for name, row in ALL.items() if " (key " not in name}
    W.write(tmp_path / "ratings.py", table)
    written = runpy.run_path(str(tmp_path / "ratings.py"))["ALL"]
    assert {n: repr(r) for n, r in written.items()} == {
        n: repr(r) for n, r in ALL.items()
    }


def test_the_ratings_file_has_the_form_that_the_script_writes():
    """The weekly job writes the whole file again. When the form changes only in the
    script, the other tests see the new form first in the pull request of the job."""
    text = (W.LLM / "ratings.py").read_text(encoding="utf-8")
    assert text.startswith(W.HEAD) and text.endswith(W.FOOT)
