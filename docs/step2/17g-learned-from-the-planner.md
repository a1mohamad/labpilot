# What the planner taught us (slices 4 and 5)

[Docs home](../README.md)

*The planner was one model call that read a list of names and wrote a plan (steps and searches) before any code was read. It was built in October
2026 (slices 4 and 5) and **left the product on 2026-12-25**: every job it had belongs to another step now ([D172](41-the-redesign.md#where-each-job-of-the-planner-goes-d172)).
This page keeps what is still true. The full story is in the archive: [the map it read](../archive/step2/12-planner-map.md),
[slice 4](../archive/step2/17d-slice-4.md), [slice 5](../archive/step2/17e-slice-5.md), [the design of October](../archive/step2/21-final-design.md).*

## Decisions of that time that are still in force

*The full first wording of each row is in [the archive](../archive/step2/21-final-design.md#212-decisions). The rows that are not here were replaced, and say by what.*

| # | decision, as it holds today |
|---|---|
| **D45** | **The whole app is modular**, and `agent/` is made of small files: `state.py`, one file for each node, and a `graph.py` that only connects → [modularization](../rules/modularization.md) |
| **D49** | **A fix is part of the answer.** LabPilot does not only name a bug or a difference: the "bugs" shape of the answer writes the corrected line, the "improve" shape says what to change first (`prompts/answer.py`). How good the fixes are was never measured (M17, slice 13); if they are weak, a call of its own writes them |
| **D50** | **An answer of a model that can be read but is wrong goes to the NEXT model.** `LLMClient.generate(..., problem_with=)` gets a function that returns a reason or nothing. The model is not asked again, its quota counts as used normally, and the walk stops after 3 rejected answers (`max_rejected_answers`, a guess) |
| **D55** | **A pool of 8 database connections.** `store.make_pool()` builds it closed, so starting the app never reaches the database; the first use opens it; a connection is tested when it is handed out. Measured with 8 searches of 7 quick round trips, one VPN exit: one shared connection 12.9 s, a pool of 2 6.2 s, of 4 4.1 s, of 8 1.7 s. Not measured: memory, and the connection limit of Supabase |
| **D56** | **The answer step works for 0, 1 and 2 files.** The words for each situation are the answer shapes of [D180](41-the-redesign.md#the-answer-shapes-d180) now |
| **D58** | **The last answer goes into the next prompt**, so "do the second one" can be understood. It was an excerpt of 2,000 characters; since D104 it is the whole last answer. Older answers are not sent |
| **D62** | **The API takes no file, one file or two.** A single file is put in the slot of its own side (`A-...` or `B-...`), whatever slot the page sent it in. An unknown id answers 404. The page keeps the stored files in the browser after a refresh |

## Facts we measured, and still use

**Asking a model for a fixed form** (a "function call": the model writes the name of a function and its arguments, our code reads them; the model runs nothing)

- Gemini: mode `ANY` with `allowedFunctionNames` forces the call. Mode `AUTO` together with `allowedFunctionNames` answers 400 (3 live runs, Flash-Lite, 2026-10-18).
- "Detect, never configure": the form is always sent. If the model answers with a call, it is used; if not, the first JSON object in its text is read; if there is none, the next
  model is asked. So no list says which model supports what.
- The same question at temperature 0 gave different step lists in different runs, so code always checks the answer.

**Many searches at the same time**

- With one search for each of several questions, each search node gets only its own input, and the key that collects the results needs an "add" rule. Without that rule one search works
  and two fail, so the error hides until the first real case (LangGraph `Send`, tested 2026-10-19). The graph of today does not use `Send`; the small example stays: `examples/langgraph/graph_with_send.py`.
- Rerank ONCE, against the clear question, not once for each search. That rule of D53 lives on inside D203.

**A libpq bug that lost chats.** psycopg sends many rows at once in "pipeline mode", and libpq can break there with `SSL error: bad length` when a message is large
([PostgreSQL bug 18907](https://www.postgresql.org/message-id/18907-d41b9bcf6f29edda%40postgresql.org)). A chat of about 150 KB failed in 9 of 15 tries. So
`api/checkpoints.py` saves one row at a time (`_SafeSaver`, `_OneAtATime`). **Open:** `store/writer.py` still sends its rows with `executemany` at an upload. Two real uploads of 826 pieces (6.1 MB) went well (2026-10-24); if
an upload ever fails with that error, give it the same cursor. Look at both again when psycopg or libpq changes.

**Lessons about working**

- A reserve that nobody counted grows until it fills the gap: "half of the prompt for the rest" wasted about 4,000 of 12,000 tokens.
- A `.zip` is ONE upload, so it meets the limit of one file first. At 5 MB a zip of 7 MB was refused although archives of 10 MB were allowed. Both limits are 10 MB now.
- Run the whole test suite before every commit: one comma too many (`total_budget`) made every model call fail, and only the suite saw it.

## Questions that closed with the planner

M5 (is the map worth it?) and M16 (a normal model or Jev for the list of steps?) were never run. There is no map and no list of steps any more, so both are closed.
The numbers around them (2 to 5 searches, 12,000 tokens for the map, 300 characters for a hint) were guesses and are gone too.
