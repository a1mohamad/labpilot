# Traps that still bite

[Docs home](../README.md)

### Traps that still bite — each was found the hard way

- **The two number spaces.** `search()` returns `SearchHit.chunk_index`, an ID in the corpus. `rerank()`
  returns POSITIONS into the list it was handed. `hits[p]` is right; looking up chunk `p` cites the wrong
  file and line with full confidence. Two test files number their ids from 100 so the confusion is
  provable rather than plausible.
- **`skip()` truncates to whatever `top_n` it is handed**, so the cut must happen AFTER the call and
  `rank()` must be asked for everything. Both halves are pinned by tests.
- **A fixture numbered from zero, or holding one chunk, cannot fail.** A one-chunk file cannot tell a
  correct `start_line` from a lost one, and ids starting at 0 cannot tell an id from a position. Both
  were found by mutation, not by reading.
- **Spending quota makes a suite slower, never redder.** A function took its chain as a DEFAULT ARGUMENT
  evaluated at import time, so monkeypatching the module attribute never reached it and every test run
  spent live rerank quota (four Gemini tiers, then Cohere's 1,000-a-MONTH). `tests/conftest.py` now
  keeps the rerank chain empty outside smoke.
- **`database` tests are green-by-absence.** They skip themselves when `DATABASE_URL` is missing, so
  read the skip reasons (`pytest -q -rs`) before believing a count. CI runs a `pgvector/pgvector:pg17`
  service container (no secret; 533 tests in ~15 s against ~40 s over the VPN to Supabase), and
  `test_ci_really_runs_the_database_tests` fails the build if the workflow ever loses `DATABASE_URL` or
  the service.
- **The page.** Trust a DOM read over a screenshot (the browser pane's screenshots once went stale
  mid-session while `result.hidden` was false and `/compare` had returned 200). A CSS `display` rule beats
  the `[hidden]` attribute, so `[hidden]` is forced off globally. Two cards sat out of line because one
  hint wraps and the other does not — found by LOOKING, not reading.
- **A rewound session can revert files on disk while git still holds the right versions.** Check
  `git status` and `git diff` before rewriting anything; `git checkout -- <file>` restores to whatever HEAD
  is NOW (see the mutation-testing rule in Conventions).
- **A one-token typo can break every call, and only the suite shows it.** `total_budget: float = (DEFAULT_TOTAL_BUDGET,)` (a trailing comma made a tuple) came in with the lesson 5 commit and every `LLMClient()` call failed before its first request. Run the whole suite before each commit, not after (17.21).
- **A save of a real size fails in a way a small test never shows.** psycopg's `executemany` runs in pipeline mode, and libpq has a bug there (PostgreSQL bug report #18907): a large message over SSL fails with `SSL error: bad length` when the network takes it in pieces. The chat save of the search path (about 150 KB) failed in about half the runs of one afternoon and in none the next hour. `open_saver` sends one statement at a time now; `store/writer.py` still uses `executemany`. Two real uploads of 826 pieces (6.1 MB) through SSL were stored without an error (2026-10-24); watch it when psycopg or libpq changes.
- **Never size a benchmark to the machine you wish you had.** A 30,000-row HNSW build with
  `maintenance_work_mem=512MB` took the Supabase free instance down on 2026-09-05. Run that class of
  work on a local container.
- **CI runs on Linux, and we work on Windows.** A test or a script must not depend on the system: sort paths as text
  (`path.as_posix()`), and give a fake clock to EVERY module that reads the time. Look at the CI run after a push
  ([34](../step2/34-cleanup-before-slice-12.md#ci-after-the-merge-2026-11-24-to-26)).
- **Check the exit ISP before any call that spends a model** — the rule and the two commands are in
  [the network precondition](sources-and-network.md#network-precondition--check-the-exit-isp-before-any-llm-work).
