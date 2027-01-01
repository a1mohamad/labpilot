# Step 2 progress

[Docs home](../README.md)

One line for each slice. The story of a slice stands on its page. The older, long rows and the diary of September and October are in
[the archive](../archive/status/step2-progress.md).

### Where Step 2 stands

| slice | what it is | state | page |
|---|---|---|---|
| 0 | does LangGraph fit in 512 MB? | done 2026-09-23: yes, about 55 MB when imported | [10](../step2/10-slice-0-memory.md) |
| 1 | how fast is each model? | done 2026-09-30; measured again in slice 11 | [15](../step2/15-slice-1-latency.md), [31d](../step2/31d-model-measurement.md) |
| 2 | a graph in place of one function, and a chat that is saved | done 2026-10-14 | [17a](../step2/17a-chat-memory.md), [LangGraph](../step2/17b-langgraph.md) |
| 3 | the summaries of A and B, made at the same time | done 2026-10-18 | [LangGraph](../step2/17b-langgraph.md) |
| 4 | the planner | done 2026-10-19; **replaced** by the redesign (D172) | [what it taught us](../step2/17g-learned-from-the-planner.md) |
| 5 | run the plan: one search for each query | done 2026-10-21; **replaced** by the redesign | [the same page](../step2/17g-learned-from-the-planner.md) |
| 6 | follow-up questions; 0, 1 or 2 files | done 2026-10-22 | [17f](../archive/step2/17f-slice-6.md) |
| 7 | the claims of A, and a check of each one | done 2026-10-24; the claims stay, the check became the tool "compare" | [claims](../step2/23-claims.md), [25](../step2/25-slice-7-measurements.md) |
| 8 | the gate: do A and B belong together? | done 2026-10-31 | [28](../step2/28-slice-8-gate.md) |
| 9 | find differences, find bugs, saved results | done 2026-11-10; the two finders became the tools "compare" and "bug check" | [29a](../step2/29a-slice-9-findings.md), [29b](../step2/29b-slice-9-followups.md) |
| 10 | the timer, the pause that asks the user | done 2026-11-14 | [31a](../step2/31a-slice-10-design.md), [31b](../archive/step2/31b-slice-10-built.md) |
| 11 | routing: each task has its own list of models | done 2026-11-24 | [33](../step2/33-slice-11-routing.md) |
| 12 | big repositories; it became THE REDESIGN: a real agent | built and merged 2026-12-25 (pull request 5) | [41](../step2/41-the-redesign.md), [42](../step2/42-the-redesign-measured.md) |
| - | make the redesign more accurate and faster | since 2026-12-26 in small parts; the new loop with Quick, Normal and Deep on 2027-01-01; next: tune the modes and the tools | [43](../step2/43-the-optimization-plan.md), [44](../step2/44-the-optimization-measured.md), [45](../step2/45-the-loop-and-its-modes.md) |
| 13 | measure everything on many pairs, and set every number that is still a guess | not started | [27](../step2/27-slice-7-decisions-and-slice-13.md), [33.5](../step2/33-slice-11-routing.md) |
| 14 | decision models on more jobs, with Jev | no slice of its own any more: part of "more accurate and faster" since 2026-12-26 (D219) | [43](../step2/43-the-optimization-plan.md#code-and-decision-models-before-a-normal-model), [jev](../llm/jev.md) |

**What slice 13 owes**, besides the rules on page 27: the accuracy of every model on the NEW tasks (D185), at least 5 cases for every cell that
can lead a route (33.5), and the final answer with the longer summaries (D154).

**The old rule for slice 14** (the user, 2026-10-28: all work on Jev stays there) ended with D219. The pilot M15 of Jev found
27 to 29 of 32 claims, 10 to 30 times faster than a normal model; that is not a proof ([25.5](../step2/25-slice-7-measurements.md)).

**Generation time is still the hard limit of the whole step.** Read [the numbers](../step2/42-the-redesign-measured.md) before you add a step.
