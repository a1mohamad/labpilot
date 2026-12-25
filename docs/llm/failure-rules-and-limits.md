# What happens when a call fails

[Docs home](../README.md)

*Free models fail every day. This page says what the program does with each kind of failure (in the code: `llm/_failures.py`, `defaults.py`, `_health.py`). The limits stand on
[the limits of each provider](limits.md). The older rules, with how each one was found → [the archive](../archive/llm/failure-rules-and-limits.md).*

### How the chain decides

| the failure | what we do | why |
|---|---|---|
| 429, "too many" | next tier at once; this one rests 1 minute or longer | asking again does not help (D131) |
| 429 until tomorrow | everything on this quota is skipped | the quota is spent, not the model |
| 429 with a limit of 0 | only this model is out; the quota stays | it is not on our plan and never will be |
| 500, 502, 503, 504, no answer | **once more after 1 s**, if the failure came within 10 s; then the next tier | the server is busy or fell over (D129, D190) |
| no first piece in 10 s (strong Gemini 25 s), or a silence of 15 s | next tier | a silent model is not asked again |
| 400, 403, 404, too long, no key | next tier | a second try cannot change it |
| an answer that can be read but is wrong | next tier, at most 3 times | D50 |

Around it stand the race (a second model beside a late one, D130) and a time limit for the whole step → [routing](../step2/33-slice-11-routing.md).

When no model answers, the program raises `AllFreeTiersExhausted`. Every step has a way to go on without its answer, except the final answer itself.

### Things that looked like something else

- **LiteRouter says 403 for "too fast"**, not 429. Without its own rule we would have marked good models as dead.
- **A 200 is not an answer.** One model wrote `ok.ok.ok.` without an end and was counted as working. A test call must stop by itself, have text, and be read.
- **A failure after 10.2 s was our own VPN**, one after 60 s a hang of the provider. Read how LONG a failure took before you blame somebody.
- **A tier that fails early can hide a second bug.** GLM-5.2 was refused, and behind the refusal its answer had a form that our code could not read.
- **When a model dies, ask if the model died or only the way to it.** GLM-5.2 was gone at Mistral and alive at another gateway.
- **An issued key is not a working key.** Google and Cerebras were "verified" because the key existed; the first real call was refused.
- **Two scores from two versions of an index cannot be compared** (Flash-Lite 37 on one, 23 on the next).

### Models that think

- `max_tokens` pays for thinking AND answer. An empty answer usually means that the budget was too small.
- Some models return a list of blocks ("thinking", "text") and not a text. `_visible_text` keeps the text only.
- The word for the level differs for the same model at two providers: Cloudflare wants `xhigh`, Groq wants `high`.
- More thinking is not a better answer: the reports of 2026-08-17 were longer and better at "medium" than at "high" ([the test](../step0/prompt-experiments.md#thinking-burn-high-is-not-better-measured-2026-08-17)).
- Some models need the field to work at all: GLM-5.3 Flash returned nothing in 3 of 5 calls without an effort, and worked 5 of 5 with one.
- Mistral wants `top_p: 1` when the temperature is 0.

### Rules for every call

- Temperature is 0, so that two runs can be compared. The text can still differ a little.
- The log says which model answered and why it stopped (`stop` or `length`), so a cut answer is seen.
- A secret of GitHub must have the same name in `.env.example` and in `smoke.yaml`; one wrong letter broke every weekly run in August.
