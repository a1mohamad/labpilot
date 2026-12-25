# The gateways: what is special about each one

[Docs home](../README.md)

*A gateway is a provider that sells or gives models of many companies behind one address. This page says what each one does that others do not. Limits → [one page](limits.md). Which models are
alive this week → `labpilot/llm/registry/state.py` and [the weekly job](../step3/daily-chain-update.md). The first tests of each one, with every number → the archive:
[Cline, Kilo, Requesty](../archive/llm/gateways.md), [Routeway](../archive/step2/13-routeway.md), [Mistral](../archive/step2/16-mistral.md), [Bazaarlink](../archive/step2/22-bazaarlink.md),
[the sweep of October](../archive/step2/20-free-model-sweep.md).*

### The gateways we use

| gateway | what is special |
|---|---|
| **Google AI Studio** | The largest free amount. Six keys, each with its own quota for each model (D192). The strong Flash models answer "high demand" (503) often. Google renames silently: we asked for `gemini-3.5-flash` and `gemini-3.6-flash` answered. A blocked network answers 400 "User location is not supported"; a blocked ACCOUNT answers 403 |
| **LiteRouter** | The strongest free models (DeepSeek, GLM, MiniMax, Kimi, Mistral). One call at a time. Its free list changes every week, sometimes within minutes. It refuses with **403**, also for "too fast". On 2026-12-23 it refused every call until the user verified the account |
| **OrcaRouter** | DeepSeek V4.1 Flash 1214 and GLM-5.3 Flash. "Free model capacity is limited" can last 3 hours and is not our fault |
| **Token Harbor** | Fast, and many calls at the same time. **The staff may read free chats, and the models may be trained on them** (accepted by the user, D134). A call can hang while the line stays open, so our own stop is needed |
| **Kilo** | It buys from OpenRouter on ITS account, so it is a second quota for the same models: 3 calls there cost our OpenRouter account 0. Its 200 an hour are counted for our shared internet address |
| **OpenRouter** | 50 calls a day. "Shared pool" 429s come from the computer behind it, and no second account helps. Free models need the setting "allow training on my data" |
| **Requesty** | One call at a time. Worth having because it does not depend on Google or OpenRouter |
| **Routeway** | **Use it only for its Gemma copies.** Other models stand on its free list and do not answer. The copies are changed by the community, so they are not the original Gemma. It keeps the same question for an hour, so a test must change its words each time |
| **Bazaarlink** | 60 units a day, so only small jobs. The plain model names are PAID; the free ones end with `:free` or `free`. We send `X-Free-Fallback: false`, so that nothing is ever billed |
| **Groq** | Very fast, but 8,000 tokens a minute with the answer included: small jobs only. In the code its window is 8,000, so a longer prompt is refused before the call |
| **Cloudflare** | Paid in "neurons", small daily amount. Its strong new models are refused on the free plan (403) |
| **Mistral** | The small models and the embedder are free. Medium, Small, Magistral and Devstral answer 429 with limit 0 since October; Large and GLM are refused (403). Some names mean another model than before |
| **Cline** | Its answer has another form, `{"data": {"choices": ...}}`, so it has its own reader (`llm/cline.py`). Models named `cline-free/...` work only inside the Cline program. We do not pretend to be that program |

### Rules we learned here

- **The list of what a gateway SERVES is not the list of what is FREE.** A model was added from the wrong list once, and every call was refused as "paid".
- **A free model can become a paid one without a word.** The weekly job looks at every list.
- **A client gate is not something to get around.** Zen (OpenCode) and part of Cline answer only their own program. Sending our calls as if they were that program would be a lie, so we do not use them.
- **"It cost nothing" is proven only by a paid call beside it.** On Cline a paid test call moved the balance at once and the free ones did not. On OpenRouter the counter is a minute late, so wait before you read it.
- **Whose account pays?** It stands in the error text (`user_id`), not in the description of the gateway.
- **A small model with a famous name on two gateways is not the same offer:** window, longest answer and the words for thinking can differ.

### Not used, and why

Zen (only inside OpenCode), Cerebras (wants a payment method: 402), OVH (its anonymous free use is 2 calls a minute for a shared address), Synapse Garden (every call failed with 500), Cohere's chat models
(good in the test of November, never added; the user's decision, D127), Z.ai and Hugging Face for GLM (paid or $0.10 a month).
