# The vector store

[Docs home](../README.md)

*Where uploaded works live: Postgres with pgvector, on the free Supabase plan. As it is in the code on 2026-12-25 (`labpilot/store/`). How it was designed, measured and repaired in September, with every number →
[the archive](../archive/step1/vector-store.md).*

## The tables

| table | one row is | note |
|---|---|---|
| `artifacts` | one upload: id, name, side A or B, embedder, width | the id is the side plus a hash of the content, so the same file is stored once |
| `chunks` | one piece: text, header, file, lines, vector | for the SEARCH only |
| `files` | the whole text of one file (D201, 2026-12-25) | every step that reads code reads this table |
| `saved_results` | a summary, claims, a verdict, what a check found | [saved results](../step2/29b-slice-9-followups.md) |
| `checkpoints` and three more | a saved chat | made by LangGraph → [chat memory](../step2/17a-chat-memory.md) |

Everything of an upload goes away with its row in `artifacts` (`on delete cascade`). `python -m scripts.setup.setup_checkpoints` makes all tables, and it is safe to repeat.

## Rules, and why

- **The embedder is written on the upload, not on each piece.** So the pieces cannot disagree. The search refuses a vector of another model; without that it would return nonsense and no error.
- **One upload is one transaction.** Pieces are written in groups of 96 to save memory, but all or none stay. Half a repository would give wrong answers with full confidence.
- **The vector column has no fixed width,** because the embedders have different ones.
- **No second copy of a truth:** no counter of pieces, no side on each piece.
- **Sort by the DISTANCE** (`order by v <=> q`), never by a score made from it: only that form can use an index.
- **A vector comes back with about 7 right digits** (float4). A text comes back exactly.

## No index: every search looks at all pieces of one upload

This was measured three times, and the first two answers were wrong because of the test data (random vectors, too few rows).

| | exact search | with an HNSW index |
|---|---|---|
| 5 real repositories, 9,929 to 24,364 pieces, local | 34 to 108 ms | 0.4 to 1.9 ms |
| finds the true best | always | 86% to 100%; 100% after tuning |
| place for each piece | 8 KB | 20 KB |

**Decision: exact search.** 34 ms do not matter beside a model call of many seconds, the answer is always right, and 500 MB is the limit that hurts. Slice 8 confirmed it on the real database: 2.9, 6.1 and 11.3 ms for 335, 729 and 1,387 pieces.
Only TIME can open this question again, at about 20,000 pieces in one upload. The form would then be: one part of the table for each upload, `hnsw.ef_search = 100`, half precision.

## The connection

- Use the **session pooler**, port **5432**: `postgresql://postgres.<ref>:<password>@aws-0-<region>.pooler.supabase.com:5432/postgres`. Port 6543 refuses prepared statements, and that looks like a fault in our code. The direct address works only with IPv6.
- The user is `postgres.<project-ref>`. A wrong region answers "Tenant or user not found".
- A statement may take 2 minutes; an open transaction has no limit. Supabase allows 15 connections in all, and our pool has 8.
- The free project sleeps after a week without use.

## Free places for vectors (their own pages, 2026-09-05)

Supabase 500 MB of disk and **500 MB of memory** (the real limit: 10 s for a search over 30,000 pieces, 150 ms on a local machine) · **Neon** 0.5 GB with up to 8 GB of memory, also Postgres, so it would need one changed line · Qdrant 4 GB, needs another client · Pinecone and Zilliz have no exact search ·
Upstash takes at most 1,536 numbers a vector. **If we ever move: Neon.** The question of a card was not checked for Qdrant, Pinecone and Zilliz.

## Tests against a real database

They skip without `DATABASE_URL`, so **read the skips** (`pytest -q -rs`) before you believe a green run. CI has its own Postgres. Each run uses its own schema with a random name, because one common name let two runs delete each other's tables; and the schema is set when
the connection starts, because the pooler forgets a later `set search_path`.
