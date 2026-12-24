"""How strong is a new model? The invented names are far from the real ones."""

from __future__ import annotations

import pytest

from scripts.routing import scores as SC
from scripts.routing import strength as ST
from scripts.routing.names import FAMILY, IDS, family_of, strength_of_family


def table(version=SC.BORDERS_FOR, **rows) -> SC.Scores:
    out = SC.Scores(version)
    for name, number in rows.items():
        maker = {"name": "Zeta"}
        SC._add(
            out.rows,
            {
                "name": name.replace("_", " ").replace("dot", "."),
                "evaluations": {SC.INDEX: number},
                "model_creator": maker,
            },
        )
    return out


# ------------------------------------------------------------- 1. a known family


def test_a_known_model_has_the_strength_of_its_family_at_every_provider():
    for model_id in ("glm-5.4-cheap:free", "z-ai/glm-5.4", "glm-5.4-stable:free"):
        found = ST.strength_of(model_id)
        assert (found.value, found.family) == (5, "GLM-5.4")
    assert ST.strength_of("deepseek-v4.1-flash-1301:free").value == 5


def test_a_known_family_wins_over_a_score():
    low = table(**{"GLM-5.4": 1.0})
    assert ST.strength_of("glm-5.4:free", scores=low).value == 5


def test_every_family_that_an_id_can_give_has_a_strength():
    for _, family in IDS:
        assert strength_of_family(family, {})[0] in (1, 2, 3, 4, 5)


# ------------------------------------------------------- 2. Artificial Analysis


@pytest.mark.parametrize("border, ours", SC.BORDERS)
def test_a_score_becomes_our_strength_at_each_border(border, ours):
    found = table(**{"Quux 7": border})
    assert ST.strength_of("quux-7:free", scores=found).value == ours
    found = table(**{"Quux 7": border - 0.1})
    assert ST.strength_of("quux-7:free", scores=found).value == ours - 1


def test_not_measured_is_not_zero():
    found = table(**{"Quux 7": None})
    s = ST.strength_of("quux-7:free", scores=found)
    assert (s.value, s.confidence) == (3, "low") and "guess" in s.source


def test_the_row_nearest_to_the_effort_that_we_send_is_taken():
    found = table(**{"Quux 7 (Max)": 40, "Quux 7 (High)": 20, "Quux 7 (Low)": 2})
    assert found.strength_of("quux-7", "high") == 4
    assert found.strength_of("quux-7", "xhigh") == 5
    only_low = table(**{"Quux 7 (Low)": 2, "Quux 7 (Non-reasoning)": 2})
    assert only_low.strength_of("quux-7", "high") is None


@pytest.mark.parametrize(
    "theirs, ours",
    [
        ("Quux-7.5-Flash (Max)", "x/quux-7.5-flash:free"),
        ("Zeta Quux 7", "quux-7"),  # the maker stands in front
        ("Quux Mini 7.5", "quux-mini-7-5-free"),  # no dot at the provider
        ("Quux 7 Flash 1214 (Max)", "quux-7-flash-1214-free"),
        ("Quux 7 Flash", "quux-7-flash-cheap:free"),
    ],
)
def test_their_names_and_the_ids_of_the_providers_are_joined(theirs, ours):
    assert table(**{theirs: 30}).strength_of(ours) == 5


@pytest.mark.parametrize("ours", ["quux-7", "quux-7-pro", "quux-7.1-flash", "quux"])
def test_another_model_is_never_taken_for_the_same(ours):
    assert table(**{"Quux 7 Flash": 30}).strength_of(ours) is None


def test_another_version_of_the_index_gives_no_strength():
    found = table("5.2", **{"Quux 7": 60})
    assert not found.usable
    assert found.strength_of("quux-7") is None


def test_no_score_can_be_printed_by_accident():
    assert "33.25" not in repr(table(**{"Quux 7": 33.25}))


class Reply:
    def __init__(self, body, status=200):
        self.status_code, self.body = status, body

    def json(self):
        if isinstance(self.body, Exception):
            raise self.body
        return self.body


def page(number, more, name="Quux 7", version=5.1):
    item = {"name": name, "evaluations": {SC.INDEX: number}, "model_creator": None}
    return {
        "intelligence_index_version": version,
        "pagination": {"has_more": more},
        "data": [item],
    }


def reading(monkeypatch, *replies):
    monkeypatch.setenv(SC.KEY, "secret")
    monkeypatch.setattr(SC.time, "sleep", lambda s: None)
    left, asked = list(replies), []

    def get(url, headers, params, timeout, allow_redirects):
        assert headers == {"x-api-key": "secret"} and not allow_redirects
        asked.append(params["page"])
        reply = left.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply

    return SC.read(get), asked


def test_every_page_is_read_once(monkeypatch):
    replies = Reply(page(30, True)), Reply(page(5, False, "Quux 8"))
    (found, why), asked = reading(monkeypatch, *replies)
    assert (why, asked) == ("", [1, 2])
    assert (found.strength_of("quux-7"), found.strength_of("quux-8")) == (5, 2)


@pytest.mark.parametrize(
    "replies",
    [
        [Reply({}, 401)],
        [Reply({}, 429)],
        [Reply({}, 503), Reply({}, 503)],
        [SC.requests.ConnectionError(), SC.requests.Timeout()],
        [Reply(ValueError("no JSON"))],
        [Reply({"data": []})],
        [Reply(page(None, False))],
        [Reply(page(30, True)), Reply(page(30, False, version=5.2))],
    ],
    ids=["401", "429", "5xx", "broken", "no JSON", "shape", "empty", "two versions"],
)
def test_the_job_goes_on_when_the_scores_cannot_be_read(monkeypatch, replies):
    (found, why), _ = reading(monkeypatch, *replies)
    assert found is None and why and "secret" not in why


def test_without_a_key_nothing_is_asked(monkeypatch):
    monkeypatch.delenv(SC.KEY, raising=False)
    assert SC.read(get=None) == (None, f"{SC.KEY} is not set")


# ------------------------------------------------------ 3. the most similar model

KNOWN = {
    "quux-3.1-flash": 4,
    "quux-3-flash": 2,
    "quux-3": 5,
    "quux-2-code": 1,
    "quux-9": 4,
    "blip-1-30b": 4,
    "old-2": 1,
}


@pytest.fixture
def invented(monkeypatch):
    monkeypatch.setattr(ST, "known_ids", lambda: [(k, k) for k in KNOWN])
    monkeypatch.setattr(ST, "strength_of_family", lambda f, c=None: (KNOWN[f], "low"))
    monkeypatch.setattr(ST, "family_of_id", lambda i: None)


@pytest.mark.parametrize(
    "model_id, strength, words",
    [
        ("quux-3.2-flash:free", 4, "like quux-3.1-flash"),  # the nearest older one
        ("x/quux-3-flash-1214", 2, "like quux-3-flash"),
        ("quux-3.2-flash-lite", 3, "one step under quux-3.1-flash"),
        ("quux-3.1-nano", 3, "one step under quux-3.1-flash"),
        ("quux-3.2", 5, "like quux-3"),
        ("quux-3.2-pro", 3, "guess"),  # only smaller ones are known
        ("quux-3.2-code", 3, "newer than quux-2-code"),
        ("blip-1.1-32b", 4, "like blip-1-30b"),
        ("blip-1.1-14b", 3, "one step under blip-1-30b"),
        ("blip-1.1-200b", 3, "guess"),
        ("old-2-instruct", 1, "like old-2"),
        ("old-2.5", 3, "newer than old-2"),  # an old version proves nothing
        ("old-3", 3, "newer than old-2"),
        ("old-3-flash", 3, "newer than old-2"),  # also when it is a bigger one
        ("old-2-flash", 1, "one step under old-2"),
        ("quux-2", 3, "older than quux-3"),
        ("old-1", 1, "older than old-2"),
        ("nobody-1", 3, "guess: nothing similar"),
    ],
)
def test_the_most_similar_model(invented, model_id, strength, words):
    found = ST.strength_of(model_id)
    assert (found.value, found.confidence) == (strength, "low")
    assert words in found.source


@pytest.mark.parametrize("size", ["flash", "pro", "nano", "mini", "max", "large"])
def test_a_model_never_takes_the_strength_of_another_size(monkeypatch, invented, size):
    for other in ("flash", "pro", "nano", "mini", "max", "large"):
        if other == size:
            continue
        monkeypatch.setattr(
            ST, "known_ids", lambda o=other: [(f"quux-3-{o}", "quux-3")]
        )
        assert "like" not in ST.strength_of(f"quux-3.1-{size}").source


def test_two_ids_of_one_unknown_model_have_one_family(invented):
    ids = ("a/nobody-7:free", "nobody-7-cheap:free", "nobody-7-1214", "nobody-7-stable")
    assert {ST.strength_of(i).family for i in ids} == {"nobody-7"}


# ------------------------------------------------------- a corrected strength


def test_a_corrected_strength_counts_only_where_ours_is_a_guess():
    low = next(line for line in FAMILY if line[3] == "low" and line[1])
    high = next(line for line in FAMILY if line[3] == "high" and line[1])
    other = {low[1]: 5 if low[2] != 5 else 4, high[1]: 1}
    assert strength_of_family(low[1], other) == (other[low[1]], "medium")
    assert strength_of_family(high[1], other) == (high[2], "high")
    assert family_of(f"{low[0]} (Kilo)", other)[1] == other[low[1]]


# ------------------------------------------------------- the level of thinking


def test_a_number_for_more_thinking_than_we_send_is_made_smaller():
    """D198: many models are measured only at "max", and we send "high"."""
    border = SC.BORDERS[0][0]
    only_max = table(**{"Quux 7 (Max)": border + 1})
    assert only_max.strength_of("quux-7", "high") == 4
    assert table(**{"Quux 7 (High)": border + 1}).strength_of("quux-7", "high") == 5
    assert table(**{"Quux 7": border + 1}).strength_of("quux-7", "high") == 5
    assert table(**{"Quux 7 (Max)": border / 0.9}).strength_of("quux-7", "high") == 5
    # we send xhigh to Cloudflare: its own row needs no correction
    same = table(**{"Quux 7 (Xhigh)": border + 1})
    assert same.strength_of("quux-7", "xhigh") == 5


# ---------------------------------------------------------- the latest DeepSeek


def test_deepseek_flash_is_the_latest_one_except_at_bazaarlink():
    for model_id in ("deepseek-flash:free", "deepseek-flash-cheap:free"):
        assert ST.strength_of(model_id).value == 5
        assert ST.strength_of(model_id).family == "DeepSeek V4.1 Flash"
    old = ST.strength_of("deepseek/deepseek-flash-free:free", corrected={})
    assert (old.family, old.value) == ("DeepSeek Flash", 4)
