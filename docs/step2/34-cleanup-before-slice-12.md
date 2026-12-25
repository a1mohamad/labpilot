# The cleanup of November (2026-11-24)

[Docs home](../README.md)

*Before slice 12 dead code went out and repeated code came to one place. The list of files is in [the archive](../archive/step2/34-cleanup-before-slice-12.md); many of them changed again in the redesign.*

## Decisions

| # | decision |
|---|---|
| **D140** | **(CHANGED by D167: over 100 claims the list is put in order and cut)** **`join_claims` keeps the whole list.** The limit of 48 method claims (`MAX_CLAIMS`) is gone: it was left from slice 7, and D85 already said that the list is kept whole. `CLAIMS_VERSION` is 5, so the stored claims are made again. The limit for a really big A is chosen in slice 12 |
| **D141** | **(IN FORCE, `api/tool_calls.py`. The planner in the text is gone)** **Every tool call goes through `ask_tool`** (claims, gate and planner too). A wrong answer is checked by the same function that reads it, so the chain asks the next model. A plan that does not fit the files is refused even when the chain let it through |
| **D142** | **(IN FORCE)** **Code that nothing calls is deleted, not kept**: `retrieval/usage.py`, `rerank/cloudflare.py`, `keyword_search`, `weighted_rrf`, the templates FULL, CORE, REPORT, SCAN and COMPARE, `REPORT_MAX_TOKENS`, `GEMINI_3_5_FLASH`, `GEMINI_3_7_FLASH`, `KINDS`. Their history is in git and in the older pages |

## The live test of the claims (M35)

| # | what was measured |
|---|---|
| **M35** | The real `make_claims_extractor` (real route, real groups) on three references, with the list cut at 48 and whole, from the SAME answers. 11 runs. Key: the hand-made facts of quora (12 mismatch, 20 match), and 12 (adam) and 15 (otp) facts written for this test after reading A |

| reference | runs | method claims | lost by the old limit of 48 | facts found, whole list | facts found, cut at 48 | seconds |
|---|---|---|---|---|---|---|
| quora (18 parts, 2 groups) | 4 | 43 to 60 | 0 to 12 | 11, 11, 11, 10 of 12 mismatch; 20, 20, 20, 18 of 20 match | 10, 10, 10, 10; 18, 18, 18, 18 | 8 to 12 |
| adam (39 parts, 8 groups) | 4 | 56 to 78 | 8 to 30 | 8, 9, 12, 11 of 12 | the same | 13 to 29 |
| otp (44 parts, 11 groups) | 3 | 102 to 132 | 54 to 84 | 15, 15, 15 of 15 | 13, 12, 10 | 15 to 58 |

The whole list never found less, and on otp the old limit lost real facts. Weak points that are still there: a small fact is written twice by two groups (1 to 15 a run); two facts of quora are often not listed.

## CI after the merge (2026-11-24 to 26)

Every CI run was red for two days, and the tests were green on Windows. CI runs on Linux. Three causes, and each can come back:

| cause | the repair |
|---|---|
| Windows sorts file names without looking at capitals, Linux puts capitals first | sort by the path as text (`in_order` in `scripts/repo/build_docs_index.py`) |
| a test replaced the clock in one module and not in the other; a new machine has a young clock | both modules get the same clock |
| a test counted a connection that the pool was still opening (a guess, not proven) | it counts only connections that were taken and given back |

**Still open:** `test_many_steps_at_once_wait_for_a_connection_and_none_fails` failed once and then passed 5 times; nobody read the error. The two other tests that failed once belonged to the old search and are gone.
