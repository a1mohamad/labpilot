# Why we redesigned (2026-12-21)

[Docs home](../README.md)

*In December the user stopped the measuring of single parts and asked for a system that works as one. This page keeps the reasons. The design that came out of it is [the redesign](41-the-redesign.md); the whole talk,
with the first draft and the candidate ideas, is in [the archive](../archive/step2/40-the-system-design.md).*

## The user's words, in short

We have all the tools, but none of them is in the right place. It is a product with features that work apart, not a system. The search was built so that every model looks at the real cause, but the bug hunt and the comparison read
the code on their own ways. We do not want a list of differences: **we want the real cause.** Stop being perfect: this is one person with free models, who builds a correct system to learn how it works.

## The judgment

| # | point |
|---|---|
| 1 | **There was no single flow of evidence.** On a big pair one question read the code three times in three ways, and no step used what another step had found |
| 2 | **The search had lost its job.** It fed only the last answer; the steps that look for the cause ignored it |
| 3 | **It grew by adding, not by design.** Each new part stood beside the others |
| 4 | **We improved parts for numbers.** Every study asked "does this part score more?", never "does the whole work?" |
| 5 | **The goal is the cause, not a list.** Twenty differences do not answer "why is mine worse?" |
| 6 | **The measurements were not useless.** They showed what works: good summaries, a clear question, one small job for each call. The mistake was the hunt for scores |
| 7 | **A search with the user's question alone can miss a cause.** `learning_starts = 5000` does not look like "why is mine worse?" |
| 8 | Building the agreed parts first would have made more separate ways |

And one more, found in the code: every choice was made BEFORE the program had seen any code. What it found never changed what it did next. So it was a workflow and not an agent.

## What was agreed

| # | point |
|---|---|
| **V38** | **Redesign first, then code.** No measurement until the flow is designed |
| **V39** | **The principles.** (1) ONE flow of evidence. (2) Narrow step by step. (3) The goal is the CAUSE: guesses, each checked in the code. (4) Code keeps the order, the model thinks inside a step. (5) Simple and correct beats perfect. (6) Each tool has ONE clear job |
| **V40** | **Every tool gets one place** in the new flow. Where each one went → [the tools](41-the-redesign.md#the-tools-d173) |
| **V41** | **One flow for every size.** On a small pair some steps only have less to do |
| **V42** | **LabPilot must be a real agent: what it finds changes what it does next.** With a known pattern, inside the one flow, with hard limits, possible for one person with free models |

## Mistakes that must not come back

- A new part beside the others, on its own way to the code.
- Making one part better for a score. The whole is measured, from the question to the answer.
- Too big for the project: an endless loop, many agents, a new framework.
- Words that lose their meaning: "agent", "search" and "tool" each mean ONE thing.
- "More context makes an agent better": often it makes it worse. An action adds a small, checked piece.

## What others do (web, 2026-12-21)

| practice | where |
|---|---|
| narrow down: the structure, then files, then functions, then lines | [Agentless](https://arxiv.org/html/2407.01489v2), [SemNav](https://arxiv.org/pdf/2609.31176) |
| gather the evidence once, and let all checks share it | [Qodo](https://www.qodo.ai/blog/qodo-ai-code-review-platform), [Atlassian](https://www.atlassian.com/blog/bitbucket/how-we-accelerated-code-review-in-a-large-monorepo-with-two-agents-in-agentic-pipelines), [CodeRabbit](https://www.coderabbit.ai/blog/the-art-and-science-of-context-engineering) |
| find code by text search and reading, more than by vectors | [Augment](https://jxnl.co/writing/2025/09/11/why-grep-beat-embeddings-in-our-swe-bench-agent-lessons-from-augment/), [Claude Code notes](https://dangquan1402.github.io/llm-engineering-notes/2026/04/02/why-claude-code-works-and-rag-doesnt-have-to.html) |
| for a cause: guess, then check | [Sentry](https://blog.sentry.io/building-a-code-review-system-that-uses-prod-data-to-predict-bugs) |
| code keeps the order, the model is free inside a step | [CodeRabbit](https://coderabbit.ai/blog/pipeline-ai-vs-agentic-ai-for-code-reviews-let-the-model-reason-within-reason) |
