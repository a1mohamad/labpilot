# CLAUDE.md — LabPilot

LabPilot compares a reference (A: a paper or original code) with a subject (B: the code
the user built), explains **why their results diverge**, and proposes the next experiment.
It is a learning project: RAG, vector databases, agents (LangGraph, MCP), fine-tuning.

**This file is the front page and is loaded every session. The text is in [docs/](docs/README.md).
Open only the pages the task needs** (the table below). Start with
[the current status](docs/status/current.md).

## ⛔ The reader — applies to EVERY reply, in EVERY session

The user is a **beginner in agents, graphs, LangGraph, LangChain, MCP, the inside of RAG and
fine-tuning**, and their English is **B1-B2**. They know PyTorch, FastAPI, Docker and Postgres well.

1. Write the WHOLE reply for this reader: lessons, reports, errors, questions. They must never
   have to remind you.
2. **Never an opener line or a one-line definition at the top instead** (they called it cheating).
   Explain each agent word where it is first used, in common words, tied to something they know.
3. One tiny real example beside every rule. Common words, full sentences ("because", "so"), no
   idioms, no metaphors. Do not copy expert words from the docs: translate them.
4. Short: about one screen. If the user says they are confused, stop adding ideas.
5. Before sending: is every agent word explained? Could a B1 reader follow it? About one screen?

Teaching order for a NEW concept: the concept, the details, the math, its place in the pipeline.
A question about existing code gets a plain walk-through, not a lesson.
→ [Teaching and communication](docs/rules/teaching-and-communication.md)

## Rules that always bind

- **The user types ALL product code.** Claude gives it in the chat; tests are copy-paste. Claude
  edits product files only when the user asks in words. Scratch copies live outside the repo, and
  Claude says so. Lessons go in the chat, never in files. A step is given WHOLE in one message.
  Never invent extra lessons: the lesson count of the plan is a promise.
- **Git.** Only the user commits to `main`. A new branch needs permission, every time. Commit only
  when asked. Commit messages go in ONE file, `artifacts/commit_messages.txt`, overwritten.
  The user is the only author of commits, issues and pull requests; only a code review is signed by Claude.
  → [Sessions and commits](docs/rules/sessions-and-commits.md)
- **Network first.** Before any call to a model, report the exit ISP and run a real Google
  `generateContent` probe. → [Sources and network](docs/rules/sources-and-network.md)
- **Honesty.** One run is noise; say the number of runs, the pair and the model beside every number.
  Two sources count for "free": the provider's own page and the real signup. No card, ever.
- **Tests with the code**, then **break one line and read WHICH test fires**, on a kept copy of the
  file; never restore with `git checkout`. → [Mutation testing](docs/development/mutation-testing.md)
- **Modular.** Layers, one front door per package, one reason to change per file. Say which file a
  new piece goes in before writing it. → [Modularization](docs/rules/modularization.md)
- **Every test case lives in `test_cases/` and nowhere else** (D213): pairs, answer keys, questions, sample files. Read its README before
  you look for, count or add a case. Only real cases count (D214). Every group is a random, good mix, never only Python or only code against
  code (D216). An A alone is the source: nobody looks for bugs in it (D217). **Never open `questions/closed/`** (not with a search either) before its turn (D215), and never write its content anywhere.
  → [The test cases](docs/development/test-cases.md)
- **Never overfit to our own cases** (the user's most important rule): find the real cause, repair the general KIND, test on a group nobody has seen.
- **Do not design a node from one example**, and never write a prompt from the answer key
  (a `key.json` may score, never write). Every number is a guess until it is measured on many
  pairs. → [Rules for slice 13](docs/step2/27-slice-7-decisions-and-slice-13.md)
- **After every slice: a full closing review.** At the end of a session: a prompt to continue.
  Both without being asked.
- **Secrets** never in code, docs or git. `.env` is never committed.

## Docs rules (since 2026-11-24, the second one since 2026-12-25)

- **One truth:** each fact is on ONE page of `docs/`. There is no DETAILS.md any more.
- **"Write it in the docs" means REVISE, not only add** (the user). Before you write: read the whole
  page and search `docs/` for the same subject. Then change the old sentence, join what is said
  twice, take out what is not true any more, and add only what is new. A page says what is true
  TODAY; it is not a diary. **But no fact may get lost.** Text that you take out must stand on
  another page, or it goes to `docs/archive/` with its date and what replaced it. A measurement is
  always kept, also a bad one. A row D.., M.. or V.. is never deleted: it gets "replaced by D..".
  When you are not sure, keep it. In the report say what you removed and where it stands now.
- **`docs/archive/` is history.** Do not read it to learn how something works today, and never copy a rule from it.
- New work: write it on the page of its slice (`docs/step2/`), then update
  [current status](docs/status/current.md) and the row in
  [Step 2 progress](docs/status/step2-progress.md).
- New decisions are table rows `| **D134** | ... |`, new measurements `| **M35** | ... |`, and
  numbers already used are never reused. After a docs change run
  `python -m scripts.repo.build_docs_index`, then `python -m pytest tests/unit/test_docs.py -q`.
- Keep this file under 16 KB. Details go to a page, with a link here only if every session needs it.
- "CLAUDE.md section 31.19" in a code comment or an old note means
  [the section map](docs/reference/section-map.md).

## What to read for which task

| task | pages |
|---|---|
| start any session | [current status](docs/status/current.md), the brief or page of the running slice |
| the running slice (12) | **[the redesign](docs/step2/41-the-redesign.md)** (on `main` since 2026-12-25), **[the loop and its three modes](docs/step2/45-the-loop-and-its-modes.md)** (on `main` since 2027-01-01, tuning it is next), [what each part gave](docs/step2/44-the-optimization-measured.md), [the plan](docs/step2/43-the-optimization-plan.md), [why we redesigned](docs/step2/40-the-system-design.md) |
| the Step 2 plan, what is still to measure, the slices | [plan](docs/step2/00-plan.md), [rules and numbers for slice 13](docs/step2/27-slice-7-decisions-and-slice-13.md), [progress](docs/status/step2-progress.md) |
| a decision (D..) or measurement (M..) | [decisions](docs/reference/decisions.md), [measurements](docs/reference/measurements.md) |
| write or review code | [code style and tests](docs/development/code-style-and-tests.md), [layers](docs/development/architecture-layers.md), [traps](docs/rules/traps.md) |
| models, quotas, routes | [routing](docs/step2/33-slice-11-routing.md), [the limits of each provider](docs/llm/limits.md), [gateways](docs/llm/gateways.md), [when a call fails](docs/llm/failure-rules-and-limits.md), [the weekly job](docs/step3/daily-chain-update.md), `scripts/routing/README.md` |
| the prompts and the answer | [prompt rules](docs/step0/prompt-experiments.md), the shapes on [the redesign](docs/step2/41-the-redesign.md#the-answer-shapes-d180) |
| the loop, the modes, the tools of the agent | [the loop and its modes](docs/step2/45-the-loop-and-its-modes.md) |
| compare, bug check, judge | [the redesign](docs/step2/41-the-redesign.md) (D202, D203, D206), [what we measured](docs/step2/29a-slice-9-findings.md), [saved results](docs/step2/29b-slice-9-followups.md), [claims](docs/step2/23-claims.md) |
| search, rerank, embedding | [the search today](docs/step1/ask-path.md), [the ideas behind it](docs/retrieval/design.md), [embedders](docs/llm/embedder-chain.md), [rerankers](docs/llm/reranker-chain.md), [Step 1 measurements](docs/step1/measurements.md) |
| upload, chat memory, the database | [what an upload makes](docs/step2/37-slice-12-built.md), [chat memory](docs/step2/17a-chat-memory.md), [vector store](docs/step1/vector-store.md), [LangGraph rules](docs/step2/17b-langgraph.md) |
| the page, Step 3, web search | [UI](docs/product/ui.md), [the plan of the new page and the login](docs/step3/frontend-and-login.md), [build plan](docs/product/build-plan.md), [web search and MCP](docs/product/web-search-and-mcp.md) |
| a test case, an answer key, a measurement | `test_cases/README.md`, [the test cases](docs/development/test-cases.md) |
| git history, branches | [branches](docs/status/git-and-branches.md) |

## Commands

```bash
source .venv/Scripts/activate        # Python 3.13; plain `python` outside it is 3.10
python -m pytest tests/unit tests/api -q      # no network, no database
python -m pytest tests/integration -q         # real Postgres (DATABASE_URL)
ruff check . && ruff format --check .
python -m scripts.setup.setup_checkpoints     # all tables; safe to repeat
python -m scripts.repo.build_docs_index       # after every docs change
python -m scripts.cases.check                 # are all test cases sound, and is each group a good mix?
```

Smoke tests (`--run-smoke`) spend quota: never by default. Use `</dev/null` for Python in Git Bash.

## Stack in one line

FastAPI (`labpilot/api`, the entry) → LangGraph (`agent`, core) → our own LLM client
(`llm`: routes, race, health memory; `llm/registry/`: one file per gateway) + `embed`, `rerank`,
`sources`, `store` (Supabase Postgres + pgvector) → `ingest`, `prompts`, `retrieval` (core).
Adapters never import each other; core never imports adapters (`tests/unit/test_architecture.py`).
