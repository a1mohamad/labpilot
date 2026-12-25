# Slice 12: the summary part, built (2026-12-07)

> **ARCHIVE since 2026-12-25.** How the summary part and the claims were built on 2026-12-07 and 12-09. The result, the decisions and every measurement stand on the live page of the same name. This is the whole old text of the page of the same name; that page says what is true today.

[Docs home](../../README.md)

*Written 2026-12-07. The code of D144, D146, D151 to D155 is in the product, on `feat/big-repos`, not committed.
Claude wrote it on the user's request. The decisions come from [35](../../step2/35-slice-12-summary-study.md) and
[36](../../step2/36-slice-12-second-look.md); this page says what was built, what was decided while building (D157, D158,
D160, D162 to D164), and what was measured (M48 to M51).*

**UPDATE 2026-12-09:** the code is committed, pushed and merged to `main` (the user). D165 (claims at upload) was
decided on this day, and D165 to D167 were built on the same day on `feat/big-repos` (not committed); see
[the claims of a paper](#2026-12-09-the-claims-of-a-paper-d165-to-d167-m52-to-m55) below.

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
| **D160** | **(UPDATED 2026-12-09 by D165: the claims of a paper ARE made and stored at upload; U2 stays made at question time.)** **U2 is made by code at question time, not stored.** It takes milliseconds from the chunks, and a stored copy would go stale when the claims of a paper are saved later. The claims of a paper are not made at upload; the planner uses them when they are saved |
| **D161** | REPLACED by D162 (2026-12-07). |
| **D162** | **The order before `measure`, and who makes a summary** (the user, 2026-12-07). (1) The rewrite and the two summarize steps run at the same time: the rewrite reads only the chat (the question, the earlier questions, the last answer), a summary only its file. (2) The planner runs when all three are done. (3) The gate runs after the planner, because the choice after it reads the plan (a question about one file or no file is never halted, D107). (4) `measure`. The summarize steps read the summary the upload stored and make it ONCE only when the upload missed it, then store it (D110). The planner only READS the stored summary, so a summary is never made twice and a failed one costs no second call. A step that turns a vague question into a clear one goes between (1) and (2). `scripts/setup/backfill_summaries.py` makes the missing summaries of uploads made before `SUMMARY_VERSION` 2 |
| **D163** | **The answer reads the WHOLE summary, and gets the room for it** (the user, 2026-12-07, after M50). The longer summaries took room from the evidence (two tests: pairs read whole before would be searched); nothing showed missing information. So `PROMPT_EXTRAS_TOKENS` 2,000 -> 5,200 and `PROMPT_BUDGET` 30,000 -> 33,200 (the evidence keeps the room it had); the answer routes are sized 34,200. A summary is cut only past 2,100 tokens (the prompt's 700-word limit, `SUMMARY_SAFETY_TOKENS`), with a log line: only a broken answer reaches it. Whether a SHORT summary gives better answers was measured: no (M51, D164) |
| **D164** | **The answer keeps the FULL summary; no short summary is made** (2026-12-08, after M51; the user asked Claude to measure and pick the winner). Neither a short guide made by a second call, nor the long + short written by ONE merged final call (the user's idea, no extra call), gave a gain beyond the noise once compared on the same day. The merged call also made the long summary a little poorer (shorter, fewer settings), and the planner and the gate read it. So nothing is built; D163 stands |
| **D165** | **The claims of a paper are made and stored at upload; U2 stays made at question time** (the user, 2026-12-09; not built). Why: a paper does not change, so its claims do not change; under D160 the claims step ran AFTER the planner, so on the first question about a paper the planner saw its section titles but no claims, against the agreement of 2026-12-05 ("a paper side always sends its claims to the planner") and D154 item 1. The cost is the same as before (the claims were made on the first question anyway), only earlier. (1) **At upload**, a side that is not code (D146) gets its claims, at the same time as its summary calls, and they are stored only when EVERY claim group answered (never a half list, S12-18), with a version number like `SUMMARY_VERSION`, so a new claims prompt makes them again. (2) **At question time** the claims step only READS the stored claims; when they are missing (a failed call at upload, or an upload made before this change) it makes them ONCE and stores them. It runs beside the two summarize steps, BEFORE the planner (like D162), so the planner always gets the claims. (3) **U2 is not stored:** code builds it from the chunks in milliseconds with no model call, and built at question time it always comes from the newest code (a stored U2 would need a version and a rebuild after every change of the U2 code). It reads the stored claims |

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

**UPDATE 2026-12-19 (a scoring bug):** S3's key ids are numbers, and the judge's ids were compared as text, so every hit on S3 was lost (M51: 0 of 364 in `ab_summary.py`). All versions lost it in the same way: the comparison stands without S3, the totals are too low → [38](38-slice-12-vague-to-clear-study.md#2026-12-19-the-full-test-of-c12-day-1-stopped-by-the-quota).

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
- Vague to clear is next. UPDATE 2026-12-11: designed (not built, not measured): a general rewrite node fills the
  slot of D162 (after the summaries and claims, before the planner) →
  [current status](../../status/history.md#slice-12-vague-to-clear-what-we-agreed-2026-12-11).
- ~~D165 is not built.~~ UPDATE 2026-12-09: D165 to D167 are built (section below).
- A paper over 100 claims is tuned in slice 13 (`CLAIMS_KEEP`, the rank prompt); the big papers have no answer key.

## 2026-12-09: the claims of a paper (D165 to D167, M52 to M55)

*Measured and built by Claude on the user's request of 2026-12-09, on `feat/big-repos`, not committed. Scratch:
`labpilot-pairs/harness/second_look/` (`side_share.py`, `repo_share.py`, `claims_count.py`, `big_paper_summary.py`,
`claims_rank.py`); three papers downloaded with the user's yes to `labpilot-pairs/big_papers/` (arXiv 2301.04104
DreamerV3, 2304.07193 DINOv2, 2312.00752 Mamba; nine other candidates were downloaded to find the sizes and are
not used). Network: NetConnect Innovations (Frankfurt), Google answered on all 4 keys.*

| # | measurement |
|---|---|
| **M52** | **Claims from ALL of a big CODE A (the study of 2026-12-01/02, written down now).** Six big pairs whose A is code; the product claims prompt in ~2K groups with no 28K stop gave 221 to 1,310 claims a pair (3,755 in all), and they covered 59 of 72 key items, while the 28K stop gave nothing on all six. Gemini 3.5 Flash-Lite, 2 claim runs that agree; the audit and scan after it 1 run, very noisy. **Measured on code A only;** one day later D146 stopped claims for code, so it says nothing about papers |
| **M53** | **Code or text: the share of tokens** (no model). The 22 study pairs are all 0% or 100% code (they were cut down to their main files). Ten whole repositories read as a git upload reads them (the product's walker and chunker): code is 73.5% (stable-baselines3, a big `docs/`) to 98.3% of the tokens, and EVERY one has text files (README, CHANGELOG, docs). So "every file is code" (the old rule) called all ten a paper. The old list of four code suffixes saw only 48% of openai-baselines as code |
| **M54** | **How many claims a paper gives** (product claims prompt v5, ~2K groups, no 28K stop, Gemini 3.5 Flash-Lite, 2 runs, 216 calls, 0 groups failed). Run 1 / run 2: S3 (4K tokens) 39 / 44; ADAM1 (17K) 52 / 63; PA1 (20K) 87 / 86; OTP1 (22K) 113 / 112; WS1 (19K) 128 / 140; DreamerV3 (32K) 218 / 155; DINOv2 (41K) 241 / 199; Mamba (63K) 251 / 267. So a paper of about 20K can already pass 100, and the count moves by up to 30% between runs |
| **M55** | **Rank the claims and cut** (the user's idea). One call reads the paper's map-reduce summary (made with the product prompts) and the numbered claims and gives the order of ALL of them (prompt in `prompts/claims_rank.py`); compared with the paper order, the method claims first, a random order, and the same call WITHOUT the summary. Gemini 3.5 Flash-Lite, 1 rank call per paper, run and variant (32 calls, at most 19 s each; the model left out 0 to 5 of 251 numbers). **Scored on the key items where A states a fact** (31 items on the 5 keyed papers), by patterns Claude wrote from the keys and checked by eye: a model judge was not usable (it marked OTP1 0 of 4 while its claims plainly state all four). On the two keyed papers over 100 claims (WS1, OTP1; 19 items over the 2 runs), items still covered after the cut, rank with summary / without / paper order / random: **keep 100: 19 / 19 / 17 / 18; keep 50: 18 / 15 / 11 / 12; keep 30: 17 / 10 / 9 / 9.** The three papers under 100 claims lose nothing at 100. Reported results are 20% to 52% of all claims of the big papers, and 0% to 16% of the 100 kept by the rank. **Limits:** only 2 keyed papers pass 100; 2 runs; patterns written by Claude; the big papers have no key, so their cut is judged only by the share of results |

| # | decision |
|---|---|
| **D166** | **A side is text (a paper, a standard, a report) when its text files hold MORE than half of its tokens**; code is every suffix the walker reads as code (now in ONE shared module, `labpilot/file_kinds.py`) plus `.ipynb`. Only the text files of such a side give claims (a script beside a paper is never sent). The planner and U2 use the same rule, so a paper with a small script still shows its claims, and a repository with a README is still code. Measured in M53 (the user agreed on 2026-12-09 to decide by the share of tokens) |
| **D167** | **A paper is read whole for claims, and a list longer than 100 is ranked and cut** (the user's idea, 2026-12-09, after M54 and M55). (1) The 28,000 stop is gone; `CLAIMS_BUDGET` is now 200,000 tokens, only a guard against a whole book (a guess, not measured). (2) More than `CLAIMS_KEEP` = 100 claims (the user's first guess; slice 13 tunes it): one call on the new `claims_rank` route reads the side's stored summary and the numbered claims and gives the order; the top 100 are kept in their own order. Without a summary the rank still runs (M55: weaker). (3) When no tier ranks, the method claims are kept first and the reported results last. (4) The key of the saved claims names the rank wording and the kept number (`claims:A:v5r1k100`), so the lists of the old rules are never read back. (5) The claims are quiet like the summary: the page no longer lists them as made or reused analysis, because they are read on every question |

**UPDATE 2026-12-09 to D165 (built):** at upload, side A starts its summary and its claims at the same time; only
the rank step waits for the summary (`api/stored_at_upload.py`). The claims are saved only when every group
answered. At question time the claims step runs at the start, beside the rewrite and the two summaries, and the
planner runs after it; nothing after the search asks for the claims again. A known cost: when the upload missed the
claims, the first question makes them even when the gate then halts the pair or the pair is read whole; normally the
upload has made them and this step only reads them. A summary the upload missed is being made at the same time by
its summarize step, so in that rare case the rank runs without it.

**What was built:** `labpilot/file_kinds.py` (the shared code suffixes, `is_program`), `ingest/side_kind.py`
(`text_share`, `is_text_side`), `prompts/claims_rank.py` (the measured prompt, `CLAIMS_KEEP`,
`CLAIMS_RANK_VERSION`), `agent/claims_order.py` (the tool and `read_order`), `api/claims.py` (D165 to D167),
`api/stored_at_upload.py` and the upload route, `agent/graph.py` and `agent/choices.py` (the claims before the
planner), `api/saved.py` (the key, quiet), `api/planning.py` and `prompts/united.py` (D166), `llm/routes.py`
(`claims_rank`: small, strength 3, 30K, 12K, 40 s) and `llm/stand_ins.py` (it reads the planner's bench until slice
13). `llm/routes.py` is 401 lines and is named in the long-module list of the architecture test.

**Tests:** new `test_file_kinds`, `ingest/test_side_kind`, `agent/test_claims_order`, `prompts/test_claims_rank`,
`api/test_stored_at_upload`; new and rewritten cases in `api/test_claims`, `agent/test_extract_claims`,
`agent/test_choices`, `prompts/test_claims`, `prompts/test_united`, `api/test_saved`, `api/test_ask_finders`,
`api/test_artifacts`, and three integration tests (the halted pair now reads A's claims; the claims are quiet).
Related unit and api tests: 1,739 passed, 1 skipped; related integration files (real Postgres): 62 of 62 after the
fixes. The full suite was not run. Mutation check (8 one-line breaks on kept copies, restored from the copies): all
8 caught, each by its own test.
