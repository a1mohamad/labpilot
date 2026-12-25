# LabPilot documentation

LabPilot reads a reference (A) and a subject (B), explains why their results diverge and
proposes the next experiment. These pages hold the design, the decisions with their reasons,
every measurement, and the rules of the project.

**Start here:** [current status](status/current.md) · [product overview](product/overview.md) ·
[the whole tree](SUMMARY.md)

## The folders

| folder | what is in it |
|---|---|
| [status/](status/current.md) | where the project stands, what is next, the branches, the history |
| [rules/](rules/sessions-and-commits.md) | how we work: [sessions and commits](rules/sessions-and-commits.md), [teaching](rules/teaching-and-communication.md), [modularization](rules/modularization.md), [sources and network](rules/sources-and-network.md), [traps](rules/traps.md) |
| [product/](product/overview.md) | the product, [the UI](product/ui.md), [the memory budget](product/memory-budget.md), [the build plan](product/build-plan.md), [web search and MCP](product/web-search-and-mcp.md), [risks](product/open-risks.md), [out of scope](product/out-of-scope.md) |
| [development/](development/environment.md) | **[the test cases](development/test-cases.md)**, [environment](development/environment.md), [code style and tests](development/code-style-and-tests.md), [mutation testing](development/mutation-testing.md), [layers](development/architecture-layers.md), [CI](development/ci-and-smoke-tests.md), [git](development/git-and-dependencies.md) |
| [architecture/](architecture/stack.md) | the stack |
| [llm/](llm/chains.md) | [the kinds of models](llm/chains.md), [limits](llm/limits.md), [gateways](llm/gateways.md), [what happens when a call fails](llm/failure-rules-and-limits.md), [accounts](llm/platform-accounts.md) |
| [retrieval/](retrieval/design.md) | retrieval design and [chunking](retrieval/chunking.md) |
| [step0/](step0/slices-1-to-4.md), [step1/](step1/plan.md), [step2/](step2/00-plan.md), [step3/](step3/daily-chain-update.md), [step4/](step4/fine-tuning.md) | the work, step by step and slice by slice |
| [reference/](reference/section-map.md) | generated: [section map](reference/section-map.md), [decisions](reference/decisions.md), [measurements](reference/measurements.md); and [the sample pair](reference/sample-pair.md) |
| [archive/](archive/README.md) | history: replaced designs, day-by-day reports, the logs of slice 8, retired rules |

## How to read a page

A page says what is true today. A page that begins with "the report of ..." tells what was done and measured then, and says at the top what holds now.
`archive/` is history: nobody has to read it to work here. Where two pages disagree, this order wins: [current status](status/current.md),
[the redesign](step2/41-the-redesign.md), then the other pages, then the archive.

**D** numbers are decisions, **M** measurements, **V** points agreed with the user. The tables in [reference/](reference/decisions.md) say where each one stands.
Many decisions begin with their state: IN FORCE, CHANGED or REPLACED by another one.

## How to change the docs

One truth: each fact is on one page. Revise a page, do not only add to it, and lose no fact.
The rules are in the repository's [CLAUDE.md](../CLAUDE.md). After a change:

```bash
python -m scripts.repo.build_docs_index
python -m pytest tests/unit/test_docs.py -q
```

`SUMMARY.md` has the form that mdBook reads, so the folder can become a web site later.
