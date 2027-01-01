# The redesign: one system with a real agent inside (2026-12-22)

[Docs home](../README.md)

*Agreed with the user on 2026-12-22 in one long talk: web research, reading of our code, and one decision at a time.
**BUILT on 2026-12-25** (branch `refactor/redesign`). This page is the design as it stands in the code; what
changed while it was built is in D201 to D212, and the numbers are on [42, the measurements](42-the-redesign-measured.md). **What the optimization
changed since 2026-12-26 is in D221 to D264 on [44, the optimization measured](44-the-optimization-measured.md), and the loop of today stands on [45, the loop and its three modes](45-the-loop-and-its-modes.md)**; a row here that is changed names its new row. The
reasons (the judgment, V38 to V42) stay on [40, the system design](40-the-system-design.md). A number marked "a guess" is
not measured yet.*

## Why, in short

- **The parts lost their meaning.** RAG was made to point every step at the code that matters, but only the answer reads
  what it finds. The planner writes a file beside each query and the search ignores it. The comparison passes on a
  sentence without its code. The bug hunt never sees the question. Big pairs made this visible.
- **Too many tokens.** The idea of the redesign started here: the router's (at most) 6 files a side, sent whole, are
  about 31,000 tokens (M87). The user's idea: choose files, then search INSIDE them and keep only the best chunks.
- **It is not an agent.** What the system finds never changes what it does next (V42). The user's rule: **the redesign
  and the agent are ONE piece of work**, because an agent changes the meaning of every tool.

## The flow (D171)

```
UPLOAD    summaries and part summaries; claims when A is a paper          (as today)
   |
1 CLEAR?  a decision model reads the USER'S words: is the question clear? (a later question of a chat: does it point back?)
   |        no or unsure -> the rewrite C12 (D168) writes a clear question
   |        yes          -> the words stay as they are
2 DECIDE  a decision model reads the CLEAR question:
   |        files needed?  A, B or both?  what does the user want?  can saved results answer it?
   |        no files needed      -> chat answer
   |        saved results enough -> 6
3 GATE    do A and B belong together? (only for a question about both; saved for the pair)
   |        a decision model says yes; its "no" must be confirmed by a normal model
   |
4 START   made by code: file maps, settings that differ, one-side lists, copy check, "already found"
   |        a big work: a decision model gives every function a chance, the best ones that fit are opened
   |
5 CHECK   the first check always runs: compare, bug check or read
   |        Quick, or the answer can read the whole work for an explanation or a fact? -> the last check, then 6
   |
  LOOP    think (plan jobs) -> act (readers do them) -> notes -> again; code decides the end (page 45)
   |      then a last check of the main findings
6 ANSWER  the shape for this situation, from the notes (proven, only probable) and the real code
   |
7 SAVE    notes in the chat; differences and bugs for every chat with these files
```

**ReAct** = "reason + act": the model thinks, does one or a few actions, reads the result, and thinks again. It replaced
plan-and-execute (one plan, made before any code was seen). Since 2026-12-31 one model plans and several readers act (D265).

**Where it is in the code:** `labpilot/agent/graph.py` connects the steps, and every step is one file beside it (`clear`,
`decide`, `gate`, `start`, `choose`, `first_check`, `full_check`, `think`, `act`, `prove`, `respond`, `remember`); `route.py` holds the
choices between them. The tools without a model are in `agent/tools/`, those that call one in `api/tools/`. The functions
that need a model or the database are handed in by `api/asking.py` (`Parts`).

**The same flow in every situation**

| situation | what changes |
|---|---|
| chat, or files exist but are not needed | no loop, a direct answer |
| only B | no compare |
| only A | no compare and no bug check: A is trusted and explained (D106) |
| A and B, the question is about one side | only the tools for that side |
| A is a paper, B is code | compare works on the claims and the code |
| small pair (both works together at most 30,000 tokens, D205) | nothing to choose: compare reads all the code, and the answer too |
| big pair | the best functions of each side (D231, D245): up to 30,000 tokens a side for the quick reader, the best 12,000 for a strong one; two strong models on two accounts stand ready (D247, D249, D253) |
| one small file | read whole |
| files of B that are copies of A | code already gives the changed places |
| "find ALL bugs", "list EVERY difference" | the full check: code goes over all the files (D178) |
| follow-up | the notes of the chat when they are enough; else the whole way again, with what earlier questions found |

This keeps V41 (one flow for every size): "read it whole" is now one way to fill the pack, not a separate path.

## Decisions

| # | decision |
|---|---|
| **D168** | **The rewrite of an unclear question is C12** (2026-12-20). One call reads the summaries, the names in the files, the match table and the chat, and writes ONE short clear question. A clear question comes back unchanged; `ask` (a question to the person) is only an offer (V33). Its known errors H1 to H3 (M78) are accepted. In the code: `prompts/clear.py`. First wording → [39](../archive/step2/39-slice-12-what-is-left.md#decisions) |
| **D169** | (CHANGED by D172) The router chooses the files. Its method stayed, as the first turn of the agent |
| **D170** | (The loop inside: changed by D265.) **The investigation is a ReAct loop inside a small fixed workflow.** Fixed: the steps before and after. Free: what the agent opens, compares and checks, and when it says it is done. This is how V42 is met. The candidates A1, A2, A3, A4 and A7 of page 40 became this one loop; A5 (replan once) is not needed, because every turn can change direction; A6 (ask the user) stays rare (V33) |
| **D171** | **The order of the steps** is the flow above. "Is it clear?" is asked about the user's own words; everything else is asked about the CLEAR question. DECIDE is the only owner of the side and of what the user wants (the cause, all bugs or differences, an explanation, an analysis of results, one small check). When it is unsure: rewrite; both sides; all the tools that fit the files; run the agent. A safe default replaces today's default plan: the user's own words, both sides, files needed |
| **D172** | **The planner goes away, and every job it has today gets an owner** (table below). **The router is no longer a separate call: it becomes the agent's first turn, with the router's method** (this changes D169, which stays true in one point: the planner does not choose the files). **Changed by D231:** a decision model scores the functions first, and this first turn is only the second road (`api/choosing.py`) |
| **D173** | (Who may start which tool: changed by D268.) **Seven tools, no more** (table below), because a small model chooses badly from many tools. The model returns one structured answer with its guesses and its next actions (as SHERLOC does), not the provider's own multi-tool calling: Gemini needs its hidden "thought signature" sent back on every turn, our routes may change model in the middle of a run, and our client sends one text |
| **D174** | **One evidence pack with three parts** (below). **On a big pair, chosen files are never sent whole.** This replaces "the chosen parts whole when they fit" of page 40 (flow step 5, judgment 7). **Changed by D235:** the answer reads small works whole and up to 30,000 tokens of a big one |
| **D175** | **Links instead of added code.** Under each chunk, code writes a short list: the VALUE of a config or setting it uses, and only the name and place of the functions, classes, parent class and callers. It starts from a chunk, not from a file, and includes configs (they were in no earlier design). A link that code cannot follow is written as "not found". This replaces +S (up to 8,000 tokens of definitions a side, V34). `ast` for Python; for other languages text search first; tree-sitter only if real pairs need it |
| **D176** | **The copy check runs for each FILE, by code, before the loop** (changes D147): identical, changed (the list of changed places), or new. No separate path, and no "how much is a copy" threshold for the pair. Only when both sides are code |
| **D177** | **Three memories** (below): the question, the chat, the files. Facts are shared by all chats with the same files; the cause is a conclusion and stays in its own chat. The agent does NOT run on every question |
| **D178** | **The full check.** Only when the user asks for everything. Code, not the agent, makes small groups of files and runs the same bug check or compare on each, once; identical files are skipped; the result is saved. If the work is too big for the quota, the most important files come first and the answer says what was not checked. A normal answer never says "these are all the bugs" |
| **D179** | **Stopping.** The agent says it is done, and code checks the hard rules: the proof is really in the pack; the first round has run, for one work as well as for two (table below; a question about both sides has at least one comparison, and a saved one of the same parts counts); the same action is never run twice. Limits: 8 turns and a time limit (guesses). At a limit, or when a model fails in the middle, it answers with what it has. **No cause found** is a valid answer: what was checked, what was rejected, what was not checked. **Changed by D221 and D232:** one clock for the whole question, and no turn when nothing is open. **Since D267** code alone decides the end, with the limits of each mode |
| **D180** | **Each situation has its own answer shape and prompt** (below). A "why" answer on A and B ends with the NEXT EXPERIMENT: one change, everything else the same. LabPilot never runs the user's code, so that experiment is the only real proof of a cause. The separate safety comparison (step 8 of page 40) is removed |
| **D181** | **A tool "analyze results"** (below). It opens D108 again in a new form: a tool that is called when the question needs it, not a node that always runs. The lesson of D108 stays: look at several kinds of pairs before writing it |
| **D182** | **Gemini Decision 1 and 2 are used now, in this redesign** (the user). They are the first choice for a job whose answer is a fixed list; a normal model does the job when they are unsure or fail. The jobs are listed below. Jev stayed in slice 14 until D219; its question types are the same (`noul`, `choice`, `score`), so one small client can serve all three |
| **D183** | **Speed counts as much as accuracy.** For every job: code first, then a decision model, then a fast model, and a strong model only where a test shows it is needed. The start for each job: Flash-Lite for the rewrite, the agent's turns, compare and the answer (12 to 16 s a comparison call, M84); a strong model for the bug check, at most 1 or 2 a question, at the same time. A strong model writes the answer only if a test shows it is clearly better. Actions that do not depend on each other run at the same time, and the first turn chooses the files AND writes the searches. Saved results are used first |
| **D184** | **The routes follow the design:** new tasks (`investigate`, `bug_check`, the decision jobs), a changed `compare`, and the tasks nobody uses any more are removed from `TASKS`. Old results in `accuracy.py` stay only for tasks that do not change. `ratings.py` needs one new fact: can this model work in a loop. The keys, limits, race and health memory do not change |
| **D201** | **Every step reads the REAL files, not the chunks (2026-12-25).** The upload also stores the whole text of each file (table `files`, `store/files.py`). The files were put together again from the search chunks before, and two things were wrong there: a chunk loses the spaces before its first line, so about half of the Python files of a big pair did not parse (no functions, no links, no table of settings), and a piece that stands in two files is stored once, so one work missed 23% of its lines. A model reported the lost spaces as a bug. The chunks are for the search; the summary and the claims of the upload still read them too ([below](#where-the-code-is-not-as-planned)). A work that was stored before is still put together from its chunks, with the spaces repaired (146 of 147 files parse), its missing lines are counted and the answer says so; uploading it again repairs it. What was found in such a work is not saved |
| **D202** | (In Quick and in the full check; what is proven after a loop: D270.) **Two judges from two different models, and they see the reason (2026-12-25).** Two votes of one model were equal in 17 of 17 cases, also when both were wrong. So the second vote takes the same route with the leading model at its end (`api/chains.two_voices`). The judge reads the suspicious code AND the functions it uses, works one small example by hand before its verdict, and may not call something real because of what it remembers about a library. Real for both: proven. Real for one, false for the other: dropped (M95) |
| **D203** | (Changed by D231: this is the second road now, when no decision model answers.) **What a big pair opens (2026-12-25; changes "chosen files are never sent whole" of D174 into a limit).** The places that the agent names, then a file or class that the PERSON names ("my PPO" opens `ppo.py`), then the 8 best pieces that the search finds inside those files, ordered by a reranker (26 instead of 23 of 39 key lines, 2 s more). A chosen file of at most 5,000 tokens is read as it is; a bigger one only says where to search; a place that is too big is opened from the inside. **One side of a comparison never costs more than 12,000 tokens (30,000 for the quick reader since D249).** The reason: nine fragments of two small scripts cost more than both files and did not hold the function with the loss (4, then 6 of 6 causes on F1-dqn, Flash-Lite, 1 run each) |
| **D204** | **The decision models in use (2026-12-25, D182 done).** "Is it clear?": Decision 2 from 0.7 on, then Decision 1 from 0.6 on; when none answers, the rewrite runs. "What does it need?" (files, sides, the wish, everything, saved results enough): Decision 2, then clef-2 of Cloudflare, then Decision 1; when it is unsure or nobody answers, a normal model decides, and after that the safe default (read more, not less). Every call takes the next Google key; the client counts the 50,000 tokens a minute. (M93, M94). **Changed by D233:** the models, their order and their limits stand in one file, and the gate has a decision model too (D222) |
| **D219** | **There is no slice 14 any more: its work is part of the optimization** (the user, 2026-12-26; it changes D73 and D182). Every small job is tried in this order: code, then a decision model, then a normal model. All decision models may compete for a job: Gemini Decision 1 and 2, the clef models, and Jev. When we know who is good at what, they get one routing, like the normal models. First every step of the agent and the app is looked at, without prejudice → [the plan](43-the-optimization-plan.md#code-and-decision-models-before-a-normal-model) |
| **D205** | **The limits (2026-12-25, guesses unless a number stands beside them).** Read whole: both works together at most 30,000 tokens. The loop: 8 turns, 3 actions a turn (its 150 s became one clock for the whole question, D221; the limits of each mode today: D266). The code a turn reads: 12,000 tokens (a reader today: 60,000 for both sides); the answer: 30,000 (14,000 until D235). A bug check: 20,000; its judges: 16,000. The full check: groups of 12,000 tokens, at most 8 of them, 4 checks at a time, tests and examples last. All in the file of their step |
| **D206** | **A changed copy is compared in small groups (2026-12-25).** A model lists 4 or 5 differences a call, however much it reads. Code knows which changed place of A belongs to which one of B, so it makes up to 4 comparisons of the same total size: 11 findings instead of 6 and 8 of 8 causes on S2 (Flash-Lite, 1 run) |
| **D207** | **What an answer cites (2026-12-25).** The real files cut into parts of about 700 tokens, at the start of functions. Code repairs the FORM of a citation (the line in backticks, two in one bracket, a wrong part number when only one part holds the line); it never changes the line, and a line that is nowhere stays wrong and is counted |
| **D208** | (GONE with the guesses, D265; the rule for a repeated finding stayed) **A guess ends with an answer (2026-12-25).** In 7 of 64 turns the agent left out a guess of the turn before, and it was gone. Code keeps it open until a turn settles it (at most 8). The same rule for findings: a repeated finding brings the effect that the first one did not name |
| **D209** | **Suspects are judged in groups of at most 6 (2026-12-25).** "Find ALL bugs" gave 18 suspects to one judge call; both judges ran out of time and all were lost. The groups run at the same time. A group that no judge answered is told as not checked, and one judge alone proves nothing: such a finding is "probable" |
| **D210** | **The notes of a chat belong to their files (2026-12-25).** When the person sends another file in the same chat, the notes about the old one never answer a question ("is it fixed now?"); code compares the ids of the works, and writes them down where the notes are made (since the review, 2026-12-25: a chat question beside a new file had given it the old notes). The same reason stands behind the version in the key of a saved check: what an older wording found is not read any more |
| **D211** | **The settings that differ are shown with their real lines (2026-12-25).** A comparison may only report what it can quote. The values of a training script stand in a long list of options that is often not among the pieces, so code found "epochs 90 and 300" and no answer said it. Now the table carries the line of A and of B; the prompt says that these lines are true and asks for each one that can move the result, and code finds the place of the quoted line anywhere in the work |
| **D212** | **What code accepts as a proof (the review of 2026-12-25).** Every rule here was a bug that a test showed first. (1) A number that is cut is another number: the quote "gamma = 0.9" does not stand in "gamma = 0.99". A quote with less than two letters or digits proves nothing. (2) The same line on both sides does not prove a difference. (3) "B never does it" is proven only when the words stand in the side that does it, in no usual spelling in the other side, and no line of that side is missing. (4) One vote is never "proven", also for a small thing; a suspect that every judge skipped is told as not checked. (5) A check that read nothing has FAILED, it did not "find nothing". (6) The full check cuts a big file into parts and leaves out no line; what was not compared and findings without room are named. (7) A percent is never subtracted from a share. (8) When B left out a code file of A, the works are not "identical". The rules have a number in the key of a saved check (`RULES_VERSION`), so what an older rule called proven is not read any more |
| **D199** | **LabPilot is an honest investigator, not a machine that must find something** (the user, 2026-12-25; it stands above every other row, and where another row says less, this one wins). It says what is true, also when nothing is wrong. It may miss something; it may not invent something. "Nothing important found" is a full result of every tool, of the loop and of the answer. The right answer for each situation and what this means for the design are [below](#the-honest-investigator-d199) |
| **D200** | **The docs are revised, not only added to** (the user, 2026-12-25; changes "old text is corrected with a dated UPDATE note"). A page says what is true today, once. No fact may get lost: text that is taken out stands on another page or goes to `docs/archive/` with its date. The rule itself is in the repository's `CLAUDE.md`, "Docs rules" |

### The honest investigator (D199)

*The user, 2026-12-25: "finding fewer things that are real and important is better than a long list with invented ones."*

| situation | the right answer |
|---|---|
| one file, no real bug | "I found no real bug", then what was checked and what could not be checked |
| two files that do the same, or give the same results | say that first; the small differences do not matter here, in one short line or not at all |
| one big cause and some small differences | the big cause first, with its proof and how it changes the result; the small ones short, marked as small |
| the results are the same, but a real hidden bug is there | both: the results are the same, AND this is wrong, and why the results do not show it |
| the code runs, but the idea is wrong | the hardest and most valuable kind: a wrong algorithm, a wrong concept, a logic fault, a wrong way of measuring. The check looks for these first. Example: mean and std for the normalization are calculated on all data, also on the test data |
| the question contains something that is not true ("why is B worse?", but the numbers say it is not) | say that first, with the numbers, and do not explain a problem that does not exist |
| no proof in the files | "I am not sure" or "not found": what was checked, what is missing. Never a probable-sounding reason as a fact |
| "list EVERY difference" or "find ALL bugs" | the whole list, small ones too, but sorted and marked as small |
| a simple question, an explanation, chat | a direct answer. No list of bugs that nobody asked for |

What this means for the design:

- **An empty list is a good result.** The first round must RUN (D179); it does not have to find something. No prompt asks for a number of
  findings, and no code treats an empty list as a failure or asks again until something comes.
- **Every finding says what it changes:** the place, what the code does there, and how that changes the result (changes it, may change it,
  changes nothing). Without a named effect it is small. "Changes nothing" is left out, except when the user asked for everything.
- **Wide search, strict judge.** A search step may collect suspects that are not sure. Only findings with a proof in the real code reach the
  answer. A suspect is never shown as a bug.
- **The answer says how sure it is:** proven in the code, probable, or not known. LabPilot does not run the code, so it never says that a run
  proved a cause.
- **Hidden causes need their own questions** in the prompts: what should this method compute, and does it? is data used twice? is the metric the
  right one? do the settings really take effect?
- **It is measured** on clean cases, where every finding is an invented one. A version that finds more but also invents more is not better.

### Where each job of the planner goes (D172)

| job today | new owner |
|---|---|
| `files`: does the question need files? | DECIDE |
| `about`: A, B or both? | DECIDE |
| `ask`: a question for the user | the rewrite C12 (its `ask` is an offer; it stays rare, V33) |
| `file`, choosing the files | the agent, first turn |
| `focus`: matching places of A and B, and what may differ | the agent, first turn: these are its first guesses |
| `queries` | the agent, when it needs a search |
| `steps`: comparison, bug hunt | the agent: they are its tools |
| `fresh`: one yes/no check | the agent: a normal question for the loop |
| what it READS: summaries, U2, match table, claims | the rewrite and the agent's first turn; the agent also gets the one-side lists (they helped the router, M45). Since D231 the first turn is the second road, so the claims of a paper are read almost only by the rewrite |
| its tested rules: follow the parent class; up to 3 parts for a vague question; look at settings AND behaviour | the agent's prompt |

### The tools (D173)

| tool | what it does | calls a model? | what exists |
|---|---|---|---|
| **read** | a function, a class or some lines; a whole file only when it is small | no | files are rebuilt by `side_files` |
| **text search** | every place with an exact text (grep-like), on the WHOLE side; a cap on places a file and on files (SHERLOC: 3 and 5), and it says how many are not shown | no | missing; in Python on the rebuilt files, no SQL needed |
| **follow links** | what a piece uses, who uses it, configs | no | `retrieval/slices.py` starts from a file: change it |
| **search by meaning** | our RAG: embeddings + BM25 + fusion, INSIDE the chosen files, or the whole side | the embedder, and a reranker when many chunks are left | the search has no file filter yet |
| **compare** | one part of A with one part of B, or a claim with code; always both ways: what B does differently or leaves out, and what B does that A never says | yes | `prompts/compare.py`, `prompts/audit.py` (tested wording) |
| **bug check** | one function or file of B | yes, a strong model | `prompts/bugs.py`, the skeptic (tested wording) |
| **analyze results** | the REPORTED results of A and B | yes, checked by code | the "result" claims of a paper are stored and never used |

Compare and bug check are focused calls: one small job a call beat one big job (judgment 6 of page 40). Since D268 code starts them
and the results check; a reader can ask for the first four tools.

### The first round always runs (D179)

*Agreed with the user on 2026-12-22.* **Before the agent may stop, the main check for this question must have run at least
once: compare, bug check or read.** Code makes sure of it. A saved result of the same check on the same parts counts. After
this round the loop begins. The reason is M41 ([below](#a-warning-from-our-own-tests)): a free loop on a weak model looked at
the file names and stopped.

| situation | the first round |
|---|---|
| code and code | code gives the copied files and the settings that differ; choose files, search inside, **compare** |
| paper and code | choose the claims and the files, search inside, **compare the claims with the code** |
| only B, "is something wrong?" | choose files, search inside, **bug check** on the most important part |
| only B, any other question | choose files, search inside, **read** the functions that were found |
| only A | choose files, search inside, **read**; no bug check (D106) |
| two works, a question about one side | the row of that side |
| everything fits (small pair, small file) | nothing to choose or search: only the last step, on the whole code |
| chat, or saved results are enough | no first round |

### The evidence pack (D174)

| part | what it holds | when it leaves |
|---|---|---|
| **start** | the clear question, short summaries, the settings that differ, the copy check, the claims when A is a paper, "already found" (kept short, also after a full check). The big file maps only in the FIRST turn (up to about 24,000 tokens, like today's planner) | never; it must be short |
| **notes** | what was found, with its place and how many readers named it; lines that are right; the jobs and their state; what is missing in the files | never; it is small |
| **open code** | for a reader the code of its job, for the answer the places behind the findings | with its job |

- **A chunk FINDS a place; compare reads the whole function or class.** False claims come mostly from code that was not
  sent (M86).
- **"A does not do X" becomes a note only after code searched all of A for it.**
- **The model never writes a line number.** Every piece has an id; code adds the file and the lines.
- "Already compared" names the function, not only the file.
- The answer opens the places of the supported notes again and reads the real code, so a wrong note can be seen.
- The files of a question are loaded from the database once and kept OUTSIDE the LangGraph state (the state is saved
  with the chat, and a side may be up to 20 MB).
- The proof keeps its chunk ids, so the page can still resolve the citations.

**The size.** Small pair: 33,200 tokens in ONE call (compare), then small calls with the findings and the code around
them. No prompt adds two calls together. Big pair: search may bring many candidates, about 10 to 20 chunks stay (a chunk
is about 340 tokens on average, 510 at most). A limit of about 12,000 tokens a turn after the first one is a guess.

### The three memories (D177)

| memory | lives | what it holds |
|---|---|---|
| working | one question | the evidence pack |
| chat | one chat | the clear questions, the last answer, the notes. NOT the code chunks and NOT the full prompt (today a chat on the search path saves about 150 KB) |
| files | every chat with these files | summaries, claims, the gate's verdict, extracted results, every difference and bug that was found, each saved under the exact parts it was read from, and the focus the call was given |

- Every question starts with a short list made by code: "already found" and "already compared". So the agent never does
  the same work twice, and the list grows with every question.
- A result with failed calls is never saved (this closes S12-18).

### The answer shapes (D180)

| situation | the answer | next experiment? |
|---|---|---|
| chat | short and direct | no |
| only A | an explanation with its places in A, no bugs | no |
| only B | how it works, its bugs, or its results: what was asked | only when the user asks what to improve |
| A and B, "why?" | the cause and its proof, how it changes the result (difference, then what it changes, then the result), other differences, what was not checked | **yes** |

| the user wants | shape |
|---|---|
| all bugs, all differences | a list or a table, the most important first |
| an explanation | text, step by step |
| an analysis of results | a table of numbers, then what they mean |
| one small check | yes or no first, then the proof |

Four main prompts (they exist: `CHAT`, `ONE_FILE`, `REFERENCE`, `TWO_FILES`) and a small part that changes with what the
user wants; not one prompt for each combination. **Tables:** the answer may use Markdown tables. Code makes the tables of
settings and numbers, the model may write other small ones, and a cause is always explained in sentences. How the page
shows a table is Step 3 work.

### Analyze results (D181)

- **Sources:** a paper (PDF, DOCX), a README or other docs, the text outputs of a notebook, from A and from B. Not raw
  code: it holds settings, not results, so the tool says "no results found here". No `.csv` files.
- **How:** a model extracts the number and its exact sentence; code checks that the number is really in that text and does
  every calculation. Each result keeps its metric, dataset, split and source, or "not stated".
- **For a report on one work** the numbers are used freely (best epoch, the gap between train and validation).
- **For a comparison, very carefully:** numbers say WHAT went wrong, never why. Two numbers are subtracted only when they
  were measured in the same way.
- Weak point: `pypdf` can mix up the rows of a table. Plots are Step 3. It is built as the LAST tool.

### The jobs of the decision models (D182)

A decision model writes no text: it gives a probability for each answer of a fixed list. Free: 200 calls a minute,
**50,000 input tokens a minute**, 10,000 calls a day, for each project
([limits](https://aistudio.google.com/docs/rate-limits)). So they fit small inputs. The client is `labpilot/llm/decisions/` (D197), the walk over models and keys is its
`walk.py`, and D204 says which model does which job.

| | job |
|---|---|
| built (D204) | is it clear? files needed? A, B or both? what does the user want? everything? can saved results answer it? |
| built since (D222 to D233) | do A and B belong together? the order of the search results (a); which functions first (b); does a later question point back? which situation is a chat question in? does a suspected bug misread the code? is a proven finding missing in the answer? which setting matters? |
| not needed any more | (d) and (h), a second opinion on stopping: code decides it (D232). (g) the agent's turn as a choice from a list: turns are rare now, and they added nothing (M112). Does a quoted line support its sentence? Only 2 to 4 of 360 did not (M118) |
| not measured | (c) were two results measured in the same way; (e) does this code match this claim (Jev: 27 to 29 of 32 in the pilot M15); (f) are two findings the same (code compares the words and the quoted lines) |

What we know: "is it clear?" Decision 1 right 155 and 154 of about 163 at 0.5, Decision 2 best at another cutoff, 0.78 (M61);
what the user wants 104 of 118 (M57); as a JUDGE of rewrites 20 to 32 false alarms (M56, M61). Google's guide says they
are a poor fit for reasoning in several steps. **They need their own way of asking, different from a normal prompt; the
advice to start with stands on [the plan](43-the-optimization-plan.md#code-and-decision-models-before-a-normal-model), and what is right for us is measured**.

## A warning from our own tests

| test | what it says for this design |
|---|---|
| M41 ([36](36-slice-12-second-look.md)), an agent loop we already tried (`agent_loop.py`, 2026-12-04; vague task, 1 run a cell) | Flash-Lite found 0 of 9 (R3), 5 of 11 (R1) and 0 of 19 (M1); it stopped after 3 to 6 calls with "they are different libraries", and a forced minimum of reads did not help. Gemini 4 Hydrogen found 9 of 9 and DeepSeek V4 Flash 5 of 9, with little noise. **The model was the big factor.** That loop had no summaries, no match table, no first comparison and no list of guesses, so it is a warning, not a verdict |
| **So the first round is not free** | the first round of D179 always runs, for one work as well as for two, and the loop may only ADD to it. The agent can then never do less than the fixed way |
| R21 ([26](../archive/step2/26-slice-7-built.md)) | on a small pair one plain call found 30 of 39 in 36 s; with claims and scan 26 to 29 in 181 to 244 s. M89 (75 against 143) points the other way but mixes small and big pairs. So "compare helps a small pair" is NOT proven |
| M84 ([38](38-slice-12-vague-to-clear-study.md)) | two focused comparison calls (settings / behaviour) found 86 against 67.5 of 172, with more thinking 101, and read the code twice |
| M40 ([36](36-slice-12-second-look.md)) | Flash-Lite found 0 of 24 planted bugs. DeepSeek takes 60 to 75 s a call whatever the size, so 8 turns on it would be about 8 minutes. One call on 5 to 21K tokens found about 70% of the key bugs, big B about 20% |

## What others do (web and GitHub, 2026-12-22)

Numbers are the authors' own. Long papers were partly read through a summary; what was read in full is marked.

| source | what we take |
|---|---|
| [Anthropic, Building effective agents](https://www.anthropic.com/engineering/building-effective-agents), [LangGraph docs](https://docs.langchain.com/oss/python/langgraph/workflows-agents) | the definition: in a workflow code fixes the path, in an agent the model directs its own steps |
| [SHERLOC](https://arxiv.org/abs/2606.24820) (NVIDIA; its prompt and tools read in [the code](https://github.com/NVIDIA-NeMo/Skills/tree/main/recipes/sherloc), Apache-2.0) | one loop, 4 tools (read, text search, imports, file tree), no file sent at the start, at most 20 turns, about 5 used (7 with a 30B model). It warns on repeated calls, forces an answer at the limit, and repairs badly written calls. Without thinking its 30B model fell from about 75% to 10% |
| [Simple harnesses for root causes](https://arxiv.org/abs/2610.35767) (server failures, not code) | simple loops right in 65 to 77%, hand-made agents 16 to 53%; a fixed evidence package lost to a loop |
| [Dude](https://arxiv.org/abs/2609.03416) ([code](https://github.com/VinnyLiu0817/Dude), no licence file), paper against code | check BOTH directions; notes hold places, not code; remember what was searched; drop trivial findings. Recall 59% to 80% |
| [CogniGent](https://arxiv.org/abs/2601.12522), bug search, on LangGraph | bring 100 pieces, keep about 10, write a guess for each, investigate only the good ones |
| [AuditOwl](https://github.com/anonym0wl/AuditOwl), paper against code (method read in full) | every finding has an exact quote and a place; its second check by another agent changed only 3 of 606 findings, so such a step is optional |
| [KernelPath](https://aclanthology.org/2026.emnlp-main.2201/) (results read in full) | a likely place is not a cause. On 30 cases, concrete facts about the state raised accuracy from about 20% to 90%. A hint pulled the agent to the wrong place in 20 of 20 cases: our match table is a list of guesses, never of causes |
| [Embeddings vs. grep](https://arxiv.org/abs/2611.20455) | inside an agent the search tool changed little, the model a lot; as plain search, embeddings + BM25 together were best |
| [Google's LangGraph example](https://github.com/google-gemini/gemini-fullstack-langgraph-quickstart) (code read) | after each round: "enough?" or the next searches, run at the same time, with a maximum of rounds, as a structured answer |
| [Anthropic, context engineering](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents), [evals](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents) | the smallest useful context, notes outside it, old results removed; grade the result and not the path, 20 to 50 tasks, also cases where the agent should NOT act, read the transcripts |

No project was found that does exactly our job: two code bases with different results.

## How it is built and improved

**Branch:** `refactor/redesign`, one pull request at the end. The model update came first ([D185](../step3/daily-chain-update.md));
the weekly smoke test has its new form ([D186](../development/ci-and-smoke-tests.md)). The first rows of the new tasks in
`accuracy.py` come from `scripts/routing/bench_tasks.py` (each model alone, real prompts, M97); the big test of all models
is slice 13.

**What went away** (its tested wording was reused): the planner and its schema, `fresh`, the finder paths (audit, scan,
the 2K trace pieces, the checklists), the choices that read the plan, +S as added code, the router as a separate call, the
map of the headers, and the old bench scripts of those tasks.

**What stayed:** upload, summaries, claims, U2, the match table, the rewrite C12 (now `prompts/clear.py`), the search,
the reranker, the model client with its routes, the chat saver.

**The improvement cycle** (the user's, used on 2026-12-06): (1) research how professionals fix this kind of failure; (2) error
analysis: read every miss on the DEVELOPMENT pairs; (3) group the misses into GENERAL kinds and design general fixes, at low
cost; (4) build the new version and compare it on the development pairs; (5) at the end, run only the winners ONCE on the
held-out pairs, without looking at their failures before. Never write a prompt from an answer key. Since 2026-12-25 step (5) runs on a closed group,
after each round ([D215](../development/test-cases.md#decisions)).

**Prompt and context engineering matter most** (the user's experience in this project). Start from the wording we already
measured (C12, compare v2 and K2T, the audit, the hunt questions, the planner's rules, the four answer prompts), then look
for good templates, then measure.

## What was to be measured

| question | answer |
|---|---|
| a small pair: one single call against the new flow | M98 |
| which model runs the loop, and which one writes the answer | M97, more in slice 13 |
| does the agent ADD anything to its own first round? | M99: not measurably. The loop of today: in development yes (M152), on works that nobody had seen no (M154, M155) |
| compare as one call or as two focused calls | M84 (two); small groups for a copy: D206 |
| the decision models: the first jobs | M93, M94; the jobs (a) to (g) above are open |
| the sizes: turns, tokens, groups | D203 is measured on one pair; the rest of D205 are guesses |
| does the bug check still need the checklist and the skeptic? | the checklist is gone; the judge is needed: without a good one three false bugs reached an answer (M95, M96) |

## Where the code is not as planned

*The review of 2026-12-25 compared this page with the code, row by row. Nothing here is a bug that gives a wrong answer; each one is a decision for the next step ([43](43-the-optimization-plan.md)).*

| row | planned | in the code |
|---|---|---|
| D177 | the extracted results are saved for the files | only comparisons and bug checks are saved; the results are read again for each question |
| D177 | a question starts with "already compared" | it starts with "already found" (15 findings); a comparison that found nothing is saved, but the agent does not see it |
| D171 | saved results can answer a question | only the notes of the same chat can; another chat uses them as a start |
| D178 | the most important files first | tests, examples and docs last, the others in the order of their paths. With a big A, each group of B meets only the files of A with similar names |
| D179 | a paper: choose the claims, compare the claims with the code | the comparison reads the text of the paper itself; the claims stand in the file map, for the choice of places |
| D173 | the search uses a reranker when many chunks are left | only in the first turn, not in the searches that the agent starts |
| D180 | code makes the tables | code gives the values and their lines, the model writes the table |
| D183 | Flash-Lite for the turns, the comparison and the answer | the routes put DeepSeek V4.1 Flash and MiniMax M3.1 Flash first (M97): better, and slower |
| D184 | `ratings.py` says if a model can work in a loop | not there. The steps of the loop have routes under their own names, and borrow the order of an older task until they are measured (D276) |
| D201 | every step reads the real files | the summary and the claims read the chunks, where a piece that stands in two files is there once |

## Facts found in the code on 2026-12-22 (the code before the redesign)

| # | fact | where |
|---|---|---|
| 1 | On a pair that fits whole, the comparison does not run: only the bug hunt and the `fresh` check may. So "one question reads the code three times" is true for big pairs only | `agent/choices.py` (`after_search`) |
| 2 | The search ignores the file the planner wrote beside a query, and no search can be limited to some files | `api/searching.py`, `store/keyword.py`, `store/vector_search.py` |
| 3 | The comparison's findings carry no code (`evidence` is empty), so the answer gets a sentence and may never see its code | `api/difference_compare.py` |
| 4 | `ask_tool` OFFERS one tool; nothing forces the model to use it. A wrong answer goes to the next model | `api/tool_calls.py`, `llm/gemini.py` (page 40 says "forced") |
| 5 | +S follows functions and classes only: `from config import BATCH_SIZE` is skipped. The match table reads no YAML | `retrieval/slices.py`, `prompts/_code_facts.py` |
| 6 | The reranker takes at most 50 documents, and 20 a side are sent to it | `rerank/`, `api/searching.py` |
| 7 | Several steps load the same files from the database again in one question | `side_files`, `read_parts` |
