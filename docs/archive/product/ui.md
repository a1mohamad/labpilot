# The user interface (Step 3)

> **ARCHIVE since 2026-12-25.** The notes for the page as they grew until December 2026. This is the whole old text of the page of the same name; that page says what is true today.

[Docs home](../../README.md)

### UI shape — Step 3, recorded now

Two **named** slots, not a generic file list. The names make the comparison
direction visible: "compare A to B" is clear, "compare these 3 files" is not.

```
┌──────────────────────────┬──────────────────────────────┐
│  A — the reference       │  B — the implementation      │
│  📄 paper.pdf · 42 chunks│   + add file / folder / link │
└──────────────────────────┴──────────────────────────────┘
        (chat history)
┌─────────────────────────────────────────────────────────┐
│ Compare these and explain why the results diverge.      │ ← prefilled
└─────────────────────────────────────────────────────────┘
```

- **Both slots start empty.** Files are the user's data — never guess them. Only
  the *prompt* is prefilled.
- **The default prompt changes with state** — three fixed, versioned strings:
  0 artifacts → *"Ask a question, or add files to compare."* ·
  1 → *"Summarize this and find likely bugs."* ·
  2 → *"Compare these and explain why the results diverge."*
- **After the first turn the slots collapse to a thin bar** and stay visible all
  session. The empty slot is a permanent, passive invitation.
- **Show the chunk count** after ingest (`✓ 42 chunks`) — it proves the file was
  really read.
- **Show which model answered** under each reply — required by the `LLMResult`
  rule, so the user can tell tier 1 from tier 6.
- **Every finding shows its source** (`train.py:42`, `§4.2`) — the citation rule.

**The agent asks for what it is missing.** This is the active half of the design,
and it means the user never has to read instructions first:

> **you:** now compare it with my code
> **LabPilot:** I need a second file to compare. Add your code in slot B ↑

Because each capability declares its artifact precondition, the agent knows
exactly what is absent. It never fails silently and never pretends.

#### Notes for Step 3 from slice 6 (2026-10-22)

The page of Steps 0 to 2 is throwaway. These are the limits it taught us, so the real page does not repeat them.

- **A chat and its files must be kept together on the SERVER, not in one browser.** The page keeps two global `localStorage` keys, `labpilot.thread` and `labpilot.artifacts`. They are not tied to each other: they are right only while there is one chat per browser, and the page has no "new chat" button. The saved chat already holds the last `a`, `b`, `history` and `last_answer`, so a route such as `GET /chats/{thread_id}` can give a page the files and the earlier messages in any browser, and a real "new chat" is then safe.
- **"Remove this file from the chat" means STOP SENDING ITS ID.** It does not delete the artifact. The server already accepts 0, 1 or 2 ids at every message and clears the summary of a file that is no longer sent (D62, 17.24). Replacing a file already works: a new upload takes the slot.
- **Deleting old artifacts (D23, 17.6) will make `404 unknown_artifact` normal.** The page already empties the slot and says "add it again". The real message should say that the file was removed to free space.
- **Show what the server did:** the rewritten question of a follow-up, which files an answer used, and `n of m` parts for each side (the last one exists).
- **The prefilled question follows the number of stored sides** (version 2 of the three fixed strings). Keep the rule that the box is never sent empty, because its text is also the search query.
- **Ids carry their side** (`A-...`, `B-...`), and `ask()` uses that to put a lone artifact in its own slot. If the id format changes, `_in_their_own_slots` changes with it.
- **Show the model's thinking LIVE, like ChatGPT, and never save it (the user's decision, 2026-11-23).** While an answer is being made, the page shows the thinking pieces as they arrive, in a block that folds away when the answer starts. The text is NOT stored: not in the database, not in the saved chat (`last_answer`, `history`) and not in a later prompt, because it can be long, the answer does not need it and it would fill the 500 MB database. After a refresh it is gone. Only the NUMBER of thinking tokens goes to the log, when the provider reports it. It needs the streaming of the model calls (built in the scratch copy on 2026-11-23, not tested, not in the repository) and the SSE channel to the page. Today `_stream.py` throws the thinking away, so it must hand the thinking pieces to a callback (Google sends them as parts with `thought: true`, because the request asks for `includeThoughts`; other providers use fields such as `reasoning`, or send none). Open: which of the parallel calls of one question to show (first idea: only the final answer, `respond`, with the step names for the others), and what to show when a provider hides its thinking (then only the step name). The thinking is shown as text of the model, not as a fact: it can be wrong, and it can differ from the answer.
- **A refresh while a question is on its way loses that answer.** The saved chat holds an answer only after the message has finished. Showing progress (SSE) and giving the page a way to ask for the answer of a message it sent belong together.
- **An "Optimize prompt" button (an idea of the user, 2026-10-22, D63).** It must work at turn 0, with no history and even with no file, so it needs its OWN small instruction: it clarifies and structures the question, and it does not resolve "it" or "the second one" (that is the job of the follow-up rewrite). It is a small new route that calls one cheap model and returns the new text; the page puts it in the box, so the person can edit it before sending. Showing the rewrite is also the safe form: today the follow-up rewrite is silent, and a wrong one is invisible. Rules: a question that is already good comes back unchanged; the prefilled default question needs no button; each click spends one call of a limited quota (use the cheap chain of slice 11); the saved history keeps ONE of the two questions (decide which, and show the rewritten one). Low priority: after chats kept on the server, "new chat" and the progress display (SSE).
  **UPDATE 2026-12-11 (designed, not measured):** the button calls the general REWRITE node of slice 12, not its own
  instruction: the same node runs in the background when the button is not used, it ALSO resolves follow-ups (it reads
  the earlier clear questions and the last answer), and it reads the summaries, U2, the match table and A's claims.
  The box gets its `merged` question (one question that may name up to 3 parts); when the node says the question is
  already clear, the page says so instead of changing it. Asking the user with options after sending is a different
  thing (D109 C) → [current status](../../status/history.md#slice-12-vague-to-clear-what-we-agreed-2026-12-11).

#### When to stop and ask the user (V33, 2026-12-18)

*Agreed with the user: asking must be RARE, so Step 3 needs a good mechanism that stops only when it is really needed.
The stop rule below is Claude's proposal. It is not built and not measured.*

**Two different questions to the user.** They must not be mixed on the page, and one message gets at most one of them.

| | who writes it | what it asks | example | state |
|---|---|---|---|---|
| A | the planner's `ask` field (D109) | a FACT only the user knows | "What F1 did you get, and on which data?" | built in slice 10 (`labpilot/agent/ask_user.py`): the agent pauses before the answer |
| B | the rewrite's `ask` field (slice 12, C12) | what the user's QUESTION means | "Which algorithm do you mean: DQN, PPO or SAC?" | scratch only |

**What the rewrite's `ask` is today (C12).** The field is always in the output and is usually empty. It is only an offer:
the clear question is always written, so the agent can always go on. The model fills it too often to be the one that
decides: 5 of 75 rewrites on the G2 screen, some of them beside a good clear question ("Why does mine do that and the
reference does not?" got a clear question about PPO and still an `ask`). In the chat set it was 3 of 12, all with
nothing to point at ("Why does it happen?").

**The three parts of the mechanism**

1. **The rewrite suggests.** It writes the clear question and, sometimes, an `ask` with 2 to 4 options.
2. **Our code decides, not the model.** The proposed stop rule:
   - STOP and ask first only when no answer is possible: no file is uploaded AND nothing in the chat says what "it" is;
   - in every other case do NOT stop: answer the clear question, and show the options under the answer as small
     buttons ("Only DQN", "Only PPO"). A click sends that narrower question.
3. **The page shows it.** Buttons with the options, a free text box, and always a way to skip ("just answer"). A skipped
   question still gives a normal answer. The 1 minute wait of D109 C stays as it is.

This is narrower than V7, where the agent stops whenever the pieces of the work cannot choose.

**To measure before it is built:** a set of questions where asking is right and a set where it is annoying; count both
mistakes (it stopped without need; it went on and answered the wrong thing). Open: V14 (does the rewrite's `ask`
replace the planner's for unclear questions, or do both stay) and whether the buttons under the answer are used.

Rules and background of the pause: [D109](../step2/31a-slice-10-design.md#313-decisions). The measurements of C12:
[38](../step2/38-slice-12-vague-to-clear-study.md#2026-12-18-the-fourth-study-day-c12-and-the-chooser-fixes).

## The three levels before they were built (2026-12-27)

*Moved here on 2027-01-01, when Quick, Normal and Deep were built (D266). What they do today stands on [the page about the user interface](../../product/ui.md#two-controls-effort-and-strength-d32-d252).*

| level | the first design (nothing is built or measured) |
|---|---|
| Quick | the first check, then the answer: today's "Fast answer" |
| Normal | the agent as it is; the start value |
| Deep | more checking for more time: for example a second strong reading, more turns, and a longer final answer |

**Ideas of the user (2026-12-27), to check before anything is built.** That session begins with official sources (the makers of agent tools, papers, well-known projects on GitHub), then our own measurement:

- **Quick:** everything in one call, no loop.
- **Normal:** the agent with its loop, clearly more accurate than Quick, so that the waiting is worth it. A part that did not do its job may run again, for example with a few more files.
- **Deep:** more turns, stronger models and more thinking. It may take much longer, and the page warns the person before it starts.
- A mode may set every lever: the strength of the models, the number of turns, the thinking level.

Two numbers already set limits to these ideas. One call with everything was only good up to about 90,000 tokens (a weak model, M128), so Quick needs another way for a bigger project. And more thinking alone found nothing more in a comparison (the next lines).

**What is known already.** "Every model thinks more" does not make a Deep: in a comparison "high" found no more than "low" and took almost three times as long ([M134](../../step2/44-the-optimization-measured.md)). Another reader does find more: a strong model beside the quick one named 17 of 18 facts, the quick one alone 10 (M131). And some free models think long even when we ask for less.

**Measured for each level:** facts in the notes and in the answer, wrong findings, seconds. The final answer at low, medium and high is part of it (today it is "low").
