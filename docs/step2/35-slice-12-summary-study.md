# Slice 12: the summary study (2026-12-05)

[Docs home](../README.md)

The user's roadmap for big repositories: **(1) a good SUMMARY of each side, (2) turn a vague question into a clear
one, (3) search with the router** (the router was measured in the scratch study of 2026-12-03 to 12-04). This page is
step 1. All numbers come from scratch scripts in `labpilot-pairs/harness/second_look/` (the full tables are in
`SUMMARY_STUDY_2026-12-05.md` there), not from the product path. No product code is changed yet.

## What was compared

Every piece was built once per side, as ingest would build it, on 14 keyed pairs (10 small, 4 big):

| piece | made by | cost |
|---|---|---|
| today's summary (`SUMMARY_VERSION` 1) | one call on the FIRST 12,000 tokens of the side | 1 call |
| map-reduce text summary | parts of at most 12,000 tokens (whole files; a bigger file is cut between its chunks), one call per part, all parts at the same time, then one call joins them (at most about 1,000 tokens, five fixed sections) | small side 1 to 6 calls, big side 11 to 18 calls; 5 to 47 s a side |
| code cards v2 | code, no model: `ast` for `.py` and notebooks (functions, classes, defaults, top-level settings; magic lines removed), regex for Go and Rust | 0 calls |
| folder tree with sizes | code | 0 calls |
| outline | the product map (`build_map`) from the chunk headers | 0 calls |
| claims | the product claims prompt, groups of about 2K, at the same time | papers only |

Three uses were measured: the router's file picks, the gate, and the planner's search queries. The planner was scored
with a keyword search (BM25) over the product chunks and a pool of 8 chunks a side: an item of the key counts when the
pool holds its place on each side. No embeddings and no rerank (the product search needs the database).

## M36: the results (Gemini 3.5 Flash-Lite, 3 runs)

| # | measurement |
|---|---|
| **M36** | Summary study, round 1, Gemini 3.5 Flash-Lite, 3 runs, 14 pairs. **Content** (by hand, 1 build): the map-reduce summary covers ~10 of 10 key items of S1, ~4.5 of 6 of PPO1, ~7-8 of 12 of NB2; today's summary ~0, ~0-1 and ~2, because it reads only the first 12K (for S1 only `buffers.py`). **Planner** (items reached, run by run): small vague (of 35) outline only 3/11/1, + today's summary 3/1/2, + map-reduce text + cards 13/13/13; big clear (of 49) outline only 11/12/28, + map-reduce text 27/29/25; big vague (of 76) 7 to 23 with every input. Today's summary adds nothing to the planner. **Router picks:** cards v2 + tree R3 9/9/9, R1 6/7/7; tree alone R3 9/9/9, R1 6/6/6 (0.8K tokens against 14.4K); text summaries do not help picking. **Gate:** every answered verdict right with today's summary and with the map-reduce summary (18 small cases and 8 big cases, 3 runs each). **Strong planner** (Gemini 3.6 Flash, 1 run): not better. **Cost found:** Flash-Lite thinks first, so a final summary needs `max_tokens` 12,000 (4 of 11 were cut at 4,000); Flash-Lite has a free DAILY limit of 500 calls a key (the study used all three keys on 2026-12-05) |

**What is proven:** the map-reduce summary holds the facts that today's summary misses, and the gate is right with it.
**What is not proven:** which planner input is best (the new inputs are within the noise of each other), and whether
any input solves a vague question on a big repository.

## D144: the stored summary is map-reduce

| # | decision |
|---|---|
| **D144** | **The summary stored at ingest (D110) is the map-reduce summary, and the gate reads it.** Parts of at most 12,000 tokens made of whole files (a bigger file is cut between its chunks); one call per part, all at the same time; one final call joins the part summaries into at most about 1,000 tokens, with fixed sections (what it is, where things are, how it works, key settings and numbers, inputs and checks). Prompts are general and explicit; `max_tokens` leaves room for a model that thinks first. It replaces `SUMMARY_VERSION` 1 (the first 12K only). Measured in M36 |

UPDATE 2026-12-05 to D143: D143 guessed groups of 40,000 to 50,000 tokens. The study used parts of 12,000 tokens,
because many small calls run at the same time and each part summary keeps more detail. The rule "a file is never cut"
became "whole files are packed; only a file bigger than one part is cut, between its chunks". The other points of
D143 (groups follow files and folders) are kept.

## Agreed with the user, not numbered yet

- **Code cards v2:** a paper gets claims, never a code card (both are "a short version of one side"). A notebook card
  is made like a `.py` card, cell by cell, magic lines removed, plus the top-level settings. The folder tree is part of
  the cards by default; it is split out only if a measurement shows that one package hurts.
- **A paper side always sends its claims to the planner.**

## Round 2, in progress (2026-12-05 evening)

The user's two new ideas: **(1) the united item:** outline + code cards + tree in ONE piece for code (each name with
its line numbers), outline + claims for a paper (claims under their section titles); made by code. **(2) keep the
part summaries:** each part summary (at most about 1,000 tokens) is stored at ingest, and the planner gets ALL of them
instead of the one final summary.

Done (Flash-Lite, 3 runs, sum of runs, clear + vague): small code pairs, of 210: outline only 58, detailed 85,
text + united item 87, part summaries + united item 89. Paper pairs (S3, ADAM1, OTP1): 51 to 78, very noisy. The
big pairs and the router were NOT run: the daily limit stopped the study. A computed ceiling (no model): with the
best 8 chunks a side, 64 of the 76 big-pair items could be reached, while the planner reaches 7 to 23. So the pool is
not the blocker; the planner's 2 to 5 queries are. A better summary alone will probably not solve vague questions on
big repositories (a guess).

**Next:** the big pairs and the router for round 2; then the user chooses what is stored at ingest and what each
step reads; then the code step. Then the vague question.
