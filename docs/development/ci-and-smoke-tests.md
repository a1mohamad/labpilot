# CI and the smoke tests

## The weekly smoke run

**One file, `tests/smoke/test_the_product.py`, and one question: does LabPilot still work with real models?** (D186, built
2026-12-25; 6 of 6 passed in its first run, 109 s.) Every call goes through its route, as in the app, so one dead model does not make it red.

| test | what it proves |
|---|---|
| a stored pair gets an answer | upload, both summaries, the search for the cause, the answer names the one planted cause, at least half of its citations open |
| a question without files | the chat answer |
| the gate | two texts that belong together go on, two that do not are stopped |
| one embedder, one reranker, one decision model | each step has at least one provider that answers |

Which single model is dead is the job of the [weekly model update](../step3/daily-chain-update.md). Run it by hand (it spends quota, about
20 calls): `python -m pytest tests/smoke --run-smoke -q`.

| # | decision |
|---|---|
| **D186** | **The smoke test asks ONE question: does LabPilot still work with real models?** (the user, 2026-12-23). The run was red in all of its last 12 weeks. On 2026-12-21 it had 76 failures in 38 minutes: 74 were single models or free lists, and they hid 2 failures of the product tests: the summary (the test still had the word limit of an old prompt: 489 words, 450 allowed) and the claims (LiteRouter refused every call that day, "account verification required", and the other models of the step were too slow). Both causes were found on 2026-12-25; the product itself worked. So the tests that call every model and read every free list leave the weekly run: that is the job of the model update ([D185](../step3/daily-chain-update.md)). What stays is a few tests of the product: a stored pair gets an answer, its citations resolve, the summary and the gate work, one embedder and one reranker answer. One dead model must not make it red, because the routes take the next one. It is built inside the redesign, because the planner it tests goes away. The two jobs stay separate |

[Docs home](../README.md)

### Linting, hooks, and CI — added 2026-08-10

**One tool, one pinned version, three places.** `ruff` runs in the editor, in the
pre-commit hook, and in CI. If the versions drift, a commit that is green locally
fails in CI for no real reason — so `ruff.toml`, `requirements-dev.txt`, and
`.pre-commit-config.yaml` (`rev:`) must all name the **same** version.

- `ruff.toml` — line length 88, rules `E,F,I,UP,B` (style · unused/undefined ·
  import order · outdated syntax · common bugs).
- `.pre-commit-config.yaml` — `ruff-check --fix` and `ruff-format` on staged
  files. Needs `pre-commit install` **once per clone**: hooks live in `.git/`,
  which is never cloned or committed.
- `.vscode/settings.json` — format on save, fix and sort imports on save,
  `ruff.importStrategy: fromEnvironment` so the editor uses the venv's ruff and
  not the extension's bundled copy. Committed, because it holds project settings
  only — never a machine path.

**CI verifies; it never fixes.** Auto-fixing in CI means the pipeline pushes
commits to your branch, which needs write access and hides the problem instead of
showing it. So CI runs `ruff check .`, `ruff format --check .`, `pytest -q`.

**`CLAUDE.md` is CI-checked source, not prose — found the hard way 2026-08-28.**
`ruff format` formats Python code blocks **inside Markdown files**, so a
` ```python ` fence in this file is held to the same standard as `labpilot/`.
A block whose inline comments were aligned with six spaces instead of PEP 8's
two turned CI red:

```
--> CLAUDE.md:3956:46      1 file would be reformatted, 113 files already formatted
```

Two consequences. **Write every ` ```python ` fence here as real formatted
Python** — or tag the fence with no language when it is pseudo-code, which is
what most blocks in this file already do. And **run all three CI commands before
saying a change is clean**; `pytest -q` alone passed happily while
`ruff format --check .` was failing.

**CI brings its own database — 2026-09-04.** A `pgvector/pgvector:pg17`
service container, `DATABASE_URL` set at job level, and one step that installs
the extension into `public` so the shape matches Supabase. **No secret**, so
pull requests from forks work. Do **not** point CI at the real project: every
push would share one database, and two concurrent jobs both running
`drop schema labpilot_test cascade` is the 2026-09-04 flake with a new cause.

> **The tests that most need CI are the ones that skip when it is not
> configured.** A `database` test is green-by-absence, so "CI passes" said
> nothing about ten of them for a week.

**Two workflows, and the split is about quota:**

| Workflow | Trigger | Runs | Cost |
|---|---|---|---|
| `ci.yaml` | every push and PR | lint + unit + **database** tests | **zero** — no provider is called |
| `smoke.yaml` | manual button + Mondays 06:00 UTC | smoke only | about 20 calls |

The weekly smoke run exists for one reason: **free models disappear without
warning**. Better to get an email on Monday than to find out mid-session. Secrets
come from GitHub Actions secrets, never from the YAML — which is why the provider
reads its key at call time rather than storing it.

**A bug worth remembering:** the workflow originally set the env var as
`OPENROUTE_API_KEY` — missing the `R` — while mapping it from the correctly
named secret. The secret reference was right; the *variable name* was wrong, so
every scheduled run failed with `OPENROUTER_API_KEY is not set`. A typo on the
left of the colon is invisible to YAML validation and to CI, because the only
thing that notices is the code reading `os.environ`.

#### Two rules from the old smoke tests (2026-08 to 2026-12)

The tests of every single model are gone (D186). What they taught stays true for every test:

- **Parametrize over the list the code uses, never over its parts** (2026-09-19). The rerank test ran over two half lists,
  each complete, and the one tier that stood between them was watched by nobody.
- **A test that checks a FIELD, while the code applies a RULE, is a proxy.** `max_output_tokens` alone said that a model can write
  a report; the chain checks prompt plus answer against the window. Call the rule.

The whole text → [the old smoke suite](../archive/smoke-suite-until-2026-12.md).

#### A unit test now guards the workflow file

`test_every_chain_env_var_is_mapped_in_the_smoke_workflow` reads
`.github/workflows/smoke.yaml` and asserts the exact string
`NAME: ${{ secrets.NAME }}` for every `api_key_env` in `CHAIN`.

**This is the test that would have caught the 2026-08-11 `OPENROUTE_API_KEY`
typo** — a wrong variable name on the left of the colon, invisible to YAML
validation and to CI, which silently broke every scheduled run. It was verified
to fail on a misspelling before being trusted.

> **If CI configuration can drift from code, a unit test should check it.** The
> workflow is just a text file; reading it costs nothing and runs on every push.

**Secrets are still manual.** Adding a provider needs the GitHub repository
secret created by hand — the test catches the *mapping*, never the secret's
existence. `GROQ_API_KEY` was added to the workflow on 2026-08-17 and **the
repository secret must be created**, or Monday's run fails on tier 12.

**Scheduled workflows run from the default branch only.** A fix living on a
feature branch does not affect Monday's run until it reaches `main`.

**CD is deferred to Step 3.** There is nothing to deploy until Docker exists.
