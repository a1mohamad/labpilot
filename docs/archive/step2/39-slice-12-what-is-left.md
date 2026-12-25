# Slice 12: what is left (2026-12-20)

> **ARCHIVE since 2026-12-25.** All its points are built or replaced by [the redesign](../../step2/41-the-redesign.md). The text below is as it was; nobody has to read it to work on LabPilot.

[Docs home](../../README.md)

*Written 2026-12-20 after a long talk with the user. Every row of "not in the code" was checked in the product code on this
day, not taken from memory. The studies behind it are on [36](../../step2/36-slice-12-second-look.md),
[37](../../step2/37-slice-12-built.md) and [38](../../step2/38-slice-12-vague-to-clear-study.md).*

**UPDATE 2026-12-21: the order below (V37) is REPLACED by V38 → [40, the system design](../../step2/40-the-system-design.md):** redesign
first, no measurement until the flow is designed, then code only the pieces that fit. The lists below stay as the inventory.

**UPDATE 2026-12-22: the flow is designed → [41, the redesign](../../step2/41-the-redesign.md).** What became of part 1: the copy check runs for
each file (D176); C12 stays as it is (D168), but only an unclear question goes to it (D171); the router became the
agent's first turn (D172); the bug hunt in 24K groups and its chosen files became the tool "bug check" and the full
check (D173, D178). Small things: row 6 is gone (chosen files are not sent whole, D174); row 7 is solved by a search
with a file filter (D173); row 8 by D177 (a result with failed calls is never saved). Part 2 is answered by the loop.

## The order agreed with the user

| # | point |
|---|---|
| V37 | **The rest of slice 12 has two parts, in this order** (the user, 2026-12-20). **Part 1: CODE what is agreed and not in the product yet** (the list below). **Part 2: solve "how does the system use the chosen files well?" from the root**, by THINKING TOGETHER first: the user has ideas and tells them, Claude shares ideas too, and nothing is run or built in part 2 before they agree on a direction. This replaces the order of V36 for the next session; what V36 still owes (K3T, all 46 questions, the held-out pairs) belongs to part 2 |

## What is solved

| topic | state |
|---|---|
| summaries | in the product: map-reduce over parts of at most 12K tokens, the final and the part summaries stored at upload (D144, D151) |
| the file map (U2) | in the product, made by code at question time (D160) |
| claims of A | in the product, only when A is text, made and stored at upload (D146, D165 to D167) |
| vague to clear | solved as a design: C12 (D168 below); **not in the product** |
| choosing the files | the router is the best chooser we measured (D169 below); **not in the product** |

## Part 1: agreed, and NOT in the code

| # | what | decided in | what exists | still to settle before coding |
|---|---|---|---|---|
| 1 | **The copy check.** Count the share of B's lines that are also in A. When B is mostly a copy: a diff, and ONE cheap call that explains each changed place | D147, M39 (P1 to P3 24 of 24, S2 8 of 8, 3 runs) | scratch `copy_detect.py`, `diff_explain.py`; nothing in `labpilot/` | the share that counts as "a copy"; a pair that is half a copy; how its findings join the other findings |
| 2 | **The rewrite node C12**, from the FIRST question on | D168, V1, V2, V29 | scratch `vtc_c6.py` (version C12); the product rewrites only follow-ups (`agent/rewrite.py`, `prompts/followups.py`, version 1) | it runs after the summaries and the claims, before the planner (V2), so the order of D162 changes; function calling like the planner (then measure once that the form changes nothing); `ask` is kept but never stops the run (V33); whether `respond` gets the user's words or the clear question (V15) |
| 3 | **The router.** One call that only chooses files: it reads the clear question, U2 of both sides and the one-side lists, and names at most 6 files a side | D169 | scratch `route_cmp.py` (`R-U2+L`); in the product the planner names the files (`agent/chosen.py`) | a question about ONE side (the router was measured on A + B only); what the planner keeps; its route and size in `llm/routes.py`; the token cap (row 6) |
| 4 | **The bug hunt in a 24K mix of whole files**, one call a group with the three questions, instead of the 2K trace pieces; with the checklist and the skeptic as ONE job | D148, D154 item 3, M40 | scratch `bug_mix.py`, prompt v2; the product still has `TRACE_GROUP_TOKENS = 2_000` | it needs a strong model (Flash-Lite found 0 of 24 planted bugs); which files on a big B: today whole files in stored order up to 40K, not chosen by the question |
| 5 | **The same chosen files for the bug hunt** | planned on page 36 ("the mix on the router's files") | nothing; `find_bugs` gets only B and its summary | the router's choice was tested for differences, never for bugs |

**Small things found in the code on 2026-12-20, to fix in the same part**

| # | what |
|---|---|
| 6 | The comparison call sends at most 20,000 tokens of whole files a side (`COMPARE_FILE_TOKENS`); a file that does not fit is left out. The studies had NO cap: 49 of 184 sides (46 questions, 2 runs, C12 + router) were bigger than that. So the product reads less than the measured numbers assume |
| 7 | The planner prompt tells the model that LabPilot searches only inside a query's `file`. No code does that: the name is used only for the comparison and a log line. Either build it or change the sentence |
| 8 | Saved results of a half-failed run (S12-18): solved for the claims (D165); for the differences and the bugs it was true on 2026-11-28 and must be checked again |

**Measured offline, a decision is still open (not part 1):** the extended tracer (+S for Go and for callers, V34, M77); two
router calls joined (M76); the two comparison calls K2T (M84). They belong to part 2.

## Decisions

| # | decision |
|---|---|
| **D168** | **The rewrite node of LabPilot is C12** (the user, 2026-12-20: "now a vague question can become a clear one", and to be coded). Rich input, simple output (V29): one call reads the summaries, the part summaries, U2, the match table and the chat, fills small fields (`wish`, `subject`, `facts`, `missing`) and writes ONE short `clear_question`; a clear question comes back unchanged; `ask` is only an offer (V33). It replaces the cleaned question of D63 and the fields of V4 (`parts`, `merged`). **Owed:** the held-out pairs SM1, PA1, BG1 once; its known errors H1 to H3 (M78) are accepted for now |
| **D169** | **The router chooses the files; the planner does not** (the user, 2026-12-20). It replaces item 1 of D155. One job for each call: the rewrite makes the question clear, the router names the files, the planner chooses the steps and writes the search queries. Why: more targets in the chosen files in every run (M82, M87). **Known:** a part of its lead is reading more (M87); measured on A + B questions only **UPDATE 2026-12-22 (D172, [41](../../step2/41-the-redesign.md)): the router is no longer a separate call, it is the agent's first turn, with the router's method** |

## Part 2: how can the system use the chosen files well?

**The problem in one sentence:** the right files are chosen and sent whole to one comparison call, and the call writes
about 9 lines and stops, so many differences that were in front of the model never reach the user.

**What we know (facts, not solutions)**

| fact | proof |
|---|---|
| today's comparison states 62 to 67% of the targets whose file it read; 8 to 9 lines an answer, whatever the size | M82 |
| other wording alone changed almost nothing (67.5 → at most 70.5 of 172) | M83 |
| two calls with different jobs on the same files: 86; with more thinking 101 of 172 | M84 |
| less text for the same targets: only about 7% more | M88 |
| important targets are missed too (53% of the "high" ones are stated with K2T) | M90 |
| `respond` alone, with no list of differences, finds about half of what the comparison call finds | M89 |
| false claims come mostly from code that was not sent ("A does not do X") | M86 |
| on the big pairs the router's files hold about 75% of the targets (C12), so about a quarter is lost before this step | M87 |
| **not known:** how many of the listed differences survive in the final report of `respond` | — |

**The user's ideas so far (2026-12-20), to start from:** send some files whole and only the related parts of the others; good
CONTEXT engineering (what goes into each prompt) or prompt engineering, "because we already have whatever we wanted"
(summaries, part summaries, U2, +S, the candidates, the router); more ideas to come from the user.

**Ideas that came up in the talk, none chosen, none tested:** code lists the different settings and the model only judges
them; each function of B beside its twin in A (code as the search query); the whole list shown under the report by code;
the same files for the bug hunt. They are written here so they are not lost, not as a plan.

**The unmeasured rest of the study (after a direction is agreed):** K2T and its two fixes (no claim about unseen code, no
repeats) on all 46 questions; the held-out pairs once; the final report from the question to the end.

## Measurements of the talk (no model call, on the saved rows)

| # | measurement |
|---|---|
| **M87** | **Router against planner, only the choice of files** (`vtc_fair_chooser.py`; 46 keyed questions, 2 runs). 6 big pairs, 218 targets, mean of 2 runs: your words planner 122.5 (~18.4K tokens), router **146.5** (~30.0K); C12 planner 122.0 (~17.8K), router **164.0** (~31.2K; better on 16 of 25 questions, worse on 1). **At the same cost** (the planner's choice topped up to the router's tokens a side): with random files 141.2 / 147.2, with linked files 140.5 / 149.5 (your words / C12). So with the user's words the lead is about 5 to 6 targets (inside the noise), with C12 about 15 to 17 (90% ranges +1.5 to +36.2 and -2.5 to +35.5), from a few questions. 5 small pairs (165 targets): almost equal (156 to 157 against 162 to 163) |
| **M88** | **Does a smaller prompt give a fuller answer?** 350 saved answers of the full dev test. Stated, of the targets read: prompts of 15 to 30K tokens 70%, 30 to 45K 56%, over 45K 45% (pairs mixed, so easy and hard are mixed too). The fair check: the same question with the same targets read and one prompt at least 40% bigger, 108 couples: 386 against 360 targets, the small one better 31 times, worse 15, equal 62: about 7% more |
| **M89** | **`respond` alone against the comparison call** (saved rows of M47 and M51; 28 questions, 277 targets without S3, planner v10, Flash-Lite, 2 runs): the answer prompt alone, with the code and no list of differences, 75 / 72; the comparison call 143 / 144. Made on different days; run 2 of M47 used its own plan |
| **M90** | **By importance** (the 98 of 172 targets that the key rates; 16 questions, C12 + router, 2 runs): stated by today's call / by K2T: high (37) 41% / 53%, medium (50) 30% / 60%, low (11) 27% / 41%. Of the high ones 73% were in a chosen file |
