# The system design: one flow, one evidence (2026-12-21)

[Docs home](../README.md)

*Written 2026-12-21 after a long talk with the user. This chapter stops the study of slice 12 for a while. **No
measurement is run until the new flow is designed.** It replaces the order of V37 on
[39](39-slice-12-what-is-left.md): first REDESIGN, then code only what fits the design.*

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
| 1 | **There is no single flow of evidence.** One question reads the code three times in three ways: the RAG chunks or the whole reading (for `respond`), the whole chosen files (the comparison call), B up to 40K in stored order (`find_bugs`). No step uses what another step found |
| 2 | **RAG lost its job.** It only feeds `respond`; the steps that look for the cause ignore it |
| 3 | **It grew by adding, not by design.** RAG (Step 1), then the claims, audit and scan, the bug hunt, the comparison call (D155): each added beside the others, never connected |
| 4 | **We optimized pieces for numbers.** Every study asked "does this piece score more?", never "does the whole work as one flow?". A question was never measured from start to the final report. Claude kept proposing the next test and the next fix, and helped make this happen |
| 5 | **The goal is the cause, not a list.** A list of 20 differences is not an answer to "why is mine worse?" |
| 6 | **The measurements were not useless:** they showed what works (good summaries, a clear question, the router, one small job a call beats one big job). The mistake was the chase for scores, not the measuring |
| 7 | **"RAG with the question" alone can miss a cause** (`learning_starts = 5000` does not look like "why is mine worse?"). In the proposed flow the router narrows first and the chosen parts are read whole when they fit (about 30K tokens in the tests), so RAG is the tool for when they do not fit, INSIDE the chosen parts |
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

## Agreed with the user (2026-12-21)

| # | point |
|---|---|
| **V38** | **Redesign first, then code.** No measurement until the flow is designed. Only the pieces that fit the new design are coded; a piece that builds a separate path waits. Replaces the order of V37 |
| **V39** | **The principles of the system.** (1) ONE flow of evidence: every step reads the same evidence pack, and nothing reads code on its own path. (2) Narrow step by step (P1). (3) The goal is the CAUSE: hypotheses, each checked against the evidence (P4); the differences are input to that step, not the answer. (4) Code keeps the order, the model reasons inside a step (P5). (5) Simple and correct beats perfect: no chase for scores; a new design is measured from the question to the final report, in a simple way. (6) No messy mix: each tool has ONE clear job |
| **V41** | **ONE flow for every size: no separate "big path"** (the user, 2026-12-21). The same steps run on a small and a big pair; on a small pair some steps simply have less to do (the router chooses all of the few files, the whole work fits the evidence pack and no search is needed). This replaces the older idea of a size gate that sends big works to a different path (S12-2, D145, "a small pair keeps today's full read" in M37): in the new flow the full read IS the evidence pack when everything fits. Not proven yet: the measurement of the whole flow (step C) runs on small AND big pairs |
| **V40** | **What each tool we have becomes** (the table below). None is dropped; two are redesigned |

## The proposed flow (the user's, with the missing step added)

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
| **missing:** an exact-name search (grep-like: `learning_starts` exactly) and following references | in Postgres, one more query beside BM25; no new service |
| **redesign:** the 24K bug hunt (D148) | it must work on the shared pack, not on B in stored order |
| **redesign:** the comparison call | not "the answer" any more: it feeds the hypotheses, or it is the safety check |

## Open, to decide in the redesign (not measured)

- The order of the router and the planner, and what the planner still decides.
- The size of the evidence pack, and how it is cut when the chosen parts do not fit.
- The hypothesis step: how many hypotheses, how each is checked, how many calls.
- Is the safety comparison needed at all.
- What `respond` reads and writes (the cause first; the whole list of findings shown by code?).
- A question about ONE side, a paper as A, a chat with no file: the same flow, or a shorter one.
- Check that every step works the same on a small and a big pair (V41), with no size gate.
- What stays from the study's candidates: K2T (two calls), the extended tracer, two router calls.
- How the new flow is measured: from the question to the final report, few questions, simple.
