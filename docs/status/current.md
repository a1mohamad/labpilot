# Current status

[Docs home](../README.md)

**2027-01-01. Steps 0 and 1 are done. Step 2 (the agent): slices 0 to 11 are done. Slice 12 became the redesign, on `main` since 2026-12-25. Since 2027-01-01 the agent has a new loop and three modes:
Quick, Normal and Deep** ([45](../step2/45-the-loop-and-its-modes.md)).

**What this version can do, in numbers** (one run each): on works that nobody had seen it named 17 (Quick), 17 (Normal) and 14 (Deep) of 21 main facts, the version before 16, without a false claim (M154).
On five big works 6, 7 and 5 of 9, before 6 (M155). So it is built more like an agent, and it does not find more yet. The user made it the start of the next work.

**Next, in this order (the user):**

1. **Tune the three modes and solve the question of the tools** ([issue 16](https://github.com/a1mohamad/labpilot/issues/16)), in first questions and in later ones. Only the new agent against the one on `main`, no older version.
   First the test cases: new works, and other questions or faults for the used ones ([D278](../development/test-cases.md#decisions)). What is counted and open: [45](../step2/45-the-loop-and-its-modes.md#what-is-open).
   What every earlier part gave: [44, the optimization measured](../step2/44-the-optimization-measured.md); the reasons: [43, the plan](../step2/43-the-optimization-plan.md).
   From the old list still open: papers, closed groups 3 and 4, the final test.
2. Slice 13: the big measurement of every model on every new task, also the steps of the loop (D276, M159).

Next free numbers: **D280, M160, V56** (D257, D258, M139 and M143 are not used: D277).

**The list of models** was renewed by the weekly job on 2026-12-26 (pull request 11): 4 models came, 5 left. A guessed size shut one of them (`deepseek-flash`) out of 8 routes; repaired the same day ([D240](../step3/daily-chain-update.md)).

## Where the truth stands

| subject | page |
|---|---|
| the design as it is in the code | [41, the redesign](../step2/41-the-redesign.md) (D170 to D184, D199 to D212) |
| the loop and its three modes | [45](../step2/45-the-loop-and-its-modes.md) (D265 to D275) |
| the numbers | [44, since 2026-12-26](../step2/44-the-optimization-measured.md) (M101 to M159), [42, the first version](../step2/42-the-redesign-measured.md) (M93 to M100) |
| every test case, and how the closed groups are used | [the test cases](../development/test-cases.md) (D213 to D218, D278, D279), `test_cases/README.md` |
| upload: summaries, claims, the match table | [37](../step2/37-slice-12-built.md) |
| the gate: do A and B belong together? | [28](../step2/28-slice-8-gate.md) |
| models, routes, quotas | [33](../step2/33-slice-11-routing.md), [limits](../llm/limits.md) |
| the weekly job that updates the models | [the chain update](../step3/daily-chain-update.md) |
| what a chat remembers | [17a](../step2/17a-chat-memory.md) |
| the slices, one line each | [Step 2 progress](step2-progress.md) |
| how we came here | [history](history.md) |

## The flow of one question today

1. **Read what the upload stored:** both summaries, and the claims when A is a paper (made once here when the upload missed them).
2. **Clear?** A small decision model says if the question is clear. If not, or later in a chat, a model writes a clear question. A general question that needs no file is left as it is.
   It may offer to ask the user one thing (the pause).
3. **What does it need?** Files or not, A, B or both, the cause, all bugs, an explanation, one fact, the results; and can the notes of this
   chat answer it already? No files: a chat answer.
4. **Do A and B belong together?** (the gate, only for both; the verdict is saved for the pair).
5. **Start, by code only:** which files of B are copies of A, the settings that differ, the reported numbers, what earlier questions found.
6. **The first check always runs.** Both works together up to 30,000 tokens: everything is read once. A changed copy: only the changed
   places, in small groups. Big works: a model names the places, code searches inside those files. The check is a comparison, a bug check, or reading.
7. **The loop** (Normal and Deep): a model plans reading jobs, up to 4 or 5 readers do them at the same time, and their findings and right lines go into a notebook. Code ends it when nothing is open,
   when a round brought nothing new, or at a limit. There is no loop when the answer can read the whole work for an explanation or a fact.
8. **A last check** of the main findings, in every mode.
9. **The answer**, written from the notes and the real code, in the shape that fits the question.
10. **Saved:** the notes in the chat; what a check found for every chat with these files.

"Find ALL bugs" and "every difference" go over all files in groups in place of 6.

Every model call walks the route of its own task: quick and nearly-as-good models first, a second
model beside a late one (the race), a memory of failed models, a full room or busy account skipped.

## Last tests

2027-01-01, before the merge of the loop: unit and api 3,635 passed, 11 skipped; with the real Supabase database 146 of 147 passed, and the last one after a repair (it found a real fault, which is
repaired: when every model failed, the error named only the last one); ruff clean. Three real questions on the branch: the hidden cause of LBL1 was found in Normal, no bug was invented in
the good file C1, and a question without files was answered. The smoke test of the week was not run.

## Open now

- **The loop finds no more than Quick on new works, Quick is not quick, most later questions start from zero** → [what is open](../step2/45-the-loop-and-its-modes.md#what-is-open).
  The weak points of the first version stand on [42](../step2/42-the-redesign-measured.md#what-is-not-good-yet).
- **"Always under 5 minutes" is not true for Deep:** its limit is 10 minutes, and on big works it took 437 seconds in the middle (M155).
- **A live check of streaming** for Gemini 4 Hydrogen, Token Harbor and Cloudflare is owed ([33.8](../archive/step2/33-slice-11-routing.md#338-slice-11-is-closed-the-last-work-and-the-closing-review--2026-11-24)).
- **The upload of a big repository** (time, embedding quota, database space) was never checked (S12-19).
- **One database test failed once** with no known reason ([34](../step2/34-cleanup-before-slice-12.md#ci-after-the-merge-2026-11-24-to-26)).
- **At the end of Step 2: better citations** (the user's plan), with a check that refuses an answer whose citations cannot be opened
  ([29.20](../step2/29b-slice-9-followups.md)). D207 repairs only their form.
- Slice 13 measures everything on many pairs ([27.1 and 27.2](../step2/27-slice-7-decisions-and-slice-13.md), [33.5](../step2/33-slice-11-routing.md)).

After slice 13: the citations, Step 2.5 (web search, MCP), Step 3 (deployment, [the new page and the login](../step3/frontend-and-login.md)), Step 4 (fine-tuning).
