"""A decision model that puts the search results in order: one yes / no for each piece.

It lives in the entry, because `rerank/` may not import `llm/`. It uses the walk of the
decision models, so the keys share the work and their minute limits are counted once.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from labpilot.llm import AllFreeTiersExhausted, DecisionModel, decide_with, yes_no
from labpilot.prompts import (
    HAS_THE_ANSWER,
    HAS_THE_ANSWER_NO,
    HAS_THE_ANSWER_YES,
    search_order_text,
)
from labpilot.rerank import Ranking, RerankError

# About 1.7 s for 20 pieces; after this the next reranker is asked.
RANK_SECONDS = 8.0


@dataclass(frozen=True, slots=True)
class DecisionReranker:
    decision: DecisionModel
    # Every piece is about 400 tokens, and one key may read 50,000 a minute.
    max_documents: int = 30

    @property
    def name(self) -> str:
        return self.decision.name

    @property
    def model(self) -> str:
        return self.decision.model

    def rank(
        self, query: str, documents: Sequence[str], *, top_n: int | None = None
    ) -> Ranking:
        asked = {
            str(n): yes_no(
                HAS_THE_ANSWER.format(n=n),
                yes=HAS_THE_ANSWER_YES,
                no=HAS_THE_ANSWER_NO,
            )
            for n in range(len(documents))
        }
        text = search_order_text(query, documents)
        try:
            got = decide_with((self.decision,), text, asked, total_seconds=RANK_SECONDS)
        except AllFreeTiersExhausted as exc:
            raise RerankError(f"{self.name}: {exc}") from exc
        chances = [float(got.answers[str(n)].value) for n in range(len(documents))]
        # Equal chances keep the order of the search.
        order = sorted(range(len(documents)), key=lambda n: (-chances[n], n))[:top_n]
        return Ranking(
            order=tuple(order),
            scores=tuple(chances[n] for n in order),
            model=self.model,
        )
