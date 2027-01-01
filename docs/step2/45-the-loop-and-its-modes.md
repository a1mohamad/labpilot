# The loop and its three modes (built on 2026-12-31)

[Docs home](../README.md)

*This page is the agent between "the files are chosen" and "the answer is written", as it is in the code. The steps before and after it stand on
[41, the redesign](41-the-redesign.md), all numbers on [44, the optimization measured](44-the-optimization-measured.md) (M150 to M159).*

**What was measured, in one look** (one run each, main facts in the answers):

| questions | the agent before | Quick | Normal | Deep |
|---|---|---|---|---|
| 8 hard development questions, used for the repairs, of 13 (M152) | 7 | 7 | 9 | 10 |
| closed group 2, never seen, of 21 (M154) | 16 | 17 | 17 | 14 |
| five big works, never seen, of 9 (M155) | 6 | 6 | 7 | 5 |

No false claim on the works that nobody had seen. The loop found no more than Quick there, so this version is the **start** for the next work and not its end
([what is open](#what-is-open)).

## The rules it stands on

These are the rules on which the official guides (Anthropic, OpenAI, Google, LangGraph) and the agents whose code we read agree:

1. An agent is a model that uses tools in a loop. The next step follows from what the last one really showed.
2. The simplest form that does the job: one agent first.
3. A clear goal, and an end that can be checked. "I am done" is no proof; a list with nothing open is.
4. Few tools, each with one clear job.
5. The memory is a notebook outside the prompt. Each prompt is built new from it and holds only what this step needs.
6. What code can check is checked by code. A finding rests on a copied line.
7. Limits for turns and time. At a limit the agent hands in what it has and says what is missing.

**Where the sources differ: does a model or code lead the loop?** The strongest models do best without a frame, and the smaller ones of the same families do worse that way
([Freehand](https://arxiv.org/abs/2612.02442)). Our main model is a small one. So code holds the list, the order and the end, and the model decides what each step looks at.

## The flow

```
clear -> decide -> gate -> start -> choose -> FIRST LOOK -> think -> act -> think -> act ... -> prove -> respond
                                              Quick: ---------------------------------> prove -> respond
                                   in the background:  [ a strong model reads once ]
```

| step | it reads | it gives | when nobody answers |
|---|---|---|---|
| first look | the best code of each side | findings of the first check (D179) | the notes say so, and the loop plans anyway |
| **think** (`agent/think.py`, `api/planning.py`) | the question, the summaries, the list of parts with "read" or "not read", the notebook. No code | which findings explain the question, and the next jobs or none | code makes a job from the unread parts; the second time the loop ends |
| **act** (`agent/act.py`, `api/working.py`) | for each job its own code, up to 60,000 tokens for both sides | a report: findings, lines that are right, and what it still needs | the job is tried once more, then it is "not checked" |
| **prove** (`agent/prove.py`, `api/proving.py`) | the 6 main findings and the code around them, in a fresh prompt | real, small, not proven or wrong | the finding keeps its state |
| respond | the notebook in lists, and the code | the answer | the next model; at the end Flash-Lite gets its own 45 seconds |

**A job** follows one thing through the work ("follow one order from the basket to the bill") and says where to begin. It is an order to look, no question: a question is closed by any answer (M150).
Code closes a job when its reader reported and nothing that it asked for is still to be opened.

**Example, a real run** (a Java library, 202 seconds, Normal). The question: "the gradient is about 25000 and the right value is 1, why?" The first look finds that each evaluation also changes the saved
state. The planner makes 4 jobs, for example "follow the state from one call to the next". Three of the four readers report the same mistake. The next plan is empty, so the loop ends.

## The three modes (D266)

| | Quick | Normal | Deep |
|---|---|---|---|
| work | first look, last check | the same, and the loop | the same, and a longer loop |
| rounds of think and act, at most | 0 | 3 | 6 |
| new jobs in a round, at most | - | 4 | 5 |
| chosen code that must be read before the end | - | 30,000 tokens a side | 60,000 a side |
| ends after so many rounds without anything new | - | 1 | 2 |
| sentences of a paper that are checked one by one | in the first look | 8 | 24 |
| time until the answer must begin | 180 s | 330 s | 540 s |

All in `labpilot/agent/mode.py`. The start value is Normal. **In every mode there is no loop** for an explanation, a small check or a fact when the answer can read the whole work (up to 90,000 tokens).

## The end (D267)

Code decides it and always writes the reason:

1. **Nothing is open:** no new job, no open job, and the chosen code was read.
2. **A round brought nothing new:** no finding, and no code that was read for the first time.
3. **A limit** of rounds or time. Then the answer names what is still open.

The first round may not plan nothing. Before the end the planner looks back once: what explains the question, what is missing. When the question is about a file that no work has, the answer says it first.

## Decisions

| # | decision |
|---|---|
| **D265** | **One investigator with a notebook; its unit of work is a job** (2026-12-31; it changes D170, D173, D208, and replaces D232 and D264). The guesses, the actions and "done" of the old turns are gone. The planner sees no code, so it can not read instead of the readers; the readers work at the same time and fill one form. `labpilot/agent/job.py`, `plan_schema.py`, `report_schema.py` |
| **D266** | **Quick, Normal and Deep are one graph with other limits** (it builds D252). The switch "Fast answer" is gone: it was Quick. The numbers in the table above are guesses |
| **D267** | **Code decides the end,** by the three reasons above. A word of a model never ends the loop |
| **D268** | **What the model can start, and what only code starts.** A reader can ask for four tools that only read: `read`, `follow_links`, `text_search`, `search`. Code runs them after the report, and the same job goes on with the new code, two times at most. The comparison, the bug check and the results check are started only by code, because each one is itself a call that reads much code. In the versions before, the model could start them too |
| **D269** | **Nobody waits for the strong reader when there is a loop.** It needs 68 to 83 seconds. In Normal and Deep it reads once in the background (`api/second_look.py`), and only a loop that has nothing else to do waits for it. In Quick the first look waits for it, as D236 and D247 say |
| **D270** | **What is called proven after a loop** (it changes D202 for the loop). Three readers named it on their own, the quick judge does not deny it, and the last check says that it is real and changes the result. In two works without a mistake no claim had three readers; in five works with mistakes 15 had. Two readers against one judge: it stays, with a doubt. "On purpose" makes a finding only probable |
| **D271** | **The last check is done by the quick model, in 35 seconds.** A strong model did it first and was silent in 27 of 40 calls, and then the weaker model wrote 22 of 25 answers, because both needed the same free account. The check can lower a finding and never deletes one |
| **D272** | **Nothing that repeats is done twice.** A decision model marks a finding that an earlier one says already, and leaves out a planned job that repeats another one (`api/repeating.py`). A third one sorts what does not belong to the question into its own list (`api/belonging.py`). They sort, and they never close a case. So the screen of suspects (D227) is taken out: it threw out the main cause that 9 readers of two runs had reported |
| **D273** | **The answer** says first what is the same or right when the person asks "are they the same?"; without a proven cause it says "Nothing is proven yet. The most likely cause is ..."; it names a file that is asked for and missing. A proven finding that the writer forgot is added by code, because a small writer told 4 of 17 (`api/completing.py`; D225 in a new form) |
| **D274** | **The chat is saved safely.** An answer was lost or hung four times, because the line to the database broke while nothing was sent for minutes. The connection sends a sign of life now (`store/defaults.py`, `KEEP_ALIVE`), and the saving is tried three times, each time with another connection |
| **D275** | **A general question stays general when files are open** ("tabs or spaces?" beside an uploaded project). Before the rewrite a decision model is asked if the question needs the files at all. The numbers: M156. `_is_general` in `api/clearing.py` |

## What is open

*These are counted facts. Nobody has shown yet what causes them.*

- **On works that nobody had seen the loop found no more than Quick** (M154, M155), and the notes of the three modes held about the same number of main facts.
- **The times lie close together.** Quick waits about 90 seconds in its first look, mostly for the strong reader. Deep ends early on small works.
- **A reader asks for more code in 18 of 176 readings** (Normal 3 of 49, Deep 15 of 127), and never for `follow_links`.
- **Most later questions of a chat start a whole new investigation:** 7 of 9, in 88 to 267 seconds. One used the saved notes (58 s), one opened no file (33 s). Normal, one run.
- **Who writes the answer counts much:** on the same prompts Flash-Lite told 78 of 129 main facts and DeepSeek V4.1 Flash 101 (M157).
- **Overfitting is possible.** The gain of M152 stood on questions that were used for the repairs, and it did not come back in M154 and M155.
