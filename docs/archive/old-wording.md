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

## development/mutation-testing.md: before the skill was written

*The skill exists since 2026-09-03, and the planner is gone.*

The checklist above becomes a **skill** (`SKILL.md`): written once, fired every
time a new invariant is written. A skill is *reusable instructions loaded on
demand*; this file is 5,000 lines and always loaded, which makes any single rule
inside it easy to skim past. **The gain is not new ability — it is a rule that
does not get skipped.**

**Write it after slice 3, not before.** Slice 3 produces new invariants (the
token cap moving onto `embed_text`, the notebook and PDF splitters), so its
content comes from real cases rather than a guess — the same rule this project
already applies to `base.py`: *extract the abstraction after the second case
exists.*

The Step 2
[capability library](agent/design.md#the-capability-library) is already this idea implemented
across providers, with one deliberate difference: **our planner chooses in
code**, because *"never burn a generation call to decide how to spend generation
calls."*

The undo step said: `4. git checkout -- <file>            (undo, always)`. It was wrong: that command also deletes work that was not committed.
