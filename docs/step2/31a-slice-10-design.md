# Section 31: results, and the pause that asks the user (slice 10)

[Docs home](../README.md)

*Slice 10 took three planned steps OUT before they were built, and built a pause in which the program asks the user one question. As it is in the code on 2026-12-25. How it was talked through and built →
[the design](../archive/step2/31a-slice-10-design.md), [what was built](../archive/step2/31b-slice-10-built.md).*

## Why three steps were never built

The plan had a step that lists all reported results, one that says if they can be compared, and one that adds up the causes. They came from ONE trap in the first test pair. The user saw it: most works have no results at all (a repository, a script, code
that has nothing to do with machine learning), and the words of the answer already did most of the job. **The question to ask before you design a step: does the problem appear in other kinds of pairs, and does something cover it already?**

| # | decision |
|---|---|
| **D108** | **(IN FORCE, changed by D181: results are a TOOL that the agent calls when the question needs it)** **There is no `extract_outcomes` node, no "comparable?" node and no "does it add up?" node.** The need is real but small: when a question is about results, the answer must not subtract numbers that were measured in different ways. That depends on the QUESTION, not on the files. It is handled by the answer instruction, which already has COMPARABLE and the sums, and by D109 (asking the user when results are missing). A separate step comes back only if the measurement of 31.4 shows that the instruction is not enough; and then a small block with the `result` claims that already exist (no model call) is tried before any node. After a NO in COMPARABLE, the answer may give the difference only together with the reason and the direction of the bias ("observed 2.5, B is inflated by about 1.5, so the real gap is larger"); a flat ban made the answer less useful (this was agreed in the talk of 2026-11-12). The Jev jobs "comparable?" and "does it add up?" (jobs 3 and 4 of D73) are withdrawn for now and return only with that measurement. **Checked 2026-11-12 (31.7 and 31.7b): on pairs with no results the instruction invented nothing (0 of 16), and on three pairs with results on both sides all 12 answers found the real problem of the pair. One correction to the sentence above: the `result` claims exist, but `respond` never reads them (`claims_schema.py` counts only method claims for the checks, and only the `find_differences` scan receives the result claims), so "the claims already cover it" was not true; the block of result claims for the writer is still unbuilt and is the first thing to try if a later measurement fails** **UPDATE 2026-12-22 (D181, [41](41-the-redesign.md)): reported results come back as a TOOL the agent calls, not as a node; the lesson of this row stays** |
| **D109** | **(IN FORCE for B. The question comes from the rewrite now, and the program stops right after it, not before the answer. C is Step 3)** **Ask the user: a pause with one question (human in the loop). B is built in slice 10, C belongs to Step 3.** See the rules below |
| **D110** | **(IN FORCE. The gate stands after DECIDE now, D171)** **The cure is not a change of order, it is the move planned in D47 (built at the start of slice 11, by the user's decision of 2026-11-14): the two summaries are made ONCE at ingest and stored, and the gate verdict is made ONCE for each pair and stored (28.4).** Then a message reads them from the database and makes no summary call and no gate call, whatever the question is. The gate stays after the planner (it reads the plan, D107). **Rejected:** running the planner first (every normal question would wait for the planner, then the summaries, then the gate, about 6 s more). **Rejected for now:** a small change that makes the gate node skip its call when the plan says chat or one file (about 7 s and one call saved): it would be thrown away by this move. |
| **D111** | (REPLACED by D172) A new yes-or-no question (`fresh`) adds one check of B to the search. It is a normal question of the agent now. Measured before: with the check 10 of 12 right and none wrong, the search alone 9 to 10 right and 1 to 3 wrong ([31.14](../archive/step2/31b-slice-10-built.md)) |

## The pause (D109)

- LangGraph's `interrupt` stops the run and saves it. Nothing runs while it waits. The next message with a `reply` goes on, an empty reply means "just answer".
- **Rules:** at most one question; short; it can always be skipped; when the program is not sure it does NOT ask. A pause needs a saved chat.
- **What we learned by trying it on the real database (2026-11-12):**
  1. After the answer the paused step starts again from its FIRST line, so it must be cheap.
  2. `Command(resume=None)` crashes LangGraph 1.2.12. "Skip" is the empty text.
  3. A reply to a chat that does not wait gives the OLD answer and no error. So `ask()` looks first and answers 409 `nothing_to_answer`.
  4. A new message on a waiting chat starts again from the beginning.
  5. **A pause beside a slow step is shown only when the slow step ends.** So "ask while it works" (C) cannot be built with `interrupt`; it needs work in the background and a place for the answer. The user wants 1 minute of waiting there.
- When to ask at all → [V33 on the UI page](../product/ui.md#when-to-stop-and-ask-the-user-v33-2026-12-18).

**Measured with a real pair** (one pair, one run each): to "My numbers came out lower. Why?" the program asked what the numbers were, 2 of 2 times. With the answer it used both numbers and said why they could not be compared.

## Reported results: what we measured

- **No numbers were invented when a side has none:** 0 of 16 answers (4 pairs, 2 models). One answer of a weak model said "they can be compared" although one side reported nothing; the sentence "say which side has no numbers" repaired it.
- **Pairs with numbers on both sides:** 12 of 12 answers found the real problem (scored on the training data; another split; trained again on the test data), and nobody had told them to look for it. Three pairs, all by one author, all small tables.
- The tool "analyze results" of today has its own rules (D181): code checks every number in the text and does every calculation.

## Stored summaries (D110): what they save

One pair, November: a question about a stored pair went from 5 model calls to 2. The upload takes about 6 s more for a file. The seconds of a question varied more than the saving.
**A lesson:** the table `saved_results` was missing in the real database for weeks, and nobody saw it, because an error there never stops an answer. Run `python -m scripts.setup.setup_checkpoints` after every change of the tables.
**Another one:** Supabase allows 15 connections in all, so two running servers with a pool of 8 each are too many.
