# Slice 12: vague to clear, the first study (2026-12-14 and 12-15)

[Docs home](../README.md)

*Written 2026-12-15. The design is on [current status](../status/current.md#slice-12-vague-to-clear-what-we-agreed-2026-12-11)
(V1 to V16). This page holds what was built in SCRATCH, measured and agreed in the first study session. **Nothing is
in the product code. No D number is given: D168 comes after the answer measurement (level 3).** Scratch:
`labpilot-pairs/harness/second_look/vtc_*.py`, results in `sum2_out/vtc_*.json`. Model: Gemini 3.5 Flash-Lite unless
named. Network: NetConnect Innovations (Frankfurt) on 12-14, ARVANCLOUD GLOBAL TECHNOLOGIES (Frankfurt) on 12-15;
Google answered on all 4 keys both times.*

## Where we are, in one view

```
 user question ──► [ REWRITE NODE ] ──► clear question ──► [ FILE CHOOSER ] ──► files ──► [ ANSWER ] ──► answer
                    level 1                                  level 2                         level 3
                    "is the rewrite good?"                   "were the right files read?"    "does the answer state
                                                                                              the key items?"
 STATUS             works in words (S3: vague              NO GAIN yet: the clear           NOT MEASURED
                    flag 128/132, clear questions          question does not raise file      (stopped by the user,
                    unchanged 32/46, 2 rows with an        reach, for the planner or the     2026-12-15; runs next)
                    invented name, asks on 18)             router (M59); it points too
                                                           NARROW (M60)
 NEXT               S4 = S3 + 5 general rules from the level-2 error analysis (G1 to G5), then levels 2 and 3
```

| question | answer today | proof |
|---|---|---|
| Does the node turn a vague question into a clear one IN WORDS? | yes | M58 (1 run, 189 dev questions) |
| Does the clear question make the chooser read the right files? | **no, not yet** (planner 275 → 267, router 314 → 305 of 383; inside the noise) | M59 |
| Why not? | it names too FEW places: the main file only (29 of 55 lost items), several more general kinds | M60 |
| Do the answers get better? | not measured | level 3 is next |
| Planner or router? | **not decided**, a separate later choice (V18) | M59 shows the router reads the right files more often, and reads ~30% more |

**UPDATE 2026-12-16 (the second study day, [section below](#2026-12-16-the-second-study-day-root-cause-and-a-new-design)):**
the ROOT CAUSE of "no gain" was found (M63): the rewrite did the PLANNER'S job (it named files, and the planner copied
65-80% of its files from the rewrite), so a wrong pointing could not be repaired. A new design that only CLARIFIES in
the user's scope, KEEPS the user's own words beside the clear question and adds ASPECT questions for a broad wish
reached **128 against 101** key targets for the user's words on the G2 screen (M65, **1 run, 25 questions**). This is a
first good signal, **NOT a solution**: run 2, the router in the same design, the three situation prompts (C4, C5),
the full keyed set, the answers (level 3) and the held-out pairs are all still open.

| question | answer on 2026-12-16 | proof |
|---|---|---|
| Why did the clear question not help? | it named files; the planner copied them; wrong pointing could not be repaired | M63 |
| Is there a version better than the user's own words? | a first signal: user's words + C2P + C3 aspects 128 vs 101 (run 1); user's words + C2P 114 / 119 vs 101 / 111 (2 runs) | M64, M65 |
| Is the "why different" gap to the router closed? | partly: 53 vs 38 (router 58); the gap is COVERAGE (how many files are read), not wording | M65 |
| Which gate for "already clear?"? | Decision 1 + one long question (tier 1); Decision 2 + the same question with its own cutoff (tier 2) | M61 |

**UPDATE 2026-12-17 (the third study day, [section below](#2026-12-17-the-third-study-day-rich-input-simple-output)):**
the user's diagnosis: the FINAL clear question was too detailed (file names and values in S3/S4; 40-80 words with long
lists of "kinds to check" in C2P/C4), and the details misled the choosers. A new design, **C9 "rich input, simple
output"** (it reads everything, fills small slots, and writes ONE plain question of about 13 words), raised the
ROUTER's file reach from a mean of 94 to **113 of 159** (3 runs each, the same day) and the planner's from 84 to 93,
reading about the same, and kept **45 of 46** clear questions unchanged (M67 to M71). A strong candidate for the
rewrite, **not proven**: level 3 (answers) and the held-out pairs are still open.

| question | answer on 2026-12-17 | proof |
|---|---|---|
| Does a SHORT final question beat the user's words? | yes at file level, with both choosers (router 113 vs 94, planner 93 vs 84, 3 runs each) | M67, M69 |
| Does it harm clear questions? | no: 45 of 46 kept (C9); level 2 equal on 11 more keyed questions (C8) | M70 |
| What is still lost? | mostly not the rewrite's job: the chooser misses entry and helper files; key items outside the user's scope; router noise | M71 |

## What was built (scratch only)

| piece | file | what it does |
|---|---|---|
| question set v2, frozen | `vtc_questions.py`, `vtc_questions_FROZEN_2026-12-14.py`, `vtc_questions.md` | 256 questions (dev 189, held-out 51, chat 16), see V17 |
| follow-up histories | `vtc_history.py` | the earlier answer of each pair, made once with today's pipeline, so every version reads the same chat |
| the node, all versions | `vtc_node.py` | context reader (summaries, U2, match table, part summaries, only-on-one-side lists) and the versions below |
| runner | `vtc_run.py` | one version on a question set; resumable; safe writes (`vtc_io.py`) |
| scoring level 1 | `vtc_score.py`, `vtc_judge_check.py`, `vtc_hand.json` | code checks (flag, unchanged, invented names) and a judge model, checked against hand labels |
| scoring levels 2 and 3 | `vtc_level2.py`, `vtc_pipe.py`, `vtc_targets.py`, `vtc_l2_report.py`, `vtc_vs.py` | file reach of each chooser on the 48 keyed dev questions; answer + judge (level 3) |
| error analysis | `vtc_erran.py` → `vtc_erran_S3.txt` | every key item the clear question lost, with its file |
| Decision 1 | `vtc_decision.py`, `vtc_d1_clear.py` | Gemini Decision 1 as the clear/vague decider and as a judge |
| DS3 composed | `vtc_ds3.py` | Decision 1 stage 1 + the S3 writer, built from measured rows (no new call) |
| day-2 job (not run) | `vtc_morning.sh` | probe, rewrites, levels 2 and 3 in order of importance |

**The versions of the node** (all return JSON `parts` and `merged`; from S2 on also `ask`):

| version | stages | what is new |
|---|---|---|
| `T0` | 0 or 1 | today's product: a first question is not rewritten; a follow-up uses the product prompt (`prompts/followups.py`) |
| `S1` | 1 call | structured sections, the written reasoning steps first (CoT), rules 1 to 11 |
| `S2` | 1 call | RULES2: fixes for the level-1 error kinds E1 to E9, and the `ask` field (rule 12) |
| `S3` | 1 call | S2 with the flag renamed `already_clear` (E10); code returns a clear question UNCHANGED |
| `S3N`, `S3P` | 1 call | S3 without the reasoning steps (CoT test); S3 with the part summaries (only 7 rows made) |
| `M3` (two stages) | 2 calls | stage 1 understands (clear? 3 to 5 readings tied to names), stage 2 chooses and writes; a clear question skips stage 2 |
| `DS3` | Decision 1 + 1 call | Decision 1 decides "already clear?"; only a not-clear question goes to the S3 writer |
| `S4` (written, not run) | 1 call | S3 + RULES3 (G1 to G5) + the ONLY ON ONE SIDE lists |

## The error kinds and their general fixes

**Level 1 (the rewrite itself, S1 on the dev pairs, read by hand) → RULES2 (S2):**
E1 "why different" read as "why did the authors choose different values" and narrowed to settings; E2 a number in the
question turned "explain" into "why differ"; E3 a clear broad question was rewritten; E4 "everything" narrowed to one
area; E5 on two sides, a where / how / which-settings question looked at one side only; E6 with no file, a wrong
idea was kept; E7 a question nothing can resolve got a guess (now `ask`, V7); E8 a symptom got only file names, not the
areas that can cause it; E9 a word that fits several parts (several algorithms have an "update") was read as one.
**E10 (S2 → S3):** the field name `clear` was read as "my output is clear", so S2 marked vague questions clear (80/132).

**Level 2 (the files, S3 on the 6 pairs where file choice matters) → RULES3 (S4):** 55 key items that the vague
question reached (planner or router) were lost with S3's clear question.

| kind | items | general fix in RULES3 |
|---|---|---|
| G1 only the main file named; the thing lives in a parent class, the model/network file, the entry file that sets options and defaults, or a shared helper | 29 | 3b: name the whole chain, on each side |
| G2 something only ONE side has was not an area | 5 | 7b: for why / bugs / everything on two sides, one area is always what only one side has (+ the ONLY ON ONE SIDE list) |
| G3 "what else" changed the subject | 6 | 8b: "what else" keeps every earlier file and adds more |
| G4 several files are versions of one thing; one picked silently | 8 | 2a extended: name the versions that fit, or all, or ask |
| G5 more equal parts than 3; a broad question covered 2 | 7 | 11b: `merged` names all of them; `parts` groups them |

Where the clear question DID name the extra files it beat the vague question: OTP1 "codes differ why" 6 → 9 of 9
(it named the shared helper file), R2 "Why does the update differ?" 6 → 11 of 28 (it covered 3 algorithms).

## Measurements

| # | measurement |
|---|---|
| **M56** | **A judge model for the rewrite, checked by hand** (S1, run 1, 61 rewrites of S1_dqn, S3_quora, OTP1_rfc_go and chat; Claude's hand labels found 10 failed checks). Gemini 3.5 Flash-Lite with a rubric: agrees on 232 of 240 checks, catches 5 of the 10 failures, 3 false alarms (2 from one rubric word, then fixed). **Gemini Decision 1** with the same checks as yes/no questions: agrees on 195 of 232, catches 5 of 10, **32 false alarms**. So Decision 1 is not used as a judge; the Flash-Lite judge is lenient (it misses about half of the subtle errors), so the main numbers are the objective ones (file reach, answer items) and the judge is a second signal only |
| **M57** | **Gemini Decision 1 as the "already clear?" decider and the wish classifier** (all 189 dev questions + 12 chat, 2 runs; the same input as the node, without part summaries; free: 10,000 requests a day per project, 50,000 tokens a minute, model `gemini-decision-1`, Decisions API v1beta). Vague questions called not clear: **128/129 and 128/129**; clear questions called clear **38/45 and 37/43**; follow-ups called not clear 23/23 and 22/22; the wish right **104/118** in both runs. The two runs give almost the same probabilities. Most "errors" on clear questions are broad first questions that name no area (for example "B accepts or rejects different JSON documents than A. Why?"), which may really be vague |
| **M58** | **Level 1, code checks, 1 run each, the dev set (189 questions + 12 chat):** vague questions marked not clear S1 125/132, S2 80/132 (E10), **S3 128/132**, M3 127/129, DS3 128/129; clear questions returned UNCHANGED S1 30/46, S2 24/46, S3 32/46, M3 33/46, **DS3 39/45**; rows with a name not in the work S1 4, S2 6, **S3 2**, M3 3, DS3 2; `ask` used S2 18, S3 18, M3 13 (almost all on questions nothing can resolve, for example "What does this line do?"). M3 cost 358 calls for 198 questions (38 skipped stage 2 as clear). S1 changed 12 of 13 broad clear questions (`c_broad`) and 3 of 30 narrow ones |
| **M59** | **Level 2, file reach** (a key item counts when its place is in a chosen file on every side; 46 keyed dev questions about a pair, 383 items; planner v10 and the D145 router `R-U2+L`). **Vague vs vague** (the user's words), 2 runs: planner 275 / 277, router **314 / 298**; tokens read ~21K vs ~28K. **Clear vs clear** (S3's `merged`, 1 run): planner 267, router **305**. **The rewrite inside each chooser** (run 1): planner 275 → 267, router 314 → 305: no gain, inside the noise (the router's own two runs differ by 16). On the 6 pairs where the choice matters (218 items): planner 119 (vague) / 109 (S3 clear), router 153 / 144. Clear questions written by a PERSON (`c_broad`, 6 big pairs, 64 items, run 1): planner 45, router 54. On the small pairs every chooser reads nearly every file, so file reach cannot move there. S1 `merged` 277, S2 `merged` 265, S2 `parts` 263 (48 cells, run 1, against the planner's 283) |
| **M60** | **Level-2 error analysis of S3** (`vtc_erran.py`): the 55 items lost against the vague question, sorted by kind (G1 29, G4 8, G5 7, G3 6, G2 5; table above). The vague words make the planner read broadly; the clear question makes it read a small, sometimes wrong area. Also found: the F1 key expects CleanRL's continuous-action PPO, while "my PPO" does not say which PPO script (3 questions) |

**Limits of every number here:** one model (Flash-Lite), dev pairs only, the rewrite run once, level 3 not measured,
the held-out pairs not touched. Gemini 3.8 Flash did not answer on any key (2026-12-14); Gemini 3.6 Flash answered on 3 of
4 keys and wrote S3 for the 48 keyed questions (not scored yet).

## Agreed with the user (2026-12-14 and 12-15)

| # | point |
|---|---|
| V17 | **The question sets are general:** three axes, the SITUATION (A + B, only B, only A, chat with no file), the WISH (why differ, bugs, explain, locate, next step, settings) and 11 KINDS of vague wording (no subject, a pointing word, only a number, only a behaviour, the user's own words, everything, very short, weak English, mixed wishes, a word that fits several parts, a wrong idea or unknown name; the last two from CLAMBER, ACL 2024). The kinds rotate over the pairs like a Latin square: every pair gets each kind once, each kind appears 15 times. Clear controls (must stay unchanged) and five kinds of follow-up. Written from the pair's KIND only; frozen before the keys were read (the keys only tag what a question is about) |
| V18 | **The rewrite is measured INSIDE each chooser** (planner on the user's words vs on the clear question; router the same). Choosing the chooser is a SEPARATE, later decision, made with the answers (level 3), the cost (tokens, calls, time), both kinds of question and the held-out pairs, on one day. Claude had leaned toward dropping the router because of M47; the user called this out, and M59 does not support dropping it |
| V19 | **Level 3 (the answers) decides**, because the same files can give a good or a bad answer (M45, M46). During the node test the answer prompt stays FIXED (v2); if the right files are read but the answer misses items, the answer prompt is a separate step with its own error analysis (one change at a time) |
| V20 | **The next fix is the node's POINTING** (S4, from M60), kept general: no rule names a pair, a file or a key |
| V21 | **Gemini Decision 1:** good as the "already clear?" decider (M57, to test as stage 1: DS3, DS4), not as a judge (M56) |

## Open, and the next steps

1. Run `vtc_morning.sh` (the user stopped it on 2026-12-15, to start it again in person): network check, S4 on the dev set
   (+ S4 by Gemini 3.6 Flash on the keyed questions), the rest of S3P, S3N and T0; level 2 for S4 with both choosers,
   2 runs; level 3 for planner and router, each on the user's words and on S4's clear question, 2 runs.
2. Compare S4 with S3 at level 2 (the same day, with the baselines beside it); repeat the error analysis.
3. Level 1 for the questions with no key (explain, locate, settings, next step, chat) with the judge (M56: a second
   signal only); M3 and DS3 at level 2.
4. The held-out pairs SM1, PA1, BG1 (their part summaries are not stored yet; make them first).
5. Then D168 (the vague-to-clear decision) and, separately, the chooser.

**Harness problems of this session (fixed):** two processes wrote `vtc_rw.json` at the same time and broke it (639
whole rows were kept; lost rows run again); all writers now use a lock file and an atomic replace (`vtc_io.py`). A plan
that named no file, an empty answer or a failed judge call is never saved as a score. About 170 Flash-Lite requests
of the first job timed out on the first piece (the 10 s rule); later jobs used `FIRST_PIECE=45`.

**Calls used (2026-12-14 11:30 to 12-15 01:00 Tehran):** Flash-Lite about 1,560 answered + 280 failed (of 2,000);
Gemini 3.6 Flash about 51 answered (of 80); Decision 1 about 450 (of 10,000).

## 2026-12-16: the second study day (root cause and a new design)

*Written 2026-12-16 night. Scratch only, nothing in the product code, no D number. Network: dataforest GmbH, then
Hetzner Online GmbH (both Frankfurt); Google answered on all 4 keys at every check. Model: Gemini 3.5 Flash-Lite unless
named. **The problem is NOT solved.** The day found the root cause and a first design that beats the user's own words
on a small screen; everything below still needs run 2, the full keyed set, the answers (level 3) and the held-out
pairs.*

### What happened, in order

1. **S4** (RULES3, the 5 pointing rules from M60) was measured: no gain, and a new error (E11): it rewrote clear
   questions too (M62). Level 3 was **stopped by the user before it ran**: first finish level 2 and its error
   analysis, then pay for the next level (V22).
2. **Gemini Decision 2** appeared (Google, 2026-12; same free tier as Decision 1) and was compared with Decision 1
   (M61).
3. **The root cause** (M63, the user's hypothesis, checked on our data): the rewrite did the planner's job.
4. **G2**, a balanced screen set (V23), and new rewrite designs: C1 (minimal clarify), C2 / C2P (the shape of a good
   human clear question), C3 (+ aspect questions), C4 (one prompt per situation), C5 (C4 + 3 fixes) (M64, M65, M66).
5. Research of other teams' rewrite prompts (below).
6. Flash-Lite was refused on all 4 keys at 23:12 ("You exceeded your current quota"); the queued day-3 job
   (`vtc_day3.sh`) was stopped by the user.

### The root cause, in one paragraph

The S1 to S4 prompts asked the rewrite to "name WHERE to look: a file, a class, a setting". That is the PLANNER'S job.
The planner then copied the rewrite's files (65% of its chosen files for S3, 80% for S4, M63), so the rewrite, not the
planner, chose what was read, and a wrong guess could not be repaired. Every new rule made the pointing MORE precise
and the trap deeper. Others report the same (narrowing, invented context and replacing the original query are the
named failures of rewriting; libraries keep the original query beside the rewrite). The remaining gap to the router on
"why different" questions is **coverage**: a broad question has 10 to 28 answers in many files, and the router reads
about twice as many tokens; no wording alone closes that (M64), but separate ASPECT questions, each planned, do in part
(M65).

### What was built (scratch, `labpilot-pairs/harness/second_look/`)

| piece | file | what it does |
|---|---|---|
| G2 screen set | `vtc_targets.py` (`G2_WHY`, `G2_BUGS`, `G2_FILES`), `vtc_run.py` set `g2` | 25 questions on the 6 big pairs; the 9 non-key questions have target FILES tagged from the code (grep for where the subject is defined) |
| big-pair keyed set | `vtc_run.py` set `keyed_big` | the 26 keyed questions of the 6 big pairs (level 2 only where file choice can differ) |
| root-cause check | `vtc_root.py` | how many of the planner's files were named by the rewrite |
| error analysis | `vtc_erran2.py` → `vtc_erran_C2P.txt` | what "user's words + C2P" lost against the router, with the file of each lost target |
| joined plans | `vtc_join.py`, `vtc_g2.py` | the G2 score of several choosers read together (no model call) |
| rewrite versions | `vtc_node.py` (C1, C2, C2P, C3), `vtc_c4.py` (C4, C5) | see the table below |
| choosers | `vtc_level2.py` | `_merged`, `_parts`, `_both` (one call reads words + clear), `_aspects` (one plan per aspect), `_rmerged` / `_raspects` (the ROUTER on the clear question / per aspect) |
| Decision models | `vtc_decision.py` (+ a token SPREADER, 40,000 a minute per key), `vtc_d1_clear.py` (`DECISION_MODEL=gemini-decision-2`), `vtc_d_atomic.py` | the gate, the long question and the 7 atomic questions |
| jobs | `vtc_morning.sh`, `vtc_day3.sh` (both stopped), `vtc_watch.py` (watcher) | |

**Rewrite versions of the day** (all one Flash-Lite call; no file paths from C1 on):

| version | what it writes | context |
|---|---|---|
| C1 | a minimal clarification (resolve references, fix language, the work's name only for a part the user named) | the final summaries only |
| C2 | the SHAPE of a good human clear question: the wish + the subject in the work's own words + the user's facts + the KINDS of things to check | summaries + file map |
| C2P | C2 | + the part summaries |
| C3 | C2P + 2 or 3 ASPECT questions for a broad wish (a settings, b steps, c what only one side has); one aspects block per situation | summaries, file map, part summaries |
| C4 | THREE separate prompts: A + B (comparison, the subject in both works' words, the match table and the only-on-one-side lists), one file (aspects incl. a STEP-BACK question), chat (minimal) | per situation |
| C5 | C4 + 3 general fixes after reading all 41 C4 rewrites by hand: no path copied from the chat (+ a code guard that drops any path), name all versions of a script, a lone pointing word gets an `ask` | per situation |

The chooser always plans the USER'S OWN WORDS too; the files of all plans are joined (`vtc_join.py`).

### What others do (research 2026-12-16, with links)

- Libraries KEEP the original query: LlamaIndex fusion retriever and HyDE (`include_original`), Haystack
  QueryExpander (`include_original_query=True`, "maintain the same core meaning and intent"), the OpenAI cookbook (adds
  the original to the query list). LangChain MultiQueryRetriever writes 3 "versions" from "multiple perspectives".
- "Not All Queries Need Rewriting" ([arXiv 2603.13301](https://arxiv.org/html/2603.13301)): rewriting lowered
  retrieval by 9% on FiQA; named failures: narrowing a broad query ("1099" -> "1099-NEC"), invented context, swapping
  corpus terms; a CONSERVATIVE prompt cut the harm rate from 35.3% to 23.6%, "expand and clarify freely" raised it to
  42.4%.
- Step-Back prompting ([arXiv 2310.06117](https://arxiv.org/html/2310.06117)): a more general question, always used
  WITH the original; fixed 39.9% of errors, made 5.6% new ones (TimeQA).
- Corpus words help: CSQE ([arXiv 2402.18031](https://arxiv.org/html/2402.18031)); code search
  ([arXiv 2512.07022](https://arxiv.org/html/2512.07022)): identifiers and snippets from the report helped, a
  plain-language summary alone was worse than the raw report; CodeScout ([arXiv 2603.05744](https://arxiv.org/html/2603.05744)):
  "include all relevant details from the original statement".
- Gemini Decision 2 ([model page](https://aistudio.google.com/docs/models/gemini-decision-2)): "isn't a drop-in swap
  for thresholded logic" (probabilities on the full 0-1 range; re-tune cutoffs on labelled examples); "atomic checks,
  composed in code".

### Measurements of the day

| # | measurement |
|---|---|
| **M61** | **Gemini Decision 1 vs Decision 2** as the "already clear?" gate and as a judge (dev, first questions of the pairs, ~165 labelled; 2 runs unless said). ONE long question: Decision 1 AUC **0.986 / 0.988**, right at 0.5 **155/163, 154/161**, best cutoff 0.45: 157 / 156; Decision 2 AUC 0.945 / 0.945, right at 0.5 141/167 (both runs), best cutoff 0.78: 157/167 (both runs). SEVEN atomic questions with true/false descriptions combined in code (product of the probabilities): Decision 1 AUC 0.934 (1 run), best 151/167; Decision 2 AUC 0.910 / 0.910, best 147/167. As a JUDGE of rewrites (M56's hand labels, 10 failures): Flash-Lite caught 5, 3 false alarms; Decision 1 caught 5, 32 false alarms; Decision 2 caught **8**, 20 false alarms (agrees 222/244). Decision 2 answered in ~0.9 s and gave the same numbers in both runs. Free tier of both: 200 requests a minute, 50,000 tokens a minute, 10,000 a day (Google's rate-limit page). The 429s came from 3 parallel ~20K-token requests; a token spreader (40,000 a minute per key) removed them. The best cutoffs were tuned on dev: to check on the held-out pairs |
| **M62** | **S4 (RULES3) at levels 1 and 2.** Level 1 (dev, 1 run): vague questions caught 130/132 (S3 128/132); clear questions left UNCHANGED **20/46** (S3 32/46: S4 also rewrote narrow clear questions and wrote values into them, error kind E11); rows with an invented name 4 (S3 2); files named per rewritten question on the big pairs 3.42 (S3 2.73). Level 2 (the 6 big pairs, 25 keyed pair questions, 2 runs, planner v10 / router D145): user's words 119 / 121 (~18K read); S3 `merged` 109 / 98; S4 `merged` 99 / 106; S4 `parts` 117 / 112 (~20K); router on the user's words 153 / 135 (~30K); router on S3 144 / 133; router on S4 136 / 141. Question by question (both runs): S4 vs S3 8 wins / 8 losses; S4 vs the user's words 5 / 12; S4 `parts` vs S4 `merged` 11 / 1. So the pointing rules gave no gain; planning once per part helped |
| **M63** | **The root cause** (no model call, `vtc_root.py`, run 1, 25 big-pair questions): the clear question named 2.4 files (S3) / 3.7 files (S4); of the planner's chosen files, **65% (S3) and 80% (S4) were the files the rewrite named**; the planner chose 3.2 files with the user's words and 3.4 with S4, so the loss is WHICH files, not how many. Files of two plans joined (offline): the user's words + S3 `merged` 135 / 129, + S4 `merged` 130 / 130, + S4 `parts` 132 / 129, against 119 / 121 for the user's words alone (~21-24K read against ~18K) |
| **M64** | **The G2 screen** (25 questions: 8 why, 8 bugs, 9 other wishes; key items or code-tagged target files; planner v10; 1 run unless said). Of why 82 / bugs 83 / other 21: user's words 38 / 46 / 17 = **101** (~15K); C1 alone 32 / 40 / 16; user's words + C1 38 / 46 / 16 (no gain, no loss); C2 alone 29 / 27 / 19 = 75; C2P alone 37 / 51 / 16 = 104; **user's words + C2P 39 / 56 / 19 = 114** (~19K); router on the user's words 58 of 82 on why (~42K; it has no row for the 6 one-side questions). **Run 2:** user's words 43 / 50 / 18 = **111**; C2P alone 110; **user's words + C2P 47 / 53 / 19 = 119**. So the part summaries matter (C2 75, C2P 104), a rewrite should not REPLACE the user's words (alone ≈ the words), and the join beats the words in both runs (+13, +8; the words themselves move by 10 between runs). The "other" wishes (explain, locate, settings, next step) are near their ceiling already from the user's words (17-18 of 21) |
| **M65** | **C3 aspect questions** (G2, run 1; 22 of 25 rewrites, 3 "why" rewrites failed and got no aspects; one plan per aspect for the broad questions). User's words + C3 aspects 53 / 51 / 19 = **123** (~21K); **user's words + C2P + C3 aspects 53 / 56 / 19 = 128** (~22K) against 101 for the user's words; on "why", 53 against 38 (router 58, ~42K). The error analysis before it (`vtc_erran_C2P.txt`): every target "user's words + C2P" lost against the router was COVERAGE: the settings and the steps in different files (about 8), a shared helper or entry file (about 6), several versions of one script (8), more equal parts than a plan covers (3). **One run, 25 questions: a screen, not proof** |
| **M66** | **C4 read by hand** (41 rewrites: G2 + 16 chat; level 1 only). Chat: references resolved ("the second one" -> "check if the validation data is prepared differently from the training data"), a false idea turned into a check ("Why does Adam not need a learning rate?" -> "Does Adam need a learning rate?"), `ask` with options on unresolvable ones ("Which norm should I use?"). A + B: 3 aspects on broad wishes, none on narrow ones. Three general failures (-> C5): paths copied from the chat's last answer; one version of a script picked silently; a lone pointing word got a guess. Level 2 of C4 has only 3 rows a chooser (quota): **not measured** |

### Agreed with the user (2026-12-16)

| # | point |
|---|---|
| V22 | **Prototype mode, managed quota:** cheap gates first, drop a clear loser and never re-run it; level 2 only where file choice can differ (the big pairs); compare question by question with the noise beside it; a call budget before every launch. **One level at a time:** finish a level and its error analysis before paying for the next (no forward pass through all levels) |
| V23 | **G2** is the level-2 screen: 25 questions on the 6 big pairs, 8 why, 8 bugs, 9 other wishes (explain 3, locate 2, settings 3, next step 1; target files tagged from the code), all situations mixed |
| V24 | **The gate:** Decision 1 + one long question, cutoff 0.5 (tier 1); Decision 2 + the same question, its own cutoff (~0.78, tier 2); the atomic questions are dropped; the judge stays Flash-Lite and only a second signal. To confirm on the held-out pairs |
| V25 | **The rewrite's job (the root cause):** make the question clearer in the USER'S scope, with the work's own words for the subject, the user's facts and the kinds of things to check, plus aspect questions for a broad wish; NO file paths; the user's own words are always kept beside it; the chooser does all the pointing |
| V26 | **The chooser is tested fairly in the new design:** the router also gets the clear question and the aspects; the choice of chooser stays a separate, later decision (V18) |
| V27 | **One prompt per situation** (A + B, one file, chat), still ONE rewrite call (C4, C5); the extra calls of the new design are in the chooser (one plan per question form) |
| V28 | **Not solved yet:** the next session keeps improving it (the error-analysis loop) before any D168 |

### Open, and the next steps

1. Run `vtc_day3.sh` (it waits for the 11:30 reset; remove the wait line to start at once): C5 rewrites, run 2 of C3 /
   C4 / C5, and level 2 with the planner AND the router on the clear question and the aspects, 2 runs, all on one day.
2. Score with `vtc_join.py` (user's words + clear + aspects, for each version and each chooser); error analysis of
   the winner; general fixes; repeat.
3. The cost of the new design: a broad question needs 4-5 chooser calls (words, clear, 2-3 aspects); test ONE chooser
   call that reads all question forms (`_both` exists for words + clear).
4. Then the full test of the winner only: all keyed dev questions, level 3 (answers) against the router on the user's
   words, the held-out pairs SM1, PA1, BG1 (make their part summaries first), the chat set by hand.
5. Then D168 and, separately, the chooser.

**Harness problems of the day (fixed):** a Google 503 overload and two network breaks (failed rows are never saved as
results; resume makes them again); 429s on the Decision models (token spreader); a crash when Windows refused the
atomic file swap while a reader held the file (`vtc_io.py` now retries); a detached job with no completion notice
(re-run as a tracked job); the watcher read its own output (filtered).

**Calls used on 2026-12-16 (11:30 to 23:12 Tehran):** Flash-Lite 1,234 answered + 669 failed (most in the outage), then
refused on all 4 keys; Gemini 3.6 Flash about 43 (its 20 a day per key ran out); Decision 2 about 1,030; Decision 1
about 220.

## 2026-12-17: the third study day (rich input, simple output)

*Written 2026-12-17 evening. Scratch only, nothing in the product code, no D number. Network: Hetzner Online GmbH
(Falkenstein); Google answered on all 4 keys. Model: Gemini 3.5 Flash-Lite. The day did not run `vtc_day3.sh`: the
user changed the direction at the start (below). Same-day baselines were run again (run 3 of the user's words).*

### The user's diagnosis, in one paragraph

Our tools (search, planner, router) work better with a clear question (M47), so the tools are not the problem. The
problem was the FINAL question the node wrote: it tried to point at the real problem too early and too exactly (S3/S4:
file names and values; C2P/C4: 40 to 80 words with long lists of "kinds to check"). Those details can help a chooser,
but they can also mislead it, and the user's own words often did better. The first clear questions of slice 12
(written by a person, `sum_plan.py` QUESTIONS, M47) are short: the subject in common words, the user's facts and the
wish, 10 to 25 words. So: keep ALL the inputs (summaries, part summaries, U2, the match table, the chat), but make the
OUTPUT question simple. The ROUTER is the default chooser: every version is measured with the router AND the planner
in the same way, and the choice of the chooser is a side decision, not this task.

### What was built (scratch, `labpilot-pairs/harness/second_look/`)

| piece | file | what it does |
|---|---|---|
| C6 to C9 | `vtc_c6.py` (dispatch in `vtc_node.py`) | one call: read everything, fill slots (`wish`, `subject` in the work's general words, `facts`, `missing`), then write ONE short question from the slots; a minimal prompt for chat |
| one-call forms | `vtc_level2.py` choosers `_pair2` (planner) / `_rpair2` (router) | ONE chooser call reads the clear question with the user's words beside it |
| reports | `vtc_d4.py`, `vtc_d4_sum.py`, `vtc_d4_show.py`, `vtc_d4_noharm.py` | router and planner scored the same way; every run, its mean, the tokens read and the asks; rewrites beside the user's words; clear controls and chat |

**The versions of the day** (each adds to the one before):

| version | what is new | why (general kind, found by reading the rewrites) |
|---|---|---|
| C6 | rich input, slots first, a SHORT question (at most 30 words, the shapes of a person's clear question); an already clear question comes back unchanged | the user's diagnosis; concept from others: a conservative rewrite harms less ([arXiv 2603.13301](https://arxiv.org/abs/2603.13301)), rewrite only what is underspecified ([arXiv 2602.11938](https://arxiv.org/abs/2602.11938)), concise rewrites ([SAGE, arXiv 2506.19783](https://arxiv.org/html/2506.19783v1)) |
| C7 | K1 a wrong idea is added as a check and the WISH stays; K2 the work's name in brackets beside the user's own words ("the copy of the network (the target network)"); K3 name all VERSIONS of a subject | C6 turned "Is the bug in my A2C's replay buffer?" into "Does A2C use a replay buffer?" (the wish lost); a question in the user's own words got none of the work's words; "my PPO" made the router read one of several PPO scripts |
| C8 | K4 at most 5 names in a list, else one group word | K3 wrote an 11-name list of algorithms: the over-detail to avoid |
| C9 | K5 "short" limits only what the NODE adds; never remove what the user wrote (a file, a setting, a value, a list, a side) | C8 cut user details on clear questions ("What differs?" for "Which model parts, training settings or evaluation steps differ?"; "In adam.py" dropped) |

Example (G2, OTP1 v0): "codes differ why" -> C9 "Why do my HOTP and TOTP algorithms (B) differ from the reference (A)?".
C2P wrote 45 to 78 words for such questions; C9 writes 12.6 / 14.2 / 13.9 words on average (3 runs, G2).

### Measurements of the day

| # | measurement |
|---|---|
| **M67** | **C6, the short question, at level 2** (G2, the 19 questions about A + B, 159 key targets; the 6 one-side questions have no router row). The user's words, 3 runs (run 3 made the same day): router **107 / 90 / 85** (mean 94, ~28K read), planner 83 / 92 / 76 (mean 84, ~19K). C6, 2 runs: router **116 / 115** (~27K), planner 89 / 85. Question by question (router), C6 won clearly on the broadest questions: R2 v0 "Why does the update differ?" 18 / 18 vs 12 / 4 / 1; F1 v1 "Is it wrong?" 20 / 13 vs 16 / 10 / 10; R3 v1 7 / 5 vs 0 / 2 / 2; the narrow questions were near their ceiling with every version. The router is noisy on the SAME text: F1 v0, returned unchanged by C6, gave 4, 4, 4 with the user's words and 0 once |
| **M68** | **One chooser call that reads the clear question and the user's words together** (C6, run 1): planner **72** (vs 83 / 92 / 76 for the words alone: a clear loser, dropped); router 113 (vs 116 for C6 alone: no gain, dropped) |
| **M69** | **C7, C8, C9 at level 2** (G2 A + B, router / planner): C7 run 1 router 125 (~33K, it read more), planner 93; C8 runs 1-3 router 117 / 100 / 87 (run 3 misses one question: a failed call), planner 83 / 86 / 71; **C9 runs 1-3 router 99 / 123 / 118 (mean 113, ~29K), planner 93 / 100 / 86 (mean 93, ~18K)**. Without F1 v1 (131 targets): the user's words router 91 / 80 / 75, C9 90 / 103 / 98. The K3 rule (versions) made F1 v0 and F1 f2 reach 4 of 4 in every run that had it. **`ask`:** on "Is it wrong?" (F1, 11 algorithms) C8 asked in 2 of 3 runs and C9 in 1 of 3 ("Which algorithm or script: DQN, PPO, SAC?"); then the chooser reads the user's words (the product would ask the user first, V7). C9 run 1 (99) had 2 asks |
| **M70** | **No harm.** Level 1 on the 46 clear control questions of the dev set (code check: unchanged; unchanged once an added bracket name is removed; rewritten): C8 32 + 2 + 11 rewritten (4 of them CUT user details, the reason for K5); **C9 42 + 3 + 1** (the one: a reordered sentence, same meaning) (S3 32/46, DS3 39/45 in M58). Chat (12 dev questions, read by hand, C8 = C9 chat prompt): references resolved ("And for a CNN?" -> "Which optimizer should I use for a CNN?"), a false idea made a check ("Does Adam need a learning rate?"), `ask` only on the 3 with nothing to point at. Level 2 on the 11 keyed big-pair questions OUTSIDE G2 (7 clear questions written by a person + 4 follow-ups), C8, 2 runs: router 59 / 61 vs the user's words 56 / 60 / 62; planner 48 / 44 vs 47 / 45 / 49: equal |
| **M71** | **What the router still loses with the short question** (error analysis of C7 run 1, then the low C9 rows read by hand). Mostly NOT the rewrite's job: (1) the CHOOSER misses entry and helper files beside the main file (`fastjsonschema/__init__.py`, `policies.py`, `models.py`, `build_graph.py`); (2) key items outside the user's scope ("Why does my TOML decoding differ?" vs key items in the encoding files: the rewrite rightly keeps "decoding"); (3) router noise on the same text. Rewrite-side, small and not fixed: a question about both works sometimes loses one side ("Which settings are used in the PPO algorithm?"). Cost of C9: one rewrite call (about 47K tokens on the biggest pair, it reads the part summaries) + one chooser call |

**Limits of every number here:** level 2 only (file reach), the 6 big pairs, one model (Flash-Lite), dev pairs only;
C9 3 runs, C7 1 run; the fixes were found on these pairs, so only the held-out pairs can show they are general.
Level 3 (answers) is not measured.

### Agreed with the user (2026-12-17)

| # | point |
|---|---|
| V29 | **Rich input, simple output.** The node reads everything (summaries, part summaries, U2, the match table, the chat) to understand the question; the FINAL question is short and plain (the subject in the work's general words, the user's facts, the wish). Short limits only what the node adds, never the user's words. This replaces the "kinds to check" lists and the aspect questions of C2P to C5 (V25 stays: no file paths, the chooser does the pointing) |
| V30 | **The router is the default chooser** and stays it unless a strong signal says otherwise; every version is measured with the router AND the planner in the same way; choosing the chooser is a side decision, not the vague -> clear task (makes V18 and V26 stronger) |
| V31 | **C9 is the candidate for the full test**, not a final version. Next (the user continues on 2026-12-18): use the earlier measurements (the error kinds E1 to E11, G1 to G5, M56 to M66) to check and improve C9, then the full test: level 3 against the router on the user's words, the held-out pairs SM1, PA1, BG1 (part summaries first), the chat set; then D168 |

### Open, and the next steps

1. Check C9 against the earlier error kinds (E1 to E11, G1 to G5): which of them can still happen with a short
   question (for example E5, one side lost; E9, a word that fits several parts); fix only general kinds, measure.
2. The full test of C9 only: level 3 (answers, answer prompt v2 fixed, the M46/M47 judge) on all keyed dev questions,
   router on the user's words vs router on C9, the planner beside it, 2 runs, one day; the held-out pairs; the chat set.
3. Separately: the chooser's entry and helper files (M71), and the `ask` policy for a broad first question (V7).
4. Then D168 and, separately, the chooser.

**Harness notes of the day:** Google 503 "high demand" in the evening (994 failed tries since 17:55); failed rows are
never saved and a resume filled them. A rewrite that names its runs `C6` to `C9` is dispatched to `vtc_c6.py`.

**Calls used on 2026-12-17 (from 17:55 Tehran):** Flash-Lite 909 answered + 994 failed (almost all 503 retries).
