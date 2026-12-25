# The next step: make the redesign better (2026-12-25)

[Docs home](../README.md)

*Agreed with the user after the redesign was built. **Nothing on this page is built or measured.** The design as built is on
[41](41-the-redesign.md), its numbers are on [42](42-the-redesign-measured.md).*

## What was agreed

| # | point |
|---|---|
| **V43** | **The architecture comes first, and it stays.** What matters most to the user is that LabPilot is a correct agent system: every part has one clear job (the graph connects, the search finds pieces, the agent chooses the next action from what it found, the tools do one small job, code keeps the rules). The next work raises its accuracy and its speed inside this design |
| **V44** | **Every correction is general** (the user). Read the errors, group them by kind, repair the kind, measure again. No repair for one case, no word from an answer key |
| **V45** | **New pairs for this work** (the user): a new development group and a new held-out group. SM1, PA1 and BG1 have been read, so they are not held-out any more. The new held-out pairs run once, at the end |
| **V46** | **The list below holds ideas, not rules** (the user). Better ones are welcome, also from the work of other people. An idea stays only when it measures better |

## Where the design is still weak

1. **The agent's turns have not shown a gain** (M99, weak model only). They did start a new check when the first one got no answer (R3, PA1).
2. **The model can change between two turns**, so one investigation may have several "brains".
3. **The answer can spoil good notes:** on PA1 the notes said "probable" and the answer said "real bug".
4. **Small pairs take too many steps.** SM1 has 16,454 tokens and is sent whole. The old product read it and answered in one call: 84 s. The new one needs 177 s: the first steps 33 s, two comparisons 75 s, a turn 18 s, the answer 34 s. Both name 6 of 6 causes.
5. **Too few runs:** almost every number is one run.
6. **The review's repairs (D212) are not measured with real models.** They make "proven" harder to get, so the share of "probable" findings may rise: look at it in the new start number.
7. **A big reference in a full check** ("every difference"): each group of B meets only the files of A with similar names, at most 12,000 tokens. The rest is named as not compared.
8. The other places where the code is not as planned → [the list on 41](41-the-redesign.md#where-the-code-is-not-as-planned).

## Ideas for speed

| idea | why |
|---|---|
| a decision model for the gate, a normal model when it is unsure. A wrong "stop" ends the whole answer, so a normal model confirms every "stop" | the gate took 15.2 s on SM1 and 3.4 s on PA1; its input is about 3,000 tokens |
| save the extracted results for the files, as D177 planned | the same numbers are read by a model again for every question |
| the gate beside the first steps, or right after the upload | it reads only the two summaries, not the question |
| a short path when A and B fit 30,000 tokens: one call reads everything and answers, the judges check only the bugs it claims | M98: one call 8 s against 43 s, but 14 against 17 of 23 causes and one invented bug; SM1 shows no gain from the extra steps |
| start the second model after about 15 s, not 40 s (`HEDGE_REPORT`) | the answers are shorter than the old reports |
| code or a decision model in place of a normal model wherever it measures as well; more calls at the same time | the free strong models are slow, and LiteRouter takes one call at a time |

## Ideas for accuracy

| idea | why |
|---|---|
| code gives the answer two lists, "proven" and "probable" | point 3 above |
| one strong model for the whole loop | M41: the model was the big factor; point 2 above |
| decision models for "which files first?" and "does this proof support this cause?" | the open jobs (a) to (g) on [41](41-the-redesign.md#the-jobs-of-the-decision-models-d182) |
| one more reading or checking step, better context, better prompts | only where the error analysis shows a loss of that kind |

## How it is measured

1. **First a new start number:** the code of today, real routes, three runs. The final code never ran on the full question set.
2. **Four versions on the same questions:** one single call, the first check only ("Fast answer"), the full agent, and the short path. If the agent does not win on a kind of pair, it is switched off there.
3. One change at a time, against that number, with the time, the calls and the invented findings beside the causes.
4. Causes are counted by hand or by a checked judge: the text patterns also counted words under "what I could not check".
5. One question at a time when the clock matters, and nothing else running on the computer.
