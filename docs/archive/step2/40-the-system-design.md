# The system design: one flow, one evidence (2026-12-21)

> **ARCHIVE since 2026-12-25.** The talk of 2026-12-21 in full: the first draft of the flow, the candidate ideas and the questions for the research. The answers are on [the redesign](../../step2/41-the-redesign.md). This is the whole old text of the page of the same name; that page says what is true today.

[Docs home](../../README.md)

*Written 2026-12-21 after a long talk with the user. This chapter stops the study of slice 12 for a while. **No
measurement is run until the new flow is designed.** It replaces the order of V37 on
[39](39-slice-12-what-is-left.md): first REDESIGN, then code only what fits the design.*

**UPDATE 2026-12-22: the design is decided and lives on [41, the redesign](../../step2/41-the-redesign.md) (D170 to D184).** This page keeps
the REASONS: the judgment, the principles V38 to V42 and the first draft of the flow. Where the two pages differ, 41
is right. Not built yet.

## Why: the user's words, in short

The user (2026-12-21): we have all the tools (the summaries, vague to clear, the router, RAG, the planner, the nodes),
but none of them is in the right place. It is not really a system: it is a product with features that work apart. RAG
was built so that every model in the chain points at the real cause and does not waste its time on useless files and
chunks. But `find_bugs` and `find_differences` each read the code on their own path, and RAG only feeds `respond`. We
do not want a list of differences: **we want the real cause.** We were greedy for results and forgot the design. Stop
being perfect: this is one person with free models, building a correct workflow to learn its fundamentals.

## The judgment (Claude, asked for killing honesty)

| # | point |
|---|---|
| 1 | **There is no single flow of evidence.** (UPDATE 2026-12-22, checked in the code: true for big pairs; on a pair that fits whole the comparison does not run.) One question reads the code three times in three ways: the RAG chunks or the whole reading (for `respond`), the whole chosen files (the comparison call), B up to 40K in stored order (`find_bugs`). No step uses what another step found |
| 2 | **RAG lost its job.** It only feeds `respond`; the steps that look for the cause ignore it |
| 3 | **It grew by adding, not by design.** RAG (Step 1), then the claims, audit and scan, the bug hunt, the comparison call (D155): each added beside the others, never connected |
| 4 | **We optimized pieces for numbers.** Every study asked "does this piece score more?", never "does the whole work as one flow?". A question was never measured from start to the final report. Claude kept proposing the next test and the next fix, and helped make this happen |
| 5 | **The goal is the cause, not a list.** A list of 20 differences is not an answer to "why is mine worse?" |
| 6 | **The measurements were not useless:** they showed what works (good summaries, a clear question, the router, one small job a call beats one big job). The mistake was the chase for scores, not the measuring |
| 7 | **"RAG with the question" alone can miss a cause** (`learning_starts = 5000` does not look like "why is mine worse?"). In the proposed flow the router narrows first and the chosen parts are read whole when they fit (about 30K tokens in the tests), so RAG is the tool for when they do not fit, INSIDE the chosen parts. **UPDATE 2026-12-22: on a big pair chosen files are never sent whole ([D174](../../step2/41-the-redesign.md))** |
| 8 | Coding the agreed pieces before the redesign may build more separate paths (the 24K bug hunt reads B on its own) |

## What others do (web, 2026-12-21)

A common practice, not a strict standard; from tasks close to ours (fixing bugs, code review), mostly company blogs and
some papers.

| # | practice | where |
|---|---|---|
| P1 | **Narrow down step by step:** the structure, then files, then classes and functions, then lines; a fixed pipeline | [Agentless](https://arxiv.org/html/2407.01489v2), [SemNav](https://arxiv.org/pdf/2609.31176) |
| P2 | **Gather the context once, then reason; the checks SHARE it** ("a shared context engine", "one pipeline artifact"); what goes into the context is the real bottleneck; more context can make an agent dumber | [Qodo](https://www.qodo.ai/blog/qodo-ai-code-review-platform), [Atlassian](https://www.atlassian.com/blog/bitbucket/how-we-accelerated-code-review-in-a-large-monorepo-with-two-agents-in-agentic-pipelines), [CodeRabbit](https://www.coderabbit.ai/blog/the-art-and-science-of-context-engineering), [AI Engineer 2026](https://www.ai.engineer/talks/EcqMYoIV57A-why-more-context-makes-your-agent-dumber), [OpenCodeReview](https://huggingface.co/papers/2608.09290.md) |
| P3 | **Find code by searching and reading more than by embeddings:** text search (grep), read the files, follow the references; embeddings are an extra tool on big repositories; Cursor uses both | [Claude Code notes](https://dangquan1402.github.io/llm-engineering-notes/2026/04/02/why-claude-code-works-and-rag-doesnt-have-to.html), [Augment](https://jxnl.co/writing/2025/09/11/why-grep-beat-embeddings-in-our-swe-bench-agent-lessons-from-augment/), [dev.to 2026](https://dev.to/nimay_04/rag-is-not-always-the-answer-anymore-how-ai-agents-search-code-in-2026-43m3), [grep, RAG or both](https://medium.com/@jhanavibehl/code-retrieval-grep-rag-or-both-706cdefd0b70) |
| P4 | **For a root cause: guess, then check.** Hypotheses, each verified in the code | [Sentry](https://blog.sentry.io/building-a-code-review-system-that-uses-prod-data-to-predict-bugs) |
| P5 | **A fixed pipeline with free reasoning inside each step:** code keeps the order | [CodeRabbit](https://coderabbit.ai/blog/pipeline-ai-vs-agentic-ai-for-code-reviews-let-the-model-reason-within-reason) |

| practice | LabPilot today | the proposed flow |
|---|---|---|
| P1 narrow | ⚠️ the router narrows, but only the comparison call uses it | ✅ clear question → router → planner on the chosen parts |
| P2 one shared context | ❌ three separate readings | ✅ one evidence pack for every step (the main fix) |
| P3 search, read, follow references | ⚠️ the pieces exist (U2, +S, RAG) but are not connected | ✅ whole parts when they fit, search inside them when not, tracing |
| P4 hypotheses, then check | ❌ we list differences | ❌ **missing: to add** |
| P5 fixed pipeline | ✅ | ✅ |

*UPDATE 2026-12-21 (later the same day, V42): P1 and P5 come from systems that are NOT agents on purpose (the name
"Agentless" says it). Following them alone makes LabPilot a research assistant with agent-like parts, not an agent. The
order of the big steps may stay fixed, but the goal is now a real agent → [the section below](#v42-labpilot-must-become-a-real-agent-2026-12-21).*

## Agreed with the user (2026-12-21)

| # | point |
|---|---|
| **V38** | **Redesign first, then code.** No measurement until the flow is designed. Only the pieces that fit the new design are coded; a piece that builds a separate path waits. Replaces the order of V37 |
| **V39** | **The principles of the system.** (1) ONE flow of evidence: every step reads the same evidence pack, and nothing reads code on its own path. (2) Narrow step by step (P1). (3) The goal is the CAUSE: hypotheses, each checked against the evidence (P4); the differences are input to that step, not the answer. (4) Code keeps the order, the model reasons inside a step (P5). (5) Simple and correct beats perfect: no chase for scores; a new design is measured from the question to the final report, in a simple way. (6) No messy mix: each tool has ONE clear job |
| **V41** | **ONE flow for every size: no separate "big path"** (the user, 2026-12-21). The same steps run on a small and a big pair; on a small pair some steps simply have less to do (the router chooses all of the few files, the whole work fits the evidence pack and no search is needed). This replaces the older idea of a size gate that sends big works to a different path (S12-2, D145, "a small pair keeps today's full read" in M37): in the new flow the full read IS the evidence pack when everything fits. Not proven yet: the measurement of the whole flow (step C) runs on small AND big pairs |
| **V40** | **What each tool we have becomes** (the table below). None is dropped; two are redesigned |

## The proposed flow (the user's, with the missing step added)

*REPLACED 2026-12-22 by the flow of [41](../../step2/41-the-redesign.md) (D171): the planner (step 4) and the safety comparison (step 8) are
gone, steps 5 to 7 became one loop, and the chosen files are not sent whole.*

1. **Upload:** the summaries and the part summaries; the claims when A is text.
2. **The question becomes clear** (C12, D168).
3. **Narrow:** the router chooses the files (D169), then tracing narrows to the classes and functions they use.
   *Short path:* when B is mostly a copy of A, the diff of the copy check IS the evidence.
4. **The planner plans ON the chosen parts:** the steps and the queries.
5. **ONE evidence pack:** the chosen parts whole when they fit; when not, search INSIDE them (meaning, words, exact names).
6. **Find:** the differences and the bugs, both on the SAME pack.
7. **Hypotheses, then check (new):** a few causes from the findings, the summaries and the candidates; each one checked
   against the pack with the search tools; keep what holds.
8. **(Maybe) one safety comparison** on the chosen files in full.
9. **`respond` explains the cause**, from the same evidence.

## Each tool's place (V40)

| tool | its place |
|---|---|
| summaries, part summaries | the router and the planner understand the work; the hypothesis step gets ideas from them |
| file map U2, match table, candidates | the router chooses the parts; a different setting is a ready-made hypothesis |
| claims of a paper | facts to check the hypotheses against |
| C12, vague to clear | the first step after the question |
| router + tracing (+S, to extend: Go, callers) | narrowing: files, then classes and functions |
| copy check (D147) | a short path: code finds every change; the model checks which one explains the result |
| search: embeddings + BM25 + fusion (built in Step 1: `store/vector_search.py`, `store/keyword.py`, `retrieval/fusion.py`) | inside the chosen parts, as tools for checking a hypothesis |
| **missing:** an exact-name search (grep-like: `learning_starts` exactly) and following references | in Postgres, one more query beside BM25; no new service. **UPDATE 2026-12-22:** no SQL needed: the files of a side are already rebuilt in memory, so Python searches them ([D173, D175](../../step2/41-the-redesign.md)) |
| **redesign:** the 24K bug hunt (D148) | it must work on the shared pack, not on B in stored order |
| **redesign:** the comparison call | not "the answer" any more: it feeds the hypotheses, or it is the safety check |

## Open, to decide in the redesign (not measured)

*UPDATE 2026-12-22: all of these are decided on [41](../../step2/41-the-redesign.md), except the last two, which are measured in the next
session.*

- The order of the router and the planner, and what the planner still decides.
- The size of the evidence pack, and how it is cut when the chosen parts do not fit.
- The hypothesis step: how many hypotheses, how each is checked, how many calls.
- Is the safety comparison needed at all.
- What `respond` reads and writes (the cause first; the whole list of findings shown by code?).
- A question about ONE side, a paper as A, a chat with no file: the same flow, or a shorter one.
- Check that every step works the same on a small and a big pair (V41), with no size gate.
- What stays from the study's candidates: K2T (two calls), the extended tracer, two router calls.
- How the new flow is measured: from the question to the final report, few questions, simple.

## V42: LabPilot must become a real agent (2026-12-21)

*Written later on 2026-12-21, after the user read a critique from another model and checked it with Claude in the code.
Nothing here is decided except the goal itself. The ideas below are CANDIDATES for the research at the start of the
next session; each one is discussed with the user and decided together. Nothing is built.*

### What the code shows today (checked 2026-12-21)

| # | fact | where |
|---|---|---|
| 1 | Every choice on an edge reads the **plan** (made BEFORE the search), the size of the files, or the gate verdict (also before the search). `wants_bugs`, `wants_differences` and `wants_fresh` all read `state["plan"]` | `agent/choices.py`, `agent/find_bugs.py:20`, `agent/find_differences.py:29`, `agent/fresh.py:19` |
| 2 | **No edge reads a result of the search or of a finder** to choose the next step. After the finders the path is always `final_merge` → `respond` | `agent/graph.py` (`_wire_finders`) |
| 3 | **The graph has no loop:** no edge goes back to an earlier node | `agent/graph.py` |
| 4 | `fresh` ("a new check when the first analysis did not cover the question") is decided by the planner's flag `plan.fresh`, at the start, not after the analysis | `agent/fresh.py:19` |
| 5 | Our model calls use ONE forced tool as a structured answer (`ask_tool`). (Corrected 2026-12-22: ONE tool is OFFERED, nothing forces it.) The model never chooses between tools | `api/tool_calls.py` |

So LabPilot today is a **plan-and-execute workflow**: one model call (the planner) makes a plan, and code runs it. The
model makes real choices (the planner's steps, the gate's stop), but all of them BEFORE it sees any evidence. The
redesign above (P5: "code keeps the order") keeps this; only step 7 (hypotheses, then check) is agent-like.

### The goal (V42)

| # | point |
|---|---|
| **V42** | **LabPilot must be a real agent, not "agent-like"** (the user, 2026-12-21). The test of the word: **what the system finds changes what it does next**. The model looks at the evidence, chooses the next action from a set of tools, sees the result, and decides again or stops. This goal is added to the redesign (V38 to V41); it does not replace it. The agentic parts must be: (1) a standard, known pattern, checked by research, not invented; (2) inside the ONE flow of evidence (V39 (1)): an action adds to the same evidence pack, it never opens a separate path; (3) bounded: a hard limit on rounds, calls and time, within our free quotas and 512 MB; (4) feasible for one person typing the code; (5) code does what code can do (U2, the file map, the copy check, exact search need no model call); (6) tested on its paths (no extra action, one useful action, an action that finds nothing). No element of today's system is sacred: a piece may change or go if the new design needs it, after a test |

### The mistakes this must NOT repeat (from the judgment above)

- A new piece beside the others on its own path (judgment 1, 3, 8). An agent step reads and writes the shared pack.
- Optimizing one piece for a score (judgment 4). The agent is measured from the question to the final report.
- Too big for the project: an open loop, many agents, a new framework, MCP for its own sake. One person, free models.
- Words that lose their meaning: "agent", "RAG", "router" each keep ONE clear meaning on this page.
- "More context can make an agent dumber" (P2): an action adds a small, checked piece, not whole files by default.

### Candidate ideas (NOT decided; for the research and the talk)

*UPDATE 2026-12-22: decided. A1, A2, A3, A4 and A7 became ONE loop, A5 is not needed, A6 stays rare ([D170](../../step2/41-the-redesign.md)).
The five research questions below are answered on the same page.*

| # | idea | uses what we have |
|---|---|---|
| A1 | **Step 7 as a real loop:** guess a cause → choose a tool → read the result → keep, drop, or look once more; a hard limit (for example 3 rounds) | the search tools, the claims, the match table |
| A2 | **The evidence pack can grow:** when a guess needs a file or function the router did not choose, the agent asks for it; it is added to the SAME pack | U2 file map, tracing (+S), the exact-name search |
| A3 | **A toolbox the model chooses from**, each tool one job, run by code: exact-name search, words (BM25), meaning (embeddings), read one function, follow the references, look up U2, the match table, the copy-check diff, the claims of A | `store/keyword.py`, `store/vector_search.py`, `retrieval/fusion.py`, tracing, D147 |
| A4 | **"Is the evidence enough?" before `respond`:** answer / one more round / say what could not be checked | the same check as A1 |
| A5 | **Replan once:** when every guess fails, go back ONE time to the router or the planner with what was learned | the router (D169), the planner |
| A6 | **Ask the user as a tool**, rare (V33): only when the question stays vague after C12 | C12 `ask` offer, the D109 pause |
| A7 | **A trace of the actions in the state:** what was checked, with what result; follow-ups reuse it | saved findings (D104), the checkpointer |

### Questions for the research (next session)

1. Which standard patterns fit a tool that compares TWO works to find a cause: ReAct, plan-and-execute with replanning,
   a pipeline with ONE agent step inside, reflection? What do the known definitions say (for example the difference
   between a "workflow" and an "agent")? Which is the smallest one that honestly earns the name "agent"?
2. Where exactly in the 9 steps should the model choose: only in step 7, or also in step 3 (narrow) and step 5 (the pack)?
3. Native tool choice (the model picks one of several tools) or one structured answer "next action" read by code? Do our
   free models do multi-tool calling reliably? (Today `ask_tool` forces one tool.)
4. The limits: rounds, calls a question, time, quota (about 2,000 Flash-Lite calls a day).
5. How to test an agent honestly: the three paths of V42 (6), and from the question to the final report.
