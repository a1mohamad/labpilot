# Current status

[Docs home](../README.md)

**2026-12-25. Steps 0 and 1 are done. Step 2 (the agent): slices 0 to 11 are done. Slice 12 became the redesign. It is built, reviewed and
on `main` since 2026-12-25 ([pull request 5](https://github.com/a1mohamad/labpilot/pull/5)).**

**Next, in this order (the user):**

1. **Running since 2026-12-26:** make it better in accuracy and speed ([issue 16](https://github.com/a1mohamad/labpilot/issues/16)), on the branch `feat/optimize-redesign`, one small pull request for each part.
   What each part gave, the start number and what did not work → **[44, the optimization measured](../step2/44-the-optimization-measured.md)**; the reasons → [43, the plan](../step2/43-the-optimization-plan.md).
   **The most important finding:** the agent of 2026-12-25 named 95 of 117 facts in 119 s (middle), and one single call that reads all the code named 103 in 31 s. So the answer reads much more code now, together with the checked findings.
   **Since 2026-12-27:** on large projects the notes of the agent hold 153 of 188 facts, before 138 (M136), because a strong model reads beside the quick one (D247). **The checks of a comparison take half the time now, with the same facts:** 20 seconds and not 36 (mean, M141), because two strong models stand on two accounts (D253).
   **The loop is decided (2026-12-28):** more turns of the agent are not better than reading the same code again, and three times as slow, so they are not taken (D264, M149). The code that the agent opens reaches its next turn now (D263).
   **Still to do:** the reading itself (most missing facts stand in code that is open, and nobody lists them: M144, M149), the bug check (a new version is quicker, but on closed group 1 it was not more accurate, so it is not merged, M148), papers, the final answer from the notes, closed groups 2 to 4, the final test.
   The old slice 14 (decision models on more jobs, with Jev) is part of this work ([D219](../step2/41-the-redesign.md#the-jobs-of-the-decision-models-d182)).
2. **The three levels of Effort: Quick, Normal, Deep** ([D252](../product/ui.md#two-controls-effort-and-strength-d32-d252)), in a session of its own. The numbers of the agent on large projects (M127 to M136) are its start.
3. Slice 13: the big measurement of every model on every new task.

Next free numbers: **D265, M150, V56** (D257, D258, M139 and M143 belong to the bug check, which is not merged yet).

**The list of models** was renewed by the weekly job on 2026-12-26 (pull request 11): 4 models came, 5 left. A guessed size shut one of them (`deepseek-flash`) out of 8 routes; repaired the same day ([D240](../step3/daily-chain-update.md)).

## Where the truth stands

| subject | page |
|---|---|
| the design as it is in the code | [41, the redesign](../step2/41-the-redesign.md) (D170 to D184, D199 to D212) |
| its numbers, and what is not good yet | [42, the measurements](../step2/42-the-redesign-measured.md) (M93 to M100) |
| every test case, and how the closed groups are used | [the test cases](../development/test-cases.md) (D213 to D218), `test_cases/README.md` |
| upload: summaries, claims, the match table | [37](../step2/37-slice-12-built.md) |
| the gate: do A and B belong together? | [28](../step2/28-slice-8-gate.md) |
| models, routes, quotas | [33](../step2/33-slice-11-routing.md), [limits](../llm/limits.md) |
| the weekly job that updates the models | [the chain update](../step3/daily-chain-update.md) |
| what a chat remembers | [17a](../step2/17a-chat-memory.md) |
| the slices, one line each | [Step 2 progress](step2-progress.md) |
| how we came here | [history](history.md) |

## The flow of one question today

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

## Last tests

2026-12-25, after the review: unit and api 2,876 passed, 5 skipped; integration on the real Supabase database 145 passed (four files in a
second run, because the connection was dropped); ruff clean; the CI is green.
The smoke test with real models passed 6 of 6 earlier the same day, BEFORE the repairs of the review.

## Open now

- **Not better than the old product on the held-out pairs**, and the other eight weak points → [what is not good yet](../step2/42-the-redesign-measured.md#what-is-not-good-yet).
  One of them waits for a decision of the user: a quick first answer for a small pair. (When a second model starts beside a long answer is measured: D242.)
- **"Always under 5 minutes" is not proven.** The mean was 109 s on the development questions; the slowest held-out answer took 328 s (one run each).
- **A live check of streaming** for Gemini 4 Hydrogen, Token Harbor and Cloudflare is owed ([33.8](../archive/step2/33-slice-11-routing.md#338-slice-11-is-closed-the-last-work-and-the-closing-review--2026-11-24)).
- **The upload of a big repository** (time, embedding quota, database space) was never checked (S12-19).
- **One database test failed once** with no known reason ([34](../step2/34-cleanup-before-slice-12.md#ci-after-the-merge-2026-11-24-to-26)).
- **At the end of Step 2: better citations** (the user's plan), with a check that refuses an answer whose citations cannot be opened
  ([29.20](../step2/29b-slice-9-followups.md)). D207 repairs only their form.
- Slice 13 measures everything on many pairs ([27.1 and 27.2](../step2/27-slice-7-decisions-and-slice-13.md), [33.5](../step2/33-slice-11-routing.md)).

After slice 13: the citations, Step 2.5 (web search, MCP), Step 3 (deployment, [the new page and the login](../step3/frontend-and-login.md)), Step 4 (fine-tuning).
