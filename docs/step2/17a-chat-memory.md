# Section 17: chat memory, storage and cleanup

[Docs home](../README.md)

### 17. Chat memory, storage and cleanup

*What a chat remembers between two messages, where it is saved, and what is never deleted. As it is in the code on 2026-12-25. How it was planned and built in October →
[the archive](../archive/step2/17a-chat-memory.md); the measurements of the saving → [17.14](../archive/step2/17b-slice-2.md).*

#### How it works

- One chat has one name, the `thread_id`: a random text that the server makes at the first message. The page keeps it and sends it with every question. It is not a part of the state; it says WHICH saved state to load, like
  `WHERE chat_id = ...` in SQL.
- At the end of a message the state is saved in Postgres (LangGraph calls the part that does this a "checkpointer"). The next message starts from that copy.
- The model itself remembers nothing. What it should know must stand in the prompt.

#### What a chat keeps (D177)

| kept | why |
|---|---|
| the clear questions | a follow-up like "and the batch size?" needs them |
| the whole last answer | "do the second one" points at it (D58, D104). Older answers are not sent |
| the notes: guesses, findings and their places, what was already searched | the next question does not look twice. The notes belong to their files: when another file is sent, they never answer a question (D210) |
| the ids of the files, both summaries, the verdict of the gate | |

**Never saved in a chat:** the code pieces, the whole prompt, the database connection, keys. Until December a chat with a search saved about 150 KB for each message; now it saves notes.
What was found about a pair of files is saved beside the chats, for every chat with these files.

#### Decisions

| # | decision, as it holds today |
|---|---|
| **D17** | **In force.** One chat = one `thread_id`, random, because nobody logs in: who knows the id can read the chat |
| **D18** | **In force.** The saved state is the memory between two messages |
| **D19** | **In force.** It is saved in the same Supabase database, in four tables of the library (`langgraph-checkpoint-postgres`, with the session pooler on port 5432) |
| **D20** | (REPLACED by D177) What the state holds |
| **D21** | (CHANGED by D58 and D104) The prompt gets the last questions and the findings, not old reports. The whole last answer is allowed now |
| **D22** | **In force.** Only the newest copy of a chat is kept (`PRUNE` in `api/checkpoints.py`) |
| **D23** | **Planned for Step 3, not built.** Old files are deleted when the database gets full (below) |
| **D35** | **In force.** The cleanup of old copies runs right after each message. When it fails, the answer is sent anyway and the next message tries again |
| **D36** | **In force.** The graph saves ONCE, at the end of the message (`durability="exit"`): about 1 s and not 4.5 to 6.5 s. The price: when the server dies in the middle, that message is lost |
| **D37** | **In force.** Only classes on the list `SAVED_TYPES` come back as real objects. A class that is missing there comes back as a plain dict, with one log line and no error. **A new class in `State` must be added** |
| **D38** | **In force.** A missing or empty `thread_id` starts a new chat, and every reply carries the id |

#### The tables

`python -m scripts.setup.setup_checkpoints` creates all tables; it is safe to repeat. Every table is locked with "row level security", because Supabase opens each table of `public` to its own web interface. Our app connects as `postgres`
and is not stopped by the lock. A new table needs the same switch (a test looks at `schema.sql`), and a new table of the library needs its name in `CHAT_TABLES`.

#### 17.6 Uploaded files are never deleted: the plan (D23)

Nothing deletes a file today, and all chats share one database of 500 MB. A file of 10,000 pieces needs about 90 MB, a chat almost nothing. When the database is full, every new upload fails. The same file in the same slot is stored once, also for two
different people. The plan for Step 3:

1. A column `last_used_at`, written at every question about the file.
2. Before an upload: read the size of the database.
3. Over a limit (about 350 MB, a guess): delete the files that were used longest ago. Their pieces go with them.
4. This runs at an upload and not by a clock, because the free server sleeps.
5. The page says before an upload that old files can go, and "this file was removed, please upload it again" when a chat comes back to one.

Open: who owns a file (there is no login), and a second free Supabase project as a reserve (two are allowed, one is used).

#### Known limits

- Without the tables `/compare` answers 500 and not a clear error. Run the setup script first.
- A chat that nobody uses again is never deleted.
- Who knows a chat id can read and continue the chat.
- The page has no button for a new chat, and keeps its files and its chat id in the browser → [UI](../product/ui.md).
- The cleanup knows no "graphs inside graphs" (`checkpoint_ns = ''`).
