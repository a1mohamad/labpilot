# The user interface (Step 3)

[Docs home](../README.md)

*The page of today (`web/`) is thrown away in Step 3. This page collects what the real one needs; the tools, the order and the login → [the plan](../step3/frontend-and-login.md). The longer notes → [the archive](../archive/product/ui.md).*

### UI shape — Step 3, recorded now

Two slots with NAMES, because the names show the direction of the comparison:

```
┌──────────────────────────┬──────────────────────────────┐
│  A — the reference       │  B — the implementation      │
│  paper.pdf · 42 parts    │  + add file / folder / link  │
└──────────────────────────┴──────────────────────────────┘
        (the chat)
┌─────────────────────────────────────────────────────────┐
│ Compare these and explain why the results diverge.      │ ← filled in, can be changed
└─────────────────────────────────────────────────────────┘
```

- Both slots start empty; only the question is filled in. It follows the number of files: 0 "Ask a question, or add files to compare." · 1 "Summarize this and find likely bugs." · 2 "Compare these and explain why the results diverge."
- After the first question the slots become a thin bar and stay visible.
- Show the number of parts after an upload, which model answered, the place of every finding (`train.py:42`), what was used again from before, and what could not be checked.
- When something is missing, say what: "I need a second file to compare. Add your code in slot B."

#### What the page of today taught us

- **A chat and its files belong together on the SERVER.** Today the browser keeps them in two separate places, so there is only one chat for each browser. The saved chat already knows its files, so a route like `GET /chats/{thread_id}` can give everything back, and a "new chat" button becomes safe.
- **"Remove this file" means: stop sending its id.** It does not delete the upload.
- When old uploads are deleted one day ([the plan](../step2/17a-chat-memory.md#176-uploaded-files-are-never-deleted-the-plan-d23)), the answer 404 becomes normal: "this file was removed to free space, please add it again".
- **A refresh while a question runs loses its answer.** Live progress and a way to ask for a finished answer belong together.
- Answers may hold Markdown tables (D180). How they look is Step 3 work.
- An answer 409 `nothing_to_answer` (a late second click) is ignored without a word.

#### Live progress and thinking (the user, 2026-11-23)

The page shows the steps as they run, and the thinking of the model while the answer is made. The thinking is never saved: not in the chat, not in the database, not in a later prompt. It is the text of a model and not a fact. Say it honestly: "asking DeepSeek" is true, "DeepSeek is
thinking" may not be. It needs a channel from the server to the page (SSE), and `llm/_stream.py`, which throws the thinking away today, must hand it on. Open: what to show when several calls run together, and when a provider hides its thinking.

#### Two controls: Effort and Strength (D32, D252)

**Effort** is how much the agent checks. **Strength** (Fast, Medium, Strong) is which models may answer, and it starts at Medium. Strength is a wish, not a promise, because models fail, so the page always shows which one answered. Effort exists since 2026-12-31: the list "Mode" on the page of today, and `mode` in the request. Strength is not built.

| # | decision |
|---|---|
| **D252** | **Effort has three levels, and all three will exist** (the user, 2026-12-27; it changes the meaning of Effort in D32). A level changes the whole agent, not only the thinking of the last model, so its name is true: who waits longer gets more checking. **The three are designed together, as one balance between accuracy and time.** Normal, or even Quick, may already do the job so well that nothing is left for Deep. Then the levels are moved against each other, or Deep gets another design. No level is dropped. The levels behind the button are designed and measured in a session of their own, after the agent; the button comes with the page of Step 3 |

| level | what it does today ([page 45](../step2/45-the-loop-and-its-modes.md#the-three-modes-d266)) | seconds in the middle, one run ([M154, M155](../step2/44-the-optimization-measured.md#the-step-tests)) |
|---|---|---|
| Quick | the first look and a last check, no loop | 141 on small works, 193 on big ones |
| Normal (the start value) | the same, and a loop of up to 3 rounds | 156 and 190 |
| Deep | a longer loop, up to 6 rounds, and more code that must be read | 178 and 437 |

**The levels are not balanced yet.** On works that nobody had seen the three found about the same number of facts, and their times lie close together. So the page may not promise that Deep finds more. Tuning them is the next work.

**Ideas of the user (2026-12-27), to check before they are built:** a mode may set every lever, also the strength of the models and the thinking level. Deep may take much longer, and the page warns the person before it starts.

**What is known.** "Every model thinks more" does not make a Deep: in a comparison "high" found no more than "low" and took almost three times as long (M134). A second strong reader does find more: 17 of 18 facts beside 10 (M131). One call with everything was only good up to about 90,000 tokens with a weak model (M128).

#### The button "Optimize prompt" (an idea of the user, 2026-10-22)

It writes the question again BEFORE it is sent. The new text goes into the box, and the person may change it, take it back with one click, or send it. **It works for every question, also for a clear one and also without files** (the user, 2026-12-25, V55): the page then says that the question was clear already, and changes almost nothing. It never sends by itself.

**Small and careful changes only** (the user): the structure of a good prompt, correct grammar and spelling, and the wish a little more complete. Never another meaning, never a big change.

- **With files:** the step that does it in the background today (C12, D168): a short question for our search.
- **Without files:** a prompt optimizer with its own instruction and its own context → [the design and what others do](../step2/43-the-optimization-plan.md#a-prompt-optimizer-for-questions-without-files).
- It may not add a fact or a condition that the user did not say, because a changed meaning is the biggest danger. Code checks names, numbers, links and the length, and takes the user's own words when something is wrong.

It costs one model call for each click. Low priority: after chats on the server, "new chat" and live progress.

#### When to stop and ask the user (V33, 2026-12-18)

*Agreed with the user: asking must be RARE.*

**What is built** (D109): the step that makes a question clear may offer ONE question, for example "Which algorithm do you mean: DQN, PPO or SAC?". The run stops, the page shows it, and the person answers or skips. A skipped question still gets a normal answer.

**What Step 3 should do** (a proposal, not measured): the model only suggests, and CODE decides.

- Stop first only when no answer is possible: there is no file AND nothing in the chat says what "it" is.
- In every other case answer the clear question, and show the choices under the answer as small buttons ("Only DQN", "Only PPO"). A click sends that narrower question.
- Always a free text box and a way to skip.

The model offers a question too often to decide itself: 5 of 75 rewrites, some beside a good clear question. **To measure first:** questions where asking is right and questions where it annoys; count both mistakes.

**Asking while the program works** (D109, C): the question appears while the slow steps run, and after 1 minute without an answer it counts as skipped (the user's number). It needs work in the background → [what we learned about the pause](../step2/31a-slice-10-design.md#the-pause-d109).
