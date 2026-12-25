# Slice 12: the second look (2026-12-01 to 2026-12-05)

> **ARCHIVE since 2026-12-25.** The second look day by day. The result, the decisions and every measurement stand on the live page of the same name. This is the whole old text of the page of the same name; that page says what is true today.

[Docs home](../../README.md)

*Written 2026-12-06 from the session notes of 2026-12-01 to 2026-12-05. Until this day the work below lived only in
scratch files (`labpilot-pairs/harness/second_look/SLICE12_STATE.md`, `SLICE12_DECISIONS_DRAFT.md`, `SCORES_MIX.md`).
**Nothing here is built in the product.** All numbers come from scratch scripts in `labpilot-pairs/harness/second_look/`,
which call the product's model client but not the product's graph. The summary study of the same days is on
[35](../../step2/35-slice-12-summary-study.md).*

How to read the numbers: Claude scored by hand against the answer keys (`EXPECTED.md`, used for SCORING only, never to
write a prompt or a tool). "3 runs" means three separate runs; one run is noise. The model is named beside each
number; "Flash-Lite" is Gemini 3.5 Flash-Lite.

## Why a second look

On 2026-12-01 the user said that the problems of slice 12 ([the list](../../status/history.md#slice-12-the-problem-list-2026-11-27))
are tied together, and that most of them should be fixed in a general way, not one by one: **LabPilot does not know
where to read.** So the study looked for tools that choose what to read, and measured each one.

## The test material

| set | pairs | key |
|---|---|---|
| big pairs (S12-1) | P1_rust_mio, P2_ignite, P3_tomlkit (copies with planted bugs); R1_go_toml, R2_rl_baselines_sb3, R3_jsonschema (real pairs) | `data/samples/<pair>/EXPECTED.md` |
| medium and large | F1_sb3_cleanrl (28 items), M1_sb3_cleanrl3 (19 items) | `F1_EXPECTED.md` |
| 10 small keyed pairs | S1_dqn, S2_ignite_metrics, S3_quora, NB1, NB2, PPO1, SAC1, ADAM1, OTP1, WS1 | `labpilot-pairs/pairs/SMALL_PAIRS.md`; each folder has `A/`, `B/`, `EXPECTED.md` |

Claude wrote the keys of NB2, PPO1 and SAC1 on 2026-12-04; the user has not checked them. NB1's key item BB1 (a
"trianable" typo keeps the backbone frozen) is probably wrong under Keras 3; a short TensorFlow check is owed.

## The decisions

| # | decision |
|---|---|
| **D145** | **(REPLACED 2026-12-06 by D155: the planner chooses the files; the router is a candidate for vague questions only.)** **A CLEAR question on a medium or big pair goes to the ROUTER.** (1) One small call gets the question and the file menu of both sides and picks at most 6 files on each side. It sees no code. (2) One call reads the picked files WHOLE, A and B side by side, and lists the differences. **A VAGUE question** (it names no part) goes to the area sweep, or the product asks the person to narrow it (the pause of D109). Agreed by the user on 2026-12-03 ("yes its good idea, i agree with you, in both clear and vague question decisions"). The loss is known: a difference in a file that the question does not touch is not found, which breaks part of D39 (claims as a safety net). Measured in M37. Since 2026-12-06 the router reads the united item (D151) |
| **D146** | **Claims are made only when A is not code** (a paper, a standard, a text). When A is code, A's code and B's code are compared side by side; a claim turns code into an English sentence and loses the detail (P1: B skips `do_io` in `self.inner.do_io(\|inner\| inner.peek(buf))`, but the claim "TcpStream supports peek" is true for B too). When A is a paper, the claims stay, beside the full read. The user on 2026-12-03 ("its important gain. maybe we can use it in general") and on 2026-12-05 ("we agreed claims extracting from non-code"). Measured in M38 |
| **D147** | **The COPY CHECK runs first.** It counts the share of B's lines that are also in A. When B is mostly a copy of A, LabPilot makes a diff of the two and sends it to ONE cheap call that explains each changed place. The user on 2026-12-03: an important gain, maybe for every pair and not only big ones, "but need measurements". **Not chosen yet:** the share that counts as "a copy", and the path for a pair that is half a copy. Measured in M39 **UPDATE 2026-12-22 (D176, [41](../../step2/41-the-redesign.md)): the copy check runs for each FILE, before the loop** |
| **D148** | **The bug hunt reads B in a MIX of whole files.** B's files are packed whole into groups of at most **24,000 tokens** (a file is cut only when it alone is bigger), and ONE call per group asks the three product questions (concept, method, code) in prompt v2 (the same three product instructions, concept first, three lists, at most 10 a list, general words only). It replaces the 2K TRACE pieces of D87: with two strong models, 2K pieces found no more bugs, cost 3 to 6 times the calls and gave the most false alarms. The user chose 24K on 2026-12-04 ("i select 24k. dont test other size, try to make it better"); on the same day the user asked "so you suggest drop trace at all?", and the mix is the answer that was then chosen. **It needs a strong model** (Flash-Lite found 0 of 24 planted bugs in every arm). **Open:** a second run of v1 against v2; a big B (over ~24K the files must be CHOSEN, and the router's picks were checked for differences, not for bugs); the skeptic step on the mix's findings; the strong-call budget for each question; joining a tiny last group to the one before it. Measured in M40 **UPDATE 2026-12-22 (D173, D178, [41](../../step2/41-the-redesign.md)): the bug hunt becomes the tool "bug check" and, when the user asks for all bugs, the full check** |
| **D149** | **How slice 12 measures (the user's rules of 2026-12-04).** (1) A new tool is shaped on the 10 SMALL keyed pairs first and is tried on big pairs only for scale, because "a big program working is just some small programs working"; the first tools were measured on big pairs, and the strong quota burned. (2) ONE model for every comparison of methods, sizes or prompts; across models the results cannot be trusted. (3) Every long job runs in the background with a quiet watcher that reports progress, 429s, stalls and bad answers, so no time is lost on a dead provider. (4) A design that works only with strong models is not a solution: free strong calls are about 60 a day and unstable, so the cheap model does the wide work and a strong model gets a small fixed budget for each question |
| **D150** | **The new LiteRouter models may be used for the rest of slice 12; slice 13 updates the free models** (`ratings.py`, `accuracy.py` and the routes), together with the models that died or became paid on 2026-12-04. The user's proposal, 2026-12-04 |
| **D151** | **(UPDATED 2026-12-06 by D155: the united item is U2, with full paths and every default argument. UPDATED 2026-12-07 by D160: U2 is made by code at question time, not stored; the part summaries ARE stored at ingest, [37](../../step2/37-slice-12-built.md).)** **What is stored at ingest, and who reads it** (the user, 2026-12-06): the map-reduce text summary (D144) and the UNITED ITEM of each side are made at ingest and stored. The **gate** reads the text summary. The **router** reads the united item. The united item is made by code, no model: for code, the folder tree with sizes and, under each file, what it defines with its line numbers (classes, methods, functions with their default arguments) and its settings with values and lines (notebooks cell by cell, magic lines removed); for a paper, its section titles with their lines and the claims found in each section. **Still open on 2026-12-06:** whether the part summaries are stored too, and what the planner reads (measured on [35](../../step2/35-slice-12-summary-study.md)) |

## The measurements

| # | measurement |
|---|---|
| **M37** | **The router and the file menu.** Clear questions (one per algorithm), Flash-Lite, 3 runs: F1 18/18/20 of 28, R2 16/17/15 of 28; the picked files hold 26 to 27 of 28 items. File menu for the picker on CLEAR questions (F1, R2, 2-3 runs): the tree, code cards, map-reduce summaries and today's map all pick 26-27 of 28, so a summary adds nothing there. On VAGUE questions: code cards R3 9/9/9, R1 6/7/7; the tree R3 9/5/5, R1 4/4/4; the D143 map-reduce summaries R3 5/5/5, R1 5/6. Small pairs read whole against the router: S1 10/9/8 against 8/8/8, NB1 5/7/7 against 4/5/6, S3 equal (3 runs), so a small pair (up to about 45K) keeps today's full read |
| **M38** | **Claims when A is code.** The audit through claims found 0 of 6 on P1 and 0 on R1; with the exact right B code given ("perfect search"), the checker still found 1 of 10 logic bugs through claims; claims in the background on R2: 17 of 28 with about 95 findings (1 run), the same reach as the router with about 3 times the noise; the claims path cost 275 audit calls on the six big pairs. With a paper as A (S3), claims and the full read are complementary (claims found #6 #9 #10 #17, the full read #1 #11) |
| **M39** | **The copy check, diff and explain.** P1-P3 24 of 24 and S2 8 of 8, in every run (3 runs, Flash-Lite), at any size |
| **M40** | **The bug hunt.** (a) Arms on S3 and NB1, 1 run a cell: Gemini 3.6 Flash today (D87) 4.5 / 3 of 4, whole files 4 / 3 of 4, one call per file 4 / 3 of 4; DeepSeek V4.1 Flash (1017) today 5 / 4 of 4, whole 6 / 4 of 4, per file 7.5 / 4 of 4; today's arm used 10-13 calls against 2-3 and gave 3-5 false alarms against 0-1. (b) The mix by cap, DeepSeek V4.1 Flash 1017, 7 small pairs, 37 key bugs, 1 run: 24K 21 bugs in 7 calls (617 s, calls one after another), 20K 21 in 8, 15K 20 in 10, 12K 26 in 11 (943 s); for the most important bugs 12K equals 24K. (c) Prompt v1 against v2 at 24K, 1 run: 7 small pairs 21 against 26; P1-P3 5 against 5 (inside the run-to-run noise, S2 alone moved 3, 1, 4). (d) By the size of B: 5-21K in 1 call about 70% of the key bugs; 32K (P1) 3 of 6; 63-65K (P2, P3) in 4 calls about 20%. (e) Flash-Lite: 0 of 24 planted bugs in every arm. (f) Time: DeepSeek thinks ~12K tokens a call, so every call costs 60-75 s whatever its size. (g) The final answer alone says "PROBLEMS IN B: NONE" in 28 of 30 answers, so the bug hunt is its own job |
| **M41** | **Vague questions and the final answer.** Area sweep v2 (files grouped into areas, one call per area, 2 samples), Flash-Lite, 3 runs: R3 2/3/4 of 9, R1 6/3/4 of 11, M1 15/13/17 of 19, with 31-59 findings of noise; F1 21 of 28 and R2 18 of 28 (1 run, 86 and 164 findings). The same sweep on DeepSeek V4 Flash: R3 9 of 9 (1 run, 170 findings). Agent loop (`agent_loop.py`: the model picks its own reads): Flash-Lite R3 0, R1 5, M1 0-5; Gemini 4 Hydrogen v3 R3 9 of 9 (1 run, 17 findings); DeepSeek V4 Flash v3 R3 5 of 9 (10 findings). A weak model in an agent quits early on a rewrite ("they are different libraries"). A-only names (`a_only.py`, A's public names never seen in B, no model): R3 5 of 9 key items in the list, 4 in its first 4 lines; mostly noise on rewrites. **The final answer:** with the found items passed in ("ALREADY FOUND"), DQN 10/10/10 against 4/6/8 without them (3 runs) |

**Reading (guesses from 1-run cells, two models agree):** on a vague question the MODEL is the big factor, not the
method: with the same strong model the fixed sweep found as much or more than the agent (R3 9 against 5); the agent's
gain is low noise.

## What each step does, by size and question (the plan for the code, not built)

| step | small (about 45K or less) | medium or big, clear question | medium or big, vague question |
|---|---|---|---|
| copy check (D147) | first | first | first |
| compare | full read, one call (today) | the router (D145) | open: the sweep on a strong model, or ask the person |
| what the picker reads | the tree | the united item (D151) | the united item |
| claims (D146) | only when A is not code | the same | the same |
| bug hunt (D148) | the 24K mix | the mix on the router's files (not tested for bugs) | open: which files |
| final answer | the two files + the found items passed in (M41) | the same | the same |

## Not solved on 2026-12-05

- **A vague question on a rewrite, with a cheap model** (Flash-Lite sweep R3 2-4 of 9). UPDATE 2026-12-11: the
  chosen direction is a rewrite node that turns the vague question into clear ones before the planner (designed, not
  measured; [current status](../../status/history.md#slice-12-vague-to-clear-what-we-agreed-2026-12-11)); the sweep and
  the agent loop are not in the plan. The study of 2026-12-06 on
  [35](../../step2/35-slice-12-summary-study.md) continues here.
- **Which files the bug hunt reads on a big B** when there is no question: no method beat a random choice on 2026-12-02.
- **Noise in the finding lists:** no filter was built or tested (the sweep lists error display, docs, CLI flags, and
  compares B with B in areas that have no A file).
- **The final answer over `PROMPT_BUDGET` 30K** (37-40K seen on F1 and NB1): the fix (the found items and only their
  quoted lines, not whole files) is designed and not tested.
- **Saved results** (S12-17: which files were read; S12-18: half-failed runs are saved): not touched.
- **The product path end to end on the big pairs** (a baseline): never run, it needs the database or an in-memory path.

## What others do (web, 2026-12-03)

Cursor Bugbot v1 runs 8 passes in a shuffled order and keeps what 2 or more agree on, then a validator; v2 is an agent.
A check by an independent model beats the same model checking itself (Sifting the Noise, arXiv 2601.22952). Agentless
narrows files, then functions, then lines; Aider's repo map ranks names by references (like the code cards). On vague
tasks, one short question to the person recovers most of the loss (Ambig-SWE, CLARITI). Differential testing runs A and
B on the same inputs; LabPilot does not run code.

**UPDATE 2026-12-06 to D145:** the planner, not the router, now chooses the files by default (**D155** on
[35](../../step2/35-slice-12-summary-study.md)); the router stays a candidate for vague questions until the vague-to-clear step is
measured (M47: equal on clear questions, about 15% better on vague ones, with more reading).
