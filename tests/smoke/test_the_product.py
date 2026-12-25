"""THE WEEKLY RUN asks ONE question: does LabPilot still work with real models? (D186)

It calls the product the way the app does, and every call goes through its route. So one
dead model does not make it red: the next one answers, as it does for a person. Which
single model is dead is the job of the weekly model update, not of this file.

What it spends in one run: two small uploads with their summaries, one question with its
agent (about 10 calls), two calls of the gate, and one call each for an embedder, a
reranker and a decision model. It needs a Postgres, and it skips without one.
"""

from __future__ import annotations

import math

import pytest
from dotenv import load_dotenv

from labpilot.agent import HALT_VERDICT
from labpilot.api import asking, ingestion
from labpilot.api.chains import for_task
from labpilot.api.deciding import MODELS
from labpilot.api.gate import make_gate
from labpilot.api.reranking import rank
from labpilot.api.saved import SavedResults
from labpilot.api.summaries import store_summary, stored_summary
from labpilot.embed import MIGRATION, EmbeddingError
from labpilot.llm import LLMClient
from labpilot.llm.decisions import yes_no
from labpilot.llm.decisions.walk import decide_with
from labpilot.prompts import find_citations, resolve
from labpilot.rerank import SKIP

load_dotenv()

pytestmark = pytest.mark.smoke

TRAIN = '''\
"""Train a small classifier on the digits."""
import numpy as np


def batches(x, y, size, seed):
    rng = np.random.default_rng(seed)
{shuffle}
    for start in range(0, len(x), size):
        yield x[start : start + size], y[start : start + size]


def train(x, y, classes, epochs=20, rate=0.1, seed=0):
    weights = np.zeros((x.shape[1], classes))
    for epoch in range(epochs):
        for xb, yb in batches(x, y, 32, seed + epoch):
            scores = xb @ weights
            chance = np.exp(scores - scores.max(axis=1, keepdims=True))
            chance /= chance.sum(axis=1, keepdims=True)
            chance[np.arange(len(yb)), yb] -= 1.0
            weights -= rate * xb.T @ chance / len(yb)
    return weights
'''
# The one difference: B shuffles the labels on their own, so they belong to other rows.
REFERENCE = TRAIN.format(
    shuffle="    order = rng.permutation(len(x))\n    x, y = x[order], y[order]"
)
SUBJECT = TRAIN.format(
    shuffle="    x = x[rng.permutation(len(x))]\n    y = y[rng.permutation(len(y))]"
)
QUESTION = "Why is my test accuracy so much lower than the reference?"


@pytest.fixture
def pair(db) -> tuple[str, str]:
    ids = []
    for side, text in (("A", REFERENCE), ("B", SUBJECT)):
        made = ingestion.ingest_artifact(db, text.encode(), name="train.py", side=side)
        assert store_summary(db, LLMClient(), made.artifact.id), "no summary was made"
        ids.append(made.artifact.id)
    return ids[0], ids[1]


def test_a_stored_pair_gets_an_answer_with_the_cause_and_real_citations(db, pair):
    for artifact_id in pair:
        summary = stored_summary(SavedResults(db))(artifact_id)
        assert len(summary.split()) > 20, f"the summary says nothing: {summary!r}"

    out = asking.ask(db, *pair, question=QUESTION, client=LLMClient())

    text = out.result.text
    print(text)
    assert "shuffl" in text.lower() or "permut" in text.lower(), text
    cited = find_citations(text)
    landed = [one for one in cited if resolve(*one, out.chunks)]
    # A model may reword a line, so this asks for a share. Under a half means that the
    # ids or the lines moved.
    assert cited and len(landed) >= len(cited) / 2, (cited, text)


def test_a_question_without_files_gets_an_answer():
    out = asking.ask(
        None, "", "", question="What is a learning rate?", client=LLMClient()
    )
    assert len(out.result.text.split()) > 10


def test_the_gate_stops_two_works_that_have_nothing_in_common():
    gate = make_gate(for_task(LLMClient(), "gate"))
    paper = (
        "A paper that decides with a recurrent network if two questions are the same."
    )
    code = "A training script for a recurrent network that finds duplicate questions."
    other = "A library that sends web requests, follows redirects and keeps cookies."
    assert gate(paper, code).verdict != HALT_VERDICT
    assert gate(paper, other).verdict == HALT_VERDICT


def test_one_embedder_answers_in_its_own_space():
    errors = []
    for embedder in MIGRATION:
        try:
            batch = embedder.embed(["the clip norm", "a learning rate"], task="query")
        except EmbeddingError as exc:
            errors.append(str(exc))
            continue
        assert len(batch.vectors) == 2
        for vector in batch.vectors:
            assert len(vector) == embedder.dim
            assert math.hypot(*vector) == pytest.approx(1.0, abs=1e-3)
        return
    raise AssertionError(f"no embedder answered: {errors}")


def test_a_reranker_puts_the_line_that_answers_first():
    texts = ["def load(path): return open(path)", "print(loss)", "CLIP_NORM = 1.5"]
    ranking = rank("which value is the gradient clip norm?", texts)
    assert ranking.model != SKIP, "no reranker answered"
    assert ranking.order[0] == 2


def test_a_decision_model_decides():
    asked = {"code": yes_no("Is this text program code?", yes="code", no="prose")}
    given = decide_with(MODELS, "def add(a, b):\n    return a + b", asked)
    assert given.answers["code"].value > 0.5
