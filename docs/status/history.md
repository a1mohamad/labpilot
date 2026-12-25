# Status history

*Older status notes, newest first. The newest facts are in [current status](current.md).*

[Docs home](../README.md)

## The notes of slice 12, 2026-11-27 to 2026-12-25

*Moved here from [current status](current.md) on 2026-12-25, word for word. **It is history.** Slice 12 became [the redesign](../step2/41-the-redesign.md):
the planner, the router as a call of its own, the audit, the scan and the bug hunt in small pieces do not exist any more. "Next" and "next free numbers" mean
the day of each note.*

**What became of the problem list below (S12-1 to S12-20), 2026-12-25**

| problem | state |
|---|---|
| S12-1 test pairs | done: big pairs with keys exist and were measured (M96 on [42](../step2/42-the-redesign-measured.md)) |
| S12-2 | removed on 2026-11-29 |
| S12-3 summary of a big side | done: D144 ([37](../step2/37-slice-12-built.md)) |
| S12-4, S12-5 a big A | done for a paper (D167). A code A gets no claims (D146) and is compared as code |
| S12-6 to S12-12 what the audit, the scan and the bug hunt read | those steps are gone. The agent chooses the places, and the answer says what was not checked (D174, D178, D203) |
| S12-13 cost of a big B | replaced by fixed limits (D205) |
| S12-14 search | the map is gone; the search works inside the chosen files, with one rerank (D203) |
| S12-15, S12-16 what stays in the last prompt | replaced: the answer is written from the notes and the real code of their places (D174) |
| S12-17, S12-18 saved results | done: saved under the parts that were read, never when a call failed (D177, D210) |
| S12-19 upload of a big repository | **open** |
| S12-20 the free limits | they stay; every plan must fit them |

**UPDATE 2026-12-07: the summary part of slice 12 is BUILT** (D144, D146, D151 to D155 in the code, not
committed), with D157, D158, D160 and D162 to D164 decided while building and M48 to M51 measured →
[37](../step2/37-slice-12-built.md). The answer keeps the full summary: no short summary (D164, M51).
Next: vague to clear.

**UPDATE 2026-12-09:** the summary part is committed, pushed and merged to `main` (the user). Decided and BUILT on
the same day on `feat/big-repos` (not committed): **D165** the claims of a paper are made at upload, read before the
planner, made once only when missing; **D166** a side is text when text holds more than half of its tokens, and only
its text files give claims; **D167** no 28K stop, a list over 100 claims is ranked by one call that reads the
summary, and the top 100 are kept. Measured: M52 to M55 → [37](../step2/37-slice-12-built.md). Next: vague to clear.

**UPDATE 2026-12-11:** the design of VAGUE to CLEAR was agreed with the user (talk and web research only: nothing
built, nothing measured, no D number yet) → [the section below](#slice-12-vague-to-clear-what-we-agreed-2026-12-11).
It changes D63 (the cleaned question) and fills the empty slot of D162. Next: the question sets, then the
measurement, then D168.

**UPDATE 2026-12-22: THE REDESIGN IS DECIDED → [41, the redesign](../step2/41-the-redesign.md) (D170 to D184).** The user and
Claude did the research on agents and decided the whole design in one session: a ReAct loop inside a small fixed
workflow (clear? → decide → gate → start → LOOP → answer → save), seven tools, one evidence pack that stays small
(chosen files are never sent whole on a big pair), links instead of added code, three memories, the Gemini decision
models from now on, an answer shape for each situation, and speed as important as accuracy. **Nothing is built,
nothing is measured.** Next session: build it all on a NEW branch, `refactor/redesign`, then improve it with the
error-analysis cycle. (Next free numbers: see the UPDATE of 2026-12-24.)

**UPDATE 2026-12-23: one session comes BEFORE the redesign: the model update, automated with GitHub Actions →
[D185](../step3/daily-chain-update.md).** 14 live tiers left their free lists. The weekly smoke test gets a new form inside the
redesign → [D186](../development/ci-and-smoke-tests.md) (not built yet).
**The model update is BUILT the same day** and on `main` (its first run on GitHub was green) →
[what is built](../step3/daily-chain-update.md#what-is-built-2026-12-23) (D187, D188, M91). 14 models left, 26 new or
returned ones are trusted (D189: one good sitting is enough for a new model), 4 are not. GLM-5.3 on OpenRouter waits for its first test. There are 6 Google keys now (D192). LiteRouter refused
every call until the user verified the account the same evening; it works again.

**UPDATE 2026-12-24: the weekly job ADDS good new models by itself → [D194 to D198](../step3/daily-chain-update.md#what-is-built-2026-12-23)**
(branch `feat/auto-models`, one pull request). One model is one line of `added_models.jsonl`, with a strength and its limits;
a line that the user deletes never comes back. It also checks the decision models, which have a small client now
(`labpilot/llm/decisions/`, not connected to any step). The weekly work of the user: read the pull request, delete a
line if a model is not wanted, merge. Measured: M92. **Next: the user revises the redesign prompt, then the redesign.**
Next free numbers: **D201, M93, V43** (D199, the honest investigator, and D200, the docs are revised, are on [41](../step2/41-the-redesign.md)).

**UPDATE 2026-12-21: STOP and REDESIGN → [40, the system design](../step2/40-the-system-design.md).** The user and Claude
agreed that LabPilot is not one system: one question reads the code three times on three separate paths (RAG for
`respond`, the chosen files for the comparison call, B in stored order for the bug hunt), and it lists differences
instead of finding the cause. **V38:** redesign first, no measurement until then, code only what fits. **V39:** the
principles (one evidence pack for every step; narrow step by step; hypotheses, then check; code keeps the order;
simple and correct beats perfect). **V40:** the place of each tool we have. **V41:** one flow for every size, no separate big
path. Next free numbers: **D170, M91, V42** (UPDATE below: now V43).

**UPDATE 2026-12-21 (later): V42, LabPilot must become a REAL agent →
[40, V42](../archive/step2/40-the-system-design.md#v42-labpilot-must-become-a-real-agent-2026-12-21).** Checked in the code: every
choice on an edge reads the plan made before the search, no edge reads a result, and the graph has no loop; so today it
is a plan-and-execute workflow, and the redesign alone keeps it so (only step 7 is agent-like). The goal now: what the
system finds changes what it does next, inside the one flow of evidence, bounded, standard, feasible. Seven candidate
ideas (A1 to A7) and five research questions are listed; **nothing decided, nothing built**. Next session: research on
the agentic part, then decide with the user, then the redesign of page 40. Next free numbers: **D170, M91, V43**.

**UPDATE 2026-12-20 (evening): the plan for the next session → [39, what is left](../archive/step2/39-slice-12-what-is-left.md).** Decided by the user:
**D168** (the rewrite node is C12) and **D169** (the router chooses the files, not the planner). **V37, the order:** part 1, CODE
what is agreed and not in the product (the copy check, C12, the router, the 24K bug hunt, the chosen files for the bug
hunt); part 2, think together about how the system can use the chosen files well. M87 to M90. Next free numbers:
**D170, M91, V38**.

**UPDATE 2026-12-20:** the full dev test is complete and the answer step has a strong candidate (scratch only, **not decided**)
→ [38, the 2026-12-20 section](../archive/step2/38-slice-12-vague-to-clear-study.md#2026-12-20-the-full-dev-test-is-complete-and-the-answer-step-is-found).
With today's answer step C12 gives no gain in the answers (router 210 / 199 → 215 / 203 of 383, 2 runs). The limit is ONE
call, not the wording (V35 tested): **K2T**, two calls at the same time (settings / behaviour) with HIGH thinking, states
67.5 → **101** of 172 items on the same files (16 questions, 2 runs). With it C12 is ahead of your words with the router
(94 → 101; K2 74 → 86), not with the planner. Next: K3T (no claims about code that was not read, no repeats), then all 46
questions, the router, the held-out pairs. Next free numbers: **D168, M87**.

**UPDATE 2026-12-19:** the full test of C12, day 1 (scratch only, stopped by the quota, **not decided**) →
[38, the 2026-12-19 section](../archive/step2/38-slice-12-vague-to-clear-study.md#2026-12-19-the-full-test-of-c12-day-1-stopped-by-the-quota).
All 201 dev questions rewritten and read; on the 46 keyed A+B questions the router reads 314 → 322 of 383 targets with
C12, but the ANSWERS show no gain yet (194 → 196 of 357, 1 run, 44 questions). The biggest loss is now the answer step:
it states about 65% of the targets whose file it read. Agreed V34 (trace functions and classes, never whole helper
files; +S already does it for Python). A scoring bug on S3 was fixed (it also lowered the totals of M45 to M47 and M51).
On the really vague big-pair questions C12 does help the file choice: 49% → 68% (M81). Next, in the order of V36: finish
the test with C12 unchanged, then the answer step, the router, and only then a small C13. Next free numbers: **D168,
M82**.

**UPDATE 2026-12-18:** the fourth study day of vague to clear (scratch only, prototype numbers, **not decided**) →
[38, the 2026-12-18 section](../archive/step2/38-slice-12-vague-to-clear-study.md#2026-12-18-the-fourth-study-day-c12-and-the-chooser-fixes).
C7 over 3 runs = C9; the drop after C7 came from `ask` replacing the question. New candidate **C12** (C9 + `ask` only
an offer, both sides kept, a clear question unchanged, a word that fits several parts means all): router mean 94 →
**116**, clear questions kept **46/46**. The chooser fixes, measured offline: two router calls joined (124), + linked
files (131); both simulated from stored runs. Agreed: V32 (the order of the work) and V33 (asking the user must be rare: Step 3, [UI](../product/ui.md#when-to-stop-and-ask-the-user-v33-2026-12-18)). Next: the full test of C12. Next free
numbers: **D168, M77**.

**UPDATE 2026-12-17:** the third study day of vague to clear (scratch only, a candidate, **not decided**) →
[38, the 2026-12-17 section](../archive/step2/38-slice-12-vague-to-clear-study.md#2026-12-17-the-third-study-day-rich-input-simple-output).
The user's diagnosis: the FINAL clear question was too detailed and misled the choosers. New design **C9, rich input,
simple output** (V29): the node reads everything, fills small slots and writes ONE plain question of about 13 words,
never removing the user's words. File reach on the G2 A+B questions (159 targets, 3 runs each, the same day): router
94 → **113**, planner 84 → **93**, reading about the same; 45 of 46 clear questions kept (M67 to M71). The router stays
the default chooser and both choosers are measured the same way (V30). Next: check C9 against the earlier error kinds,
then the full test (answers, held-out pairs, chat) (V31). Next free numbers: **D168, M72**.

**UPDATE 2026-12-16:** the second study day of vague to clear (scratch only, **not solved**, no D number) →
[38, the 2026-12-16 section](../archive/step2/38-slice-12-vague-to-clear-study.md#2026-12-16-the-second-study-day-root-cause-and-a-new-design).
The ROOT CAUSE of "no gain" was found (M63): the rewrite did the planner's job (it named files, the planner copied
65-80% of them). A new design (clarify in the user's scope with no file paths, keep the user's own words beside it, add
aspect questions for a broad wish; each planned) reached 128 against 101 for the user's words on the G2 screen (M65,
1 run, 25 questions): a first signal only. Gate: Decision 1 (tier 1), Decision 2 (tier 2) (M61). Agreed V22 to V28
(prototype mode, one level at a time, G2, the rewrite's job, a fair chooser test, one prompt per situation). Next free
numbers: **D168, M67**.

**UPDATE 2026-12-15:** the first STUDY of vague to clear (scratch only, no product code, no D number) →
[38](../step2/38-slice-12-vague-to-clear-study.md). A general question set (256 questions, V17); node versions S1 to
S3, M3 (two stages) and DS3 (Gemini Decision 1 + writer); M56 to M60. In words the node works (M58), but its clear
question does **not** yet make the planner or the router read the right files (M59), because it points too narrow (M60).
The next fix S4 (RULES3) is written, not run; the answers (level 3) are not measured. Agreed: V17 to V21 (the rewrite is
measured inside each chooser; the chooser is a separate, later choice). Next free numbers: **D168, M61**.

**UPDATE 2026-11-27:** the problems of slice 12 are listed [below](#slice-12-the-problem-list-2026-11-27) (S12-1 to
S12-20). No design is chosen and no code is written. `main` was at `a0d921d` with a green CI before this docs change.

| | |
|---|---|
| branch | `refactor/redesign`, made from `main` (b029f86) on 2026-12-25; nothing is pushed |
| last tests by Claude | 2026-12-25, the last code of `refactor/redesign`: unit and api 2,781 passed, 5 skipped; integration on the real Supabase database 145 passed; the new smoke test 6 of 6 (earlier the same day). ruff clean |
| cleanup | dead code out, repeats in one place, claims list whole (D140 to D142, M35), and CI green again → [34](../step2/34-cleanup-before-slice-12.md) |
| closed last | slice 11, routing → [33.8](../archive/step2/33-slice-11-routing.md#338-slice-11-is-closed-the-last-work-and-the-closing-review--2026-11-24) |

## Slice 12: vague to clear, what we agreed (2026-12-11)

*Agreed with the user in one session of talk and web research. **Nothing is built and nothing is measured.** The
points below are the DESIGN to measure; they get D numbers (from D168) only after the measurement. This is the one
page for this design; the other pages point here.*

**Why this step.** Our tools work well on CLEAR questions and are weaker on VAGUE ones (M47, 14 pairs, 2 runs: clear
questions planner 76 / 76, router 78 / 77; vague questions planner 67 / 68, router 77 / 76). The user's view: turning
a vague question into a clear one is the last missing piece of slice 12; with a clear question the planner, the file
choice, the reading and the planned bug hunt (D148) work as measured. A vague question exists at EVERY size, so the
step is general: small pairs, a paper against code, big repositories. Big pairs only show the damage more. (An older
guess of Claude, 2026-12-05, not measured: "a turn from vague to clear on big pairs needs one more step after the
summary"; the reason then: the planner writes 2 to 5 queries, while a vague question on a big repository has 10 to 28
targets, and a perfect choice of 8 chunks a side could reach 64 of 76 items.)

**What was agreed**

| # | point |
|---|---|
| V1 | **One general REWRITE node.** Today's follow-up rewrite and the vague-to-clear job become one node (the user's hypothesis; to measure, V9). It runs from the FIRST question, not only on follow-ups. A question that is already clear comes back unchanged |
| V2 | **A separate node BEFORE the planner**, in the slot that D162 left: (1) the two summaries and A's claims (stored, only read), (2) the rewrite node, (3) the planner plans the CLEAR question, (4) the gate, the search and the rest as today. Why: the planner gets a better input; one job per node; the optimizer button can call the node alone, before any planner run. The planner does NOT write the clear question (this changes D63, which put a cleaned question in the planner's answer) |
| V3 | **It reads what the repository holds**, not only the question. Always: the question, both final summaries (D144), U2 and the match table (made by code at question time, D160; the table only when both sides are code), A's claims when A is a paper (D165, D166). On a follow-up also: the earlier questions in their CLEAR version, and the last answer. Example: "and the batch size?" after "…in the DQN part…" becomes "Is B's DQN batch size different from A's?". The part summaries (D151) are a SECOND version to compare, not the default: on F1's vague question the planner with all 31 part summaries chose a different algorithm in each run (M43) |
| V4 | **The answer is structured** (a fixed JSON shape, like a Pydantic response model): `clear` (true when the question was already good), `parts` (1 to 3 clear questions, one per part of the work) and `merged` (ONE clear question that names all those parts). One call makes all three; no second call to merge. "Up to 3" is a limit, not a goal: when the pieces point to one part, there is one. Example on F1: `parts` = the DQN, PPO and SAC questions; `merged` = "Why do B's results differ from A's in the DQN, PPO and SAC parts? Check their settings, networks and training loops." |
| V5 | **Is the question clear enough? The node decides it** (the `clear` field). Code adds a HINT, not a rule: names of U2 (a file, class, function or setting) found in the question. No separate model check: it costs a call, and models are weak at telling clear from vague (Ambig-SWE) |
| V6 | **The optimizer prompt button (Step 3, the user's idea of D63).** The user clicks BEFORE sending; the same node runs; `merged` goes in the box; the user may edit it, then sends. When `clear` is true the page says the question is already clear. When the user does not click, the node runs in the background after sending, by default. See [UI](../product/ui.md) |
| V7 | **Asking the user is a different thing** (D109, the dynamic UI with options, Step 3 part C): after sending, the agent stops and shows one short question with choices built from the pieces, for example "Which part: DQN, PPO or SAC?". Only when the pieces cannot choose. Ambig-SWE: an agent that may ask gained up to 74% on vague tasks. **UPDATE 2026-12-18 (V33):** asking must be rare; the stop rule and the page are Step 3 work → [UI](../product/ui.md#when-to-stop-and-ask-the-user-v33-2026-12-18) |
| V8 | **The cost is accepted:** one more call, about 10 to 20 s (the user: worth it). The real time is written beside every result. A known cost: today the rewrite runs AT THE SAME TIME as the summaries; the new node waits for them (usually stored, so fast) |

**To measure, not to guess** (each is open until a number decides it)

| # | open point |
|---|---|
| V9 | The rewrite and the clarify job in ONE node (V1), against today's rewrite kept and a clarify node after it |
| V10 | The planner reads `merged` (1 planner call) or `parts` (one planner call per part): key items found and tokens read, the same day |
| V11 | The node reads the part summaries or not (V3) |
| V12 | **No harm:** clear first questions stay at least as good (planner 76 / 76 in M47); follow-ups stay at least as good as today's rewrite; count the clear questions the node wrongly changes and the vague ones it wrongly lets through |
| V13 | **The gain:** rewrite + planner against the router on the ORIGINAL vague question, and against the planner on the vague question (D155 item 4 decides the router after this) |
| V14 | Who asks the user (V7): the rewrite node or the planner's `ask` field (D109) |
| V15 | Does `respond` answer the user's own words or the clear question (D63 said the user's words for a first question) |
| V16 | The user's expectation, a guess: the files chosen for a clear question fit the 24K bug-hunt mix (D148) in one or two groups, with a margin (~30K) |

**What others do (web, 2026-12-11), short.** A rewrite step BEFORE the search is a known method
([Rewrite-Retrieve-Read](https://arxiv.org/abs/2305.14283)). A rewrite that reads what the corpus holds beats one from
the model's memory ([CSQE](https://arxiv.org/abs/2402.18031), [ThinkQE](https://arxiv.org/html/2506.09260v1)). One
vague question can become several clear ones ([Tree of Clarifications](https://arxiv.org/pdf/2310.14696)). The usual
follow-up rewrite is one call with the history, and a clear question is returned as is. Asking the user helps a lot,
and models are weak at telling clear from vague ([Ambig-SWE](https://arxiv.org/abs/2502.13069v3)). Showing rewritten
questions for the user to pick is compared in [AT-CoT](https://arxiv.org/html/2504.12113v2). No paper was found that
measures a "rewrite before sending" button.

**UPDATE 2026-12-15:** steps 1 and 2 below are done and step 3 is begun in the first study →
[38](../step2/38-slice-12-vague-to-clear-study.md) (V17 to V21, M56 to M60). V9 to V16 stay open; the first numbers for
V12 and V13 are on file level only (M59: no gain yet).

**The next work, in order**

1. **Question sets per pair** (the 11 dev pairs and the held-out SM1, PA1, BG1), in scratch: several KINDS of vague
   wording, clear questions, and a few follow-ups, written from the pair's KIND only, never from a key. Today each
   pair has one vague question with the same words for every pair (`sum_plan.py` VAGUE), the weak spot of M47.
2. **Shape the node's prompt on the small pairs**, then error analysis on the dev pairs only.
3. **Measure end to end** (V9 to V13): Gemini 3.5 Flash-Lite, 2 runs, answers judged against the keys (a judge checked
   by hand first), the noise and the tokens read beside every number, versions compared inside one day; then the
   held-out pairs.
4. **Decide (D168) and give the code steps.**

## Slice 12: the problem list (2026-11-27)

*Made with the user, one problem at a time, to refer to by number (S12-1 ...) while solving. Read from the code and
the older notes; **no model was run and nothing here is tested on a big repository**. "Big" means the total tokens of
one side (A or B), in one file or many. The plan of the work is in [the brief](../archive/step2/slice-12-brief.md). The list may be incomplete.*

**Before any fix**

| # | problem |
|---|---|
| S12-1 | There is no test pair with a big repository and no answer key for one. **UPDATE 2026-11-28:** four pairs downloaded, with keys (`data/samples/slice12_pairs/pairs.json`); their baseline is not measured |
| S12-2 | ~~There is no shared size check in tokens (D43): each step has its own limit~~ **REMOVED 2026-11-29** (agreed with the user): not a problem by itself, because a step may have its own limit and count. It began as the user's idea of 2026-10-14: a size gate that says when a big repository takes the big path (Top N). See S12-4 and S12-6 |

**Agreed 2026-11-29 about the limits and S12-7 to S12-12:** a big repository needs a good mechanism, and changing a
number alone is not the fix. A and B are designed together, and their numbers may differ. A piece size (the audit's
24,000, the scan's 2,000) skips no text by itself, so it is not a problem without proof; it is a guess to measure later.
Claude's grouping, **not confirmed yet:** two things are missing, (1) choosing what to read (mostly S12-12, S12-7, S12-9,
S12-10) and (2) working with pieces: what proof each call gets, how answers are joined, and saying what was not read
(S12-8, S12-11, and part of S12-7, S12-9, S12-10).

**What LabPilot reads**

| # | problem |
|---|---|
| S12-3 | **Summary:** only the first 12,000 tokens, in stored order. The gate reads only the summaries (a wrong halt on a big repository is a guess). **Agreed 2026-11-29:** 12,000 was chosen so that Gemma could take the call (16,000 input tokens a minute, [17c](../archive/step2/17c-slice-3.md)), and other models need not have that limit. The size gate chooses before the text is built: a small side (about 12K or less) keeps a model list with Gemma; a bigger one gets bigger text and a list of models that can take it, without Gemma. So every model of a list can take its text. The user's idea for a big side, not built or tested: summarize groups of files, then summarize those summaries (candidate (b) of D46). To watch: quotas, time (the summary stop is 30 s), lost details, a failed group saved as complete (S12-18), related files kept together, a maximum size. 12K and 50K are example sizes: measure them. Research comes before the design |
| S12-4 | **Claims:** A over 28,000 tokens (`CLAIMS_BUDGET`) gets none, and the user is not told, only the server log. For a big A we must choose which parts are read and how many claims are kept, because each claim also costs audit calls (D140). The group size is open (M27). **The size gate (the user, 2026-10-14):** only over a limit does a big side take the big path; a side that fits is read as today. **Agreed 2026-11-29:** the number 28,000 is not the problem. The problem is that there is no good path for a big A, so the program must stop there. It began as a first guess when claims were one call; claims are read in groups now. Do not remove it before the big path exists, because the audit and scan cost grows with the claims. 90,000 (D69) is a starting idea only: no test shows that it is the right total. **UPDATE 2026-12-09: solved for a paper A by D167** (read whole, over 100 claims ranked with the summary and cut to 100; a guard of 200,000 tokens); a code A gets no claims (D146, D166) ([37](../step2/37-slice-12-built.md)) |
| S12-5 | **No differences at all** when A is over 28,000: there are no claims, A is also over the 20,000 the scan can read as text, so the audit and the scan both do not run. It mostly follows from S12-4. The scan reading only the claim list stays a problem (S12-9) |
| S12-6 | **B is read up to 40,000 tokens** (audit, scan, bug hunt, fresh check): whole files in stored order, not chosen by the question. A large file that does not fit can be skipped completely. Only the server log says so. **The size gate (the user, 2026-10-14):** only over this step's own limit are files chosen by importance; a B that fits is read whole |

**S12-3, the strategy chosen by the user on 2026-11-29.** Not designed in full, built or measured. The other options
(overview only, chosen files, overview plus files, one big call, a rolling summary) were not compared with it.

| # | decision |
|---|---|
| **D143** | **(REPLACED by D144, 2026-12-05: parts of 12,000 tokens; the "groups follow files and folders" idea stays.)** **The summary of a big side is map-reduce, and its groups follow files and folders.** (1) Summarize groups, then summarize those summaries. (2) A group has a cap of 40,000 or 50,000 tokens, a first guess, with a margin, so that the choice of folders can move. (3) **A file is never cut in the middle.** (4) A folder stays whole in one group when it fits the cap; one or more folders may share a group, and the margin may be used to cover a whole folder. (5) A folder that is too big is split between its files; the rest of it goes in one call, together with other folders when they fit the cap |

**UPDATE 2026-12-05:** the summary study chose **D144** (the stored summary is map-reduce over parts of 12,000
tokens, all at the same time, a final of at most ~1,000 tokens; the gate reads it) and measured **M36**; it changes
the group size of D143 → [35](../step2/35-slice-12-summary-study.md). Round 2 (the united item, the part summaries
for the planner) is in progress.

### Slice 12: the decisions in force (2026-12-06)

**UPDATE 2026-12-22: the redesign changes several rows of this table → [41](../step2/41-the-redesign.md).** What the planner
reads and who chooses the files (D172), what is read and +S (D174, D175), copies (D176), the bug hunt (D173, D178),
the answer (D180). The rows describe the code until the redesign is built.

*One list of what is decided NOW. Each row names the page that holds the full text. An older decision that a newer
one replaced is marked "REPLACED" where it is written; it is kept there because numbers are never reused.
**UPDATE 2026-12-07:** the rows of D144, D146, D151 to D155 are built ([37](../step2/37-slice-12-built.md)); D147
(copies) and D148 (the bug hunt) are not.*

| topic | in force | replaces |
|---|---|---|
| the stored summary, the gate | **D144**: map-reduce, parts of 12K tokens in parallel, a final of ~1K; the gate reads it ([35](../step2/35-slice-12-summary-study.md)) | D143 (40-50K groups); D46 (owed since slice 3) |
| what is stored at ingest | **D151** + **D155**: the text summary and the part summaries ([36](../step2/36-slice-12-second-look.md), [35](../step2/35-slice-12-summary-study.md)). U2 is made by code at question time (**D160**, [37](../step2/37-slice-12-built.md)). **D165** (2026-12-09, built): the claims of a paper A are made and stored at upload (complete or not at all, with a version in the key); the claims step reads them and makes them once only when missing, before the planner ([37](../step2/37-slice-12-built.md)) | the claims made when the claims step runs (D160) |
| the order before the search | **D162**: the rewrite and the two summaries together, then the planner, then the gate; a summary the upload missed is made once by its summarize step, the planner only reads ([37](../step2/37-slice-12-built.md)) | the planner beside the summaries |
| the summaries in the answer | **D163** + **D164**: the whole summary, with room for it (`PROMPT_BUDGET` 33,200); no short summary, it gave no gain beyond the noise (M51) ([37](../step2/37-slice-12-built.md)) | — |
| what the planner reads | **D153** + **D155**: each side's text summary and U2, plus the match table when both sides are code; prompt v10 (a `focus`, a `file` per query, up to 3 parts on a vague question); the part summaries are not read | D47 (today's 12K summary beside the map); the outline (`corpus_map`) |
| who chooses the files | **D155**: the planner; the router (D145 picker, 6 files, one-side lists) is a candidate for VAGUE questions until vague-to-clear is measured. **UPDATE 2026-12-20: D169, the router chooses the files; not built ([39](../archive/step2/39-slice-12-what-is-left.md))** | D145 (the router for every clear question) |
| what is read, how the answer is written | **D155**: the chosen files whole + **+S** (imported definitions, 8K a side); answer prompt **v2** (file pair by file pair, a candidate checklist) | — |
| claims | **D146**: only when A is not code; **D166**: "not code" means text holds more than half of the side's tokens, and only its text files give claims; **D167**: read whole (no 28K stop), over 100 claims ranked by one call with the summary and cut to 100 ([37](../step2/37-slice-12-built.md)) | part of D39 (claims as a safety net for code); "every file is code"; the 28K stop |
| copies | **D147**: the copy check first, then a diff and one explain call (the "copy" share not chosen) **UPDATE 2026-12-20: still not built, first in the list of [39](../archive/step2/39-slice-12-what-is-left.md)** | — |
| the bug hunt | **D148**: B in a 24K mix of whole files, three questions in one call, prompt v2; with the checklist and the skeptic designed as ONE job (**D154** item 3) **UPDATE 2026-12-20: still not built ([39](../archive/step2/39-slice-12-what-is-left.md))** | D87 (2K trace pieces) |
| quotas | **D152**: the room books `tokens_per_minute` (Flash-Lite 250,000 a key) ([31e](../archive/step2/31e-spreader.md)); a 4th Google key (2026-12-06, the user's decision) | the room booking `max_input_tokens` |
| the order of the work | **D154**: ingest, planner/reading/answer, the bug hunt as one job, routes; the final answer is measured in slice 13 | — |
| how slice 12 measures | **D149**: small pairs first, one model per comparison, a watcher on every long job; and (12-06) error analysis on the dev pairs, a held-out test set, the cost beside every gain | — |
| models | **D150**: the LiteRouter models may be used now; slice 13 updates `ratings.py` and the routes | — |
| vague to clear | **designed, not measured (2026-12-11):** one general rewrite node before the planner, which reads the summaries, U2, the match table and the claims and returns `clear`, `parts` and `merged` ([the section above](#slice-12-vague-to-clear-what-we-agreed-2026-12-11)); a D number after the measurement. **UPDATE 2026-12-15:** first study, not decided ([38](../step2/38-slice-12-vague-to-clear-study.md)). **UPDATE 2026-12-16:** root cause found, a new design in test (V25), not decided. **UPDATE 2026-12-20: D168, C12 is the rewrite node; not built ([39](../archive/step2/39-slice-12-what-is-left.md))** | D63 (the planner returns the cleaned question) |

**Open:** vague-to-clear (designed 2026-12-11, to measure); which of answer v2's two changes gives its gain; the "copy" share of D147. Every number, the code and the other
details are decided by measurement.

**The user's order of work for slice 12:** first choose the strategy for every problem, then write the code.

**Wrong or missed findings**

| # | problem |
|---|---|
| S12-7 | **Audit, unread files:** it can say "B is missing this" when an unread file has it. The prompt does not say that B is partial, and the judge reads the same part of B |
| S12-8 | **Audit, pieces of B:** in one vote "same" in any piece wins, so a "differs" is dropped when two places in B disagree and sit in two pieces. If the call with the right piece fails, a false "missing" can stay. The user's view: real, but not a big problem. |
| S12-9 | **Scan, a big A:** over 20,000 it gets only the list of claims, which is not all of A, so it can say "A never says this" when A does. The judge gets the same list |
| S12-10 | **Scan, unread files:** it says nothing about them. A guess: on a big repository it may also give many small findings that take the room of important ones |
| S12-11 | **A model decides without seeing the proof** (one root, the user's point, with two places to fix). (a) Finding suspects: each piece of B answers the checklist alone, one "no" with a quote makes a suspect, and a "yes" from another piece is not used; trace reads small pieces, so it can also miss a bug that needs two files. (b) Judging: when the B that was read is over 30,000, the skeptic sees only the parts the suspects point at; a concept suspect goes only when both votes say "false" (or "repeat"). Fixing (a) alone does not fix (b) |
| S12-12 | **A weak checklist:** it is written from the summary (S12-3) and the part headers of the B that was read, cut at 6,000 characters |

**Cost**

| # | problem |
|---|---|
| S12-13 | **More B means many more calls.** Estimates by arithmetic: audit = claim batches (30) x pieces of B (about 24,000) x 2 votes; the scan sends A again with each 2,000-token piece (A 20,000 and B 40,000: about 440,000 input tokens); the bug hunt makes about 28 calls before the skeptic for 40,000 of B and about 126 for 200,000. Each judge call gets all the B that was read, but its route is sized for a 12,000-token prompt (`TASKS` in `llm/routes.py`) |

**What is searched, kept and saved**

| # | problem |
|---|---|
| S12-14 | **Search:** the planner map is cut at 12,000 tokens and `file_scores` is not given to it; at most 6 planner queries; the rerank window, rerank at all and a cap on the parts list are not tested on a big B ([26.9](../archive/step2/26-slice-7-built.md)) |
| S12-15 | **Final prompt (30,000):** nothing makes sure the important parts stay (M34, [29.14](../step2/29b-slice-9-followups.md)) |
| S12-16 | **Finding lines:** at most 25% of the prompt, in a fixed order that does not look at the question (M32, [29.13](../step2/29b-slice-9-followups.md)) |
| S12-17 | **Saved results, the name:** it does not say which parts of B were read. Correct today (the same files every time); wrong once files are chosen by the question. **Idea of the user, Claude agrees, not built:** put the parts that were read in the name, as a hash; choose the files BEFORE the saved result is looked up; change `with_saved_steps` too. The cost: a different set of files is checked again. No D number yet |
| S12-18 | **Saved results, incomplete:** when some model calls fail, what came back is still saved and used again (claims with missing groups; differences when only the audit or only the scan answered; bugs when only some questions answered). **It can happen today.** S12-17 does not fix it. Checked in the code 2026-11-28, it is wider: judge calls that fail leave unjudged differences, and a bug whose skeptic calls all fail is saved as "unchecked" |

**Other**

| # | problem |
|---|---|
| S12-19 | **Upload of a big repository:** the time, the embedding quota and the database space were not checked. Size limits exist in the code |
| S12-20 | **Limits for every fix:** free quotas (Gemma 16,000 input tokens a minute for each key and model, LiteRouter one call at a time), the answer time (the goal is 4 to 5 minutes, not proven), 512 MB of memory, 500 MB of database |

UPDATE 2026-11-27 to the brief: its job 10 names `FileFacts.expand`, but no Python file has `FileFacts` now, so that
job looks outdated. The brief itself is not changed yet. Also still in the brief and not discussed on this day: M13 and
M14, the audit answer "I need more context", and the rerun of `run_r23.py`.

## Open, as it was written until 2026-12-25

- **Proof of speed:** a first answer on two files took 219 to 275 s with quotas and 248 to 330 s with most
  daily quotas spent; "always under 5 minutes" is NOT proven. Two runs on fresh quotas are owed (otp, quora).
- **`method` and `concept` have one good model** (DeepSeek V4.1 Flash). Ling, MiniMax M3.1 and Gemini 4 Hydrogen
  are not really measured there.
- **Live check of streaming** for Gemini 4 Hydrogen, Token Harbor and Cloudflare; one weekly smoke run.
- The **fast mode** of `find_bugs` is built and NOT measured.
- **The weekly Smoke run is red** and three database tests failed once with no known reason ([34](../step2/34-cleanup-before-slice-12.md#ci-after-the-merge-2026-11-24-to-26)).
- The next free numbers are **D194**, **M92** and **V43** (UPDATE 2026-12-24: D187 to D193 and M91 are on [the chain update](../step3/daily-chain-update.md); UPDATE 2026-12-23: D185 is on [the chain update](../step3/daily-chain-update.md), D186 on [CI and smoke](../development/ci-and-smoke-tests.md); UPDATE 2026-12-22: D170 to D184 are on [41](../step2/41-the-redesign.md); UPDATE 2026-12-21, later: V42 is on [40](../step2/40-the-system-design.md); UPDATE 2026-12-21: V38 to V41 are on [40](../step2/40-the-system-design.md); UPDATE 2026-12-20: D168, D169, M87 to M90 and V37 are on [39](../archive/step2/39-slice-12-what-is-left.md); UPDATE 2026-12-16: M61 to M66 and V22 to V28 are on [38](../step2/38-slice-12-vague-to-clear-study.md); before that: **D168** and **M61**; UPDATE 2026-12-15: M56 to M60 are on [38](../step2/38-slice-12-vague-to-clear-study.md); D168 is kept for the vague-to-clear decision; before that update: **D168** and **M56**; D165 to D167 and M52 to M55 are on [37](../step2/37-slice-12-built.md), 2026-12-09; D156 to D164, M48 to M51 are on [37](../step2/37-slice-12-built.md), 2026-12-07; D145 to D151 and M37 to M41 are on [36](../step2/36-slice-12-second-look.md), D152 and M42 on [31e](../archive/step2/31e-spreader.md), D153 to D155 and M43 to M47 on [35](../step2/35-slice-12-summary-study.md), 2026-12-06).
- **Slice 13 owes** the measurement of the final answer with the new, longer summaries (D154).
- **At the end of Step 2: make citations much better** (the user's plan), with the check that refuses an answer whose
  citations cannot be resolved ([29.20](../step2/29b-slice-9-followups.md)). Commit `63a0381` on `feat/agent-nodes` holds the old reminder.
- Slice 13 measures everything on many pairs ([27.1 and 27.2](../step2/27-slice-7-decisions-and-slice-13.md), [33.5](../step2/33-slice-11-routing.md)); slice 14 tries Jev.

## The slices of Step 2, as written until 2026-12-25

0-11 done. **12** big repositories (next) · **13** measure, tune, generalize · **14** Jev for decisions ·
then the citations work, Step 2.5 (web search, MCP), Step 3 (deployment, UI), Step 4 (fine-tuning).
The table with the story of each slice: [Step 2 progress](step2-progress.md). Older notes: [history](history.md).

## Three diary notes of October 2026

*They stood on the page of the traps until 2026-12-25.*

- **2026-10-24 (night)** — slice 7: all measurements ran (M10, M11, M21, M24, M15, the D74 baseline) and the closing review was done, with nothing written into the repository while a `merge_per_file.py` run needed a clean tree. The big result is that A must be read in groups of about 2,000 tokens (R1); the baseline on the search path is weak and the user asked whether the system finds the real causes (25.9). The review found a real defect (one failed claim search loses the whole answer), two stray `+` characters in the claims instruction, and no weekly live test for the three new calls; 11 tests and three patches were handed over in `artifacts/slice7-review/` → section 25. **Next: type the patches, decide R1 to R24 (the complete list is in 25.11), design the cause-finding step (R13), and also try the stuffed approach (the user's plan for the next session).**
- **2026-10-24 (late night)** — slice 7: every change of 25.11 built and measured by Claude at the user's request (R1-R24 but R11 and R12), with Step 1 re-checked: R23 (fill the budget) is the big win, the rerank window and rerank itself change nothing on this pair, the stuffed path keeps all of B (parts first) and answers at once (R21), the citation ids are one list again, the never-called reader is fixed, CHECK v3 → section 26.
- **2026-10-29** — slice 8 started on `feat/correspondence-gate`. The cosine gate of 2026-08-11 was replaced by the user's idea: compare the two summaries with ONE function-calling call (verdict FULL, PARTIAL or NONE plus a reason), the planner runs beside it, and on NONE a prepared answer from the two summaries ends the run. Decisions D78 to D83, measurement M28 and the files are in [section 28](../archive/step2/28-slice-8-gate.md#28-slice-8--the-correspondence-gate-redesigned-on-summaries--decided-2026-10-29). Summaries at ingest (slice 12) and Jev as the gate (slice 14) were kept as later moves. Nothing is built yet.

## Current Status

**Status of 2026-11-24 (routing made fast): the fix of the slow runs is built, tested (2,488 unit and api tests, 191 database tests) and measured in the scratch copy l3 (files in `artifacts/slice11-waits/l3/`): a race between models inside each call, a memory of bad providers, quick-and-nearly-as-good models first (D130 to D133). The worst case takes about 4 minutes with quotas and 4 to 5.5 minutes with most daily quotas empty; under 5 minutes always is NOT proven. The repository has none of it and nothing is committed. See [section 33.7](../archive/step2/33-slice-11-routing.md#337-routing-made-fast-the-race-the-memory-of-bad-providers-and-the-new-order--2026-11-24).**

**Status of 2026-11-23 (routing, streaming and the wait rules): streaming was tested live on every provider and fixed, and the wait and retry rules were chosen from 497 measured calls (D129: 10 s for the first piece, 15 s of silence, no retry of a 503, one retry after 1 s of another fast failure). All of it is in the scratch copy l2 only (a copy is in `artifacts/slice11-waits/`); the repository has none of it and nothing is committed. Google was overloaded, so arms A, B and C were not compared. See [section 33.6](../archive/step2/33-slice-11-routing.md#336-streaming-its-wait-limits-and-the-retry-rule-tested-and-measured--2026-11-23).**

**Status of 2026-11-21 (routing, lesson 2 and the tools): lesson 2 (one computed route for every task, the bench of every model on every task) is built and measured in a scratch copy and handed to the user to type; the repository does not have it yet. `scripts/` was reorganised into folders by job, and the measuring tools are in `scripts/routing/`. Nothing is committed. See [section 33](../archive/step2/33-slice-11-routing.md#33-slice-11-lesson-2-one-computed-route-for-every-task-and-the-tools-that-keep-it-up-to-date--2026-11-20-and-21).**

**Status of 2026-11-19 (routing, lesson 1 DONE): the user typed lesson 1 on branch `feat/routing` (made from `feat/stored-summaries`): the spreader (rooms, skip a busy tier, no waiting), the retry rule of 1 s and 3 s, the stop of a hung call, and the labels on the tiers. It is checked and tested: 329 tests of `tests/unit/llm` and the four api and script test files that touch it pass, 8 deliberate breaks were all caught, `ruff` is clean. The full suite was NOT run. The routes (`labpilot/llm/routes.py`) and the wiring are lesson 2 and are not in the repository yet. Nothing is committed. See [section 31.22](../archive/step2/31e-spreader.md#3122-routing-lesson-1-typed-checked-and-tested--2026-11-19).**

**Status of 2026-11-16 (the spreader and the routes): the spreader and one route for each of the 20 tasks are built and tested in a scratch copy ([section 31.20](../archive/step2/31e-spreader.md#3120-the-spreader-and-the-routing-chain-built-in-a-scratch-copy-2026-11-16-lesson-1-follows-the-repository-has-none-of-this-code-yet)); the repository has none of that code yet and nothing is committed. The rules (D112 to D116): a tier is asked again after 1 s and after 3 s and then the walk goes to the next tier at once; a busy tier (a full minute room, one call already open, an account that must rest) is skipped and never waited for; every task has its own route with the stop of a hung call; the tiers that may be read by the provider (Token Harbor) are left out by default. NEXT: the user types lesson 1 (the spreader), then lesson 2 (the routes and the wiring); the Gemma models on Google are measured again.**

**Status of 2026-11-16 (the measurement): every model was measured for speed and trust ([section 31.19](../step2/31d-model-measurement.md#3119-the-measurement-of-every-model-speed-trust-long-prompts-and-hidden-limits--2026-11-16)): 71 models, five calls each (100, 200, 500, 4,000 tokens and one long prompt of up to 20,000), no timeout and no output limit of ours. 64 models are trusted by the rule (4 of 5 valid) and 7 are not. The input length changes the speed very little (median 3.8 s at 100 tokens, 5.0 s at 20,000). The hidden limits found: Mistral allows 2 requests a minute for each model (and Nemo is Ministral 8B), Requesty takes one request at a time, Cloudflare GPT-OSS 120B stops at 256 output tokens when no limit is sent, LiteRouter wants 7 s between the starts of two messages, Gemini 3.8 Flash needs 155 to 579 s, and one Token Harbor call hung for 40 minutes. Everything is in `artifacts/slice11-measure/results.jsonl`. The registry was NOT changed and the spreader copy is still in the scratch folder. NEXT: the user decides the chain changes of 31.19, then the routing design.**

**Status of 2026-11-16 (later): TOKEN HARBOR IS IN THE CHAIN (section 31.17). Its four `:free` models (DeepSeek V4.1 Flash, DeepSeek V4 Flash, MiMo V2.6 Flash, MiMo V2.5) answered 20 of 20 calls in 2.8 to 7.3 s. Its own FAQ gives 60 requests a minute and 1,800 an hour per account, no limit on concurrent requests, and a value-based free allowance on a rolling 7 days whose size is not published. `CHAIN` has 112 tiers. These four are for small jobs only, because staff may read free-route conversations and the providers may train on them. The key variable is `TOKEN_HARBOR_API_KEY`. Nothing is committed.**

**Status of 2026-11-16: the first job of the rest of slice 11 (the chain cleanup) is done and the ROUTING GUIDE is written ([section 31.18](../archive/step2/31c-routing-guide.md#3118-the-routing-guide-tasks-limits-of-every-provider-and-what-can-serve-what--2026-11-16-the-basis-of-the-routing-design-of-slice-11)): the 18 tasks with difficulty and call counts, the limits of every provider, and what each provider can serve. Nine LiteRouter tiers and two more (Beam on Cline, Ling on Kilo) are in `KNOWN_DEAD` (36 names), Gemini 3.7 and 3.5 Flash left the chain (Google redirects them), a new category `NOT_TRUSTED` (9 tiers since 2026-11-17: the three Google Gemma 4 31B tiers, the four OrcaRouter ones and both Muse Glimmer routes) sits at the end of the chain, and Hy4 preview (OrcaRouter) joined after a 5-of-5 test; `CHAIN` has 112 tiers (108 until Token Harbor joined, 2026-11-16). Nothing is committed on `feat/stored-summaries`. NEXT: design the routing table from 31.17 and 31.18, starting with the room spreader (D70).**

**Status of 2026-11-15: D110 (the first job of slice 11) is BUILT, measured and mutation-checked ([section 31.16](../archive/step2/31b-slice-10-built.md#3116-d110-is-built-the-summaries-and-the-gate-verdict-are-stored--2026-11-15)). The two summaries are made when a file is uploaded and stored in `saved_results`, and the gate verdict is made at the first question that has both files and stored too. A question about a stored pair now makes 2 model calls instead of 5. The gate stays AFTER the planner (the plan is read by `halted()`). The branch is `feat/stored-summaries`; nothing is committed. The rest of slice 11 (routing, the chain cleanup, the fast chain for a chat question) is NOT started. The real database had no `saved_results` table until `create_schema` was run on 2026-11-15, so D104 never saved anything there before.**

**Status of 2026-11-14: slices 0 to 10 of Step 2 are DONE (slice 10 closed: sections 31.11 to 31.15). Slice 10 was REDESIGNED on 2026-11-12 ([section 31](../archive/step2/31a-slice-10-design.md#31-slice-10-redesigned--2026-11-12)): there is NO `extract_outcomes` node and NO comparability node (D108); instead the timer (S1, 08d16b4), the COMPARABLE sentence, the ask-the-user pause (D109, B), and ONE planner change with four choices (D107): `ask`, `about`, `files` and `fresh`, used by the graph (a chat question and a one-file question run less; `fresh` adds one new check of B, D111). Lessons 1 to 5 are typed by the user and the tests are in the repository; the full suite on the repository was NOT reported by the user when this was written (the scratch build gave 2279 passed, 0 failed), so run `python -m pytest tests -q` once. Nothing of slice 10 is committed yet. C of D109 (ask while the agent works) stays in Step 3; D110 (summaries and the gate verdict stored) was built at the start of slice 11 on 2026-11-15 (31.16). **Next: the rest of slice 11 (routing).**

**Phase: STEP 2 IS IN PROGRESS — status of 2026-10-24. STEP 0 AND STEP 1 ARE COMPLETE AND
CLOSED.** Step 1 was nine slices (1, 1b, 2, 3, 4, 5, 6, 7 and 8), all done, and slice 8 ran
three times (v1, v2, v3). Step 2 is planned as FOURTEEN slices (0 to 13, rewritten on 2026-10-14, see section 21; a fifteenth, slice 14 "Jev for decisions", was added on 2026-10-23, see D73 in 23.2): **slices 0 (does
LangGraph fit), 1 (the latency ranking) and 2 (the skeleton and chat memory) are done, and slice 3
(`summarize` for A and B at the same time) is DONE: lessons 1 to 3 on 2026-10-15 to 17 (17.16, 17.17) and the D45 task, a check of the whole app and the split of `api/services.py`, on 2026-10-18 (17.18). Slice 4, the planner, is DONE: lesson 1 (function calling) on 2026-10-18 (17.19), lessons 2 to 5 and the map with signatures and first sentences on 2026-10-18/19 (17.20), and a closing review of slices 3 and 4 on 2026-10-19 (17.21). Slice 5, run the plan, is DONE: lesson 1 (`Send`, a fan-out whose size is decided while the program runs) on 2026-10-19 (17.22), lessons 2 and 3 (one search for each query, the merge, the pool, `respond` and the summaries) on 2026-10-20 and 21, the move to `search_one` only (D57) and its closing review on 2026-10-21 (17.23). The planner and the summarizer are wired into `ask()` now; M5 and M16 are owed (slice 13). Slice 6, follow-ups and `respond` for 0, 1 and 2 files, is DONE: lesson 1 (the follow-up rewrite and the last answer) on 2026-10-21, lesson 2 (one prompt function, three instructions, the budget of 30,000, the exact outline charge, the API and the page) on 2026-10-22, and its closing review (17.24). The instructions measured in slice 6 are a SMALL sample and M18 re-measures them in slice 13. Slice 7 (claims, check, retry) is IN PROGRESS: lesson 1 (`extract_claims`, with a quote for every claim) was built and tested in a temp copy on 2026-10-22 and typed by the user; the design work, the research and the size test of that day are in section 23. Lesson 2 (one check for each claim, the findings in the report) is DONE on 2026-10-24 (24.1, 1834 tests green). Lesson 3 (the bounded retry loop, D4) is DONE on 2026-10-24: a plain `for` loop inside the check node, typed by the user, all tests green (24.2). A talk about evaluation loops produced D74 to D76 (24.3, 24.4). The measurements of the end of slice 7 and its closing review ran on 2026-10-24 (section 25): reading A in groups of about 2,000 tokens beats one call (9.3 against 2.8 to 3.2 of 12 facts), no rerank for each claim, Jev is a promising checker but not proven, the end-to-end baseline on the search path is weak (judged 5, surfaced 2, absent 12 of 19, and 7 of the 10 countable misses never reached the report writer), and the review found a real defect (one failed claim search loses the whole answer) whose tested patch is NOT in the repository yet.** **Late the same night every change of 25.11 was built and measured by Claude at the user's request ([section 26](../archive/step2/26-slice-7-built.md#26-slice-7--every-change-of-2511-built-and-measured-and-step-1-re-checked--2026-10-24-late-night)): the search path 29-31 of 39 against 13-16, the stuffed answer 30 in 36 s, the claim check 30 of 32; 20 commits on `feat/check-claims`, local, not pushed.** The user writes the graph code lesson by lesson, so
`labpilot/agent/` holds the real graph (`build_graph`: plan and two summaries together, measure, stuff or
one search for each query then merge, respond, remember). `ask()` runs it, and with a `thread_id` the chat is saved in Postgres. Read
[Where Step 2 stands](../archive/status/step2-progress.md#where-step-2-stands--updated-2026-10-21) below and
[STEP 2 — the plan](../step2/00-plan.md#step-2--the-plan-recorded-2026-09-22) before anything else. The plan
OVERTURNS older text in two places: no findings score has ever been measured on the search
path (C3), and the planner cannot use `build_context` (C5; the planner's map is now built,
section 12).

**1834 passed, 137 skipped — measured 2026-10-24 by the user, full suite without `--run-smoke`, BEFORE lesson 3 (ruff was not run for this number). After lesson 3 the user reported the full suite green and did not write the count down; Claude measured unit and api alone on 2026-10-24: 1705 passed, 5 skipped, and `ruff check` and `ruff format --check` clean** **Closing review of slice 7, 2026-10-24, in a scratch copy of the committed tree: unit and api 1706 passed and 5 skipped before any change; the whole suite (unit, api and database tests, no `--run-smoke`) gave 1,884 passed, 138 skipped and 1 failed in 20 minutes (2,023 tests collected). The one failure was a database connection that Supabase closed in the middle of a search, in `test_a_chat_on_the_searched_path_is_saved_and_comes_back_as_real_objects` (a test that also failed once before, on 2026-10-21, with another network error); it passed 3 of 3 on a re-run, and it does not touch claims or any changed code. No skip is about the database; the skips are the smoke tests and three others with a stated reason.** (run `pytest` for the current
count; a number written here goes stale on the next commit). The RAG system ingests a
file, a `.zip` or a git URL; stores it in pgvector; and answers a question by
stuffing when the pair fits and by search + fusion + gate + rerank when it does
not. Every constant in that sentence was measured — see
[STEP 1 IS CLOSED](#-step-1-is-closed--2026-09-19-all-nine-slices-measured-and-shipped)
for the numbers and the four defects measuring found.

**How this file is organised (2026-10-08).** This is the COMPACT version that is loaded every
session. [DETAILS.md](../archive/README.md) is the full, unabridged text it was cut from: the long Step 0
and Step 1 narratives, the old START HERE blocks and the dated session notes, word for word.
Every heading of the old file still exists here, so an old link still lands; where a section
was compacted it ends with a line saying which part of DETAILS.md holds the full story. Code
comments cite sections of this file by number (for example "14.3", "10c", "11.9"); those
numbers are kept.

**ONE THING LANDED AFTER STEP 1 CLOSED: `typesafe/jev-1.13` IS CHAIN 3's
SECOND MODEL** — **on `main`, and `feat/jev-probe` is byte-identical to it**
(`git diff --stat main feat/jev-probe` is empty, checked 2026-09-22). This block
read *"not merged"* for three days after it was; the gateway sweep, Qwen,
DeepSeek and the GLM-5.2 move are all on `main` too.
A **decision model, not an LLM** — it returns typed probabilities and cannot
write a word. Measured on two corpora it beats every rerank tier except
flash-lite, and beats flash-lite on `geo`, the unsaturated one. It is the
**first non-Google tier** in a chain that was eight-of-eleven Google, and the
**first PAID tier in any chain here** ($0.042/M input, and the balance does not
report it for a minute). It costs the 512MB budget **0.6 KB** and adds no
dependency and no env var. Read
[Jev, the decision model](../llm/jev.md#jev--the-decision-model-and-the-first-paid-tier-2026-09-19)
before touching `api/reranking.py`, and note that it does **not** help the
generation-time problem below — it cannot generate.

> ### ✅ THE GOOGLE EMBED BATCH DEFECT IS FIXED — 2026-09-27, proven LIVE
>
> Branch `fix/google-embed-batch`, three commits. **Google refused two things,
> and both are now handled:** a batch too BIG (96 texts, ~47,869 tokens against
> a 30,000/minute bucket) and a minute too FULL (a second 40-text batch inside
> the same minute). The first fix alone only moved the failure to batch 2.
>
> ```
> max_batch_size   a PROVIDER field: 96 Mistral, 40 Google. embed_batches clamps
> Pace             limits a provider ENFORCES - not Rate, which Mistral runs 11x
>                  past. Only Google has one: 30,000 tokens + 100 TEXTS a minute
> pacing.reserve   one 62s window PER POOL (key + model), at 90% headroom; waits
>                  before a request that would overflow it. Shared across calls,
>                  so side B does not start inside side A's full minute
> 429 / 503        a WAIT, never a size: 20s, then 60s (or Retry-After), the SAME
>                  batch again. Past that the error names the DAILY budget
> EmbeddingError   carries status + retry_after - branch on the field, not text
> batches         cut by tokens so TWO fit a minute, not one
> ```
>
> **Live, exit `185.254.96.11` AS58212 dataforest, Google 200:** 160 real
> chunks on `gemini-embedding-001`, 4 batches of 40, **zero refusals**, the
> pacer holding batch 3 for ~50s. Took 1.29 min against 1.78 promised. These
> chunks were small, so the 100-TEXTS limit bound; **the token path is proven
> only in simulation** - `tests/unit/embed/test_google_pacing.py` runs the
> shipped `GoogleEmbedder` against a fake Google enforcing the measured rule,
> including one that counts 25% more tokens than `chars/3`.
>
> **815 passed, 5 skipped** unit + api; 216 passed integration + api. **11
> mutations, all fire** - one (a window forgotten per call) survived first
> because its test ended side A on an EMPTY minute; the premise is now asserted.
> `scripts/setup/warm_embeddings.py` now uses this too - its private copy of the
> batching and pacing was deleted on 2026-09-28.

> ### ⚠⚠⚠ STEP 2's FIRST PROBLEM IS GENERATION TIME — 400 SECONDS, MEASURED
>
> One answer took **401s**, another **497s**, and generation was **98.2%** of
> it. The slow model is the BEST model: tier 1 `glm-5.3-flash` is Toolathlon
> #1 of 42, and `gemini-3.5-flash-lite` answers in 16.4s while losing 5 of 19
> findings. Thinking is NOT the lever — tier 1's reasoning is already capped
> at 17-60 tokens.
>
> **The levers are shorter per-node output, PARALLEL nodes, and routing.**
> Step 2 also owes the first LATENCY ranking of the chain — 23 tiers ordered
> by quality and quota, never once by speed — and it must handle EVERY tier,
> because the chain falls back and any tier can serve any node.
>
> **Read [the Step 2 time block](../archive/agent/design.md#agent-design--step-2-recorded-2026-08-11)
> before designing a single node.**

> ### ✅ STEP 1 IS CLOSED — 2026-09-19. ALL NINE SLICES, MEASURED AND SHIPPED
>
> **The RAG system is complete and every number in it was measured rather than
> chosen.** `docs/slice8v3/DECISIONS.md` is the deliverable — 29 decisions,
> FOURTEEN of them now in `labpilot/` rather than in a document. `RESUME.md` is
> the working log, `FINDINGS.md` (H0–H19) the evidence. v1 and v2 are KEPT and
> stay valid for what they measured.
>
> #### THE SHIPPED SYSTEM, end to end
>
> ```
> POST /artifacts   file | .zip | git URL  ->  sources -> ingest -> embed -> pgvector
> POST /compare     {a, b, question}       ->  ask()
>
> ask()   measure both sides          one round trip, no rows move
>         fits PROMPT_BUDGET?  yes -> READ EVERYTHING BACK. no embed/search/rerank
>                              no  -> embed the question with EACH side's OWN model
>                                     search per side          SEARCH_LIMIT  50
>                                     + BM25, fused            SCORE_ALPHA   0.85
>                                     the skip gate            SKIP_MARGIN   None
>                                     rerank per side, never merged
>                                       the tier reads         RERANK_WINDOW 20
>                                       and we keep            RERANK_TOP_N  10
>                                       a tier declined ->     VECTOR_TOP_N  15
>                                     select, equal share      SIDE_SHARE    0.5
>                                     outline ladder           OUTLINE_BUDGET 4,000
>                                     build_prompt             PROMPT_BUDGET 30,000 (26,000 until 2026-10-22)
>                                     generate                 REPORT_MAX_TOKENS 32,000
> ```
>
> **23 generator tiers · 8 embedders in `MIGRATION` · 11 assembled rerank
> tiers · exact search, no index** *(as of 2026-09-19; later: 56 generator
> tiers and 13 rerank tiers, read `CHAIN` and `api/reranking.py`)*. `test_the_three_top_n_numbers_keep_their_order`
> pins the one relationship that is arithmetic rather than a knob:
> `RERANK_TOP_N <= RERANK_WINDOW <= SEARCH_LIMIT` and `RERANK_TOP_N <=
> VECTOR_TOP_N <= SEARCH_LIMIT`.
>
> #### WHAT THE THREE RUNS MEASURED — the whole of slice 8 in one table
>
> | | v1, 3 corpora | v2, 13 corpora | **v3, 20 corpora / 423 queries** |
> |---|---|---|---|
> | **embedder** | codestral stays | confirmed | **confirmed — and NOT on recall.** No model wins everywhere, averages within 0.013. **Google counts one TEXT as one request**, so it embeds 1,000 chunks a day, not 96,000, and cannot ingest a repository at all |
> | **fusion** | slice 5 OVERTURNED — every wRRF setting improved `r@50` on geo, best +0.067 | ON below `r@50` ~0.95 | **ALWAYS ON.** The v2 rule is not implementable — `r@50` needs ground truth and a user's repo has none, ever. Always-on `score a=0.85`: **gains ≥1 query on 5 corpora, loses ≥1 on NONE** |
> | **reranking** | SHIPS, +75% of headroom on geo | 9 real gains, 1 real loss | **SHIPS.** `bge-reranker-base` DELETED — worse than not reranking on three corpora, two languages, three domains |
> | **chain 3's order** | — | rests on ONE corpus | **Cohere ABOVE Voyage.** Cohere is the only reranker measured that has never hurt a corpus, and it rescues `gson` — flash-lite's worst case — by 5.8 queries |
> | **the routing signal** | does not reproduce | **DEAD** — every question kind positive | stays dead |
> | **the gate** | best tau never reranks | within noise | **`SKIP_MARGIN = None` confirmed, third corpus** |
> | **the window** | — | — | **`SEARCH_LIMIT = 50`.** Turns over between 50 and 100: `r@1` 0.711 -> 0.511 while `r@10` 0.822 -> 0.911 |
> | **`VECTOR_TOP_N`** | 25 | "should be 10" | **15** (and the 30 that shipped first was a UNIT ERROR) |
> | **exact vs HNSW** | exact | exact | **exact, CLOSED.** 2.9 / 6.1 / 11.3 ms at 335 / 729 / 1,387 rows on the real instance, against a 350 ms round trip and a 52,700 ms report |
>
> #### THE END-TO-END CLOCK — measured at last, and it is the Step 2 problem
>
> ```
> INGEST    ~26s per 100 chunks. The ESTIMATE was 1.4-2.4x optimistic and the
>           page showed it; +0.030s per chunk of overhead lands it within +-14%
>
> ANSWER    STUFF  paper + model_architecture.py   27 chunks   119.0s
>           STUFF  paper + 01-tokenizer.ipynb      29 chunks   401.5s
>           SEARCH paper + B_train.py              20 chunks   496.7s
>
>           retrieval is 8.8s of that 496.7s.  GENERATION IS 98.2%
> ```
>
> **Two findings that reframe the whole slice.** Retrieval is FREE, so every
> knob above is a QUALITY decision and any argued on latency was argued on a
> false premise. And **STUFF is not the cheap path** — it saves ~9 seconds of a
> two-to-eight-minute answer, while two STUFF runs of the same model on the same
> machine differ from each other by **282 seconds**. Generation time does not
> follow the path and barely follows prompt size.
>
> #### FOUR DEFECTS FOUND BY MEASURING, none on anyone's list
>
> thinking burn scored as a result (`papers` "answered 0 of 20" was the model
> running out of output tokens mid-sentence, and `ask()` discarded
> `finish_reason`) · the rerank chain missing its second Google account ·
> a 500 never retried · and `VECTOR_TOP_N` declared TWICE in one module, the
> second shadowing the first.
>
> **THE FIVE-WAY RULE IS NOW SIX-WAY.** *"400 / 500 / empty / timeout → next
> tier"* is FALSE for Gemma and it is measured: **gemma-4-31b answers 500 on two
> calls of three and 200 on the third.** That rule was discarding the largest
> quota in the project over a fault that clears in three seconds.
>
> #### WHAT IS DELIBERATELY LEFT OPEN
>
> | | why |
> |---|---|
> | **GENERATION TIME** | the whole clock, and unsolved. **Step 2 owns it** — see the Step 2 block above |
> | content-kind filtering | parked for a final pass |
> | merged vs per-side rerank | per-side ships on the structural-coverage argument, not on evidence |
> | how many chunks to SEND | a GENERATION property; `recall@N` is monotone and cannot have an optimum |
> | a fourth language | 20 corpora beats 13, and is still one zoo |
> | `scripts/answers/score_answers.py` retry loop | re-asks a spent quota five times; burned five hours on 2026-09-19 |

> ### ⚠ SLICE 8 WAS RE-RUN TWICE. READ `docs/slice8v2/` BEFORE ANY NUMBER BELOW
>
> **`docs/slice8/` is the FIRST run — three corpora, two of them already used.**
> **`docs/slice8v2/` is THIRTEEN corpora, nine languages and formats, 286
> queries, and it CORRECTS the first run in several places.** Start at
> `docs/slice8v2/RESUME.md`, then `DECISIONS.md`, then `FINDINGS.md`.
>
> **The third session, 2026-09-17, began by finding the MEASUREMENT INSTRUMENT
> BROKEN.** `PairScores` synthesised a score from a LISTWISE reranker's ORDER —
> `len(order) − place` — and cached it per pair, so every call produced the same
> numbers 50…1 and two calls for one query collided. **Five of thirteen rerank
> corpora and all three merged benchmarks were void.** It does NOT reach
> production: nothing in `labpilot/` outside `rerank/contracts.py` reads
> `.scores`. See `docs/slice8v2/FINDINGS.md` **G14**.
>
> **What the third session settled, and what it overturned:**
>
> | | |
> |---|---|
> | **how many chunks to SEND** | **20**, and N is a **COUNT**, not a coverage share — cv 0.41 against ~1.0 over a 15× range of corpus sizes. **CORRECTED**: the experiment picked its chunks by VECTOR SEARCH ALONE - `chosen()` uses `dense_orders` and no reranker touches it - so it measures the DEGRADED path directly: **`VECTOR_TOP_N` should be 10 per side, not 25**. `RERANK_TOP_N` is NOT measured by it. Reranked chunks are better ordered, so their optimum is at most 20 and may be lower - an argument, not a number |
> | **the skip gate** | **`SKIP_MARGIN` stays `None`.** The v2 run's `0.05` is OVERTURNED: the best GLOBAL tau is worth **+2.4 queries out of 286**, and the best per-corpus tau is never the same twice |
> | **merged vs per-side reranking** | **PER SIDE, confirmed.** Merged starves a side entirely on **43 of 57** queries — where the broken instrument had reported **0 of 20** |
> | **fusion** | switch the keyword channel **ON below `r@50` ≈ 0.95 and OFF above** — every recall gain lands on the three corpora below it, and every corpus at or above is exactly +0.000. And the method is **SCORE FUSION**, not wRRF, whose entire MRR range sits inside one-query resolution |
> | **the routing signal** | **DEAD.** Weighted over 286 queries every question kind is POSITIVE. `structure` — slice 6's −0.534, which became a design principle — is **+0.169**, and its worst case was **one query** scored −0.500 |
> | **reranking** | still ships, restated against each fixture's RESOLUTION: **9 REAL gains, 1 REAL loss, 3 nothing measurable**. "Helped 10, hurt 3" overstated both sides |
> | **chain 3's order** | **rests on ONE corpus.** On three more, Cohere beats flash-lite 2–1 and has never hurt a corpus, while flash-lite hurts on 3 of 13. Their means are +6.0q and +6.1q — indistinguishable. Flash-lite belongs first for **budget** (1,000/day against 1,000/month), not for quality, and **Cohere does not belong at tier 7** |
> | **the splitter decides the rerank tier** | a language with no AST splitter gives chunks ~2× larger, so one rerank call is ~2× the tokens. At `SEARCH_LIMIT = 50` **Voyage serves 0 of 13 corpora and both Gemma tiers serve 4 of 13**; at a window of 30 Gemma serves **all 13** — 28,800 calls a day against Flash-Lite's 1,000. `scripts/retrieval/tier_reach.py` |
>
> **THE ONE METHODOLOGICAL RULE THIS SESSION EARNED, because the same error
> produced three different wrong conclusions:**
>
> > **Print the DENOMINATOR beside every ratio, and judge a delta against what
> > the fixture can RESOLVE, not against zero.** One query is 0.042 MRR on the
> > 12-query `docx` and 0.011 on the 45-query `geo`.
>
> ```
> top-N      USED at N=5 over <3 answerable questions  ->  "the best N is 5"
> reranking  an MRR delta on 13 queries beside one on 45  ->  "helped 10, hurt 3"
> routing    a per-kind delta with ONE query in the kind  ->  structure = -0.534
> ```
>
> **✅ FIXED 2026-09-27 - see the Google embed block at the top of Current Status.**
>

> **History of that pair of defects (both RESOLVED 2026-09-27).** Slice 8 recorded two
> production defects here. (1) `MAX_BATCH_SIZE = 96` was a **Mistral** constant with a global
> name, so a 96-text Google batch (~32,800 tokens against a 30,000/minute ceiling) was
> refused on the **first batch**; `embed_batches()` halved only on a refusal naming *tokens*,
> which Google's does not. Decision A8 had shipped `SMALL_CORPUS_CHUNKS = 500`, routing every
> small corpus to Google first, so the shipped routing could not finish an ingest. (2)
> `embedding_minutes()` counted HTTP calls where Google counts TEXTS, reporting ~118 minutes
> for a 10,000-chunk Google ingest against a truth of **ten days**. The fix first existed only
> in `scripts/setup/warm_embeddings.py`, which hid the product's defect. Both are now fixed in the
> product (the text budget by `daily_text_budget`, the batch by `max_batch_size` plus pacing —
> see the Google embed block above), and the script's private copy was deleted on 2026-09-28.


### Older status notes

The dated session notes (2026-08-11 to 2026-09-28), the old "START HERE" layers (the slice 4, slice 7 and
slice 8 eras, with their now-obsolete "next task" lines) and the "where the code stands at the end of session 3"
list were moved word for word into [DETAILS.md](../archive/README.md) (section "Current Status"). Everything in them that
still matters is in the sections below or in the Step 2 plan.
