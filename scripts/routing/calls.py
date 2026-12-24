"""Test calls that can never block: every call, provider and job has a hard end.

The production code already gives up on a silent model (labpilot/llm/_stream.py:
the first piece, a silence in the middle) and can cancel a call for real. This
module adds what a TEST needs around it: a stop for the whole call, the app's own retry
(once, after 1 s, for the same failures), a stop for a provider that keeps failing, and
a stop for the job. It knows nothing about lists, trust or files.

What a result means (Result.kind):

    ok        the answer is whole
    empty     nothing in it, cut, or thinking text in it   the MODEL failed
    slow      no first piece, a silence, or over the stop   the MODEL failed
    overload  HTTP 5xx, also after one retry                the MODEL failed
    error     any other answer that is not usable           the MODEL failed
    refused   "this model does not exist / is not free"     the MODEL is not served
    quota     429, a spent allowance, "one call at a time"  says nothing about it
    broken    the connection failed, also after one retry   says nothing about it
    account   the provider refuses OUR key or account       says nothing about it
    local     our own code refused it (no key, too long)    says nothing about it
    unknown   never asked: its provider or the job was stopped

`unknown` is never "gone", and a broken connection is never the model's failure.
"""

from __future__ import annotations

import contextvars
import dataclasses
import random
import re
import string
import threading
import time
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field

import requests

from labpilot.llm import _health
from labpilot.llm._allowance import allowance_key
from labpilot.llm._failures import wait_before_retry, worth_a_second_try
from labpilot.llm._stream import Cancel, cancel_token, first_piece_limit
from labpilot.llm.defaults import FAST_FAILURE_SECONDS, RETRY_DELAYS
from labpilot.llm.errors import LLMError
from scripts.routing._common import REPO

OK, EMPTY, SLOW, OVERLOAD, ERROR = "ok", "empty", "slow", "overload", "error"
REFUSED, QUOTA, BROKEN = "refused", "quota", "broken"
ACCOUNT, LOCAL, UNKNOWN = "account", "local", "unknown"
MODEL_FAILED = frozenset({EMPTY, SLOW, OVERLOAD, ERROR, REFUSED})
SAYS_NOTHING = frozenset({QUOTA, BROKEN, ACCOUNT, LOCAL, UNKNOWN})

# The five sizes of a full sitting, in prompt tokens (about).
SIZES = {"100": 100, "200": 200, "500": 500, "4k": 4_000, "long": 20_000}
FULL = tuple(SIZES)
QUICK = ("100",)
MAX_TOKENS = 4096


@dataclass(frozen=True, slots=True)
class Limits:
    """Seconds. First guesses of the user (2026-12-23); every one is hard.

    Not here: connecting (10 s, `timeout` of every tier) and a silence in the
    middle (15 s, IDLE_SECONDS). The plan said 20 s for the silence, but production
    gives a model up after 15, so a model that needs 20 is no use to us.
    """

    first_piece: float = 20.0
    short_call: float = 60.0
    long_call: float = 120.0
    # The strong Gemini models think for long: Hydrogen took 29 to 117 s for one line.
    # The routes give them 100 to 180 s too.
    patient_call: float = 120.0
    # No limit for ONE provider (D191, the user): every call has its own end, and three
    # failures in a row stop a provider. This is only the net under a fault of our own:
    # about 45 LiteRouter models, one call at a time, need 10 to 25 minutes.
    job: float = 3000.0
    failures_in_a_row: int = 3
    retry_wait: float = RETRY_DELAYS[0]


ACCOUNT_REFUSED = "the provider refuses our account"


@dataclass(frozen=True, slots=True)
class Result:
    name: str
    size: str
    kind: str
    seconds: float = 0.0
    why: str = ""
    served: str = ""
    # Would the app ask this model again after 1 s? (its rule, not one of ours)
    again: bool = False

    @property
    def ok(self) -> bool:
        return self.kind == OK


@dataclass(frozen=True, slots=True)
class Job:
    """What to ask one tier: `sizes`, and `if_bad` when one of them fails."""

    tier: object
    sizes: tuple[str, ...] = QUICK
    if_bad: tuple[str, ...] = ()
    # Its gateway does not list it any more, so a refusal is the expected answer
    # and not a sign that the provider is broken.
    expect_refusal: bool = False
    # The same model on several accounts (D192): each call goes to the next one, so a
    # sitting of 5 calls takes at most ONE call from the day of each Google key.
    keys: tuple = ()
    patient: bool = False

    def on(self, call: int):
        """The tier for call number `call` of this job (0 is the first)."""
        return self.keys[call % len(self.keys)] if self.keys else self.tier


def on_every_key(tier, chain, start: int = 0) -> tuple:
    """This Google model on all its accounts, beginning with key number `start`.

    Five calls and six keys: the key that is left out is another one when `start`
    moves, so every key is asked again after a week or two. Other providers have one
    account: nothing to spread.
    """
    if not tier.api_key_env.startswith("GOOGLE"):
        return ()
    twins = [t for t in chain if t.model == tier.model and provider_key(t) == "GOOGLE"]
    first = start % len(twins)
    return (*twins[first:], *twins[:first])


# --------------------------------------------------------------------- one call

_NOT_SERVED = re.compile(
    r"not available|misspelled|no model found|not found|does not exist|invalid model|"
    r"unavailable for free|only available via|not subscribed|no longer|deprecated|"
    # LiteRouter, 2026-12-24: 403 "Model ... was removed on ... raised its price"
    r"was removed",
    re.IGNORECASE,
)
_QUOTA_WORDS = re.compile(
    r"quota|allowance|too many|concurrent|cooldown|rate.?limit|per day|"
    r"seconds between|slow down",
    re.IGNORECASE,
)
_ACCOUNT_WORDS = re.compile(
    r"api.?key|permission_denied|unauthorized|location is not supported|"
    # LiteRouter, 2026-12-23: 403 "Account verification required" on every model
    r"verif(y|ication)|account (is|has been) ",
    re.IGNORECASE,
)


def _is_broken(exc: BaseException | None) -> bool:
    while exc is not None:
        if isinstance(exc, (requests.exceptions.RequestException, OSError)):
            return True
        exc = exc.__cause__
    return False


def kind_of(error: LLMError) -> str:
    """What a failed call says. A doubt never counts against the model."""
    text, status = str(error), error.status
    if error.slow or "cancelled" in text:
        return SLOW
    if status is None:
        if _is_broken(error):
            return BROKEN
        if "empty answer" in text or "ended before the answer" in text:
            return EMPTY
        return LOCAL if error.retryable is False else ERROR
    if status == 429:
        return QUOTA
    if status >= 500:
        return OVERLOAD
    if status in (404, 410):
        return REFUSED
    if status == 401 or _ACCOUNT_WORDS.search(text):
        return ACCOUNT  # our key, account or exit, not this model
    if status in (402, 403) and _QUOTA_WORDS.search(text):
        return QUOTA  # LiteRouter's "one at a time" is a 403, a spent day a 402
    if status == 402 or _NOT_SERVED.search(text):
        return REFUSED
    return ERROR


_SOURCE: list[str] = []


def _source() -> str:
    if not _SOURCE:
        files = sorted((REPO / "labpilot").rglob("*.py"))
        _SOURCE.append("".join(p.read_text(encoding="utf-8") for p in files))
    return _SOURCE[0]


def _code() -> str:
    letters = string.ascii_uppercase + string.digits
    return "ACCESS-" + "".join(random.choices(letters, k=6))


def prompt_of(tokens: int) -> str:
    """Real code between two random codes, so that no cache can answer it."""
    body = _source()[random.randint(0, 50_000) :][: int(tokens * 3.9)]
    return (
        f"Code A is {_code()}.\n{body}\nCode B is {_code()}.\nReply with one line: "
        "A=<code A>; B=<code B>; then one sentence about what the code above does."
    )


def tokens_for(tier, size: str) -> int:
    """The size, or less for a tier that cannot take it (Groq, Gemma) or whose day
    is counted in tokens (Cloudflare, Bazaarlink)."""
    tokens = SIZES[size]
    if tier.api_key_env.startswith(("CLOUDFLARE", "BAZAARLINK")):
        tokens = min(tokens, 8_000)
    room = int((tier.context_window - MAX_TOKENS) / 1.6)
    if tier.max_input_tokens:
        room = min(room, int(tier.max_input_tokens / 1.6))
    return max(50, min(tokens, room))


def the_app_asks_again(error: LLMError, seconds: float) -> bool:
    """The retry rule of the app (llm/_race.py): a fast failure that a second try can
    change, for example a 503 or an empty answer. So a call of the test is good when the
    app would have had its answer. Never a 429, a 403 or a slow model."""
    return (
        seconds <= FAST_FAILURE_SECONDS
        and worth_a_second_try(error)
        and wait_before_retry(error, 0) is not None
    )


def ask(tier, size: str, stop: float, limits: Limits) -> Result:
    """One call, ended for real after `stop` seconds whatever the server does."""
    token = Cancel()
    timer = threading.Timer(stop, token.cancel)
    timer.daemon = True
    prompt = prompt_of(tokens_for(tier, size))

    def run():
        first_piece_limit.set(limits.first_piece)
        cancel_token.set(token)
        return tier.complete(prompt, max_tokens=min(MAX_TOKENS, tier.max_output_tokens))

    started = time.monotonic()
    timer.start()
    try:
        answer = contextvars.copy_context().run(run)
    except LLMError as exc:
        kind = SLOW if token.done else kind_of(exc)
        why = f"over {stop:.0f} s" if token.done else str(exc)
        seconds = _since(started)
        again = the_app_asks_again(exc, seconds)
        why = " ".join(why.split())[:300]
        return Result(tier.name, size, kind, seconds, why, again=again)
    finally:
        timer.cancel()
    seconds = _since(started)
    finish = str(answer.finish_reason).lower()
    if not answer.text.strip():
        return Result(tier.name, size, EMPTY, seconds, "an empty answer")
    if finish not in ("stop", "end_turn"):
        return Result(tier.name, size, EMPTY, seconds, f"cut: {finish}", answer.model)
    if "<think>" in answer.text:
        return Result(tier.name, size, EMPTY, seconds, "thinking text", answer.model)
    return Result(tier.name, size, OK, seconds, "", answer.model)


def _since(started: float) -> float:
    return round(time.monotonic() - started, 2)


# ----------------------------------------------------------- a provider, the job


class Provider:
    """The clock and the failures of one provider, shared by its lanes."""

    def __init__(self, name: str, limits: Limits, started: float) -> None:
        self.ends = started + limits.job
        self.limits = limits
        self.stopped = ""
        self._row = 0
        self._lock = threading.Lock()

    def left(self) -> float:
        return self.ends - time.monotonic()

    def why_stopped(self) -> str:
        if not self.stopped and self.left() <= 1.0:
            self.stopped = "no time left for this job"
        return self.stopped

    def note(self, result: Result, expected: bool, one_of_many: bool = False) -> None:
        with self._lock:
            # Every model there gets the same answer, except when the next call goes
            # to another account.
            if result.kind == ACCOUNT and not one_of_many:
                self.stopped = f"{ACCOUNT_REFUSED}: {result.why}"
            if result.ok or result.kind == LOCAL:
                self._row = 0
            elif not (expected and result.kind == REFUSED):
                self._row += 1
            if one_of_many:
                return  # five calls at most, and each one tries another key
            if self._row >= self.limits.failures_in_a_row and not self.stopped:
                self.stopped = f"{self._row} failures in a row at this provider"

    def spent(self, pool: str) -> None:
        self.stopped = f"over 90% of the free allowance of {pool} is used"


def provider_key(tier) -> str:
    """GOOGLE_API_KEY_2 is the same provider as GOOGLE_API_KEY."""
    return re.sub(r"_API_KEY.*$", "", tier.api_key_env)


def clock_key(tier) -> str:
    """Whose failures are counted together.

    A Google model that is overloaded (503) says nothing about the other Google models,
    so each has its own count; elsewhere three failures speak for the provider.
    """
    name = provider_key(tier)
    return f"{name}:{tier.model}" if name == "GOOGLE" else name


def lane_key(tier) -> str:
    """The tiers that must be asked one after the other.

    Google and Mistral limit each (key, model) pair, so each pair is a lane; for the
    others the account is one lane.
    """
    if tier.api_key_env.startswith(("GOOGLE", "MISTRAL")):
        return tier.pool
    return tier.api_key_env


def gap(tier) -> float:
    """Seconds to rest between two calls of a lane."""
    if tier.api_key_env.startswith("BAZAARLINK"):
        return 20.0  # a burst gets the account blocked for minutes
    rest = tier.seconds_between_calls + tier.seconds_after_call
    per_minute = tier.requests_per_minute
    return max(rest, 60.0 / per_minute + 0.5 if per_minute else 1.0)


@dataclass
class Run:
    """Ask every job, providers at the same time. `record` gets each result at once."""

    record: Callable[[object, Result], None]
    limits: Limits = field(default_factory=Limits)
    known: Callable[[object, str], Result | None] = lambda tier, size: None
    ask: Callable[[object, str, float, Limits], Result] = ask
    gap: Callable[[object], float] = gap

    def go(self, jobs: Iterable[Job]) -> dict[str, list[Result]]:
        started = time.monotonic()
        jobs = list(jobs)
        results: dict[str, list[Result]] = {j.tier.name: [] for j in jobs}
        providers: dict[str, Provider] = {}
        lanes: dict[str, list[Job]] = {}
        for job in jobs:
            name = clock_key(job.tier)
            providers.setdefault(name, Provider(name, self.limits, started))
            lanes.setdefault(lane_key(job.tier), []).append(job)
        threads = [
            threading.Thread(
                target=self._lane,
                args=(lane, providers[clock_key(lane[0].tier)], results),
                daemon=True,
            )
            for lane in lanes.values()
        ]
        for thread in threads:
            thread.start()
        # A lane ends by its own clock. This is the net under it: the job goes on
        # without a lane that does not, and what it never asked is UNKNOWN.
        for thread in threads:
            thread.join(max(0.0, started + self.limits.job + 5 - time.monotonic()))
        done = {name: list(found) for name, found in results.items()}
        for job in jobs:
            if not done[job.tier.name]:
                done[job.tier.name] = [_never_asked(job, "the job was stopped")]
        return done

    def _lane(self, lane: list[Job], provider: Provider, results) -> None:
        last_call = False
        for job in lane:
            out = results[job.tier.name]
            sizes, more = list(job.sizes), list(job.if_bad)
            failed = 0
            while sizes:
                size = sizes.pop(0)
                before = self.known(job.tier, size)
                if before is not None:
                    result = before
                else:
                    # The account rests between two calls, but not when it is stopped:
                    # 30 rests of 9 s for models that are never asked are 5 minutes.
                    if last_call and not provider.why_stopped():
                        rest = self.gap(job.tier)
                        if job.keys:  # the next call goes to another account
                            rest = min(rest, 2.0)
                        time.sleep(max(0.0, min(rest, provider.left())))
                    reason = provider.why_stopped()
                    if reason:
                        out.append(_never_asked(job, reason, size))
                        break
                    result = self._one(job, size, provider, job.on(len(out)))
                    last_call = True
                    provider.note(result, job.expect_refusal, bool(job.keys))
                    if _health.left(allowance_key(job.tier.pool)) > 0:
                        provider.spent(job.tier.pool)
                out.append(result)
                if result.kind in (REFUSED, LOCAL):
                    break  # the next size gets the same answer
                if result.kind in (QUOTA, ACCOUNT) and not job.keys:
                    break  # so does this one, but not on another account
                if not result.ok:
                    failed += 1
                    sizes, more = [*sizes, *more], []
                if failed >= 2 and not job.keys:
                    break  # 4 of 5 is out of reach. With keys: every key is asked

    def _one(self, job: Job, size: str, provider: Provider, tier) -> Result:
        most = self.limits.long_call if size == "long" else self.limits.short_call
        if job.patient:
            most = max(most, self.limits.patient_call)
        result = _never_asked(job, "not asked", size)
        for attempt in range(2):
            if attempt:
                time.sleep(self.limits.retry_wait)
            stop = min(most, provider.left())
            if stop <= 0:
                break
            result = self.ask(tier, size, stop, self.limits)
            # A sitting belongs to the MODEL, whatever account answered.
            result = dataclasses.replace(result, name=job.tier.name)
            if result.kind == SLOW and stop < most:
                # It was our clock that ended, not its time.
                result = _never_asked(job, "no time left for this job", size)
            self.record(tier, result)
            if result.kind != BROKEN and not result.again:
                break
        return result


def _never_asked(job: Job, why: str, size: str = "") -> Result:
    return Result(job.tier.name, size, UNKNOWN, 0.0, why)
