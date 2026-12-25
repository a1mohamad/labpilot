# Current status

[Docs home](../README.md)

**2026-12-25. Steps 0 and 1 are done. Step 2 (the agent): slices 0 to 11 are DONE, and slice 12 became
THE REDESIGN, which is BUILT on the branch `refactor/redesign` (not pushed, not merged).** The design as it is built →
[41, the redesign](../step2/41-the-redesign.md) (D170 to D184, D199 to D211). The numbers →
[42, the measurements](../step2/42-the-redesign-measured.md) (M93 to M100).

**Next, in this order (the user, 2026-12-25):** (1) the revision of all docs, one pull request for `refactor/redesign` and a review of all its new
code; the user merges. (2) Make it better in accuracy and speed, with new test pairs → [43, the optimization plan](../step2/43-the-optimization-plan.md)
(V43 to V46). (3) Slice 13, the big measurement of every model on every new task. Next free numbers: **D212, M101, V47**.

*Everything below the next section is older: it says how we came here.*

## The flow of one question today

*As it is built on `refactor/redesign` since 2026-12-25. What the flow was before → page 41, "Facts found in the code on 2026-12-22".*

1. **Read what the upload stored:** both summaries, and the claims when A is a paper (made once here when the upload missed them).
2. **Clear?** A small decision model says if the question is clear. If not, or later in a chat, a model writes a clear question.
   It may offer to ask the user one thing (the pause).
3. **What does it need?** Files or not, A, B or both, the cause, all bugs, an explanation, one fact, the results; and can the notes of this
   chat answer it already? No files: a chat answer.
4. **Do A and B belong together?** (the gate, only for both; the verdict is saved for the pair).
5. **Start, by code only:** which files of B are copies of A, the settings that differ, the reported numbers, what earlier questions found.
6. **The first check always runs.** Both works together up to 30,000 tokens: everything is read once. A changed copy: only the changed
   places, in small groups. Big works: a model names the places, code searches inside those files. The check is a comparison, a bug check, or reading.
7. **The loop:** the agent reads the notes and the open code, settles its guesses, and starts up to 3 actions (seven tools) or stops. At most
   8 turns or 150 seconds. The same action never runs twice.
8. **The answer**, written from the notes and the real code, in the shape that fits the question.
9. **Saved:** the notes in the chat; what a check found for every chat with these files.

"Find ALL bugs" and "every difference" go over all files in groups in place of 6 and 7. The switch "Fast answer" on the page leaves out step 7.

Every model call walks the route of its own task: quick and nearly-as-good models first, a second
model beside a late one (the race), a memory of failed models, a full room or busy account skipped.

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
[40, V42](../step2/40-the-system-design.md#v42-labpilot-must-become-a-real-agent-2026-12-21).** Checked in the code: every
choice on an edge reads the plan made before the search, no edge reads a result, and the graph has no loop; so today it
is a plan-and-execute workflow, and the redesign alone keeps it so (only step 7 is agent-like). The goal now: what the
system finds changes what it does next, inside the one flow of evidence, bounded, standard, feasible. Seven candidate
ideas (A1 to A7) and five research questions are listed; **nothing decided, nothing built**. Next session: research on
the agentic part, then decide with the user, then the redesign of page 40. Next free numbers: **D170, M91, V43**.

**UPDATE 2026-12-20 (evening): the plan for the next session → [39, what is left](../step2/39-slice-12-what-is-left.md).** Decided by the user:
**D168** (the rewrite node is C12) and **D169** (the router chooses the files, not the planner). **V37, the order:** part 1, CODE
what is agreed and not in the product (the copy check, C12, the router, the 24K bug hunt, the chosen files for the bug
hunt); part 2, think together about how the system can use the chosen files well. M87 to M90. Next free numbers:
**D170, M91, V38**.

**UPDATE 2026-12-20:** the full dev test is complete and the answer step has a strong candidate (scratch only, **not decided**)
→ [38, the 2026-12-20 section](../step2/38-slice-12-vague-to-clear-study.md#2026-12-20-the-full-dev-test-is-complete-and-the-answer-step-is-found).
With today's answer step C12 gives no gain in the answers (router 210 / 199 → 215 / 203 of 383, 2 runs). The limit is ONE
call, not the wording (V35 tested): **K2T**, two calls at the same time (settings / behaviour) with HIGH thinking, states
67.5 → **101** of 172 items on the same files (16 questions, 2 runs). With it C12 is ahead of your words with the router
(94 → 101; K2 74 → 86), not with the planner. Next: K3T (no claims about code that was not read, no repeats), then all 46
questions, the router, the held-out pairs. Next free numbers: **D168, M87**.

**UPDATE 2026-12-19:** the full test of C12, day 1 (scratch only, stopped by the quota, **not decided**) →
[38, the 2026-12-19 section](../step2/38-slice-12-vague-to-clear-study.md#2026-12-19-the-full-test-of-c12-day-1-stopped-by-the-quota).
All 201 dev questions rewritten and read; on the 46 keyed A+B questions the router reads 314 → 322 of 383 targets with
C12, but the ANSWERS show no gain yet (194 → 196 of 357, 1 run, 44 questions). The biggest loss is now the answer step:
it states about 65% of the targets whose file it read. Agreed V34 (trace functions and classes, never whole helper
files; +S already does it for Python). A scoring bug on S3 was fixed (it also lowered the totals of M45 to M47 and M51).
On the really vague big-pair questions C12 does help the file choice: 49% → 68% (M81). Next, in the order of V36: finish
the test with C12 unchanged, then the answer step, the router, and only then a small C13. Next free numbers: **D168,
M82**.

**UPDATE 2026-12-18:** the fourth study day of vague to clear (scratch only, prototype numbers, **not decided**) →
[38, the 2026-12-18 section](../step2/38-slice-12-vague-to-clear-study.md#2026-12-18-the-fourth-study-day-c12-and-the-chooser-fixes).
C7 over 3 runs = C9; the drop after C7 came from `ask` replacing the question. New candidate **C12** (C9 + `ask` only
an offer, both sides kept, a clear question unchanged, a word that fits several parts means all): router mean 94 →
**116**, clear questions kept **46/46**. The chooser fixes, measured offline: two router calls joined (124), + linked
files (131); both simulated from stored runs. Agreed: V32 (the order of the work) and V33 (asking the user must be rare: Step 3, [UI](../product/ui.md#when-to-stop-and-ask-the-user-v33-2026-12-18)). Next: the full test of C12. Next free
numbers: **D168, M77**.

**UPDATE 2026-12-17:** the third study day of vague to clear (scratch only, a candidate, **not decided**) →
[38, the 2026-12-17 section](../step2/38-slice-12-vague-to-clear-study.md#2026-12-17-the-third-study-day-rich-input-simple-output).
The user's diagnosis: the FINAL clear question was too detailed and misled the choosers. New design **C9, rich input,
simple output** (V29): the node reads everything, fills small slots and writes ONE plain question of about 13 words,
never removing the user's words. File reach on the G2 A+B questions (159 targets, 3 runs each, the same day): router
94 → **113**, planner 84 → **93**, reading about the same; 45 of 46 clear questions kept (M67 to M71). The router stays
the default chooser and both choosers are measured the same way (V30). Next: check C9 against the earlier error kinds,
then the full test (answers, held-out pairs, chat) (V31). Next free numbers: **D168, M72**.

**UPDATE 2026-12-16:** the second study day of vague to clear (scratch only, **not solved**, no D number) →
[38, the 2026-12-16 section](../step2/38-slice-12-vague-to-clear-study.md#2026-12-16-the-second-study-day-root-cause-and-a-new-design).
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
| closed last | slice 11, routing → [33.8](../step2/33-slice-11-routing.md#338-slice-11-is-closed-the-last-work-and-the-closing-review--2026-11-24) |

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
one side (A or B), in one file or many. The plan of the work is in [the brief](../step2/slice-12-brief.md). The list may be incomplete.*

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
| S12-3 | **Summary:** only the first 12,000 tokens, in stored order. The gate reads only the summaries (a wrong halt on a big repository is a guess). **Agreed 2026-11-29:** 12,000 was chosen so that Gemma could take the call (16,000 input tokens a minute, [17c](../step2/17c-slice-3.md)), and other models need not have that limit. The size gate chooses before the text is built: a small side (about 12K or less) keeps a model list with Gemma; a bigger one gets bigger text and a list of models that can take it, without Gemma. So every model of a list can take its text. The user's idea for a big side, not built or tested: summarize groups of files, then summarize those summaries (candidate (b) of D46). To watch: quotas, time (the summary stop is 30 s), lost details, a failed group saved as complete (S12-18), related files kept together, a maximum size. 12K and 50K are example sizes: measure them. Research comes before the design |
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
| who chooses the files | **D155**: the planner; the router (D145 picker, 6 files, one-side lists) is a candidate for VAGUE questions until vague-to-clear is measured. **UPDATE 2026-12-20: D169, the router chooses the files; not built ([39](../step2/39-slice-12-what-is-left.md))** | D145 (the router for every clear question) |
| what is read, how the answer is written | **D155**: the chosen files whole + **+S** (imported definitions, 8K a side); answer prompt **v2** (file pair by file pair, a candidate checklist) | — |
| claims | **D146**: only when A is not code; **D166**: "not code" means text holds more than half of the side's tokens, and only its text files give claims; **D167**: read whole (no 28K stop), over 100 claims ranked by one call with the summary and cut to 100 ([37](../step2/37-slice-12-built.md)) | part of D39 (claims as a safety net for code); "every file is code"; the 28K stop |
| copies | **D147**: the copy check first, then a diff and one explain call (the "copy" share not chosen) **UPDATE 2026-12-20: still not built, first in the list of [39](../step2/39-slice-12-what-is-left.md)** | — |
| the bug hunt | **D148**: B in a 24K mix of whole files, three questions in one call, prompt v2; with the checklist and the skeptic designed as ONE job (**D154** item 3) **UPDATE 2026-12-20: still not built ([39](../step2/39-slice-12-what-is-left.md))** | D87 (2K trace pieces) |
| quotas | **D152**: the room books `tokens_per_minute` (Flash-Lite 250,000 a key) ([31e](../step2/31e-spreader.md)); a 4th Google key (2026-12-06, the user's decision) | the room booking `max_input_tokens` |
| the order of the work | **D154**: ingest, planner/reading/answer, the bug hunt as one job, routes; the final answer is measured in slice 13 | — |
| how slice 12 measures | **D149**: small pairs first, one model per comparison, a watcher on every long job; and (12-06) error analysis on the dev pairs, a held-out test set, the cost beside every gain | — |
| models | **D150**: the LiteRouter models may be used now; slice 13 updates `ratings.py` and the routes | — |
| vague to clear | **designed, not measured (2026-12-11):** one general rewrite node before the planner, which reads the summaries, U2, the match table and the claims and returns `clear`, `parts` and `merged` ([the section above](#slice-12-vague-to-clear-what-we-agreed-2026-12-11)); a D number after the measurement. **UPDATE 2026-12-15:** first study, not decided ([38](../step2/38-slice-12-vague-to-clear-study.md)). **UPDATE 2026-12-16:** root cause found, a new design in test (V25), not decided. **UPDATE 2026-12-20: D168, C12 is the rewrite node; not built ([39](../step2/39-slice-12-what-is-left.md))** | D63 (the planner returns the cleaned question) |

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
| S12-14 | **Search:** the planner map is cut at 12,000 tokens and `file_scores` is not given to it; at most 6 planner queries; the rerank window, rerank at all and a cap on the parts list are not tested on a big B ([26.9](../step2/26-slice-7-built.md)) |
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

## Open now

- **Proof of speed:** a first answer on two files took 219 to 275 s with quotas and 248 to 330 s with most
  daily quotas spent; "always under 5 minutes" is NOT proven. Two runs on fresh quotas are owed (otp, quora).
- **`method` and `concept` have one good model** (DeepSeek V4.1 Flash). Ling, MiniMax M3.1 and Gemini 4 Hydrogen
  are not really measured there.
- **Live check of streaming** for Gemini 4 Hydrogen, Token Harbor and Cloudflare; one weekly smoke run.
- The **fast mode** of `find_bugs` is built and NOT measured.
- **The weekly Smoke run is red** and three database tests failed once with no known reason ([34](../step2/34-cleanup-before-slice-12.md#ci-after-the-merge-2026-11-24-to-26)).
- The next free numbers are **D194**, **M92** and **V43** (UPDATE 2026-12-24: D187 to D193 and M91 are on [the chain update](../step3/daily-chain-update.md); UPDATE 2026-12-23: D185 is on [the chain update](../step3/daily-chain-update.md), D186 on [CI and smoke](../development/ci-and-smoke-tests.md); UPDATE 2026-12-22: D170 to D184 are on [41](../step2/41-the-redesign.md); UPDATE 2026-12-21, later: V42 is on [40](../step2/40-the-system-design.md); UPDATE 2026-12-21: V38 to V41 are on [40](../step2/40-the-system-design.md); UPDATE 2026-12-20: D168, D169, M87 to M90 and V37 are on [39](../step2/39-slice-12-what-is-left.md); UPDATE 2026-12-16: M61 to M66 and V22 to V28 are on [38](../step2/38-slice-12-vague-to-clear-study.md); before that: **D168** and **M61**; UPDATE 2026-12-15: M56 to M60 are on [38](../step2/38-slice-12-vague-to-clear-study.md); D168 is kept for the vague-to-clear decision; before that update: **D168** and **M56**; D165 to D167 and M52 to M55 are on [37](../step2/37-slice-12-built.md), 2026-12-09; D156 to D164, M48 to M51 are on [37](../step2/37-slice-12-built.md), 2026-12-07; D145 to D151 and M37 to M41 are on [36](../step2/36-slice-12-second-look.md), D152 and M42 on [31e](../step2/31e-spreader.md), D153 to D155 and M43 to M47 on [35](../step2/35-slice-12-summary-study.md), 2026-12-06).
- **Slice 13 owes** the measurement of the final answer with the new, longer summaries (D154).
- **At the end of Step 2: make citations much better** (the user's plan), with the check that refuses an answer whose
  citations cannot be resolved ([29.20](../step2/29b-slice-9-followups.md)). Commit `63a0381` on `feat/agent-nodes` holds the old reminder.
- Slice 13 measures everything on many pairs ([27.1 and 27.2](../step2/27-slice-7-decisions-and-slice-13.md), [33.5](../step2/33-slice-11-routing.md)); slice 14 tries Jev.

## The slices of Step 2

0-11 done. **12** big repositories (next) · **13** measure, tune, generalize · **14** Jev for decisions ·
then the citations work, Step 2.5 (web search, MCP), Step 3 (deployment, UI), Step 4 (fine-tuning).
The table with the story of each slice: [Step 2 progress](step2-progress.md). Older notes: [history](history.md).
