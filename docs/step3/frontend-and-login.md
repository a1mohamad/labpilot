# The new page and the login (Step 3, the plan)

[Docs home](../README.md)

*Agreed with the user on 2026-12-25. **Nothing on this page is built.** What the page must show and do is on [the UI page](../product/ui.md); this page
says with which tools, in which order, and what the login needs. The work is followed in [issue 6](https://github.com/a1mohamad/labpilot/issues/6).*

## The choices

| # | point |
|---|---|
| **V47** | **TypeScript and Next.js for the page** (the user). FastAPI stays the only server for the agent, the files and the database; Next.js is only the page. The types come from the description that FastAPI already gives of its answers (OpenAPI), so a renamed field in Python is seen in the page before it runs |
| **V48** | **A login, with the login service of Supabase.** The database is there already, and LabPilot then stores no passwords. Its free limits must be read on the provider's own page before the work starts |
| **V49** | **Every file and every chat gets an owner, before other people use LabPilot.** The server checks the owner on every request; the page alone protects nothing ([below](#what-the-login-needs-in-the-database)) |
| **V50** | **Three.js is optional: only on the front page, and last.** The answers are text, tables and code, so 3D helps nobody in the chat and makes the page heavier. It is loaded only where it is shown |
| **V51** | **The start is after the optimization session** ([43](../step2/43-the-optimization-plan.md)), because that session may still change the shape of the answers |

## The order

1. **Chats on the server:** a list of chats, and a route that gives a chat back with its files. Today the browser keeps them, so there is one chat for each browser.
2. **Owners and login** (V48, V49).
3. **The new page** (V47): the two file slots, the chat, answers with tables and citations that open the line of the file.
4. **Live progress:** the steps as they run. It needs a channel from the server to the page ([UI](../product/ui.md#live-progress-and-thinking-the-user-2026-11-23)).
5. **The 3D front page** (V50).

## What the login needs in the database

*Read in the code on 2026-12-25 (`store/schema.sql`, `api/ingestion.py`).*

- The tables `artifacts` (the uploaded works) and the saved chats have no column for a person. Whoever has the id of a file or a chat can use it.
- The id of a work is made from its side and its content (`A-9f2c...`). Two people who upload the same paper as A get the same id, and the second
  upload deletes the first row and writes it again. The saved results of the first go with it.
- So the owner must be a part of what makes a work unique, or a shared work must be stored once and linked to each owner. **Open:** the second way
  saves embedding calls, but then one person may not delete or replace the work of another.
- What is stored today has no owner. **Open:** give it to the user's own account, or delete it (only with the user's yes).

## The size (a guess, not a measurement)

Lines with comments and empty lines. On 2026-12-25 `main` (c99efb4) had 69,021 lines of code in 483 files: the product 25,339, tests 28,813,
scripts 13,001, examples and data 1,868. The docs are not counted.

| part | lines, guessed |
|---|---|
| the page: file slots, chat, answers, list of chats | 4,000 to 6,000 |
| the connection to the API, types, live progress | 1,000 to 1,500 |
| login and account pages | 300 to 600 |
| Three.js | 300 to 1,000 |
| tests of the page | 1,500 to 2,500 |
| new Python code for the server, with tests | 2,000 to 4,000 |
| today's `web/` goes away | -1,232 |
| **the whole project after it** | **about 77,000 to 83,000** |
