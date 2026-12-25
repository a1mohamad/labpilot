# Section 29a: finding differences and bugs, what we measured (slice 9)

[Docs home](../README.md)

*In November LabPilot had two steps that searched on their own: one listed the differences between A and B, one hunted bugs in B. **Both steps are gone since 2026-12-25; the tools "compare" and "bug check" do
their work** ([41](41-the-redesign.md#the-tools-d173)), with much of their tested wording. This page keeps what we measured and which decisions still hold. The full text, day by day → [the archive](../archive/step2/29a-slice-9-findings.md).*

## The test cases

| case | A | B |
|---|---|---|
| quora | a paper (4,300 tokens) | one Python file (19,000) |
| adam | the Adam paper, PDF (16,000) | `adam.py` of PyTorch, with 4 bugs put in |
| otp | two internet standards (21,000) | a Go repository (6,400), with 4 bugs put in |
| 7 blind cases | standards, articles, code in C, C#, Java, JavaScript, PHP, Rust, TypeScript | a helper wrote the keys before any run |

Three cases and 1 to 4 runs each, with labels by Claude. A gap of one or two is noise.

## What we learned, and still use

**Finding differences**

- **Ask in both directions.** What does B do differently from A, and what does B do that A never says? One call for both directions lost the second kind (D97).
- **A search alone cannot find what A leaves out.** The code lines that were "least similar" to A were only writing files and building addresses (at or below chance on all three cases).
- **Facts of A against the WHOLE of B in one call** were right for 31 and 28 of 32 claims with 2 calls. One check for each claim got 31 of 32 with about 40 calls.

**Finding bugs**

- **The model matters most.** Flash-Lite found 1 or 2 easy bugs a case with every prompt; strong models 3 of 4 on adam and otp.
- **Three small questions beat one big one:** what does this code compute, step by step? is the way of measuring right? is the idea right? (The three reviews in `prompts/bug_check.py` come from here.)
- **Wrong IDEAS need their own question.** A one-time code that can be used twice, or an unsafe short secret, was found only when the model first wrote a checklist of what an expert would check: 6 to 7 of 7 wrong ideas
  instead of 4. The checklist is gone in the redesign; its question stands in the prompt.
- **A second opinion is needed.** Of 28 false suspects two votes removed 17 to 21, and kept 16 of 17 real ones. Three votes were not better, "a panel is only as good as its judges". Today two DIFFERENT models vote (D202, M95).
- **Real defects were thrown away as "intended"**, because the code does them on purpose. So "is it false?" and "is it wanted?" are two questions.
- **19 true findings had a quote in the wrong place.** Looking for the quote in the other parts placed 15 of them right (D91).

**On the blind cases** (bugs put in, found): the old step 18 of 21, the short new hunt 15 of 21. On the clean case (no bug put in) the short hunt wrote 2 lines, 1 doubtful, and the old step 5, 2 doubtful.

## Decisions

| # | decision |
|---|---|
| **D84** | **(REPLACED by D96, then D173)** **find_missing is CR.** One call for each group of about 2,000 tokens of B, at most 4 at once, with the WHOLE list of A's claims and the `NEAR_A_PARTS = 3` nearest parts of A, which `store.nearest_parts` reads from the stored vectors in one query. Kinds "silent" and "differs" (with a fact number; `a_says` is that claim's text, or "A states it otherwise"). A is never put beside B whole any more, so the scan has no size limit on A. Repeats are merged by (kind, topic). Two embedders, or a dropped connection, stop the scan and not the answer. `DIFFERENCES_VERSION` 2 |
| **D85** | **(CHANGED by D140 and D167: up to 100 claims are kept)** **The claims list is kept whole.** `join_claims` no longer caps it; `fan_out_claims` checks only the first `MAX_CLAIMS = 48` method claims, the same ones as before, and the scan reads every claim. The scan runs after the claims (it needs them) |
| **D86** | **(DONE: a function that nobody calls is not reported as a difference)** **The never-called findings of the old scan are removed** (26.10, the user's view: an unused function is rarely the cause). `FileFacts` still serves the checker |
| **D87** | **(REPLACED by D148, then D173 and D202)** **(The reading is REPLACED 2026-12-04 by D148: whole files in a 24K mix, not 2K trace pieces.)** **find_bugs reads one file alone**: B when there are two, else the file there is. Three hunter questions (trace per 2K group with the summary; method and numbers, and concept, over the whole file in groups of 24K, concept with the summary), all at once, on the FULL chain (strong models first); suspects with an invented quote are dropped; repeats on one line are merged. Then the skeptic on the cheap chain: `SKEPTIC_VOTES = 2` at once, whole file when it is at most 30K tokens, else the suspects' own parts; a suspect is dropped only when every vote answered and every one says false or intended; one "real" makes it real; a lost or split vote keeps it as "unclear"; no vote keeps it "unchecked". `BUGS_VERSION` 1 |
| **D88** | **(REPLACED by D179: the first check runs on works of every size)** **find_bugs runs on the stuffed path too**, unlike the checks and the scan (R21): one call over a whole file found about half of what the hunt finds. It is allowed with one file and with two; `PLANNER_VERSION` 4 |
| **D89** | **(REPLACED by D177: the findings stand in the notes)** **The bugs reach the answer** as their own block (`[real - logic] ...`); a real high-severity bug ranks with the differences, the rest with the silent lines; the part of a real bug is shown first among the evidence. `Bug` is a saved type and is cleared after each message |
| **D90** | **(REPLACED by D173: no checklist step)** **find_bugs gets a checklist step.** Two questions write the checklist an expert uses for this kind of work, at the same time, from the summary and the headers of the parts only (`STANDARDS`: 12 to 20 MUST and MUST NOT obligations; `PITFALLS`: 6 to 12 known pitfalls of the method and their known fixes). The two lists are merged (the same words are one obligation). Then `AUDIT` answers EVERY obligation by its number, for each 24K group: "no" (with the part and the quote), "yes" or "n/a". Each "no" is a suspect of kind concept, with the obligation in its text, and it goes to the same skeptic. The checklists are asked first and the hunts run while they are written; with no checklist there is no audit and the hunts still give their answer. On the full chain. `BUGS_VERSION` 2 |
| **D91** | **(IN FORCE, `agent/_quote.py` and D211)** **A quote is placed where it really is**: the named part first, then any part of the same call, then the first piece of the quote (split at "..." and at line ends, at least 9 characters). A quote that is in no part is still dropped as made up. Used by the hunters and the audit |
| **D92** | **(REPLACED by D202)** **A concept suspect is dropped only when every vote says false**; "intended" makes it "unclear". Every other kind keeps the rule of D87 |
| **D93** | **(REPLACED by the computed routes, D123)** **The trace question goes to a cheap chain led by Gemini 3.1 Flash-Lite** (`for_trace`, `TRACE_FIRST`). The method, concept, checklist and audit calls stay on the full chain. If the 3.1 keys fail, the chain falls back to the rest of the full chain |
| **D94** | **(REPLACED by D178 and D205. The rule "do not cut a file when it can be avoided" stayed for the summaries, D144)** **The smart cut: a file is not cut in the middle when it can be avoided.** (1) The big groups follow files: a group boundary that falls inside a file moves to the start or the end of that file, whichever is nearer, when the file fits in one group; a bigger file is cut between its parts, as before. 24,000 is a target, not a hard limit. (2) The read limit takes WHOLE files: a file that does not fit is skipped and the next file is tried; only when nothing was taken and the first file alone is bigger than the limit are its first parts read. The log says how many files were read and skipped. The trace groups (2K) still cut files on purpose, because trace looks inside one function. `groups_of(..., files=...)` and `whole_files` in `prompts/_groups.py` are shared, so the claims groups and the `find_missing` scan can use them later |
| **D95** | **(REPLACED by D202: two votes stay, from two different models)** **The skeptic keeps 2 votes** (point 2 above) |
| **D96** | **(REPLACED by D173: the tool "compare")** **One node `find_differences` replaces the check fan-out (`check_one` x 48 with the re-query loop) and the `find_missing` scan.** `extract_claims` stays as the shared preparation (the list of A's facts). |
| **D97** | **(CHANGED by D173: the tool compares in both directions)** **Inside the node, two independent requests at the same time: AUDIT (A -> B) and SCAN (B -> A)**, as defined above. One request for both directions is rejected: it lost B's extra behaviour in the GPT test, and SCAN2 was not better. |
| **D98** | **(REPLACED by D173 and D208)** **`find_differences` has its own JUDGE (2 Flash-Lite votes, the rules above) and its own MERGE.** The merge leads with a strong model and a short time limit, then falls back to Flash-Lite (improvement 1; the Flash-Lite-only merge missed repeats). |
| **D99** | **(REPLACED by D173: the tool "bug check")** **`find_bugs` stays a separate node, unrelated to A**: the bug finder of D87/D90 (trace, method, concept, the standards and pitfalls checklists and their audit) with its 2-vote skeptic, on bounded clients. Removing its skeptic was not measured, so it stays. |
| **D100** | **(REPLACED by D208: code joins repeated findings in the notes)** **A last cheap merge before `respond`** (one Flash-Lite call over both nodes' short texts) hides a point found by both nodes; it changes no node's own list. |
| **D101** | **(IN FORCE, `prompts/claims.py`)** **Claims write one fact for each row of a table in A** (improvement 2; the base64url row was lost). `CLAIMS_VERSION` goes up. |
| **D102** | **(REPLACED by D132)** **Time limits for every call**: a whole-file call reads at most 120 s within a 300 s budget; a small call 40 s within 150 s, with no retry on the same tier. |
| **D103** | **(REPLACED by the switch "Fast answer", which leaves out the turns of the agent)** **Effort**: v3 is the normal mode now. The v2 short hunt is the planned FAST mode; its backend switch belongs to slice 11 and the user control to Step 3 (D32). Not built now. |

## What others do

RFCAudit turns a standard into small duties and checks the code against each one; a pass that doubts its own findings raised the share of right ones from 36% to 82%. SciCoQA: the best models find about 47% of the real
differences between a paper and its code, and what is left out is the hardest kind. Cursor Bugbot: several passes, keep what comes back. Read in full or in part → [29.9](../archive/step2/29a-slice-9-findings.md#299-the-redesign-one-find_differences-node-measured-on-blind-cases--2026-11-03).

## Still open

- When A is code too, the finding was never measured on many pairs (M30), and the blind cases have all been seen (M29): slice 13.
- A row of a table in A (the base64 alphabet for web addresses) was lost by the claims; D101 is the repair, and it was not measured alone.
