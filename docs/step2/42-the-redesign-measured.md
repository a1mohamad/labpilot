# The redesign, measured (2026-12-25)

[Docs home](../README.md)

*The numbers behind [41, the redesign](41-the-redesign.md). All of them are from one day and one VPN exit (Hetzner, Falkenstein, Germany).
**Almost every number is ONE run, so a difference of two or three causes is noise.** The questions, the causes that count and the
clean cases were written down before any run. Scratch: `artifacts/redesign/bench/` (git-ignored).*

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

*"Before" is `main` at b029f86 with its real routes. "New, weak model" is the new code with Gemini 3.5 Flash-Lite for every call; "new" uses the real routes.*

@@TABLE@@

### The held-out pairs, one time

@@HELD@@

## What is not good yet

@@OPEN@@
