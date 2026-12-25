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

## llm/jev.md: where else Jev fits (September 2026)

*Written before the agent existed. Today's table is on the page.*

### WHERE ELSE IT FITS — Step 2, and none of it is built

Reranking is the only thing Jev does here today, and it is the smallest of its
uses. Read the capability library by OUTPUT TYPE rather than by task, and six
Step 2 nodes stop being prose:

| Step 2 node | output | Jev primitive |
|---|---|---|
| **the correspondence gate** | FULL / PARTIAL / NONE | `choice`, 3 options |
| **`verify(claim, code)`** | match / mismatch / absent | `choice`, 3 options |
| **§6 comparability** | YES / NO / CANNOT TELL | `choice`, 3 options |
| **`find_missing`** | is this B decision in A? | `noul` per column |
| **the `representation` check** | same idea, different language? | `noul` |
| **the four finding axes** | kind · box · basis · direction · magnitude | 7-way, 5-way, 3-way, 3-way `choice` + `score` |
| `summarize` · `find_bugs` · `explain_divergence` · `propose_next` | prose | ❌ impossible |

**Three of those are places this project has already MEASURED a failure**,
which is the real argument rather than the neatness:

- **§6 broke and we watched it break.** Slice 8 job 9: flash-lite wrote in §6
  that the two F1 numbers are not comparable, then compared them in §9. Prose
  can contradict itself across sections; **a typed value read by code cannot**.
- **The gate cannot live in a prompt** — this file's own rule: *"the model will
  find something, being unhelpful is against its training."* Jev has no urge to
  be helpful; it returns a distribution.
- **`verify` batches 5 claims per call only to save quota**, and this file says
  merging claims destroys detail. Jev removes the reason to batch.

It also brings **calibrated confidence** free, which axis 4 needs and which a
model's opinion of itself is not.

**Two limits, and the first is the one that matters.** Jev cannot write the
report, so it does **not** touch the 98.2% — it attacks the nine cheap calls,
not the expensive one. And it is unmeasured on all six: reranking asks *"is
this relevant?"*, `verify` asks *"does the code do what the claim says?"*, and
that is a harder question. **Build the typed nodes behind a small interface so
Jev is a second implementation later, not a rewrite** — that costs nothing and
is good design regardless.

- **Step 2 owns the rest of it.** `verify` (match/mismatch/absent), the
  correspondence gate, §6 comparability and the four classification axes are
  all typed decisions Jev fits, and **none is built** — the capability library
  does not exist yet. Jev cannot write the report, so it does not touch the
  400-second problem.

## step3/daily-chain-update.md: before it was built

*Talked through with the user on 2026-11-18. Nothing is built. It belongs at the end of Step 3 (deployment), where Airflow, the offline job runner of this file, is planned (Architecture and Stack).*

**UPDATE 2026-12-23: it is built EARLIER, before the redesign, in its own session (D185 below), and it is BUILT.** Why now: Today a person reads the lists, probes each model and edits `registry.py` by hand.

## product/build-plan.md: Step 3

**At its END: the daily update of the chain and the routes (section 32)** | Docker, Render/Fly.io, Airflow or a scheduled workflow

## retrieval/chunking.md: notebooks

it is JSON — the author already chunked it. **Designed here, never built — it lands in Step 1 slice 3**
