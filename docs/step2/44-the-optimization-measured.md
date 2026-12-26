# The optimization, measured (from 2026-12-26)

*What each part of [the plan](43-the-optimization-plan.md) gave. The work is followed in
[issue 16](https://github.com/a1mohamad/labpilot/issues/16). Bad numbers stand here too.*

**How to read the numbers.** A **step test** asks one step many times on saved inputs; it is
quick and cheap, and it says nothing about the whole agent. "Decision 1" and "Decision 2" are
Gemini Decision models: they write no text, they give a chance for each answer of a fixed list.
A **cutoff** is the chance from which their "yes" counts. It belongs to one model and one wording.
"One run" means that the difference may be luck.

## The decisions

| # | decision |
|---|---|
| **D221** | **One clock for the whole question** (2026-12-26; it replaces the old 150 s, which only covered the checks). 240 s for a question, 360 s when the person asks for everything, and 60 s of it are kept for the answer. Every model call reads this clock, so no step can use the time of the answer. The numbers are guesses. `labpilot/clock.py` |
| **D222** | **The gate asks a decision model first** (2026-12-26; it changes D107). Its "yes, A and B belong together" is believed. A "no" would stop the question, so a normal model must confirm it. The numbers: M102. `labpilot/api/gate.py` |
| **D223** | **A decision model puts the search results in order first** (2026-12-26). As good as Flash-Lite, and it spares the 500 daily calls of Flash-Lite that ran out on 2026-12-25. The numbers: M103. `labpilot/api/decision_reranker.py` |
| **D224** | **A chat question gets only the paragraph of its own situation** (2026-12-26). Six situations: a false claim inside the question, a file that nobody gave, an unclear wish, a thing that nobody knows, a matter of taste, an answer that may have changed. A normal question gets none of them, so LabPilot does not become an assistant that always asks back. The numbers: M104. `labpilot/api/chat_situation.py` |
| **D225** | **A proven finding cannot get lost in the answer** (2026-12-26). When the answer leaves out a proven finding of this question, code adds it, at most four. The numbers: M105. `labpilot/api/left_out.py` |
| **D226** | **Settings that differ and that code itself read become findings** (2026-12-26). Code reads `lr = 0.1`, `config.lr = 0.1`, `SGD(lr=0.1)`, dictionaries and options with two names. An option against a default value is only "probable", because the caller may change it. The model's reading of the settings stays, because it alone found 20 causes. The numbers: M106. `labpilot/api/tools/settings_by_code.py` |
| **D227** | **A suspected bug that misreads the code never reaches the judges** (2026-12-26). One small question to Decision 2: "does the code really do this?". It throws out, it never proves. The numbers: M107. `labpilot/api/tools/screen_suspects.py` |
| **D228** | **A quick model rescues a call that runs out of time** (2026-12-26). 10 to 20 seconds before the end of a call, a model that was measured as quick on this task starts beside the slow ones. The second judge is never rescued by the model of the first one, because two votes of one model are one vote. `labpilot/llm/_race.py` |
| **D229** | **The answer reads its findings in two lists: PROVEN and ONLY PROBABLE** (2026-12-26). The list says how a point may be told. The numbers: M108. `labpilot/api/finding_lines.py` |
| **D230** | **A later question that stands alone needs no rewrite** (2026-12-26). "And the timeout?" points back to the chat; "Is there a bug in my parser?" does not. A decision model says which one it is. The numbers: M109. `labpilot/api/clearing.py` |
| **D231** | **A decision model scores every function of a big work** (2026-12-26; it changes D172). The best functions that fit are opened. The normal model, which chose from a list of names, is only the second road. The numbers: M110. `labpilot/api/best_places.py` |
| **D232** | **A turn of the agent begins only when something is open** (2026-12-26; it adds to D179): a check did not work, or part of a big work was read and nothing in it matters. The numbers: M112. A check that did not work may start once more. `labpilot/agent/stop_rules.py` |
| **D233** | **One routing for the decision models** (2026-12-26; it changes D197). `labpilot/llm/decisions/decision_jobs.jsonl` has one line for each model on each small job: the order, the chance from which its answer counts, the number of the wording, and how good it was. No step has its own list any more. A model that the weekly job marked as dead is not asked, and a text that is too long for a model is not sent to it (clef cuts it without an error). **The free limits:** Cloudflare's 10,000 "neurons" a day and the 300 credits a month of Jev are counted in the table `free_use`, so a restart does not forget them. The decision models take at most 40% and 50% of them; the rest is for the writers, the embedder and the reranker. After this update run `python -m scripts.setup.setup_checkpoints` once: it adds the table. |
| **D234** | **The weekly job checks who is good at which small job** (2026-12-26; it builds D220). `scripts/routing/job_check.py` asks each working decision model 171 small questions with known answers, for five jobs. A model moves before another one only when it is 8 points better, because one example is already 2 to 4 points. A working model that is as good as the first one gets the last place. A person deletes a line to refuse it. |
| **D235** | **The answer reads small works whole, and up to 30,000 tokens of a big one** (2026-12-26; it changes D174, which gave it only the places behind the findings, 14,000 tokens). The findings come first, then the open places, the best one first. The numbers: M111 and M116. `labpilot/api/answering.py` |

## The step tests

| # | result |
|---|---|
| **M102** | **The gate** (108 pairs: every real pair of the development cases, and A of one case with B of another; labels checked by hand; one run, cutoff 0.5, the first 60 words of both summaries). Right: Decision 2 108, Decision 1 107, clef-2 107, clef and clef-flash 105. 0.4 s, against 3 to 15 s with a normal model. |
| **M103** | **Which piece answers the question?** (144 questions with known lines, 18 projects, one run.) The right piece stands first: the search alone 0.56, Flash-Lite 0.73 (134 questions), **Decision 2 0.74** (137), Decision 1 0.73 (140), clef-flash 0.59. Among the first 8: 0.93, then 0.98, 0.98, 0.96 and 0.88. clef-2 (0.67) and Jev (0.53) had only 15 questions, so these two numbers say little. About 1.8 s for 20 pieces. |
| **M104** | **The six situations of a chat question** (72 examples written for this test, no test case among them). The cutoffs were chosen on one half. On the other half 25 to 31 of 31 were right for each situation, and no normal question got a wrong paragraph. The mistakes are real overlaps, for example "taste" and "unclear". |
| **M105** | **Where do causes get lost?** (82 causes of the keys, saved runs of 2026-12-25.) In the notes and in the answer 41; in the notes but lost in the answer 5; only in the answer 17; nowhere 19. |
| **M106** | **Who finds a cause in code against code?** (99 facts, 12 saved comparisons.) The model's reading of the settings 58, its reading of the behaviour 47, the table made by code 27. Only by code 5, only by the reading of the settings 20. |
| **M107** | **Can a decision model judge a suspected bug?** (44 suspects with a proven truth: 30 true, 14 false; one run.) "Does the code really do this?", Decision 2, below 0.3 is thrown out: all 30 true ones stay, 10 of 14 false ones go. As a real judge ("is it a bug?") it kept only 22 of the 30 true ones, so it is **no** judge. |
| **M108** | **Two lists in the notes** (20 saved questions, 2 answers each for the old and the new instruction, written by Flash-Lite from the same notes and code). Causes named 78 of 126 (old 71), false claims 2 (old 6), probable points told as sure 18 of 72 (old 29). |
| **M109** | **Does a later question point back to the chat?** (112 questions in 28 chats, written for this test, one run.) Decision 1 at 0.25: none of the 56 that need the chat was missed, 4 of the others got a needless rewrite. Decision 2 at 0.3: none missed, 15 needless. |
| **M110** | **Which functions of a big work first?** (75 facts of the keys on 24 big sides; is the function with the quoted line opened?) Files in their order 21 of 75. Decision 2 with the first 300 characters of each function: 63 of 75 in 12,000 tokens, 68 in 20,000, 71 in 30,000, **all 75 in 45,000**. With 150 characters 62. Decision 1 only 28 of 41, so it is no second model here. Against the old way on saved runs (252 facts, the same few questions many times): 219, the old way 186. |
| **M111** | **Should the answer read all the code of small works?** (10 questions, 2 answers each, Flash-Lite, the same notes.) The parts behind the findings 18 of 26 facts, all the code 19 of 26, all the code **without** notes 16 of 26 and one false claim. So the notes help. |
| **M112** | **What do the agent's own turns add?** (20 pairs of runs of the start version with the same first check, one run.) Facts with turns 30 of 46, without 31; false claims 2 and 1; seconds 198 and 150 (mean). |
| **M113** | **How much code may one comparison of a big pair read?** (13 questions, 50 facts, two readings each, Flash-Lite, one run; the pieces in the order of M110.) 12,000 tokens a side: 27 facts named. 24,000: 29. 40,000: 28. Two and three groups of 12,000: 27 and 28. All of them 7 to 8 seconds a call. So for this model the window is not the limit: it writes only one to three differences for each reading, whatever it reads. A strong model is not tested yet. |
| **M114** | **Does a question need the open files?** (56 questions about 14 invented works, written for this test, one run.) Decision 2 at 0.2: no needed file missed, 3 of 28 general questions open files for nothing; at 0.1: none missed, 5 needless. The real question that failed ("after an update of the library my chrF went from 0.55 to 55") had 0.17, so the limit is 0.1 now. Another wording was not better. |
| **M115** | **The first weekly check of the small jobs** (171 examples, one run). Decision 1 / Decision 2 / Jev: later question 96 / 86 / 98%, clear 79 / 86 / 89%, gate 96 / 100 / 100%, files needed 96 / 89 / 100%, chat situation 91 / 97 / 100%. The limits of Jev were chosen on the same examples, so its numbers are too good. Cloudflare gave no answer: its free day was used up. |
| **M116** | **How much code should the answer read in a big work?** (9 questions, 2 answers each, Flash-Lite, the same notes, one run.) 14,000 tokens: 35 of 68 facts; 30,000: 41; 60,000: 39 of 64. False claims 2, 2 and 1. Seconds 8, 8 and 10. The biggest gain was a question about reported results (0 and 4 of 4), because the lines with the numbers stood in the code that was not shown before. |

## What did not work

- A decision model as the judge of a bug (M107).
- Decision 1 for the choice of functions (M110).
- A second and a third group of code for the comparison of a big pair (M113).
- "One TLS connection after the other" in our measuring tools. It was meant to help the VPN and it made every step with many calls slower. **So the times of 2026-12-25 (M93 to M101) are partly too long.** A test on 2026-12-26 showed that 32 connections at the same moment all worked.
