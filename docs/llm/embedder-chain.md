# The embedders

[Docs home](../README.md)

*An embedder turns a text into a vector, so that texts with a similar meaning can be found. How each model was tested → [embedders measured](../step1/embedders-measured.md) and
[the results of Step 1](../step1/measurements.md). The questions from before the choice → [the archive](../archive/llm/embedder-chain.md).*

## One model for one work

**Two vectors can be compared only when the same model made both.** So a stored work is tied to one embedder, and the name and the width of the model stand on every row. A second embedder is not a
backup for one question; it means that the whole work is embedded again. Never finish half a work with another model.

**The exception is the same model with another key.** The vectors of two Google accounts were compared and are the same to the last digit, so a work that stopped in the middle can be finished with the next key.

## The order

*From the code (`labpilot/embed/registry.py`, `MIGRATION`), ordered by what we measured on up to 20 collections of texts (2026-09-18). MRR says how high the right piece stands: 1.0 is always first.*

| # | model | provider | width | MRR | note |
|---|---|---|---|---|---|
| 1 | `codestral-embed` | Mistral | 1536 | **0.634** | made for code; 50,000 tokens a minute |
| 2 | `gemini-embedding-001` | Google, 6 keys | 3072 | 0.602 | slow: 30,000 tokens a minute and 1,000 texts a day for each key |
| 3 | `embed-v4.0` | Cohere | 1536 | 0.593 | shares its 1,000 calls a month with the reranker |
| 4 | `gemini-embedding-2` | Google, 6 keys | 3072 | 0.563 | newer, but weaker on 3 of 4 collections. Its vectors do not fit those of 001 |
| 5 | `mistral-embed` | Mistral | 1024 | 0.511 | the weakest of the big ones and by far the fastest |
| 6 | `bge-base-en-v1.5` | Cloudflare | 768 | 0.149 lower than the others, 4 of 4 | the last one |

**A big upload.** When the first model would need more than 6 minutes, the same list is ordered by time and not by strength. Over 2 minutes the person sees the estimate first (`api/ingestion.py`).

## Rules

- **A busy provider: wait and try again. A dead one: embed the work again with the next model.**
- **Count before you start.** The number of texts is known, so a work that cannot be finished with today's quota is not begun.
- **Google gives ONE vector for several texts** when they are sent as one list. Each text needs its own `Content` object.
- **A vector wider than 2,000 cannot have a normal index in pgvector** (measured on 0.8.2). A cast to half precision works, was 5 times faster on 2,000 rows (65 against 326 ms), and lost nothing in the top 10. The query must be written with the
  same cast, or the index is not used and nobody says so. LabPilot searches without an index today, because it is exact and fast enough → [vector store](../step1/vector-store.md).
