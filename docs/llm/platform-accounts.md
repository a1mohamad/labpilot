# Platform accounts

[Docs home](../README.md)

## Platform Accounts — Verified August 2026

*The heading keeps its old name because other pages link to it; the table is of 2026-12-25. "Works" means that a request was answered, not that an account exists. No account has a card, ever. Limits →
[one page](limits.md); what is special about each gateway → [gateways](gateways.md). The table of August, and the first calls to each provider → [the archive](../archive/llm/platform-accounts.md).*

| platform | what for | sign-up |
|---|---|---|
| Google AI Studio (6 keys) | writers, rerankers, embedders, decision models | no card |
| LiteRouter, OrcaRouter, Token Harbor, Kilo, OpenRouter, Requesty, Routeway, Bazaarlink, Cline | writers | no card; LiteRouter asked for a verification on 2026-12-23 |
| Groq, Cloudflare | small writers; Cloudflare also an embedder and a decision model | no card |
| Mistral | the first embedder, small writers | **phone number**, no card |
| Cohere, Voyage | rerankers; Cohere also an embedder | no card |
| Netlify | the free way to Jev | no card |
| Supabase | the database | no card |
| Kaggle | fine-tuning (Step 4), about 30 GPU hours a week | phone number |
| Lightning AI | one try on a bigger GPU, 5 credits once | phone number |
| Hugging Face | keeps the fine-tuned model and the public demo | no card |
| Modal | serves the fine-tuned model, $30 of credit | no card |

**Dead:** Cerebras (402, wants a payment method; tested again on 2026-09-19).

### May one person have two accounts?

*Read on the providers' own pages on 2026-12-26. The rule for LabPilot: **one account for each provider, and no second key to get more free calls.** Losing the first account would cost more than waiting for the next free day.*

| provider | its rules |
|---|---|
| [LiteRouter](https://literouter.com/terms) | forbidden: the free limits count for the person, not for the account; all accounts may be closed, also the first one |
| [Requesty](https://requesty.ai/terms), [Kilo](https://kilo.ai/terms), [Cohere](https://cohere.com/terms-of-use) | one account for each person |
| [Cloudflare](https://www.cloudflare.com/terms/) | no automatically made accounts, and no way around the quotas |
| [OrcaRouter](https://www.orcarouter.ai/terms.html), [Token Harbor](https://tokenharbor.ai/terms), [Routeway](https://routeway.ai/terms), [TeamoRouter](https://teamorouter.com/terms), [Bazaarlink](https://bazaarlink.ai/terms), [Voyage](https://www.voyageai.com/tos), [Groq](https://console.groq.com/docs/legal/services-agreement) | a second account is not named, but getting around the free limits or the fees is forbidden |
| [Mistral](https://legal.mistral.ai/terms/commercial-terms-of-service) | nothing found; its rules for free accounts were not read |

Token Harbor and Cloudflare announce new versions for January 2027; those were not read.

### Google AI Studio — the account restriction of 2026-08-11

**What happened.** Every `generateContent` call returned
`403 PERMISSION_DENIED — "Your project has been denied access. Please contact
support."` The key itself was fine: `ListModels` returned `200 OK` with the same
key. A brand-new project created minutes later was marked `Restricted`
immediately, before it had ever made a request, with the tooltip *"This
Project's API access is restricted. Please set up billing to continue."*

**What it was not.** Not billing — Google's own pricing page says AI Studio is
free in all available regions. Not the region — Google's available-regions page
lists Germany, which is what the billing dialog showed. Not the model slugs —
they were verified against the live model list.

**How the two refusals differ, and why that identified the cause:**

| What fires | Error | Meaning |
|---|---|---|
| Request comes from a refused **IP** | `400 FAILED_PRECONDITION` — *"User location is not supported"* | checked **per request**, on the IP — **not on the ISP**: one ISP's addresses can differ, measured 2026-08-27 |
| Project or account is flagged | `403 PERMISSION_DENIED` — *"project has been denied access"* | applied **before** any request is judged |

A per-request check cannot restrict a project that has made no requests. So the
flag was on the **Google account**, and every project it created inherited it.

**The fix: a different Google account.** There are six keys now (D192); the risk of the same flag stays, and the user knows it.

**Rule going forward: do not use this account through a VPN or a location-
switcher extension.** The flagged account was being used with one; the working
account was not. A mismatch between account country and connection country is a
standard anti-fraud trigger. Losing this account too would cost two tiers.

**That rule cannot be obeyed literally here, so it is replaced by a check.**
*(2026-08-27.)* The user works from behind a VPN and has no unproxied route to
Google at all, so "do not use a VPN" is not an available option — the honest
version is **"use an exit Google accepts, and prove it before every LLM
session."** That is
[the network precondition](../rules/sources-and-network.md#network-precondition--check-the-exit-isp-before-any-llm-work).
Keep the account-country warning as the reason a `403` would appear; the `400`
is the exit, and it is the one that actually happens here.

**And the general lesson, which cost an afternoon:** an issued API key is not a
working API. Google was recorded as "created and verified" on 2026-08-08 and had
never once returned a token.

**Confirmed again on 2026-08-11, and this time it cost a whole tier.** Cerebras
was recorded as "verified, no card" on 2026-08-08 on the strength of a signup
alone. Its first ever request returned `402 Payment Required`. The plan had made
it the chain's only independent quota.

**Rule: a platform is "verified" only when a request has returned a token.** The
Platform Accounts table now carries a *"Proven live?"* column for exactly this
reason. Cloudflare and Cohere are currently in the unproven state — do not build
on either until one call has succeeded.

### Lightning AI — read the credit maths before using it

*Re-verified 2026-08-09 against lightning.ai/pricing. An earlier version of this
file said "15 credits per month" and "~3 hrs on A100" — **both were wrong.**
Corrected below. If your account balance disagrees with this, trust the account
and update this section again.*

The advertised **"up to 80 free GPU hours"** is not 80 hours, and not monthly.
Their FAQ, exact wording:

> "You get 5 free Lightning credits upon registration. Add a card for 25 more.
> If you don't use them, they expire in 12 months."

So under this project's no-card rule the real allowance is **5 credits, once,
ever** (~$1 each). The 80-hour headline assumes 30 credits — i.e. a card — on
the *cheapest interruptible* machine. Every figure on that page is worded
*"to start"*: nothing here refills each month.

Official rates (per GPU/hr, billed by the second) and what 5 credits actually buy:

| GPU | VRAM | $/hr | Hours from 5 credits |
|---|---|---|---|
| T4 | 16 GB | $0.42 | ~12 hrs |
| L4 | 24 GB | $0.48 | ~10 hrs |
| L40S | 48 GB | $2.14 | ~2.3 hrs |
| A100 | 40 GB | $2.19 | **~2.3 hrs** |
| A100 | 80 GB | $2.71 | ~1.8 hrs |
| H100 | 80 GB | $4.50 | ~1.1 hrs |
| H200 | 141 GB | $6.53 | ~0.8 hrs |

Free-tier caps that also matter: **A100/H100/H200 sessions are limited to 4
hours**, max **1 GPU per Studio**, max 2 concurrent GPUs, 50GB persistent
storage. T4/L4/L40S sessions are uncapped in length.

**What it is:** a cloud development environment (browser VS Code, Jupyter, SSH
from a local IDE). The free Studio is **CPU-only** and must be restarted every
4 hours. GPU time always costs credits.

**Use it for:** the 26B OOM test (see [Fine-Tuning](../step4/fine-tuning.md#fine-tuning-plan)) — and
understand this is a **single ~2-hour shot on an A100**, not a resource to come
back to. Plan the run completely on the free CPU Studio first, then switch that
same Studio to A100 only when the code is ready to execute.

**Do not use it for:** routine training — Kaggle gives ~30 GPU-hrs *per week*,
which is vastly more. And **not for serving the demo** — see the correction
below.

**Habit to keep:** always stop the machine when finishing work. Credit platforms
charge for the time the machine is *on*, not the time spent typing. This is the
most common way free credits are lost.

### Checked and rejected — do not revisit
All of these require a card, or are the wrong category. Recorded so this
research is never repeated.

| Platform | Reason |
|---|---|
| Nebius AI Cloud | Card required; charges $25 on signup |
| Nebius Token Factory | Card required at signup form |
| Beam Cloud | Only $1 free; card required to unlock the rest |
| Cerebrium | "Add a payment method to deploy apps" |
| Saturn Cloud | Pricing page shows only pay-as-you-go and Enterprise |
| RunPod | Card + $10 deposit required |
| Oracle Cloud Always Free | Card required at signup (virtual cards rejected) |
| Koyeb | Free tier closed to new users after the Mistral acquisition |
| Northflank, Intel Tiber | Card or coupon required |
| GCP / AWS / Azure trial credits | Card required; GPU quota often refused |
| SageMaker Studio Lab | Closed to new signups on 2026-07-30 |
| Google Colab | Terms forbid serving a notebook as a web service |
| Incus | Not a hosting service — it organises a Linux machine you already own. No GPU, no server, no public URL. Would also need WSL2 on this 8GB machine. Genuinely useful only for sandboxing agents that *execute* code — a v2 concern, since v1 only reads code. |
| Octopus Deploy | A deployment orchestration tool, not a host. Provides no compute. |
