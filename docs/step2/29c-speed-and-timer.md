# Section 29c: speed, and the timer that measures it

[Docs home](../README.md)

*In November one first question took 1,318 seconds. The timer was built to see where the time goes, and it is still in use. The times of today → [42](42-the-redesign-measured.md). The full text → [the archive](../archive/step2/29c-speed-and-timer.md).*

## The timer

`labpilot/timing.py` writes one log line for each step (name, start, end, seconds) and one for each model call (the step that made it, the model that answered, the seconds, how many models failed before). A script can read the same numbers
from `record.timing`. The lines are hidden in a running server; `LABPILOT_LOG=info` shows them. To time one question: `scripts/timing/time_one_question.py`.

It was checked against a clock of our own: steps that sleep 2.0, 3.0, 1.0, 0.5 and 2.5 s were measured as 2.001, 3.001, 1.000, 0.501 and 2.500, and on a real run every web request lay inside its step.

**A trap:** a new thread does not know which step it belongs to. Every job of a thread pool in `api/` is wrapped by `in_this_context(...)`, and a test looks for a job without it.

## What it showed in November

| run (the OTP pair, one run each) | seconds | calls |
|---|---|---|
| the real lists of models, two measurements at the same time (M33) | 1,318 | 37 |
| one model for each step, no second choice | 368 | 37 |

- So most of the 1,318 s were probably failed models and waiting, not work. That is one run against one, so it is a strong sign and not a proof.
- Two steps took 79% of the 368 s: the bug hunt (142 s) and the last answer (146 s). Everything before them ended after 45 s.
- **How long an answer takes depends on how much is WRITTEN, not on how much is read:** a tiny pair also needed 132 s for its long report.
- Saving the chat took 5 s in one run and 18 s in another, over the VPN.

## The four repairs planned then

| # | repair | state |
|---|---|---|
| S1 | a timer for each step | done |
| S2 | a fast answer when a question needs no file | done: DECIDE sends such a question straight to the answer (D171); 5 to 8 s with the weak model |
| S3 | no step may walk a list of 108 models | done: routes, the race, and a memory of failed models ([33](33-slice-11-routing.md)) |
| S4 | saved findings only when the question needs them | done: DECIDE asks if the notes can answer it |

| # | decision |
|---|---|
| **D107** | **(REPLACED by D171 and D172: DECIDE answers these four questions, not a planner)** **The planner makes four decisions about the question in ONE change, at the end of slice 10 (the fourth was added on 2026-11-12):** (1) which file it is about, A, B or both (D105); (2) whether it needs the files at all (S2, S4: a chat question gets the small CHAT prompt, no parts, no findings, no summaries); (3) whether the saved findings answer it, or a new check is needed (D104 path b: the question becomes one claim for one audit, or a small bug hunt on the parts it names, and the new findings are merged into the saved list with the merge that removes repeats); (4) whether to ask the user one short question before `respond` (the field `ask`, D109, section 31). An unclear answer counts as the safe side (both files; files needed; saved findings plus a normal search; NO question, because a missing question only makes the answer a little less exact, while a wrong pause wastes the user's time). The reply says which path ran ("answered from the earlier analysis" or "checked again"). The fields are checked in code (D50), `PLANNER_VERSION` goes up ONCE, and ONE test of about 10 real questions of each kind, on two tiers, measures all four choices (how often the planner chooses right, how often it asks when it should not or stays silent when it should ask, the seconds and calls, faults read by hand). Slice 11 keeps only the fast model chain for a chat question (routing) and S3 |
