# Old wording

[Docs home](../README.md)

*Sentences that were taken out of pages in the revision of 2026-12-25, because they are not true any more. Each part names the page and what is true now. Whole old pages stand beside this one.*

## llm/jev.md: the Netlify route "is not used"

*True until 2026-09-29. Since then the route is live.*

A **Netlify AI Gateway proxy** was designed and built first, because Netlify
injects `TYPESAFE_API_KEY` into its own compute and is the genuine no-card
route. It is **not used** and is not in the repository. Keep it only as the
fallback if OpenRouter ever refuses: Netlify Free is 300 credits/month with no
card, 180 credits to the dollar, but AI Gateway runs **only on Netlify
compute** — so it needs a proxy function and a second deployment target, and a
production deploy costs 15 of those 300 credits.

