# Section 33: routing, how a model is chosen for each call

[Docs home](../README.md)

### 33. Routing: how a model is chosen for each call

*LabPilot uses only free models. Each one is slow, busy or empty at some time of the day. So every task (for example "is the question clear?" or "find bugs") has its own list of
models, a **route**, and the call walks down that list until one gives a good answer. A model at one provider with one key is called a **tier** in the code. The page says how it
works in the code on 2027-01-01. How it was designed and measured in November →
[slice 11](../archive/step2/33-slice-11-routing.md), [the first guide](../archive/step2/31c-routing-guide.md), [the spreader](../archive/step2/31e-spreader.md).*

**Example.** Task `gate` ("do A and B belong together?"). Its route starts with Gemini 3.5 Flash-Lite. Key 1 is full for this minute: it is skipped, nobody waits. Key 2 is asked.
After 6 seconds it has not answered: DeepSeek V4 Flash is started beside it. The first good answer wins, and the other call is stopped.

#### The parts, and where they are

| part | file | what it does |
|---|---|---|
| the tasks | `llm/routes.py`, `TASKS` | 16 tasks: how strong a model must be, how long the prompt and the answer are, how many calls, when a call is stopped |
| the models | `llm/registry/`, one file for each provider | address, key, limits. 163 tiers, 44 of them dead, on 2026-12-25 |
| dead or not trusted | `llm/registry/state.py` | one line for each, with its reason (D188) |
| how good and fast | `llm/ratings.py`, `llm/accuracy.py` | strength 1 to 5, seconds, calls a day; results on each task |
| the order | `llm/routes.py` | computed from these tables, never written by hand |
| the walk | `llm/chain.py`, `_race.py`, `_health.py`, `_rooms.py`, `_pacing.py` | asks, starts a second one, skips, remembers |

The weekly job keeps the models and their speed up to date → [the chain update](../step3/daily-chain-update.md), and `scripts/routing/README.md`.

#### How the order is made

1. **Filter.** A tier is left out when it is too weak, when the prompt and the answer do not fit, when a limit of its minute is too small, when it has only about 20 calls a day and the task
   reads no files, when it takes one call at a time and the task sends many, or when it is too slow.
2. **Score.** Accuracy on this task, minus a price for being slow, plus a little for a big quota, minus a little for failed calls.
3. **Quick and nearly as good first** (D132). A tier that answers in the target time, and is at most 0.20 less accurate than the best, stands before every slower one.
   The other keys of the same Google model follow directly.

**A step that nobody measured** borrows the whole route of the task that is most like it (`LIKE`, D276). Today these are `plan`, `read_job` and `check_findings`.

The numbers in the formula (weights, target times) are first guesses; slice 13 sets them.

#### Decisions

| # | decision, as it holds today |
|---|---|
| **D112** | (REPLACED by D129) When a failed call is repeated |
| **D113** | **In force. A busy tier is skipped, never waited for.** Before a call the walk checks: is the quota spent? is there time left? is there room in this minute (Google counts for each key AND model)? does the account take only one call at a time, and is one open? did it rest long enough? The only wait left is a rest of at most 2 s. A failed call still counts for the minute (measured at Google) |
| **D114** | (REPLACED by D123) One route for every task, written by hand. "Every task has its own route" stayed |
| **D115** | **In force, with other numbers. A call that hangs is stopped.** One call at Token Harbor stayed open for 40 minutes, because the server kept the line alive. The stop is 20 to 120 s, by task |
| **D116** | (ENDED by D134) Token Harbor was left out because its staff may read free chats |
| **D123** | **In force. A route is computed, never written by hand.** A new model needs one row; all routes follow |
| **D124** | **In force: filter, then one score.** For a whole task the time comes from the tests of the model on that task, corrected by how fast this provider is (at most 2 times). A tier that takes one call at a time loses 0.10 in a step that runs beside other steps |
| **D125** | **In force. A result on few cases is pulled toward a guess** made from the strength: `(n x result + 3 x guess) / (n + 3)`. A model that nobody tested gets the guess alone |
| **D126** | **In force, with other numbers. Each kind of answer asks for its own length** (`max_tokens` in `TASKS`), so a model with a short maximum can still write the short ones |
| **D127** | (DONE) Changes of the model list in November |
| **D128** | **In force. A model is never pushed down because it is good at many tasks.** The only rule against crowding is the one for "one call at a time", because that is a real limit |
| **D129** | **In force, changed by D131 and D190.** The first piece of an answer must come within **10 s** (the strong Gemini models: 25 s, D193), and a silence in the middle may last **15 s**. A failure that came within 10 s is asked again **once, after 1 s**. A provider that asks for more than 3 s is not waited for. A silent model is not asked again |
| **D130** | **In force. A race inside each call.** When a tier is late (6 to 40 s, by task), a second one of ANOTHER account and model starts beside it, later a third. The first good answer wins |
| **D131** | **In force. A memory of bad tiers,** inside the running program only. After a failure a tier rests: quota 1 minute to 1 hour, gone 10 minutes to 1 hour, overloaded 10 to 30 s, silent 20 to 60 s, other 10 s to 2 minutes. A 429 is never repeated: the next tier is asked at once. When nothing else is left, a tier that rests less than 120 s more is asked anyway |
| **D132** | **In force. Quick and nearly as good first** (above). A whole step has a time limit too: 40 to 100 s, an answer about files 300 s |
| **D133** | **In force. The answer thinks at "low"**, and only the answer: low thinking made the search for method bugs much worse (0.95 to 0.57 and 1.0 to 0.27) |
| **D134** | **In force. Token Harbor may be used** (the user accepts that its staff may read free chats), and rests when more than 90% of its weekly allowance is used. It says so in the header of every answer (`llm/_allowance.py`) |
| **D135** | **In force. Streamed answers report their tokens.** Nine gateways accept the setting. It is off for Token Harbor and Cloudflare until somebody tries it |
| **D136** | **In force. No database connection is held while a model answers.** `store.PooledConnection` takes one for each query and gives it back. A read on a dead connection is sent once more |
| **D137** | (REPLACED by the switch "Fast answer" of the redesign, which leaves out the turns of the agent) A fast mode of the bug hunt. It was never measured |
| **D138** | **In force. One file for each gateway** in `llm/registry/`, and `order.py` for the order |
| **D139** | (REPLACED by D187 and D193) Gemini 3.8 Flash stays trusted. The weekly job decides trust now |
| **D152** | **In force. The minute limit in tokens is its own number** (`tokens_per_minute`), apart from "the biggest prompt of one call". Flash-Lite 250,000 a key (M42), Gemma 16,000 |

*D187 to D198, the rules of the weekly job (also "a 503 is asked again once", six Google keys, more patience for the strong Gemini models), stand on
[the chain update](../step3/daily-chain-update.md). The first, longer wording of the rows above is in the archive.*

#### The routes today

*Read from the code on 2027-01-01; the weekly job may change them. To see them all: `python -m scripts.routing.compare_routes`.*

| task | first models | second model starts after |
|---|---|---|
| `summary`, `claims` | Gemini 3.5 Flash-Lite; then Nemotron 3 Ultra (Kilo) or MiMo V2.5 (Token Harbor) | 12 s |
| `rewrite`, `decide` | DeepSeek V4.1 Flash and MiniMax M3.1 Flash (LiteRouter) | 6 s |
| `gate` | Gemini 3.5 Flash-Lite, DeepSeek V4 Flash cheap (LiteRouter) | 6 s |
| `investigate` (the choice of places, the numbers of a result) and `plan` (the planner of the loop) | DeepSeek V4.1 Flash (LiteRouter), MiniMax M3.1 Flash (LiteRouter), Gemini 3.5 Flash-Lite | 12 s |
| `read_job` (a reader of the loop), `check_findings` (the last check) | Gemini 3.5 Flash-Lite, all keys; then the strong models of `bug_check` (`job_reader` in `api/chains.py`) | 25 s |
| `compare` | MiniMax M3.1 Flash, then DeepSeek V4.1 Flash (LiteRouter) | 30 s |
| `bug_check` | DeepSeek V4.1 Flash (Token Harbor, OrcaRouter, LiteRouter) | 30 s |
| `judge` | Gemini 3.5 Flash-Lite, DeepSeek V4.1 Flash. The second judge starts with another model (D202) | 18 s |
| `respond_one`, `respond_two` | DeepSeek V4.1 Flash, MiniMax M3.1 Flash (LiteRouter); when all fail, Flash-Lite alone for 45 s more | 60 s (D242) |

#### What we measured, and still use

- **Google and Gemma: a retry of a busy key is the same dice roll again** (497 calls, one evening, 2026-11-23): 32 of 150 first tries worked, then 25 of 106 after 1 s and 13 of 77 after 3 s. Away from
  Google 140 of 151 working calls had started within 10 s. On 2026-12-23 5 of 11 retries of one model worked, so a 503 gets one more try (D190).
- **The longest first answer on two files** in November, with the old flow, one run each: 219 to 275 s with quotas, 248 to 330 s with most of the day's quotas spent. Today's times → [42](42-the-redesign-measured.md).
- **Low or medium thinking for a long report:** 60 to 111 s against 117 to 121 s (DeepSeek V4.1 Flash).
- **LiteRouter takes ONE call at a time.** In a step with several calls the others go to the next model.
- All tables of the bench of November (19 old tasks, 1,648 rows) → [33.2](../archive/step2/33-slice-11-routing.md#332-the-bench-lesson-3-what-was-measured) and [33.7](../archive/step2/33-slice-11-routing.md#337-routing-made-fast-the-race-the-memory-of-bad-providers-and-the-new-order--2026-11-24).
  Speed and trust of each model → [31d](31d-model-measurement.md).

| # | measurement |
|---|---|
| **M42** | **The free per-minute token limit of Gemini 3.5 Flash-Lite**, 2026-12-06. Planner prompts of 19K to 53K tokens sent on three keys at the same time gave 41 answers 429 in 8 minutes; the error named the quota `GenerateContentInputTokensPerModelPerMinute-FreeTier`, value 250000, for each key (`peek9.py`, 3 keys). With a token spreader in the scratch harness (each key keeps the tokens it sent in the last 60 s and a call goes to the key with the most room), the same kind of prompts gave 0 answers 429 in 12 calls, and 5 in the next 168 calls (each passed on another key). The daily limit is a separate quota: 500 calls a key, reset at midnight Pacific time (11:30 in Tehran) |

#### 33.5 The bench numbers that cannot be trusted, and the plan for slice 13 (the user's call, 2026-11-22)

*This is the plan for slice 13. A first part is built: `scripts/routing/bench_tasks.py` (2026-12-25) asks each model directly and alone, and saves every answer. The old bench is gone. The numbers below are from its log, `artifacts/routing-bench/logs/bench.jsonl`.*

**What is wrong (read from `artifacts/routing-bench/logs/bench.jsonl`, 1,648 rows, 17.5 hours of calls):**
1. **Half the time went to calls that gave no result.** 284 rows failed and took 8.6 of the 17.5 hours. 59 of them waited 200 s or more each and took 7.7 hours alone. Most were `AllFreeTiersExhausted` (176 rows): every tier of the family failed, and the bench waited for each call until its stop (the product stop, doubled in round 2). Families with the most failed rows: MiMo V2.5 53, Ling 3.1 Flash 43, MiMo V2.6 Flash 24, Gemma 4 31B 23, Hy4 20, North Mini Code 16, Gemini 4 Hydrogen 16, Qwen 3.7 Flash 12.
2. **A cell `(0.00, 999.0, n)` is not a measurement.** `999.0` is a placeholder written by `analyze_bench.py` when no case of the cell succeeded (there is no time to report). It means "every call failed", often for network, quota or one-call-at-a-time reasons, not "the model is wrong". Today it still pushes the model down the route.
3. **Too few cases.** 109 of 278 cells rest on 1 case and 160 (58%) on 1 or 2. On 1 case the time and the accuracy are noise. The shrink toward the strength guess (D125) makes those cells 60 to 75% guess, so the hard routes follow the Artificial Analysis scores more than our bench.
4. **Wasted calls on models that are always near the bottom.** Weak or not-trusted families were run on every task although no route will ever use them first.

**The plan (slice 13, before any new number is trusted):**

| # | change |
|---|---|
| B1 | **No waiting for a dead call.** The bench uses the product rule only: no read timeout as a wait, a retry after 1 s and 3 s only for the cases D112 retries, no retry for 400, 403, 404, a daily 429 or a refusal, and every provider's own limits (D113: a busy tier is skipped, never waited for). A call that gives no answer is logged as FAILED at once and the next case starts. The hang stop stays only as a guard against a call that never ends (D115), at the product value and never doubled |
| B2 | **A family that keeps failing is stopped.** After 2 failed cases in a row on one task (no answer at all), the family's remaining cases on that task are skipped and the cell is marked "not measured", not 0.00 |
| B3 | **"Not measured" is not zero.** `analyze_bench.py` writes a cell only from scored cases; a cell where every case failed is left out, so the route uses the strength guess (D125) and the failure count goes into the `penalty` of `ratings.py`. No `999.0` placeholder in `accuracy.py` |
| B4 | **Skip the families that are known to sit at the bottom.** A family whose strength is below the task's minimum, or that is not trusted, or that the current route puts below place 10 with no chance to reach the top 3 (checked with `compare_routes.py`), is not benched on that task |
| B5 | **More cases where it matters.** Every cell of a family that can reach the top 3 of a route gets at least 5 scored cases, spread over several pairs (the new pairs of slice 12 and 13, 27.1), with a rerun of each cell that had 1 or 2 cases today, starting with the zero rows. Report the spread beside each mean and the number of cases |
| B6 | **Time is the median of scored calls only**, and the bench writes how many calls failed beside it |

**What done looks like:** a bench run that spends no hour on failed calls, an `accuracy.py` with no 0.00 / 999.0 rows and no route-leading cell under 5 cases, and the routes recomputed and compared with `compare_routes.py`.

#### Still open

- No strong model was compared as reader, planner or last checker. What the saved runs say: [M159](44-the-optimization-measured.md#the-step-tests).
- A live check of streaming for Gemini 4 Hydrogen, Token Harbor and Cloudflare.
- "Always under 5 minutes" is not proven.
- The weights, the target times, the stops and the rests are guesses ([27.2](27-slice-7-decisions-and-slice-13.md)).
