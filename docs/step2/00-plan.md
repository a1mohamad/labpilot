# Step 2: the plan

[Docs home](../README.md)

## STEP 2 — the plan, recorded 2026-09-22

*Step 2 turns the search system of Step 1 into an agent. This page keeps the decisions of the first plan with what became of each, the research behind them, and the measurements that are
still owed. How the agent works today → [the redesign](41-the-redesign.md). The slices, one line each → [progress](../status/step2-progress.md). The first text, with the long slice table →
[the archive](../archive/step2/00-plan.md).*

### Decisions

| # | decision, as it holds today |
|---|---|
| **D1** | (REPLACED by D170) First one plan, then run it ("plan-and-execute"). The investigation is a loop now, inside a small fixed workflow |
| **D2** | (REPLACED by D172 and D173) The planner writes the search texts. The agent writes them now, after it has seen something |
| **D3** | (REPLACED by D13) |
| **D4** | (REPLACED by D179) Search again at most 2 times when nothing was found. The loop has its own limits now |
| **D5** | **In force.** A follow-up question ("and the batch size?") is first written as a question that stands alone. Today D168 does it |
| **D6** | **In force.** A clear question is not rewritten (D168, M94) |
| **D7** | **In force.** `agent/` is the core: it may not import a model, a database or the prompts. `api/` hands every function in (`Parts` in `agent/graph.py`) |
| **D8** | **In force, built.** An exact text search beside the search by meaning (the tool "text search", D173) |
| **D9** | **In force.** A key of the state that must grow needs an "add" rule → [LangGraph](17b-langgraph.md) |
| **D10** | (REPLACED by D172) A token limit for the map of the planner |
| **D11** | (REPLACED by D172) The map is ordered and shortened. Its rule "never hide a file without saying so" stayed |
| **D12** | (DONE) Look at decision models → D73, D182 |
| **D13** | **In force.** When code reads the answer, the model is asked for a fixed form: always send the form, and if the model ignores it, read the first JSON in its text (M3: 23 of 24 models can do it) |
| **D29** | **In force. A fixed form when code reads the answer, plain text when a person reads it** |
| **D30** | (REPLACED by D172) The planner is a model call and not a list of key words. The questions it answered are asked by DECIDE now, with a decision model |
| **D31** | **In force. One last node, `respond`, writes every answer**, for 0, 1 and 2 files |
| **D32** | **Planned for Step 3.** The page gets two controls: Effort (how much the agent checks, in three levels: D252) and Strength (which models). A request, not a promise, because models fail → [UI](../product/ui.md). Its reasons → [19.8](../archive/step2/19-design-decisions.md#198-two-controls-in-the-ui-effort-and-strength-d32-step-3) |
| **D33** | **Planned for Step 2.5.** Two kinds of web search: a quick one (one call, only the short texts) and a deep one (read the pages) → [web search](../product/web-search-and-mcp.md) |
| **D34** | (DONE) A small lesson about function calling |

### The research of September, and what we still use from it

| # | finding | how sure |
|---|---|---|
| **F1** | A search by meaning fails on questions that need thinking: the same model gets 59 on simple questions and 18 on hard ones (BRIGHT) | checked by other researchers |
| **F2** | Letting a model think about the question BEFORE the search helps (+12.2) | published |
| **F3** | Rewriting a GOOD question can hurt (-10.8) | published |
| **F4** | Many searches for one question lost to one simple search in one test (ARAGOG) | published |
| **F5** | Good systems let the model write its own searches, in a loop | company texts |
| **F6** | Claude Code has no vector search: it uses text search and reads files | written by others |
| **F7** | Text search in a loop reached over 90% of a search by meaning | read in a blog, not in the paper |
| **F8** | On code with good names an exact search is hard to beat | blogs |
| **F9** | First plan, then run: better than a free loop on LONG tasks with parallel steps (92% against 85%); the free loop wins on short ones | one test |
| **F10** | With many providers: ask for a form, and be ready to read it out of the text | advice |
| **F11** | More than 60% of follow-up questions cannot be understood alone | one study |
| **F12** | A search loop needs a hard limit, or it never ends | advice |

F5, F6 and F12 are the shape of the loop of today. F9 is why the steps around the loop stayed fixed. Sources and the reading of them →
[the archive](../archive/step2/00-plan.md#1-the-research--twelve-findings-with-their-strength).

### Measurements: what is done and what is owed

| # | question | state |
|---|---|---|
| M1 | does LangGraph fit in 512 MB? | done: about 55 MB ([10](10-slice-0-memory.md)) |
| M2 | how fast is each model? | done ([15](15-slice-1-latency.md), [31d](31d-model-measurement.md)) |
| M3 | which models can call a function? | done: 23 of 24 ([9](09-function-calling.md)) |
| M4 | the user's question against searches written by a planner against claims | CLOSED: the planner and the claim searches are gone |
| M5 | the planner with and without the map | CLOSED: never run, both are gone |
| M6 | how many known causes does a whole answer find, when the work is searched and not read whole? | done in small (M96); many pairs: slice 13 |
| M7 | the exact text search against the search by meaning | owed, slice 13. Both are tools now |
| M8 | time and written tokens of each step | the timer exists; a table over many pairs is owed, slice 13 |
| M9 | the whole paper in the call of the planner | CLOSED with the planner |
| M15 | who judges a claim better, a normal model or Jev? | done as a pilot: Jev 27 to 29 of 32 ([25.5](25-slice-7-measurements.md)) |
| M16 | the list of steps: a normal model or Jev | CLOSED with the planner |
| M17 | **are the proposed fixes right?** Right, partly, wrong or none; and does a fix break the code? | owed, slice 13. The answer keys need a column "right fix" first |
| M18 | the instructions of the answer, on more pairs and more models | owed, slice 13, for the answer shapes of D180 |
| M24 | a reranker for each claim | done: not worth it ([25.4](25-slice-7-measurements.md)) |
| M25 | Jev on the jobs of a decision model | owed, now part of the optimization (D219; it was slice 14) |

*M10 to M14 and M27 stand on [claims](23-claims.md). The full wording of each row → [the archive](../archive/step2/00-plan.md#6-measurements-owed).*

**Read this before you trust a number from August or September:** every score "13 of 19" was made with ALL the code in one prompt. The search had not run, so those numbers say nothing about it (C3).

### Not Step 2

Web search and MCP are Step 2.5. The new page, live progress and the deployment are Step 3. Fine-tuning is Step 4.
