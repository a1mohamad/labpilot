# Section 27: the rules for slice 13

[Docs home](../README.md)

### 27. The rules for slice 13: many pairs, and every number that is still a guess

*Slice 13 is the big measurement. These are the user's rules for it. The page also held the 22 decisions of 2026-10-24; most of their code left with the redesign, and the full table is in
[the archive](../archive/step2/27-slice-7-decisions-and-slice-13.md#part-1--claims-checks-and-the-scan-of-b).*

**Which of the 22 decisions are still in the code:**

| # | decision | where it is now |
|---|---|---|
| 1, 3, 4 | a paper is read in groups of about 2,000 tokens; the question is not in the claims prompt; a claim is a `method` or a `result` | `prompts/claims.py`, `agent/claims_schema.py` ([claims](23-claims.md)) |
| 8 | when code only uses a setting, the line that sets it is shown too | links, D175 |
| 13 | the reranker orders, it does not cut to 10; how much is read is a limit in tokens | D203 |
| 14 | the code behind a finding reaches the writer, and the numbers of the parts never move | D174, D207 |
| 19 | the search text is embedded with one more try when the provider is busy; then the words alone do the search | `api/side_search.py` (`EMBED_WAITS`) |
| 20, 21 | a read on a dead database connection is sent once more; the chat is saved through the pool | D136, D55 |
| 22 | the models of Cline think at "medium": at "high" one report took 547 s and was cut, at "medium" 78 s | `llm/registry/cline.py`. Nobody checked the "high" of the other gateways |

The others (2, 5 to 7, 9 to 12, 15 to 18) belonged to steps that do not exist any more, or were replaced: 2 by D167, 12 and 16 by D205, 17 by D180.

#### 27.1 FOR SLICE 13 (the user's rule, 2026-10-28): every decision must be shown to work on MANY cases, not on `quora_siamese` alone

**The rule, in the user's words made precise.** Many decisions above are good in general: reading A in small groups, keeping a verdict whose quote is not found, the order of the ids, the share of the budget. But some were found by looking at ONE pair (`quora_siamese`), its answer key (`EXPECTED.md`, the 19 findings) and 32 claims that one person wrote for it. A decision made that way can be right for this pair and wrong or useless for the next one. So slice 13 has TWO jobs, and the second is as important as the first:

1. **Check:** does each decision of the system still work on many different pairs?
2. **Generalize:** where a decision only fits our pair, find a solution that covers many cases, and change the decision, the numbers or the algorithm for that. A special case is not a solution.

**The danger, stated plainly.** Every number in section 26 comes from one paper, one code file, one key and about 3 runs for each cell. We read the key while we tuned. That is close to writing the prompt from the answer key, which the project forbids (the comparison template section: the key may be used to SCORE, never to WRITE). A gap under about 6 of 39 is noise (26.1). So a higher score on this pair is a reason to look, not a proof.

**What slice 13 must do.**
- **Many pairs.** Build a set that is not one pair: a paper with code, code against code, a big repository as A or B (the new pair of slice 12), a language other than Python (Go was used only for claims, M11), a field other than machine learning, a pair with no divergence, and a pair that does not correspond. Several answer keys, each with the impact column (R22). Write each key BEFORE the runs, and never change a prompt after reading a key.
- **Tune on some, test on others.** Keep a held-out set that nobody reads while tuning (since 2026-12-25: [the closed groups](../development/test-cases.md#why-closed-groups)). A decision passes only on the held-out pairs.
- **One decision at a time.** Switch each decision off (an ablation) and measure the report. Report the result for EACH pair, not only the mean, with the denominator beside every ratio (the project rule from slice 8).
- **Noise.** Several runs for each cell, at least 5 for the cells that decide (M27). Several tiers, because the chain falls back. Name the corpus and the tier beside every number.
- **Keep, change or remove.** Keep a decision that helps on most pairs and hurts on none. If it helps on only one pair, do not keep it as it is: replace it with a general mechanism, or remove it.
- **Numbers too.** The constants of 27.2 are first guesses. Sweep each on the many pairs and choose from the sweep, or make it depend on the size of the input.
- **New algorithms are allowed.** If many pairs show that a whole step is weak, plan a new algorithm for it. The goal is a system that works on repositories we have not seen.

**A second case where this rule was broken (2026-11-12).** The slice 10 plan (`extract_outcomes`, "comparable?", "does it add up?") was built on the one trap of the quora pair. The user caught it: many inputs have no results at all (a repository, a script, LabPilot's own code, a pair outside machine learning), and the answer instruction and the `result` claims already cover most of it. The nodes were withdrawn (D108) and the work was replaced by a measurement first (section 31). **The check before designing a node: does the problem appear in other kinds of pair, and does something already cover it?**

**Clarification of 27.1 (the user, 2026-10-28).** The aim is NOT to drop the decisions. Most of them (smaller groups, the retry on a dead connection, and others) are expected to work on other pairs and to stay. Slice 13 measures to CONFIRM them, and to find the few that do not work. **The numbers are the largest risk:** a number can be the best one for `quora_siamese` and a poor one for other pairs. Each number is a first guess until it is swept on many pairs: see the table below.

#### 27.2 FOR SLICE 13 (the user's rule, 2026-11-10): tune every number that is still a guess

**The rule.** LabPilot has many numbers that decide how much is read, how it is cut, how many calls run and how much goes into a prompt. Most of them are **our first guess**, or were measured on **one pair** (`quora_siamese`) or on the three cases of slice 9. They were never swept to find the best value. A number can be the best one for our pair and a poor one for others (27.1). **Slice 13 tunes them**: for each number, try several values on MANY pairs, on held-out pairs too, with several runs a cell, and choose from the results. Count quality (findings, claims, coverage, faults read by hand), seconds and calls. A number may also become a value that DEPENDS on the input size or the model, if one fixed value cannot fit all cases.

**How to tune.** One number at a time; the others stay fixed. Name the pair, the tier and the denominator beside every result. Numbers that are linked (for example how much is read whole and how much one side may cost) are tuned together. Choose by the worst pair, not only by the mean.

**The numbers** (read from the code on 2026-12-25). "Guess" means never measured. The numbers of the old steps, with what was known about each →
[the archive](../archive/step2/27-slice-7-decisions-and-slice-13.md#272-for-slice-13-the-users-rule-2026-11-10-tune-every-number-that-is-still-a-guess).

| group | number | today | where | known |
|---|---|---|---|---|
| what is read whole | `WHOLE_TOKENS` | 30,000 (both works together) | `agent/first_round.py` | from D61, a decision; not tuned |
| | `SMALL_FILE_TOKENS` | 5,000 | `agent/choose.py` | one pair (D203) |
| | `CLAIMS_BUDGET` | 200,000 | `prompts/claims.py` | guess, a guard against a whole book (D167) |
| the first check | `SIDE_TOKENS` | 12,000 a side | `api/tools/compare.py` | one pair (D203) |
| | `COPY_GROUP_TOKENS`, `COPY_GROUPS` | 9,000, 4 | `agent/first_round.py` | one pair (D206) |
| | `CHECK_TOKENS`, `JUDGE_TOKENS`, `JUDGED_AT_ONCE` | 20,000, 16,000, 6 | `api/tools/bug_check.py` | guess; the 6 after one failed run (D209) |
| the loop | `MAX_TURNS`, `LOOP_SECONDS`, `ACTIONS_A_TURN` | 8, 150 s, 3 | `agent/stop_rules.py` | guess (D205) |
| | `JOB_TOKENS` (the code a reader of the loop gets, both sides) | 60,000 | `api/job_code.py` | M128; it replaced `OPEN_TOKENS` (12,000) |
| | the limits of each mode: rounds, jobs, code that must be read, seconds | [the table](45-the-loop-and-its-modes.md#the-three-modes-d266) | `agent/mode.py` | guesses |
| | `GUESSES_KEPT`, `FINDINGS_KEPT` | 8, 40 | `agent/notes.py` | guess |
| the full check | `GROUP_TOKENS`, `MAX_GROUPS` | 12,000, 8 | `agent/full_check.py` | guess |
| the answer | `ANSWER_CODE_TOKENS` | 14,000 | `api/answering.py` | guess |
| | `KEPT_ANSWER_CHARS` | 20,000 | `prompts/followups.py` | the whole last answer (D104) |
| group sizes | `CLAIMS_GROUP_TOKENS` | 2,000 | `prompts/claims.py` | one paper; 2,000 and 2,900 are within noise (M27) |
| | `CLAIMS_KEEP` | 100 | `prompts/claims_rank.py` | [37](37-slice-12-built.md) (D167) |
| | `SUMMARY_PART_TOKENS` | 12,000 | `prompts/summary.py` | measured, M36 ([35](35-slice-12-summary-study.md)) |
| search | `SEARCH_LIMIT` | 50 | `store/defaults.py` | slice 8 (20 collections of texts) |
| | `RERANK_WINDOW` | 20 | `api/side_search.py` | slice 8: 10 to 30 are equally good, for one question |
| | `FIRST_CHUNKS` | 8 a side | `api/asking.py` | one pair (D203) |
| | `SCORE_ALPHA` | 0.85 | `retrieval/fusion.py` | slice 8 (20 collections) |
| | `POOL_SIZE` | 8 | `store/defaults.py` | measured with short queries only (D55) |
| the decision models | `SURE_CHOICE`, `NO_FILES_BELOW`, `EVERYTHING_FROM`, `SAVED_FROM` | 0.5, 0.2, 0.8, 0.8 | `api/deciding.py` | 134 questions, one run (M93) |
| calls | `CALLS_AT_ONCE`, `ACTIONS_AT_ONCE` | 6, 4 | `api/tool_calls.py`, `agent/run_actions.py` | guess |
| | `DEFAULT_MAX_REJECTED_ANSWERS` | 3 | `llm/defaults.py` | guess (D50) |
| | `HEDGE_REPORT` | 60 s (40 until 2026-12-26) | `llm/routes.py` | measured on 30 answers: earlier is quicker and worse ([D242, M124](44-the-optimization-measured.md)) |

**Out of this list on purpose:** the chunk sizes (`CHUNK_SIZE`, `MAX_CHUNK_TOKENS`, ...), because a change there means that every stored file is cut and embedded again; limits that a provider sets; and
the safety limits of uploads (`MAX_UPLOAD_BYTES`, `MAX_FILE_BYTES`, ...).

**When a new number is added, add it to this table the same day.**
