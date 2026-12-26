"""added_models.jsonl: one line is one model, and every line can be deleted."""

from __future__ import annotations

import dataclasses

import pytest

from labpilot.llm.registry import CHAIN, GOOGLE_KEYS, KNOWN_DEAD, added, order
from labpilot.llm.registry.added import AddedModel, tiers_of


def model(provider="LITEROUTER", model_id="zeta-9:free", **more) -> AddedModel:
    values = {
        "family": "zeta-9",
        "strength": 4,
        "confidence": "low",
        "strength_from": "test",
        "context_window": 100_000,
        "max_output_tokens": 20_000,
        "limits": "stated",
        "added": "2026-12-26",
    }
    return AddedModel(provider, model_id, **{**values, **more})


ALL = tuple(model(p, f"x/zeta-{i}:free") for i, p in enumerate(added.SHOWN))


def test_a_model_is_one_line_and_reads_back_the_same():
    text = added.as_text(ALL)
    assert len(text.splitlines()) == len(ALL)
    assert added.read(text) == ALL


@pytest.mark.parametrize("gone", range(len(ALL)))
def test_any_line_can_be_deleted_also_the_last_one(gone):
    lines = added.as_text(ALL).splitlines()
    del lines[gone]
    left = added.read("\n".join(lines))
    assert left == ALL[:gone] + ALL[gone + 1 :]
    chain, _, _ = order.chain_of(left, (), ())
    assert ALL[gone].name not in {t.name for t in chain}


def test_an_empty_or_missing_file_is_no_added_model(tmp_path):
    assert added.read("") == added.read("\n\n") == ()
    assert added.load(tmp_path / "missing.jsonl") == ()


@pytest.mark.parametrize(
    "change",
    [
        {"provider": "NOBODY"},
        {"model": 'x"; import os'},
        {"model": "two words"},
        {"strength": 6},
        {"strength": "4"},
        {"context_window": 0},
        {"max_output_tokens": 200_000},
    ],
)
def test_a_broken_line_is_named(change):
    text = added.as_text([model(), dataclasses.replace(model(), **change)])
    with pytest.raises(ValueError, match="line 2"):
        added.read(text)


@pytest.mark.parametrize("line", ["{", '{"provider": "KILO"}', "[]", '{"x": 1}'])
def test_a_line_that_is_not_a_model_is_an_error(line):
    with pytest.raises(ValueError, match="line 1"):
        added.read(line)


# ------------------------------------------------------------------ the tiers

# What the tiers of one gateway have in common and a new one must have too.
SHARED = (
    "url",
    "api_key_env",
    "seconds_between_calls",
    "seconds_after_call",
    "seconds_after_cut",
    "max_concurrent",
    "extra_headers",
    "account_env",
    "allowance_header",
    "stream_usage",
)
WITH_OWN_FUNCTION = ("KILO", "REQUESTY", "LITEROUTER", "ORCAROUTER", "CLINE")


@pytest.mark.parametrize("provider", list(added.SHOWN))
def test_an_added_tier_is_built_like_the_others_of_its_gateway(provider):
    ours = [t for t in CHAIN if t.api_key_env == f"{provider}_API_KEY"]
    new = tiers_of(model(provider))[0]
    for name in SHARED:
        values = {repr(getattr(t, name, None)) for t in ours}
        assert repr(getattr(new, name, None)) in values, name
    # one shared quota, or one for each model: like the others
    shares = len({t.pool for t in ours}) == 1
    assert (new.pool == ours[0].pool) == shares
    if provider in WITH_OWN_FUNCTION:  # the reasoning field
        assert new.extra_body == ours[0].extra_body


def test_an_added_google_model_is_on_every_key_and_may_start_slowly():
    tiers = tiers_of(model("GOOGLE", "gemini-zeta"))
    assert [t.api_key_env for t in tiers] == list(GOOGLE_KEYS)
    assert len({t.pool for t in tiers}) == len(GOOGLE_KEYS)
    assert {t.thinking for t in tiers} == {None}
    assert {t.first_piece_seconds for t in tiers} == {25.0}


def test_every_name_the_job_can_write_is_known_as_one():
    assert all(added.is_added_name(m.name) for m in ALL)
    by_hand = {t.name.split(" (key ")[0] for t in CHAIN} - {m.name for m in added.ADDED}
    assert not [n for n in by_hand if added.is_added_name(n)]


# --------------------------------------------------------------- its place in CHAIN


def test_the_place_follows_from_the_strength():
    models = [model("KILO", f"x/zeta-{s}", strength=s) for s in (1, 2, 3, 4, 5)]
    chain, _, _ = order.chain_of(models, (), ())
    names = [t.name for t in chain]
    places = [names.index(m.name) for m in models]
    assert places == sorted(places, reverse=True)
    assert places[4] < names.index("Gemini 3.6 Flash") < places[2]


def test_an_added_model_moves_no_other_model():
    before = [t.name for t in order.chain_of((), (), ())[0]]
    after = [t.name for t in order.chain_of(ALL, (), ())[0]]
    assert [n for n in after if n in before] == before


def test_an_added_model_can_be_dead_or_not_trusted_like_the_others():
    dead, flaky = ALL[0].name, ALL[1].name
    chain, not_trusted, known_dead = order.chain_of(ALL, {flaky: ""}, {dead: ""})
    assert (not_trusted, known_dead) == ((flaky,), (dead,))
    assert [t.name for t in chain[-2:]] == [flaky, dead]


def test_openrouter_waits_behind_the_same_model_at_kilo():
    """Kilo gives 200 calls an hour and OpenRouter 50 a day."""
    twins = [model("OPENROUTER", "x/zeta:free"), model("KILO", "x/zeta:free")]
    names = [t.name for t in order.chain_of(twins, (), ())[0]]
    assert names.index("x/zeta:free (Kilo)") < names.index("x/zeta:free (OpenRouter)")


def test_the_file_of_the_repository_is_right():
    names = [t.name for t in CHAIN]
    for m in added.ADDED:
        assert m.name in names
    assert len(names) == len(set(names))
    assert set(KNOWN_DEAD) <= set(names)


def test_an_id_with_capitals_is_known_as_an_added_one():
    """Cloudflare writes some ids with capitals: "@cf/moondream/moondream3.1-9B-A2B"."""
    capital = model("CLOUDFLARE", "@cf/zeta/Zeta-9-32B")
    assert capital.problem() is None and added.is_added_name(capital.name)


@pytest.mark.parametrize("bad", ["https://evil.example/x", "x//y"])
def test_an_id_is_never_a_link(bad):
    assert model("KILO", bad).problem()
