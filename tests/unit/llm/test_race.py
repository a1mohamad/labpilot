"""D130: a late call gets help, a failed tier rests, and nothing waits for it."""

import threading
import time

import pytest

from labpilot.llm import _health, _pacing
from labpilot.llm._stream import cancel_token
from labpilot.llm.chain import LLMClient
from labpilot.llm.contracts import LLMResult
from labpilot.llm.errors import AllFreeTiersExhausted, LLMError


class Tier:
    """Answers after `seconds`, or raises, and ends at once when it is cancelled."""

    def __init__(self, name, *, seconds=0.0, error=None, key=None, model=None, **kw):
        self.name = name
        self.tier = 1
        self.api_key_env = key or f"KEY_{name}"
        self.model = model or name
        self.max_concurrent = kw.get("max_concurrent")
        self.seconds, self.error = seconds, error
        self.calls = 0
        self.cancelled = threading.Event()

    @property
    def pool(self):
        return f"{self.api_key_env}:{self.model}"

    def complete(self, prompt, *, max_tokens=1024, tool=None):
        self.calls += 1
        token = cancel_token.get()
        end = time.monotonic() + self.seconds
        while time.monotonic() < end:
            if token.done:
                self.cancelled.set()
                raise LLMError("cancelled", retryable=False)
            time.sleep(0.005)
        if self.error is not None:
            raise self.error
        return LLMResult(text=self.name, model=self.model, tier=self.tier)


def ask(*tiers, **kw):
    kw.setdefault("hedge_after", 0.1)
    kw.setdefault("retry_delays", ())
    return LLMClient(chain=tiers, **kw).generate("hello")


def test_a_late_call_gets_a_second_tier_beside_it_and_the_first_answer_wins():
    slow, fast = Tier("slow", seconds=5), Tier("fast")
    started = time.monotonic()

    assert ask(slow, fast).text == "fast"

    assert time.monotonic() - started < 2
    assert slow.cancelled.wait(2)  # the loser is ended, not left to write on


def test_a_call_in_time_gets_no_help():
    first, second = Tier("first", seconds=0.02), Tier("second")

    assert ask(first, second, hedge_after=1.0).text == "first"
    assert second.calls == 0


def test_with_no_hedge_a_slow_call_is_waited_for():
    slow, fast = Tier("slow", seconds=0.3), Tier("fast")

    assert ask(slow, fast, hedge_after=None).text == "slow"
    assert fast.calls == 0


def test_the_first_call_still_wins_when_it_ends_first():
    first, helper = Tier("first", seconds=0.3), Tier("helper", seconds=5)

    assert ask(first, helper).text == "first"
    assert helper.cancelled.wait(2)


def test_help_is_never_the_same_model_or_the_same_account():
    slow = Tier("slow", seconds=5, key="K1", model="m")
    twin = Tier("twin", key="K2", model="m")
    sibling = Tier("sibling", key="K1", model="n")
    other = Tier("other")

    assert ask(slow, twin, sibling, other).text == "other"
    assert (twin.calls, sibling.calls) == (0, 0)


def test_at_most_three_calls_are_open_at_once():
    tiers = [Tier(str(n), seconds=1.0) for n in range(5)]

    ask(*tiers)

    assert [t.calls for t in tiers] == [1, 1, 1, 0, 0]


def test_a_tier_that_was_resting_is_asked_again_in_the_same_call_when_it_is_free(
    monkeypatch,
):
    monkeypatch.setattr("labpilot.llm._race.LOOK_AGAIN", 0.05)
    best, slow = Tier("best"), Tier("slow", seconds=5)
    _health.rest("best", (0.3, 0.3))

    assert ask(best, slow).text == "best"


def test_a_failed_helper_is_followed_by_another_one():
    slow = Tier("slow", seconds=5)
    broken = Tier("broken", error=LLMError("x", status=404))
    good = Tier("good")

    assert ask(slow, broken, good).text == "good"


def test_a_rejected_answer_does_not_end_the_race():
    wrong, right = Tier("wrong"), Tier("right")
    client = LLMClient(chain=(wrong, right), retry_delays=())

    result = client.generate(
        "hi", problem_with=lambda r: "no" if r.text == "wrong" else None
    )

    assert result.text == "right"


def test_a_spent_tier_is_not_asked_again_by_the_next_call():
    spent = Tier("spent", error=LLMError("x", status=429, retry_after=3600.0))
    good = Tier("good")

    ask(spent, good)
    result = ask(spent, good)

    assert spent.calls == 1
    assert "exhausted" in result.attempts[0].error


def test_a_resting_tier_is_the_last_resort_of_a_call_that_has_nothing_else():
    only = Tier("only")
    _health.rest("only", (30.0, 30.0))

    assert ask(only).text == "only"


def test_a_spent_quota_is_not_even_the_last_resort():
    only = Tier("only")
    _health.rest(only.pool, (3600.0, 3600.0))

    with pytest.raises(AllFreeTiersExhausted):
        ask(only)
    assert only.calls == 0


def test_a_busy_tier_is_asked_after_all_when_nothing_else_answers():
    busy = Tier("busy", max_concurrent=1)
    broken = Tier("broken", seconds=0.2, error=LLMError("x", status=404))
    _pacing.enter("KEY_busy", concurrent=1, gap=0.0, max_wait=0.0)
    threading.Timer(
        0.1, lambda: _pacing.leave("KEY_busy", concurrent=1, quiet=0.0)
    ).start()

    assert ask(busy, broken, hedge_after=None).text == "busy"


def silent_tier(name, **kw):
    error = LLMError("no piece", retryable=False, slow=True)
    return Tier(name, model="m", error=error, **kw)


def test_after_a_silent_key_the_next_account_of_the_model_gets_one_chance():
    """Five healthy keys were passed over for one silent one, and slow models took 100
    seconds (M133)."""
    silent, twin, other = silent_tier("silent"), Tier("twin", model="m"), Tier("other")

    assert ask(silent, twin, other).text == "twin"
    assert other.calls == 0


def test_after_two_silent_keys_every_other_model_is_asked_first():
    first, second = silent_tier("first"), silent_tier("second")
    third, other = Tier("third", model="m"), Tier("other")

    assert ask(first, second, third, other).text == "other"
    assert (second.calls, third.calls) == (1, 0)


def test_the_same_account_gets_no_chance_after_a_silence():
    silent = silent_tier("silent", key="ONE")
    sister, other = Tier("sister", model="m", key="ONE"), Tier("other")

    assert ask(silent, sister, other).text == "other"
    assert sister.calls == 0


def test_a_cut_call_rests_its_tier_and_the_walk_goes_on():
    stuck, good = Tier("stuck", seconds=5), Tier("good")

    assert ask(stuck, good, hedge_after=None, call_stop=0.1).text == "good"
    assert _health.left("stuck") > 0


def test_the_budget_ends_a_generate_with_every_call_open():
    slow, slower = Tier("slow", seconds=5), Tier("slower", seconds=5)
    started = time.monotonic()

    with pytest.raises(AllFreeTiersExhausted):
        ask(slow, slower, total_budget=0.3)

    assert time.monotonic() - started < 2
    assert slow.cancelled.wait(2)
    assert slower.cancelled.wait(2)


def test_a_loser_frees_the_one_slot_of_its_account():
    slow, fast = Tier("slow", seconds=5, max_concurrent=1), Tier("fast")

    ask(slow, fast)

    assert slow.cancelled.wait(2)
    time.sleep(0.05)
    reason, _ = _pacing.enter("KEY_slow", concurrent=1, gap=0.0, max_wait=0.0)
    assert reason is None


def test_a_bug_in_a_provider_does_not_hang_the_call():
    broken, good = Tier("broken", error=ValueError("bug")), Tier("good")

    assert ask(broken, good, hedge_after=None, call_stop=None).text == "good"


# ---- the rescue: a quick model when a call is nearly out of time


def rescued(*tiers, by, budget=0.5, before=0.3, **kw):
    kw.setdefault("hedge_after", None)
    return ask(*tiers, rescue=by, rescue_seconds=before, total_budget=budget, **kw)


def test_a_quick_model_answers_when_the_strong_one_runs_out_of_time():
    strong, quick = Tier("strong", seconds=5), Tier("quick")
    assert rescued(strong, by=(quick,)).text == "quick"
    assert strong.cancelled.wait(2)


def test_a_strong_model_that_is_in_time_needs_no_rescue():
    strong, quick = Tier("strong", seconds=0.05), Tier("quick")
    assert rescued(strong, by=(quick,)).text == "strong"
    assert quick.calls == 0


def test_the_rescue_comes_also_when_three_calls_are_open():
    slow = [Tier(str(n), seconds=5) for n in range(3)]
    quick = Tier("quick")
    found = rescued(*slow, by=(quick,), hedge_after=0.02, budget=0.8)
    assert found.text == "quick" and [t.calls for t in slow] == [1, 1, 1]


def test_a_quick_model_that_writes_already_is_not_started_twice():
    first = Tier("first", seconds=0.35, model="quick")
    twin = Tier("twin", model="quick")
    assert rescued(first, by=(twin,)).text == "first"
    assert twin.calls == 0


def test_a_spent_key_of_the_quick_model_is_followed_by_its_next_key():
    strong = Tier("strong", seconds=5)
    spent, other = Tier("spent", model="quick"), Tier("other", model="quick")
    _health.rest(spent.pool, (60.0, 60.0))
    assert rescued(strong, by=(spent, other)).text == "other"
    assert spent.calls == 0


@pytest.mark.parametrize("strong_ends", [5, 0.21], ids=["still open", "failed too"])
def test_a_helper_that_fails_is_followed_by_the_next_one(strong_ends):
    """On a day without its first model a bug check asked one key of the quick model.
    That key was silent, five more stood ready, and nobody answered (2026-12-27)."""
    strong = Tier("strong", seconds=strong_ends, error=LLMError("s", status=500))
    silent = Tier("silent", seconds=0.02, error=LLMError("x", slow=True), model="q")
    other = Tier("other", model="q", key="KEY_B")
    assert rescued(strong, by=(silent, other), budget=0.6, before=0.4).text == "other"
    assert (silent.calls, other.calls) == (1, 1)


def test_the_quick_model_helps_at_once_when_nobody_else_is_left():
    """No strong model is open and none can start, so waiting for the end is useless."""
    broken = Tier("strong", error=LLMError("x", status=404))
    started = time.monotonic()
    assert rescued(broken, by=(Tier("quick"),), budget=5, before=0.3).text == "quick"
    assert time.monotonic() - started < 2


def test_a_rescue_that_fails_leaves_the_error_of_the_call():
    strong = Tier("strong", seconds=5)
    broken = Tier("quick", error=LLMError("x", status=404))
    with pytest.raises(AllFreeTiersExhausted) as caught:
        rescued(strong, by=(broken,))
    assert {a.model for a in caught.value.attempts} == {"strong", "quick"}


# ---- a short pause of a strong model


@pytest.mark.parametrize(("turn_wait", "who"), [(0.0, "weak"), (1.0, "strong")])
def test_a_short_pause_of_an_account_is_waited_for_only_when_the_task_wants_it(
    turn_wait, who
):
    """5 of 14 reports went to a weak model, because the account of the strong ones had
    to rest for 2 to 7 seconds after the check before it."""
    first, strong = Tier("first"), Tier("strong")
    for tier in (first, strong):
        tier.api_key_env, tier.seconds_between_calls = "ONE_ACCOUNT", 0.4
    assert ask(first, hedge_after=None).text == "first"
    found = ask(strong, Tier("weak"), hedge_after=None, turn_wait=turn_wait)
    assert found.text == who


# ---- an account that takes one call at a time, after a call was cut


def one_at_a_time(name, **kw):
    tier = Tier(name, key="ONE_AT_A_TIME", max_concurrent=1, **kw)
    tier.seconds_after_cut = 30.0
    return tier


@pytest.mark.parametrize(("slow", "asked"), [(True, 0), (False, 1)])
def test_after_a_silent_model_the_next_account_is_asked_and_not_its_sister(slow, asked):
    """On their side the cut call is still open: 1 of 48 sisters answered."""
    silent = one_at_a_time("silent", error=LLMError("no piece", slow=slow, status=404))
    sister, other = one_at_a_time("sister"), Tier("other")
    ask(silent, sister, other, hedge_after=None)
    assert sister.calls == asked and other.calls == 1 - asked


def test_the_loser_of_a_race_leaves_its_account_closed_for_a_while():
    loser = one_at_a_time("loser", seconds=5)
    assert ask(loser, Tier("quick"), hedge_after=0.05).text == "quick"
    assert loser.cancelled.wait(2)
    time.sleep(0.05)
    found = ask(one_at_a_time("sister"), Tier("third"), hedge_after=None)
    assert found.text == "third"
