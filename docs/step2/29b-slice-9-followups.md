# Section 29b: follow-up questions and saved results (slice 9)

[Docs home](../README.md)

*A comparison costs minutes, so its result is kept and used again. This page keeps the decisions and measurements behind it. As it is in the code on 2026-12-25; the full text → [the archive](../archive/step2/29b-slice-9-followups.md).*

## What is saved for the files (D104, D177)

| saved | made from | made again when |
|---|---|---|
| the summary, and the summaries of its parts | one work | the file or the words of the prompt change |
| the claims | a paper A | the same |
| the verdict of the gate | both works and both summaries | one of them changes |
| what a check found | the exact places that were read, and the question | another place, another question, or new words of the prompt |

Every chat with the same files reads them, and the reply lists what was used again (`reused`). They stand in the table `saved_results` and go away with their file. A result with a failed call is not saved. An error of the database never stops an answer.

## Decisions

| # | decision |
|---|---|
| **D104** | **(IN FORCE, changed by D177: a check is saved under the places it read)** **Follow-up questions get the whole last answer and the saved findings, built at the END of slice 9.** **BUILT 2026-11-10, see 29.17 (path (b) as written is not built).** (1) **Compute the analysis ONCE for each pair of files** and save the final lists of `find_differences` and `find_bugs` (after the judge, the skeptic and the merges), keyed by the two artifact ids and the instruction versions (`DIFFERENCES_VERSION`, `BUGS_VERSION`, `CLAIMS_VERSION`). Store them in the database next to the artifacts, not only in the chat, so a new chat with the same files reuses them. Compute again only when a file or a version changes. (2) **Keep the whole last answer**, not its last 2,000 characters (a report is about 10,000 characters). Older answers stay out, or are summarized. (3) **On a follow-up, choose one of three paths:** (a) the question is about the saved findings: answer from the saved list and the last answer, plus a short search of B for the finding it names, so the model sees the real code; no audit and no hunt; (b) the question asks something new ("does B also shuffle the test set?"): treat it as a claim and run one audit on it, or one small bug hunt on the parts it names, and add the new findings to the saved list through the merge step that removes repeats; (c) the question is not about the files: just answer. (4) **Show the user which path ran** ("answered from the earlier analysis" or "checked again"). (5) Never send the bulky working material again (the parts, the votes, the audit answers). |
| **D105** | **(IN FORCE in another form, D171: a decision model says if the question is about A, B or both)** **Fix the "two files, question about one" gap at the END of slice 10.** The planner (which already reads the question) returns which file the question is about: `A`, `B` or `both`. With `A` or `B`, the plan has no `find_differences`, its queries search only that side, and `respond` answers with `ONE_FILE` on that file's parts (the other file may still be named, but no comparison sections are written). With `both`, nothing changes. A question that is unclear counts as `both`, because a wrong one-file answer hides a difference and a wrong `both` only costs a longer answer. Measure it first on about 10 real questions of each kind (about A, about B, a comparison), on two tiers, and count how often the planner chooses right (with M18). The field is checked in code like the rest of the plan (D50), and `PLANNER_VERSION` goes up |
| **D106** | **(IN FORCE. The planner in the text is gone; A alone is explained with its own shape, which ends with the same sentence)** **find_bugs reads only B.** With A and B: B, as before. With B alone: B. **With A alone: no hunt.** `bugs_task` returns nothing without B, and `allowed_steps` drops `find_bugs` (`NEEDS_B`) when B has no file, so a plan that hunts A alone is refused and goes to the next tier. `PLANNER_VERSION` 5 (`find_bugs` means "read B alone"). **A alone is answered with a new instruction, `REFERENCE`** (not `ONE_FILE`, which checks the work it reads): ANSWER, WHAT IT IS (purpose, input and output, main steps), KEY VALUES (every setting and number a faithful copy must use, cited), HARD PARTS (two to five hard formulas, steps or pieces of code in plain words, with a tiny worked example), UNCLEAR OR MISSING (what a rebuild needs and the parts do not say, why it matters, the usual choice: gaps, not errors), TO GET RIGHT (5 to 15 rules a copy must follow, which can later be checked against B), and the last line, word for word: "This file is your reference, so I did not look for bugs in it. To have it checked, add it in slot B." It never calls anything in A a bug, a mistake or wrong. 2,123 bytes, under the 2,200 guard. `respond` passes `reference=True` only when A is the only file, and `fits_whole` charges the longer instruction then |

## Measurements

| # | measurement |
|---|---|
| **M33** | **(DONE, below)** **At the end of slice 9, after D104 is built.** **MEASURED 2026-11-10 (29.20): 7 calls instead of 27 a follow-up.** About 10 real follow-up questions of each kind (about a saved finding, "fix bug 3" or "explain the second difference"; something new about the files; not about the files), on the slice 9 cases, on two tiers. Count: how often the right path is chosen, whether the answer uses the right saved finding and cites its code, the seconds and calls against running the whole analysis again, and faults read by hand. Compare with today's design (the end of the last answer only) |
| **M31** | **(DONE, below)** **At the end of slice 9, after lesson 4 and before the closing review.** **MEASURED 2026-11-10 (29.20): no gain, the code was taken out.** The same pairs and the same question, with and without the id in the finding lines, at least 2 runs each, on the search path and on the stuffed path. Count: citations that resolve, findings the answer uses or states, and faults read by hand. Keep the change only if the numbers go up; a gap of one or two is noise. One small change, typed by the user like the other lessons |
| **M32** | **(CLOSED: the finding lines are gone; the notes keep at most 40 findings)** **In slice 12, on the big test pair.** Today's rule order against the Flash-Lite rank, the same questions (narrow ones and the default one), at least 2 runs each. Count: how many lines are left out, which known findings are kept, which findings the answer uses or states, faults read by hand, and the extra seconds. Before that, at the end of slice 9 (with M31), read the count of left-out lines on the slice 9 cases: if it is zero, the rank changes nothing there |
| **M34** | **Which important pieces are lost when a big B is cut?** CLOSED in its old form: the answer is written from the notes and opens the places of the findings, so a piece behind a finding is not cut. What the search never finds is the open question → slice 13 |

**M33, follow-ups with saved results** (OTP, one run each): 7 model calls instead of 27, and 336 to 357 s instead of 388 to 497 s. The time fell less than the calls, because the last answer was most of it.
"Explain the first difference you listed" was answered about the WRONG one, because the rewrite saw only the end of the last answer. With the whole answer it was right 2 of 2 times. That is why the whole last answer is kept.

**M31, the number of the part beside each finding** (three pairs, one answer each): 16 of 17 pieces cited with it, 15 of 17 without. No gain, so it was taken out.

**A reference alone** (4 real files, one run each, 2026-11-10): no answer called anything in it a bug, and every one ended with the fixed sentence.

**What we saw on the side:** one model wrote all 125 citations in the wrong form, so none could be opened. A check that refuses such an answer is still owed (end of Step 2); D207 repairs the form today.

## Ideas for a big work that were never tried

Rank more pieces in several calls and join them by place; let a piece that several searches find go up; say how much was read and ask for a folder. The list K1 to K8 → [29.14](../archive/step2/29b-slice-9-followups.md#2914-keeping-the-most-important-parts-when-b-is-cut-m34-planned-2026-11-09-for-slice-12).
