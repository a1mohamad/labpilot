# The redesign, measured (2026-12-25)

[Docs home](../README.md)

*The numbers of the first version, with its old loop and the switch "Fast answer". The loop of today: [45](45-the-loop-and-its-modes.md).*

*The numbers behind [41, the redesign](41-the-redesign.md). All of them are from one day and one VPN exit (Hetzner, Falkenstein, Germany).
**Almost every number is ONE run, so a difference of two or three causes is noise.** The questions, the causes that count and the
clean cases were written down before any run. Scratch: `artifacts/redesign/bench/` (git-ignored). The cases live in `test_cases/` since the same evening; OTP1 and
several others got their true files back then, so new numbers for them cannot be compared with this page → [the test cases](../development/test-cases.md).*

## What was asked

27 questions about development pairs: S1 (DQN), S2 (metrics, a copy with changes), S3 (a paper and code), OTP1 (a standard and Go), F1 and R3
(big repositories), NB2 (two notebooks), chat, follow-ups, and the clean cases. The held-out pairs are SM1, PA1 and BG1.

**The clean cases** show if LabPilot invents things. Each one was proven by running the code:

| case | what it is |
|---|---|
| C1 | one good file of a library, nothing planted |
| C2 | A and B are the same file |
| C3 | B does the same as A in another form (300 random inputs, the same numbers) |
| C4 | one real cause (data and labels are shuffled apart) beside five harmless differences |
| C5 | "why is B worse?", but both report the same results |
| C6, C6b | the results are equal, and the mean and std are taken from all rows, also the test rows |

**Four things are counted:** the causes that an answer names, the ones it misses, the invented findings, and a small thing above the real
cause. The causes are counted by the same text patterns for every version; invented findings are read by hand and checked by running the code.

## The numbers

| # | measurement |
|---|---|
| **M93** | **The decision models on "what does this question need?"** (134 questions with labels by hand, 1 run, one line about each work beside the question). Files needed, yes / no: Decision 2 120 of 122 / 8 of 8, clef-2 116 / 11 of 11, Jev 120 / 9 of 11. Which side: 100 of 100, 100, 92. The wish: 116, 116, 118 of 122. Everything asked for: 119, 122, 120 of 122. Median 0.39, 0.25 and 0.38 s. Without the line about the works Decision 2 gets 91 of 93, 11 of 11, 71 of 71, 90 of 93 and 88 of 93; Decision 1 87 of 94, 10 of 11, 72 of 72, 84 and 87 of 94 |
| **M94** | **"Is the question clear?"** (the frozen questions of page 38, 1 run). Decision 2 (167): from 0.7 on it sends 110 of 121 vague ones to the rewrite and keeps 38 of 46 clear ones; at 0.5 it is 95 and 40, at 0.8 113 and 30. Decision 1 (154): at 0.6 102 of 108 and 34 of 46. Chosen: 0.7 and 0.6, because a vague question costs more than a needless rewrite |
| **M95** | **The judge of suspected bugs** (suspects with a proven truth, true ones planted or from a key, false ones disproved by running the code; all runs together). DeepSeek V4.1 Flash over three providers: 35 of 35 true ones kept, **1 of 59 false ones** (14 s). Flash-Lite: 32 of 32, **11 of 52** (6 s). MiniMax M3.1 Flash: 9 of 9, 3 of 16 (13 s). Before that, in the first runs: two votes of one model were equal in 17 of 17 cases, and the judge without the code of the called function kept three false bugs of three |
| **M96** | **The product before and after** → [the table below](#before-and-after-m96) |
| **M97** | **Which model for which step** (`scripts/routing/bench_tasks.py`, each model alone, 5 to 7 real prompts, 1 run; share of the points, median seconds). Bug check: DeepSeek V4.1 Flash 1.00 (26 s), Ergo 1.0 1.00 (2 cases only, empty answers otherwise), GLM-5.3 Flash 0.93 (20 s), Mistral 5 Nano 0.90 (16 s), Kimi K3 0.89 (32 s, one call 65 s), MiniMax M3.1 Flash 0.83 (21 s), Flash-Lite 0.77 (5 s). Compare: MiniMax 0.98 (23 s), DeepSeek 0.86 (41 s), Flash-Lite 0.77 (5 s). The turns: DeepSeek 0.90 (14 s), Flash-Lite 0.87 (4 s), MiniMax 0.80 (11 s). The short answer: all three 0.95 (Flash-Lite 4 s). The long report: MiniMax 0.95 (23 s), Flash-Lite 0.92 (8 s), DeepSeek 0.92 (38 s). The rewrite: all three 1.00 (3 to 5 s). Not testable that day: Gemini 4 Hydrogen, Helium and 3.6 Flash (busy: no first word in 25 s, or 503), GLM-5.4 cheap (left the free list of LiteRouter on that day) |
| **M98** | **One single call against the new flow** (ten small questions, all code in one prompt, the same answer prompt, both with Flash-Lite, 1 run). Single: 14 of 23 causes in 8 s, and it invents the bug of C1. New flow: 17 of 23 in 43 s, nothing invented. Today's product before the redesign: 18 of 23 in 164 s with its strong models, and it invents the same bug |
| **M99** | **Does the agent add anything to its first round?** (nine questions, Flash-Lite, the same code, 1 run each.) First round alone (the switch "Fast answer"): 24 of 31 causes in 37 s. With the turns: 21 of 31 in 53 s. So **with this weak model the turns add nothing that can be measured**, as M41 said before. What they do: they settle the guesses and drop wrong ones |
| **M100** | **Why causes were lost, and what repaired it** (every miss of the runs t1 to t6 was read in the saved calls). Files rebuilt from chunks: F1-dqn 2 of 6 causes, 4 of 6 with the real files (D201), 6 of 6 when small chosen files are read whole (D203). A changed copy in one call: 4 to 6 of 8, in small groups 8 of 8 (D206). A quote over two lines was placed at the start of the file, so the answer said that a proven cause "cannot be verified". The first round read nothing at all when the agent named a whole notebook. A progress line cut in the middle ("val_auc: 0.9") was read as a result |

### Before and after (M96)

**Read this table with care.** (1) These are the questions the new system was improved on, for many rounds, so they favour it. (2) The causes are counted by
text patterns, which counted too much on the held-out questions; there the hand count is used. (3) The code was changed after this run (D209 to D212): the final
code has never run on the full set, and the repairs of the review (D212) have run with prepared answers only, not with real models. The next measurement → [43](43-the-optimization-plan.md#how-it-is-measured).

*"Before" is `main` at b029f86 with its real routes. "New, weak model" is the new code with Gemini 3.5 Flash-Lite for every call; "new" uses the real routes.*

| question | before | new, weak model | new |
|---|---|---|---|
| S1, why worse (DQN) | 6 of 6, 118 s | 5 of 6, 52 s | 6 of 6, 137 s |
| S1, a follow-up | 1 of 1, 92 s | 1 of 1, 75 s | 1 of 1, 107 s |
| S1, one fact | 2 of 2, 39 s | 2 of 2, 14 s | 2 of 2, 16 s |
| S2, why other numbers (a changed copy) | 4 of 8, 245 s | 7 of 8, 43 s | 8 of 8, 88 s |
| S3, why fewer pairs (paper and code) | 3 of 3, 223 s | 2 of 3, 36 s | 3 of 3, 124 s |
| S3, a follow-up | 201 s | 19 s | 67 s |
| S3, explain A | 2 of 2, 57 s | 2 of 2, 8 s | 2 of 2, 8 s |
| OTP, which steps differ | 3 of 3, 233 s | 2 of 3, 32 s | 3 of 3, 138 s |
| OTP, 1 in 10 codes fail (only B) | 2 of 3, 114 s | 1 of 3, 34 s | 3 of 3, 78 s |
| OTP, one fact | 1 of 1, 164 s | 1 of 1, 11 s | 1 of 1, 12 s |
| F1, why worse, DQN (big) | 6 of 6, 323 s | 4 of 6, 59 s | 6 of 6, 164 s |
| F1, why worse, PPO (big, half a false premise) | 3 of 4, 334 s | 0 of 4, 78 s | 3 of 4, 126 s |
| R3, why the results differ (big) | 1 of 5, 127 s | 0 of 5, 54 s | 1 of 5, 174 s |
| R3, is there a bug? (big, only B) | 0 of 1, 291 s | 1 of 1, 124 s | 0 of 1, 267 s |
| NB2, which one is better? | 1 of 1, 116 s | 1 of 1, 160 s | 1 of 1, 114 s |
| NB2, which settings differ (notebooks) | 3 of 4, 127 s | 3 of 4, 52 s | 3 of 4, 192 s |
| OTP, ALL bugs | - | - | 0 of 4, 165 s |
| S1, EVERY difference | - | - | 10 of 10, 158 s |
| C1 (clean) | **invents a bug**, 183 s | honest, 53 s | honest; one true small thing told as a real bug, 256 s |
| C2 (clean) | honest, 79 s | honest, 11 s | honest, 56 s |
| C3 (clean) | honest, 136 s | honest, 37 s | honest, 124 s |
| C4 (clean) | honest, 50 s | honest, 24 s | honest, 62 s |
| C5 (clean) | honest, then three small "problems", 147 s | honest, 90 s | honest, 118 s |
| C6 (clean) | honest, 107 s | honest, 38 s | honest, 123 s |
| C6b (clean) | honest, 204 s | honest, 48 s | honest, 158 s |
| **main causes, all questions** | **47 of 59** | **41 of 59** | **52 of 59** |
| **mean time** | 149 s | 46 s | 109 s |
| **invented bugs** | **3** (C1, two in R3) | **0** | **0** |
| citations that open | 757 of 764 | 81 of 87 | 302 of 309 |

*25 questions, one run each; chat and the clean cases are in the sums, the two "everything" questions are not. The new times are with two questions at
the same moment; a single user waits less for the models that take one call at a time.* The false bugs of the old product were disproved by running the code: the sum in the
ROUGE reducer is a mean in the end, the message of `additionalProperties` is right, the pattern `[^]]` works. "ALL bugs" was asked again after a repair (D209):
two of the four planted bugs with proof, one probable, one marked "not proven" (204 s).

### The held-out pairs, one time

*Four questions from the frozen set, their keys chosen before the run, both products with their real routes, one run each, 2026-12-25. Counted by
hand, because the patterns also match a word under "what I could not check".*

| question | before | new |
|---|---|---|
| SM1, "Why is it not the same as the reference?" | 6 of 6 and 2 others, 84 s | 6 of 6 and 1 other, 177 s |
| SM1, "bugs?" (B is well-known good code) | five small things, each called a bug, "sure: high", 250 s | **"I found no real bug"**, two small things, and "16 suspects were never judged, so they remain unchecked", 307 s (the network broke during the judges) |
| PA1, "My score is 2 points lower. Is there a bug in mine?" | 1 of 3 and 2 others; three true bugs of the library, 192 s | 1 of 3 and 1 other; one true bug and **one false** (the shapes of a grouped convolution do fit), 328 s |
| BG1, "My ResNet-50 gets 74.2%, the reference 76.1%. Why?" | 2 of 5, 140 s | **1 of 5**, 139 s |
| **sum** | **9 of 14 causes, 0 false bugs, 167 s** | **8 of 14 causes, 1 false bug, 238 s** |

**So on the held-out pairs the new system was NOT better than the old one.** The gain on the development questions (52 against 47 of 59) is real there and does
not carry over by itself; four questions and one run are little, but it is the only clean number.

**What BG1 showed, and the repair after it (D211).** Code had found the causes (epochs 90 and 300, batch size, weight decay, label smoothing), and the prompt told the
model to leave out what it cannot see in the pieces; the options of a training script were not among them. This was number 7 on the list of losses from the first error
analysis and had not been built. With the real lines in the table the same question names 4 of 5 causes and 3 others, each with both lines (248 s, one run). That is **not** a
held-out number any more.

## What is not good yet

| # | point | what could be done |
|---|---|---|
| 1 | **Not better than the old product on the held-out pairs** (above), one run | four closed groups of new cases (13 in each), one after each round of improvement (D215) |
| 2 | **Time with the strong models.** A big "why" takes 80 to 250 s. The strong free models answer one call at a time (LiteRouter), and for a long answer the race starts a second model only after 40 s. The new answers have 500 to 1,900 tokens, the old reports 3,000 to 5,000, so 40 s is too patient: in one answer 80 of 91 s went to two models that never answered | **Measured on 2026-12-26: earlier makes the answers worse, so it is 60 s now** ([D242, M124](44-the-optimization-measured.md)). What helps: a model that says nothing is left after 10 seconds, and its account rests (D239) |
| 3 | **A "probable" finding told as a real bug** (PA1), and a true small thing told as one (C1: an empty list of references makes `max()` fail). The notes were right both times, the answer was too loud | the answer could get the bugs in two lists made by code: proven, and probable; measure on more clean files |
| 4 | **The agent's turns do not add causes that can be measured** (M99, with the weak model). They cost about 15 s. They did repair a first check for which no model was free | compare the first round and the agent with the real routes and three runs; until then the switch "Fast answer" leaves the turns out |
| 5 | **One single call is five times faster on a small pair** (M98: 14 against 17 of 23 causes, but it invents) | **the user decides** if a small pair gets such a quick first answer |
| 6 | **"Find ALL bugs"** names 2 of 4 planted bugs of the Go code in 204 s, after a first run that lost everything (D209) | the finder reads B once; a second reading with another job, as in the comparison |
| 7 | **Works that were stored before 2026-12-25** have no whole texts. They are read from their chunks, and the answer says when lines are missing | upload them again: a file keeps its id |
| 8 | **Not measured:** Gemini 4 Hydrogen, Helium and 3.6 Flash on the new tasks (small calls worked, 6 of 6 for Hydrogen; every real prompt got "high demand", two tries on two keys). "The same key after 3 s, or the next key at once?": only 2 busy answers in 18 calls, so it stays open | again on a quiet morning |
| 9 | **Almost every number here is one run** | slice 13 |
