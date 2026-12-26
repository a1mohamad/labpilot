"""The keys of one Google model take turns; nothing else in a chain moves."""

import time
from dataclasses import dataclass, field

from labpilot.llm import LLMClient, LLMError, LLMResult
from labpilot.llm._key_turns import share_keys
from labpilot.llm.registry import GOOGLE_KEYS

ONE, TWO, THREE = GOOGLE_KEYS[:3]


@dataclass
class Tier:
    name: str
    api_key_env: str
    model: str = "flash-lite"
    error: str = ""
    tier: int = 1
    asked: list = field(default_factory=list)

    @property
    def pool(self) -> str:
        return f"{self.api_key_env}:{self.model}"

    def complete(self, prompt, *, max_tokens, tool=None):
        self.asked.append(prompt)
        if self.error:
            raise LLMError(self.error, status=429)
        return LLMResult(text="ok", model=self.name, tier=self.tier)


def names(chain):
    return "".join(tier.name for tier in chain)


def three_keys(model: str = "flash-lite", letters: str = "abc"):
    keys = (ONE, TWO, THREE)
    return [Tier(n, key, model) for n, key in zip(letters, keys, strict=True)]


def test_each_call_starts_at_the_next_key_and_keeps_the_others_behind_it():
    chain = three_keys()
    assert [names(share_keys(chain)) for _ in range(4)] == ["abc", "bca", "cab", "abc"]


def test_the_order_of_the_models_stays():
    """Their order is measured: a better model may not lose its place."""
    strong = Tier("S", "LITEROUTER_API_KEY", "deepseek")
    chain = [strong, *three_keys(), *three_keys("helium", "xyz")]
    share_keys(chain)
    assert names(share_keys(chain)) == "Sbcayzx"


def test_two_accounts_of_other_providers_do_not_change_places():
    chain = [Tier("m", "LITEROUTER_API_KEY"), Tier("n", "TOKEN_HARBOR_API_KEY")]
    assert [names(share_keys(chain)) for _ in range(2)] == ["mn", "mn"]


def test_a_model_has_its_own_turn():
    share_keys(three_keys())
    assert names(share_keys(three_keys("helium", "xyz"))) == "xyz"


def test_the_calls_of_a_client_go_to_all_keys():
    chain = tuple(three_keys())
    for _ in range(6):
        LLMClient(chain=chain).generate("hello")
    assert [len(tier.asked) for tier in chain] == [2, 2, 2]


def test_a_key_whose_day_is_over_only_costs_its_own_turn():
    chain = tuple(three_keys())
    chain[1].error = "the day is used up"
    client = LLMClient(chain=chain, retry_delays=())
    assert {client.generate("hello").text for _ in range(6)} == {"ok"}
    assert len(chain[1].asked) == 1


def test_the_quick_model_that_rescues_a_call_shares_its_keys_too():
    class Slow(Tier):
        def complete(self, prompt, *, max_tokens, tool=None):
            time.sleep(0.5)
            return LLMResult(text="too late", model=self.name, tier=self.tier)

    quick = tuple(three_keys())
    client = LLMClient(
        chain=(Slow("S", "LITEROUTER_API_KEY", "deepseek"),),
        total_budget=0.4,
        rescue=quick,
        rescue_seconds=0.35,
    )
    assert [client.generate("hello").text for _ in range(3)] == ["ok"] * 3
    assert [len(tier.asked) for tier in quick] == [1, 1, 1]
