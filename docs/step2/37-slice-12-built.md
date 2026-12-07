# Slice 12: the summary part, built (2026-12-07)

[Docs home](../README.md)

*Written 2026-12-07. The code of D144, D146, D151 to D155 is in the product, on `feat/big-repos`, not committed.
Claude wrote it on the user's request. The decisions come from [35](35-slice-12-summary-study.md) and
[36](36-slice-12-second-look.md); this page says what was built, what was decided while building (D157, D158,
D160, D162 to D164), and what was measured (M48 to M51).*

## What was built, file by file

| piece | file(s) | decision |
|---|---|---|
| files rebuilt from chunks; notebook outputs emptied | `ingest/rebuild.py` | D155 |
| U2, the file map of a side | `prompts/united.py` | D151, D153, D160 |
| what a code file holds (settings, public names) | `prompts/_code_facts.py` | D153 |
| match table, one-side lists, candidates | `prompts/match.py` | D153, D155 |
| +S, definitions a named file uses (8K a side) | `retrieval/slices.py` | D155 |
| map-reduce summary (`SUMMARY_VERSION = 2`), part summaries stored | `prompts/summary.py`, `api/summaries.py` | D144, D151 |
| planner prompt v7 (the study's v10), pieces, budget 24K | `prompts/planner.py`, `api/planning.py` | D153, D155 |
| `focus` and a `file` per query | `agent/plan.py`, `agent/plan_schema.py` | D155 |
| the files the plan named | `agent/chosen.py`, `agent/find_differences.py` | D155 |
| answer v2, the compare step | `prompts/compare.py`, `api/difference_compare.py`, `api/difference_finder.py` | D155 |
| claims only when A is not code | `api/claims.py` | D146 |
| the order before `measure` | `agent/graph.py` | D162 |
| the whole summary in the answer, and its room | `prompts/builder.py` | D163 |
| routes: plan 24K, summary 26K ("many"), gate 3K, a new `compare`, answers 34.2K | `llm/routes.py`, `llm/stand_ins.py` | D152, D155, D158, D163 |
| summaries for uploads made before `SUMMARY_VERSION` 2 | `scripts/setup/backfill_summaries.py` | D162 |
| the old outline removed | `prompts/corpus_map.py` deleted | D153 |

## One question now

1. At upload: the map-reduce summary of the side is made and stored, and its part summaries when it has more
   than one group (D144, D151).
2. The rewrite of a follow-up and the two summarize steps run at the same time. A summarize step reads the stored
   summary; only when the upload missed it, it makes it once and stores it (D162).
3. The planner reads each side's summary (read only) and U2, and the match table when both sides are code; it
   writes `focus` and a `file` per query (D155).
4. The gate reads the two summaries (D162: after the planner).
5. The search or the whole reading, then the differences step: it reads the named files whole, +S and the
   candidates, and makes ONE compare call. The audit and the scan run only when A gave facts (a paper, D146), or
   as the fallback when the plan named no stored file or no tier answered the compare call. The judges read only
   the audit and scan findings.
6. The answer reads the whole summaries (D163) and the findings.

## Decided while building

| # | decision |
|---|---|
| **D156** | REPLACED by D163 (2026-12-07). |
| **D157** | **The saved differences key holds the named files, not the question.** The same files give the same differences, so a follow-up about them costs nothing. With no named file the key is the old one |
| **D158** | **`compare` reads the audit's bench until slice 13 measures it** (`llm/stand_ins.py`, `BENCH_OF`), so its route is not ordered by strength guesses alone. `accuracy.py` is written by a script and is not edited by hand |
| **D159** | REPLACED by D162 (2026-12-07). |
| **D160** | **U2 is made by code at question time, not stored.** It takes milliseconds from the chunks, and a stored copy would go stale when the claims of a paper are saved later. The claims of a paper are not made at upload; the planner uses them when they are saved |
| **D161** | REPLACED by D162 (2026-12-07). |
| **D162** | **The order before `measure`, and who makes a summary** (the user, 2026-12-07). (1) The rewrite and the two summarize steps run at the same time: the rewrite reads only the chat (the question, the earlier questions, the last answer), a summary only its file. (2) The planner runs when all three are done. (3) The gate runs after the planner, because the choice after it reads the plan (a question about one file or no file is never halted, D107). (4) `measure`. The summarize steps read the summary the upload stored and make it ONCE only when the upload missed it, then store it (D110). The planner only READS the stored summary, so a summary is never made twice and a failed one costs no second call. A step that turns a vague question into a clear one goes between (1) and (2). `scripts/setup/backfill_summaries.py` makes the missing summaries of uploads made before `SUMMARY_VERSION` 2 |
| **D163** | **The answer reads the WHOLE summary, and gets the room for it** (the user, 2026-12-07, after M50). The longer summaries took room from the evidence (two tests: pairs read whole before would be searched); nothing showed missing information. So `PROMPT_EXTRAS_TOKENS` 2,000 -> 5,200 and `PROMPT_BUDGET` 30,000 -> 33,200 (the evidence keeps the room it had); the answer routes are sized 34,200. A summary is cut only past 2,100 tokens (the prompt's 700-word limit, `SUMMARY_SAFETY_TOKENS`), with a log line: only a broken answer reaches it. Whether a SHORT summary gives better answers was measured: no (M51, D164) |
| **D164** | **The answer keeps the FULL summary; no short summary is made** (2026-12-08, after M51; the user asked Claude to measure and pick the winner). Neither a short guide made by a second call, nor the long + short written by ONE merged final call (the user's idea, no extra call), gave a gain beyond the noise once compared on the same day. The merged call also made the long summary a little poorer (shorter, fewer settings), and the planner and the gate read it. So nothing is built; D163 stands |

Also: the compare call's caps, not in the study: 20,000 tokens of named files a side and 4,000 of candidates
(`prompts/compare.py`); a named file that does not fit is left out and the prompt says so. The summary final
prompt is capped at 24,000 tokens; when the sections are bigger, each is cut to an equal share.

## Measured

| # | measurement |
|---|---|
| **M48** | **The match code was too slow for a big side**, and is fixed. Synthetic sides of N files: one-side lists took 0.6 s (200), 9.4 s (500), 172 s (2,000); match table 0.1 / 0.8 / 42 s. With a name index (`NameIndex`): lists 0.0 / 0.2 / 8.8 s, table 0.0 / 0.2 / 4.6 s. **The output is the same** on all 21 study pairs, read the product's way (0 different). One run each, this machine |
| **M49** | **One live run of the whole new path** on S1_dqn (1 run, 1 pair; the product's routes picked the models; one run is noise and proves only that the path works). Summary A: 5 parts + a final, 537 words, 17 s; B: 1 call, 458 words, 24 s. Planner 7 s: one focus line, both queries with their file. Compare 7 s: 10 differences (learning rate, buffer size, learning starts, batch size, train frequency, target update, exploration, Huber vs MSE, network size, gradient clipping) |
| **M50** | **How long the map-reduce summaries are** (no model call: the study's stored summaries, 34 = 17 pairs x 2 sides, 1 run each, Gemini 3.5 Flash-Lite, the same prompts as the product). Estimated tokens (3 characters a token): median 1,311, 90% at most 1,566, largest 1,727 (NB2 side B); words 323 to 668. So two summaries cost at most ~3,500 tokens (D163) |
| **M51** | **The summary block of the final answer, A/B** (2026-12-07 and 12-08; scratch `ab_summary.py`, `ab_merged.py`). The same 30 questions on 14 pairs, the same evidence (planner v10's choice, product answer prompt), Gemini 3.5 Flash-Lite, the M46/M47 judge; only the summary block changes. Key items found of 303, run 1 / run 2: on 12-07 full 75 / 72, short (a second call, ~150 words) 75 / 80, cut (first ~550 tokens) 68 / 74, none 68 / 69; on 12-08 merged long 84 / 81, merged short 76 / 89, and full again (the control) 78 / 81. **The control shows a day drift of +6 items for the same version**, so only same-day numbers compare: merged long and merged short are +3 over full (per question +0.10 items; better on 13 questions, worse on 7 and 9). Noise: the same question and version differ between runs by 0.65 items on average (up to 4); a version's total moves by 3 to 13 between runs. Items stated wrongly: 0 to 4 a run, no pattern. The summary helps a little (none is lowest) and cutting it hurts a little (cut below full on 12-07). The merged long summary: all 5 sections in 28 of 28, median 448 words (old 498), median 20 `name = value` settings (old 24) |

## Tests (2026-12-07)

Unit and api: 2,747 passed, 5 skipped. Integration (real Postgres, fake models): the full suite on the D162 order,
188 of 189 passed, and the one that failed passed alone and in the next run; after D163, the three files that
build answer prompts, 46 of 46. Old tests that checked the old outline and the old one-call summary were rewritten.
New test files: `test_rebuild`, `test_united`, `test_match`, `test_slices`, `test_compare` (prompts),
`test_chosen`, `test_difference_compare`; rewritten: `test_summary`, `test_planner` (prompts), `test_planning`
(api), `test_planner_over_the_store`, and two tests of `test_summaries_over_the_store`.

## Open

- The final answer with these pieces is measured in slice 13 (D154).
- The search does not yet look only inside a query's `file` (the queries still search the whole side).
- Two pairs give empty candidates (P1_rust_mio: Rust names are not read; P3_tomlkit): to check.
- `prompts/_hints.py` and `store.read_headers` are used only by tests now.
- Vague to clear is next.
