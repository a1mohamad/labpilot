# The rerankers

[Docs home](../README.md)

*The search brings about 20 pieces for a side. A reranker reads them beside the question and puts the best first. When all of them fail, the pieces keep the order of the search: the answer gets a little worse,
nothing breaks. How each one was measured → [reranking](../step1/reranking.md); how the order was found → [the archive](../archive/llm/reranker-chain.md).*

## The order

*From the code (`api/reranking.py`). MRR says how high the right piece stands: 1.0 is always first. Without a reranker it was 0.608 (quora) and 0.526 (geo).*

**Since 2026-12-26 the decision models stand before this table** (D223): Decision 2, then Decision 1. On 144 questions of 18 of our own projects they put the right piece first as often as Flash-Lite, in the same time, and Flash-Lite keeps its daily calls for the agent ([M103](../step2/44-the-optimization-measured.md#the-step-tests)).
They have no MRR on the two old collections. Their order is in `decision_jobs.jsonl` (D233). When none of them answers, this list goes on:

| # | model | provider | MRR quora | MRR geo | quota |
|---|---|---|---|---|---|
| 1 | Gemini 3.5 Flash-Lite | Google, 6 keys | **0.799** | 0.681 | 500 a day for each key |
| 2 | Jev | OpenRouter (paid, cheap), then Netlify (free) | 0.770 | **0.712** | [jev](jev.md) |
| 3 | Gemini 3.1 Flash-Lite | Google, 6 keys | 0.745 | - | 500 a day for each key |
| 4 | Gemma 4 26B, then 31B | Google, 6 keys | 0.732 | - | 14,400 a day for each key |
| 5 | Cohere Rerank v4 Fast | Cohere | 0.669 | 0.621 | 1,000 a month |
| 6 | Voyage Rerank 3, then 3 Lite | Voyage | 3 Lite: 0.725; 3 was never measured | - | 3 calls a minute |

- **Normal models beat the special rerankers**, and one call orders all pieces.
- Cohere stands before Voyage because it never made a collection worse in three tests, and Flash-Lite did so in 3 of 13.
- **Removed, because they were worse than no reranker:** `bge-reranker-base` (0.520), Ministral 3B (0.440), the small local one (0.472).
- Cohere cuts a text over 510 tokens in pieces and counts each one. Our pieces have at most 510.

**In the product today** the reranker reads only the FIRST search of an investigation (D203): 26 instead of 23 of 39 important lines, 2 seconds more.

### How a Gemini model must be configured for ranking

Two settings, both measured, and together worth more than the gap between
flash-lite and Cohere's purpose-built cross-encoder:

```python
{
    "thinking": None,
    "generation_config": {
        "responseMimeType": "application/json",
        "responseSchema": {"type": "ARRAY", "items": {"type": "INTEGER"}},
    },
}
```

- **`thinking=None`** — MEDIUM costs 3.88 s and 930 thought tokens against
  1.28 s and 0, for an **identical** answer. Every Gemini tier ships MEDIUM.
- **A JSON schema** — gemma 45.5 s → 14.4 s, and the reply stops being prose
  wrapped around an answer.

`GeminiProvider.generation_config` carries it, the Gemini twin of
`OpenAICompatibleProvider.extra_body`. Step 2's claim extraction needs the same
field to get parseable output.

## Why the list is put together in `api/`

`rerank/` and `llm/` are both adapters, and an adapter may not import another one. So `rerank/` gets a plain function `complete(prompt, max_tokens) -> text`, and `api/reranking.py`, which may see both, builds the
list. That also makes a reranker easy to test without any provider.
