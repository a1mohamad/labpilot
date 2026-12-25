# The next step: make the redesign better (2026-12-25)

[Docs home](../README.md)

*Agreed with the user after the redesign was built. **Done so far:** the search for ideas of other people, a look at our own saved runs, and the
test cases. **No idea on this page is built yet.** The design is on [41](41-the-redesign.md), its numbers are on [42](42-the-redesign-measured.md).*

## What was agreed

| # | point |
|---|---|
| **V43** | **The architecture comes first, and it stays.** What matters most to the user is that LabPilot is a correct agent system: every part has one clear job (the graph connects, the search finds pieces, the agent chooses the next action from what it found, the tools do one small job, code keeps the rules). The next work raises its accuracy and its speed inside this design |
| **V44** | **Every correction is general** (the user; said again in capitals on 2026-12-25 as the most important rule of all). Read the errors, find the real cause, group them by kind, repair the kind, measure again. No repair for one case, no word from an answer key. LabPilot must work on a case it has never seen |
| **V45** | **New cases for this work** (the user): DONE. There are 100 cases now: 43 for development, four closed groups of 13, and 5 that we wrote ourselves → [the test cases](../development/test-cases.md) (D213 to D218) |
| **V46** | **The list below holds ideas, not rules** (the user). Better ones are welcome, also from the work of other people. An idea stays only when it measures better |
| **V52** | **Seven ideas, in the order of the table below** (the user agreed, 2026-12-25). Speed first, because faster runs make every later test faster |
| **V53** | **Test one STEP many times on saved prompts, and the whole agent only for a winner.** Equal runs of one agent differ by 2 to 6 points, and small differences need tens of runs ([study](https://arxiv.org/abs/2602.07150)). So three runs of the whole agent show only big gains |

## What our saved runs say

| # | measurement |
|---|---|
| **M101** | **Where the time goes** (the runs of 2026-12-25 with real routes: 27 development and 4 held-out questions, one run each, two questions at the same moment; read again, nothing was called). On the 27: the first check 34% of all seconds (middle 52 s), the answer 28% (32 s), the agent's turns 11% (17 s), what the turns start 6%. **Four long answers took 48 to 49 s:** 40 s of waiting for a slow model, then Flash-Lite wrote for about 8 s. **10 of 57 calls of the first check got an answer from no model,** after 60 to 100 s each; 6 of the 10 are one question (the network broke), and the daily quota of Flash-Lite was used up by the tests of that day. **Of 22 questions that reached a turn, 14 said "done" at once;** 5 of these 14 still added something they had seen. 3 were stopped by the time limit after the last turn had been paid |

## The seven ideas

The gains are estimates. The sources, with what was really read of each, are in `artifacts/optimize/RESEARCH.md` (git-ignored).

| # | idea | from | which weak point | expected gain | cost and risk |
|---|---|---|---|---|---|
| 1 | one clock for the whole question: every call gets only the time that is left, the answer keeps its share, no turn starts when the time is over | [open-code-review](https://github.com/alibaba/open-code-review) of Alibaba (Apache-2.0, code read) | no limit for the whole question, 328 s | no very slow answers | a check may be cut; the answer must say so |
| 2 | start the second model after about 15 s, not 40 s (`HEDGE_REPORT`) | [a study of 108,261 calls](https://dev.to/folkbench/tail-latency-as-a-first-class-api-metric-9mc) (a simulation), M101 | slow answers | about 25 s on some answers | more calls; the faster model may write a weaker answer |
| 3 | no turn when nothing is open: everything was read, no open guess, no failed check | M99, M101 | small pairs take too many steps | about 17 s | in 5 of 14 questions the turn still added something |
| 4 | the gate beside the first steps | [Speculative Actions](https://arxiv.org/abs/2510.04371), [PASTE](https://arxiv.org/abs/2603.18897) | the gate takes 3 to 15 s | 3 to 15 s, once for each pair | one wasted call when the gate says stop |
| 5 | code gives the answer two lists, "proven" and "probable" | [CalBrief](https://arxiv.org/abs/2606.27383): two labels, not four | a "probable" finding told as a real bug | fewer false alarms | no call; the answer may become too careful |
| 6 | "Find ALL bugs": a second reader with ANOTHER model and the code in another order, then the same judges | [two models found 57% of planted errors, one model twice 43%](https://arxiv.org/abs/2610.01471); [ten readings: recall +119%](https://arxiv.org/abs/2509.01494); [Bugbot](https://cursor.com/blog/building-bugbot) | 2 of 4 bugs | more bugs found | more calls, more wrong suspects |
| 7 | big pairs: a second road to the files. Search the whole side with two kinds of words (names, and what happens), and join it with the files that the model named | [BLAgent](https://github.com/afifaniks/BLAgent) (no licence: the idea only) | the wrong files are chosen | more causes on big pairs | 2 to 3 s |

**Ideas that wait** (from us or from the reading): a decision model for the gate, where a normal model confirms every "stop" (its input is about 3,000 tokens; it was never tried);
the extracted results saved for the files, as D177 planned; a short path when A and B fit 30,000 tokens (one call reads everything, the judges check only the bugs it claims;
M98: 8 s against 43 s, but 14 against 17 of 23 causes and one invented bug); one strong model for the whole loop (M41); decision models for "which files first?" and "does this proof
support this cause?" (the open jobs on [41](41-the-redesign.md#the-jobs-of-the-decision-models-d182)); a judge that asks for no corrected line, because
[asking for a repair makes models blame good code](https://arxiv.org/abs/2603.00539) (26% to 73% for one model). **Left out:** hiding old results from the agent and more searches at once
(we have one or two turns, others have forty); a debate between agents (agreement is no proof); graphs of the code.

## Where the design is still weak

1. **The agent's turns have not shown a gain** (M99, weak model only). They did start a new check when the first one got no answer (R3, PA1).
2. **The model can change between two turns**, so one investigation may have several "brains".
3. **The answer can spoil good notes:** on PA1 the notes said "probable" and the answer said "real bug".
4. **Small pairs take too many steps.** SM1 has 16,454 tokens and is sent whole. The old product read it and answered in one call: 84 s. The new one needs 177 s: the first steps 33 s, two comparisons 75 s, a turn 18 s, the answer 34 s. Both name 6 of 6 causes.
5. **Too few runs:** almost every number is one run.
6. **The review's repairs (D212) are not measured with real models.** They make "proven" harder to get, so the share of "probable" findings may rise: look at it in the new start number.
7. **A big reference in a full check** ("every difference"): each group of B meets only the files of A with similar names, at most 12,000 tokens. The rest is named as not compared.
8. The other places where the code is not as planned → [the list on 41](41-the-redesign.md#where-the-code-is-not-as-planned).

## How it is measured

1. **First a small check:** the network, the smoke test once, five questions, and a look at the saved calls (D212 ran only with prepared answers).
2. **The start number:** the code of today, real routes, three runs, on the **core** of the development cases (26 cases, 40 questions; a family counts once), and on the 4 pairs of chat questions, which have their own number. One single call, the first check only ("Fast answer"), and the full agent, on the same questions. If the agent does not win on a kind of pair, it is switched off there. Compare question by question, not only the sums.
3. **One change at a time**, against that number, with the time, the calls and the invented findings beside the causes. Keep it when its gain is bigger than the difference between equal runs.
4. **After each round, one closed group, once** (D215): 11 works and 2 pairs of chat questions. Then the next round. The last closed group is opened at the very end, for the best version and the start version, three runs, counted by hand.
5. Causes are counted by hand or by a checked judge: the text patterns also counted words under "what I could not check".
6. One question at a time when the clock matters, and nothing else running on the computer.
