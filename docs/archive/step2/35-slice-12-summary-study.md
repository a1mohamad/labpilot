# Slice 12: the summary study (2026-12-05)

> **ARCHIVE since 2026-12-25.** The summary study day by day. The result, the decisions and every measurement stand on the live page of the same name. This is the whole old text of the page of the same name; that page says what is true today.

[Docs home](../../README.md)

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

**UPDATE 2026-12-06:** what is stored at ingest and who reads it is now **D151** on [36](../../step2/36-slice-12-second-look.md)
(the text summary and the united item are stored; the gate reads the text, the router the united item). The points
below stay as written.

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

**UPDATE 2026-12-06:** the round was finished and the user chose the planner design; see below.

## Round 2b and the planner design (2026-12-06)

The big pairs and the router of round 2 were run, then three new tools were tried (scratch: `plan_v7.py`,
`sum_match.py`, `sum_plan.py`; details in `SUMMARY_STUDY_2026-12-06.md` there). Gemini 3.5 Flash-Lite, 3 runs a cell.

**Why the part summaries looked weak on big pairs.** The whole gap was one question: F1's vague question names no
algorithm, and F1 holds about ten. With all 31 part summaries the planner chose a different algorithm in each run;
with the text summary it always chose DQN. On F1's clear questions the part summaries were equal or better. The part
summaries themselves are good (SB3's DQN block holds every key setting with its value).

**The new tools.**

- **Planner prompt v7:** a procedure (find the subject, match the places on A and B, see what may differ), a `focus`
  field written before the queries, and a query aimed at ONE place with several exact names. The product prompt's
  example ("learning rate 3e-4 cosine decay") pulled almost every plan toward learning-rate queries; v7's example comes
  from another field.
- **v8:** v7, and each query may name the `file` that holds its place.
- **The match table** (code, no model): every setting of both sides is read completely (all default arguments, class
  fields, argparse defaults, Go constants); files that do the same job are paired by the words of their paths and the
  names they share; the table lists the settings with the SAME NAME and a DIFFERENT VALUE (S1: `learning_rate` A
  `0.0001`, B `0.00025`). A renamed setting is not found, and the table says so.

**A weakness of the scoring found on the way.** The study scores with keyword search (BM25) and a pool of 8 chunks a
side. SB3's `dqn.py` repeats every setting name in its docstring, so a query of names lands on the docstring and the
chunk with the values falls out of the pool: plans that named exactly the right file and settings scored 0. So the
plans were ALSO scored by **file reach**: an item counts when the plan names a file that holds it on each side. With the
router (D145) reading whole files, that is the planner's job. On a one-file side it is trivially full, so only
multi-file sides tell.

| # | measurement |
|---|---|
| **M43** | **Planner inputs, round 2b and the new tools**, Gemini 3.5 Flash-Lite, 3 runs a cell, 11 pairs (WS1 left out). **Chunk reach, big pairs** (sum of runs, clear + vague): today's map 90, U+text 140, parts+U 112 (prompt ~36K, 53K on F1 and R2), M+parts+U with v7 155. **F1 vague over 6 runs:** U+text 8/11/8/8/8/8, parts+U 0/0/1/11/0/3. **File reach with v8, run by run** — small code pairs: U+text 64/66/65, parts+U 66/64/65, M+U+text 66/65/67, M+parts+U 64/65/64; papers: U+text 55/52/52, parts+U 52/51/45 (one call lost); **big pairs: U+text 55/53/58, parts+U 59/52/49, M+U+text 63/69/66, M+parts+U 58/64/62**. The match table is the only change whose gain is larger than the run-to-run noise (its worst big run beats the best run without it); it fixes the SUBJECT of a vague question on a repository with many algorithms (F1 and R2 vague: 0-4 of 28 without it, 9/9/9 with it, in every run of v7 and v8). U+text and parts+U are equal within the noise. **Router** (files picked on the big pairs, of 228): every menu 202-209, U 207, the tree alone 207. **Found:** U cuts a function's default arguments after 8 ("..."), so SB3 DQN's `target_update_interval` and `exploration_final_eps` are not in U. **Not measured:** the final answers that follow a plan; the product's real search (keyword + meaning + rerank) on these plans |

| # | decision |
|---|---|
| **D153** | **(UPDATED 2026-12-06 by D155: prompt v10 and U2.)** **What the planner reads** (the user, 2026-12-06, after M43): for EACH side its text summary (D144) and its united item (D151), and the MATCH TABLE when both sides are code. A paper side's united item holds its claims under their section titles, so the claims always reach the planner when one side is a paper (D146). The part summaries are stored at ingest (they are made anyway for the text summary) but the planner does NOT read them by default; they are kept for the vague-to-clear step. The planner prompt follows v8: a `focus` first, then queries, each with the `file` that holds its place. The outline (`prompts/corpus_map.py`, the "map") is no longer read by anything, so it is deleted when the planner changes (D142). The size on a big pair is about 16K tokens, so the planner route needs a rule by size (Gemma takes 16,000 tokens a minute) |
| **D154** | **The work that follows from D151 and D153** (the user, 2026-12-06; nothing is run or built yet). (1) **Ingest:** each side stores its map-reduce text summary, its part summaries and its united item; a paper side's claims are made at ingest (they are inside its united item); the stored version of the summary goes up, so old summaries are made again; the united item keeps EVERY default argument (the cut after 8 is a bug of the study tool). The match table is made by code when both sides exist. (2) **Router:** it reads the united item; for a clear question on a medium or big pair, the files the planner names become the files the router reads whole (how many calls this takes is a design point). (3) **Bug hunt:** the checklist (it reads the text summary and B's united item instead of part headers cut at 6,000 characters, problem S12-12), the 24K mix (D148) and the skeptic are designed and measured TOGETHER, as one job. (4) **The final answer** reads the longer new summaries; the user expects little harm; it is measured in slice 13. (5) **Routes:** the gate prompt grows to about 2,400 tokens (its route was sized for 1,500) and the planner prompt to about 16K on a big pair; `TASKS` in `llm/routes.py` and its tests change with them |

## Round 3: improving the planner from its failures (2026-12-06, evening)

The user asked for a general improvement method that does not overfit. The study used the standard one: **error
analysis** (read every miss, note why, group the notes into kinds of failure, count them, fix the biggest kinds),
**ablation** (remove one part to see what it gives), and a **held-out test set** that the fixing never looks at (the
OPRO paper reports scores on the tuning set 5-20% above the test set). Development set: the 11 study pairs. Test set:
three NEW pairs downloaded with the user's yes (minGPT against nanoGPT; the LoRA paper against `loralib`; torchvision's
ResNet and recipe against timm's), with keys written before any run.

**The three kinds of failure** (69 of 253 item cells reached in less than half of the plans): (1) a part is spread
over several files: what it inherits (a parent class), what it builds (its network or model) and what it calls; (2)
something exists on ONE side only (an option, a keyword, a check, a whole file); (3) a vague question on a work with
many parts covers only one part.

**The fixes, all general:** prompt **v10** (a vague question on a many-part work covers up to three parts; follow the
parent class); **+S** by code (the router also reads the DEFINITIONS the named files import, parent classes first,
at most 8,000 tokens a side, instead of whole files as in +X); **v11** = v10 + "only on one side" lists made by code.

| # | measurement |
|---|---|
| **M44** | **Round 3, Gemini 3.5 Flash-Lite, 3 runs, file reach** (an item counts when the router reads its place: a named file read whole, or a +S definition that holds its line). **Development set** (11 pairs), with +S, run by run: v8 small code 70/70/70, big 75/81/79; v9 big 73/84/81; **v10 small code 70/70/70, papers 50/52/52, big 77/86/81** (R2 vague 15/15/15, was 9/9/9); v11 big 82/79/63 (R2 vague 11/4/9). +X against +S on v8 big: 70/75/72 reading ~38K tokens against 75/81/79 reading ~27K (named files alone ~19K). **Test set** (3 new pairs, of 150): v8 132, **v10 139**, v11 135; the big new pair: v8 7/7/7 and 7/7/7 (router reads ~34K), v10 8/8/7 and 8/9/8 (~47K), v11 8/8/8 and 7/8/9 (~64K). +S added nothing on the test pairs (none needed a dependency) and costs nothing then. Chunk reach (keyword search, pool of 8) stays low and noisy for every prompt (test: 32, 28, 22 of 150). **Reading:** v10 is the best on both sets; its gain on the test set is small (+7 of 150) but in the same direction; the only-in lists do not help the planner. The test set is small (3 pairs), so this is a strong hint, not proof |

**Proposed, not yet agreed by the user:** the planner prompt is v10 (with U2: full paths and every default argument),
the router adds +S, and the only-in lists stay out of the planner.

## Router or planner as the file chooser (2026-12-06, late)

The user asked for a fair comparison of the two choosers, measured before any decision. Gemini 3.5 Flash-Lite.

| # | measurement |
|---|---|
| **M45** | **File choice and answers, router (D145 picker, U2 menu, with and without the one-side lists) against planner v10; all with +S.** File reach, 3 runs: development big pairs router 67/81/66 (reads ~42K), router + lists 82/90/82 (~42K), planner 77/86/81 (~26K); papers router 58/58/58, planner 50/52/52; test pairs (of 150) router 150 and router + lists 150 (~78-82K on the big new pair), planner 139 (~47K). The lists help the router's choice, though they hurt the planner (v11). **At equal cost** (router cut to its first 3 files a side, no new call): development big 68/80/77 (~32K) against the planner's 77/86/81 (~26K), so the router's lead came from reading more. **End to end** (one compare call reads the chosen code and lists differences, one judge call checks the key items; 5 big pairs, clear and vague, 2 runs): planner 55/57 (~30K read), router 3 files 50/55 (~35K), router 6 files 52/55 (~47K): within the noise, the planner equal or best with the least reading. The answers are short (~6 lines) and state far fewer items than the chosen files hold, so the compare-and-answer step now loses the most (a guess to test). Big prompts needed a 45 s first-piece wait on Flash-Lite |

**Not decided:** the user chooses after reading M44 and M45.

| # | measurement |
|---|---|
| **M46** | **Answer prompt v2** (the compare-and-answer call works file pair by file pair, and checks a list of candidates made by code: the match table and the one-side lists), router 6 files with the lists, the same 5 big pairs and questions, Gemini 3.5 Flash-Lite, 2 runs: key items the answer states **66 / 68** against 52 / 55 with the old answer prompt (planner + old answer 55 / 57); the worst new run is above every old run; ~48K read; 9 lines an answer instead of 6. The largest gains are on behaviour and one-side differences. **The planner with answer v2** on the same cases: **61 / 65** (run 2 lost one answer to "model busy", a 5-item question where run 1 found 3, so about 65 to 68), ~32K read: close to the router (a gap of 0 to 5 items) with about a third less reading. **Not tested:** which of the two changes of v2 gives the gain |

| # | measurement |
|---|---|
| **M47** | **Three file choosers on ALL 14 pairs, answer v2, Gemini 3.5 Flash-Lite, 2 runs** (key items the answer states, run 1 / run 2): planner v10 **143 / 144**; old router (D145, up to 6 files a side, with the one-side lists) **155 / 153**; router with a 32K-token budget a side (its ranked picks cut by code) **146 / 140**. Tokens read on the big pairs: ~27K, ~42K, ~40K; on the new pairs ~27K, ~37K, ~26K; the same for all three on small code and papers. The old router is about 7% better, above the noise, for about 40-55% more reading on big and new pairs. A budget in the router's prompt (16K) made it choose too few files (big pairs 56/58/47 file reach). Why the router read so much on some pairs: its cap counts FILES, and repos with few but big files (BG1: 5-6 files a side) lose nothing to a 6-file cap. NB2's notebooks are about 174K tokens with their cell outputs: notebook outputs should be stripped before a comparison read (open) |

**UPDATE 2026-12-19 (a scoring bug):** S3's key ids are numbers, and the judge's ids were compared as text, so every hit on S3 was lost (M45 to M47: 0 of 156 in `e2e.py`). All versions lost it in the same way: the comparison stands without S3, the totals are too low → [38](38-slice-12-vague-to-clear-study.md#2026-12-19-the-full-test-of-c12-day-1-stopped-by-the-quota).

By question kind (the same answers): clear questions planner 76 / 76, old router 78 / 77, budget router 77 / 76 (equal);
vague questions 67 / 68, **77 / 76**, 69 / 64. So the old router's lead is almost all on vague questions. **Decided
in D155 below.**

| # | decision |
|---|---|
| **D155** | **(Item 1 REPLACED 2026-12-20 by D169: the router chooses the files, [39](39-slice-12-what-is-left.md).)** **Who chooses the files, and how the answer is written** (the user, 2026-12-06, after M43 to M47). (1) The **planner chooses the files** by default: prompt v10 (a `focus` first; each query names the `file` that holds its place; a vague question on a work with many parts covers up to three parts; follow the parent class), reading for each side the text summary and the united item U2 (every file line with its full path, every default argument), plus the match table when both sides are code. (2) The reading adds **+S**: the definitions the chosen Python files import (parent classes first), at most 8,000 tokens a side, not whole files. (3) The **answer prompt is v2**: it compares file pair by file pair and checks a list of candidates made by code (the match table and the one-side lists). (4) The **router** (the D145 picker with the one-side lists, up to 6 files a side) is **kept as a candidate for vague questions**: there it found about 15% more (M47, vague 77 / 76 against 67 / 68), while on clear questions all choosers were equal. The final choice is made after the vague-to-clear step is built and measured on the same pairs (vague-to-clear + planner against the router on the original vague question). Open from M47: strip notebook outputs before a comparison read **UPDATE 2026-12-22 (D172, D174, D175, [41](../../step2/41-the-redesign.md)): no planner; chosen files are not sent whole on a big pair; links replace +S** |

**UPDATE 2026-12-11 to D155 item 4:** the vague-to-clear step is designed (a general rewrite node before the planner,
not built and not measured) → [current status](../../status/history.md#slice-12-vague-to-clear-what-we-agreed-2026-12-11).
The router stays a candidate until "rewrite + planner" is measured against it (V13 there).
