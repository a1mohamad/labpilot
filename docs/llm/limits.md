# The limits of each provider

[Docs home](../README.md)

*The one page for quotas and limits. Everything is free; nothing has a card. "Measured" is our own call or the provider's own header. "Weak" means: measure again before you rely on it.
How the program uses these numbers → [routing](../step2/33-slice-11-routing.md), D113. The older, longer texts →
[August](../archive/llm/quotas-and-pools.md), [constraints](../archive/llm/constraints.md), [November](../archive/step2/30-chain-update-and-limits.md#307-rate-limits-waits-and-other-limits-of-every-provider--researched-2026-11-11-for-slice-11), [the guide](../archive/step2/31c-routing-guide.md).*

### Models that write text

| provider (key) | a minute | a day | tokens | at the same time | counted for | how sure |
|---|---|---|---|---|---|---|
| **Google** (6 keys) | strong Flash models 5, Flash-Lite 15, Gemma 30 | strong Flash 20, Flash-Lite 500, Gemma 14,400; new day at midnight Pacific | Flash and Flash-Lite 250,000 in a minute; **Gemma 16,000**, only input counts | no limit | **each model of each key** | AI Studio page (August) and live refusals; M42 |
| **LiteRouter** | - | a number for each model on the dashboard ("100" or no limit) | its cards say "up to 15k tokens" a call, but 90,000 were read and answered (M122) | **one call**, then 8 s between two starts and 1 s after an end | gap and slot: the account; day: each model | measured; no outside source |
| **OrcaRouter** | 10 | 50 | - | - | the account | its own API; "free capacity limited" comes also without our fault |
| **Token Harbor** | 60, and 1,800 an hour | a weekly allowance of unknown size; every answer says how many % are used | 4 MB a call | no limit | the account | its FAQ and headers. **Its staff may read free chats** |
| **Kilo** | - | 200 an HOUR | - | - | **our internet address**, which we share with other users of the VPN | its docs |
| **Requesty** | - | 200 (one page says 50) | - | **one call** | the account | the day is weak; "one call" is measured |
| **OpenRouter** | 20 | 50 (1,000 after buying $10 once; we do not) | - | - | the account; more keys do not help | its docs and our account |
| **Routeway** | 5 | 200 | prompt plus answer: 42,000 or 62,000 by model | cuts a call at about 121 s | the account, all models together | headers |
| **Groq** | 30 (weak) | 1,000; Qwen3.8 27B only 100 | **8,000 a minute, prompt AND the reserved answer**; Qwen 1,000 written tokens a minute | - | the account | measured, M91 |
| **Cloudflare** | 300 (weak) | 10,000 "neurons": about 11 reports of GPT-OSS or 41 calls of Qwen; new day 00:00 UTC | - | - | the account | measured |
| **Mistral** | small models **2** for each model | a monthly maximum, unknown | - | - | each model; Nemo and Ministral 8B share one | measured 2026-11-16 (the headers say more) |
| **Bazaarlink** | 10 | 60 **units**, and a long prompt costs more units | we cap the answer at 8,192 | - | the account | measured: 13 calls spent it |
| **Cline** | unknown | unknown | - | - | unknown | it publishes nothing |

### Models for search, and the decision models

| what | limit |
|---|---|
| Gemini embedding 001 and 2 | 100 texts a minute, 30,000 tokens a minute, 1,000 texts a day, for each model of each key |
| Codestral Embed (Mistral) | 50,000 tokens a minute |
| Cohere (embed and rerank) | 1,000 calls a **month** for everything together; rerank 10 a minute |
| Voyage (rerank) | 3 calls and 10,000 tokens a minute; 200 million tokens once, only series 3 |
| Gemini Decision 1 and 2 | 200 calls and 50,000 tokens a minute, 10,000 calls a day, for each project (D182). Many small calls that look almost the same are refused with a 429 ("near-identical request payloads", 2026-12-26): about 0.35 s between them helps. One call reads up to 262,144 tokens |
| clef-2, clef, clef-flash | the 10,000 neurons a day of the Cloudflare account; calculated from the prices: about 458,000 tokens a day for clef-2, 2.9 million for clef-flash. A text is at most 65,536 tokens, for clef-flash 24,576, and clef cuts a longer one without an error |
| Jev | OpenRouter: paid, $0.042 for a million tokens; Netlify: 300 credits a month ([jev](jev.md)) |

### Rules that follow

1. **A key is not a quota.** Google counts for each model of each key, OpenRouter for the whole account. In the code the bucket that runs out is `quota_pool`; the key is only the login.
   A wrong bucket is silent: one spent model once switched off about 40 calls a day.
2. **"Limit 0" means "not on your plan".** It never comes back by waiting. Mistral Medium answers so since October.
3. **What a page says is not an entitlement.** Mistral's console lists models that its API refuses. Only an answered call counts.
4. **A limit that the program knows costs nothing:** a prompt that does not fit is refused on our side, before the call.
5. **You cannot see how much is left.** Only Token Harbor says it. OpenRouter's counter is about a minute late.
6. **Do not add accounts without a decision.** Several accounts behind one address is the pattern that got a Google account flagged on 2026-08-11. **And never a second account to get more free calls:** most providers forbid it, and they may close the first account too ([what each one says](platform-accounts.md#may-one-person-have-two-accounts)).

### Does a prompt fit?

We do not have the tokenizers of the providers, so the program estimates:

$$
\hat{t} = \lceil \text{chars} / 3 \rceil, \qquad \hat{t} \times 1.1 + T_{\text{out}} \le C
$$

`T_out` is the longest answer that we ask for, `C` the window of the model. The 10% is only on the estimate, because `T_out` is a number that we choose. Checked on real prompts: the estimate
was 3% and 5.5% too high, which is the safe side. Many short lines with much punctuation are the bad case (19% too low, in an artificial text).

**A thinking model spends the same budget on thinking and on the answer.** With a small `max_tokens` it thinks, writes nothing, and the answer is empty. So a small task still asks for some
thousand tokens. The same model needed 53 to 1,901 tokens for one easy question at temperature 0 (nine runs), so a cost is always a range.

**A long prompt is not a better prompt.** A right piece of 20,000 tokens gives a better answer than 100,000 tokens with the same piece somewhere in the middle.
