# Claims: what we tried and what we measured (slice 7)

[Docs home](../README.md)

*A claim is one fact that the reference A states and that can be checked in B, for example "gradients are clipped at norm 1.0". Slice 7 (2026-10-22 to 10-28) built the
claims and a check of each one. **Today only the claims are left**: they are made once, at the upload of a paper ([37](37-slice-12-built.md)), and the tool "compare" reads them beside
the code ([41](41-the-redesign.md)). The step that checked every claim alone is gone. This page joins four old pages; they are whole in the archive:
[the design](../archive/step2/23-slice-7-design.md), [lessons 2 and 3](../archive/step2/24-slice-7-lessons.md), [a big reference](../archive/step2/18-big-repository.md), [what was built](../archive/step2/26-slice-7-built.md).*

## The decisions, and what holds today

| # | decision, as it holds today |
|---|---|
| **D24** | (REPLACED by D65 and D165) One call reads all of A, and a fixed list is the backup |
| **D25** | (REPLACED by the measurement below) The user's question stands in the claims prompt |
| **D26** | (REPLACED by D167) An A that does not fit gets the sentence "A is too big" |
| **D27** | (REPLACED by D167) A big A: order the files, read the nearest ones, join the lists |
| **D28** | (BUILT as D167) Too many claims are put in order, and the best are kept: one call that reads the summary, over 100 claims |
| **D64** | (REPLACED by D165) The claims step ran after the search and before the answer. Now claims are made at upload |
| **D65** | **In force.** When the claims cannot be made, the answer goes on without claims. There is no fixed list as a backup, because such a list would hold machine-learning words only |
| **D66** | **In force.** The model writes the NUMBER of the part, and code looks up its place: a model copies a number better than a file name. A wrong number (negative, not whole, too big) is refused |
| **D67** | (REPLACED by D177) What the chat keeps |
| **D68** | (REPLACED by the measurement below and D167) A big A in parts of 12,000 tokens. That number came from a test with constants, not with claims, and it was wrong: 2,000 is right |
| **D69** | (REPLACED by D167) The plan for a big A. Its best idea stayed: every claim carries an exact quote, and code drops a claim whose quote is not in its part |
| **D70** | (BUILT in slice 11, [31e](../archive/step2/31e-spreader.md)) "Rooms": the free minute limit of Google counts for each pair of key and model, so calls are spread over the pairs |
| **D71** | (CHANGED by D152 and D192) Three Google keys. There are six now |
| **D72** | (REPLACED by the computed routes, [33](33-slice-11-routing.md)) Which model writes the claims |
| **D73** | **In force, changed by D182 and D219.** Jev, the decision model, is tried on every job whose answer is a choice (until D219 all work on Jev waited for slice 14). The decision models of Gemini are already in use. The list of jobs and the limits of Jev → [the first wording](../archive/step2/23-slice-7-design.md#232-decisions) |
| **D74** | (REPLACED by [how the redesign is measured](43-the-optimization-plan.md#how-it-is-measured)) One full run after every slice, scored by hand |
| **D75** | (BUILT in slice 9; its form today is D202 and D209) A suspected bug is judged by a second call that sees only its lines |
| **D76** | (REPLACED by D170) "No agent until a measurement asks for one." The investigation is an agent loop now; its tools are still small functions with one job |
| **D77** | (DONE in slice 9, then REPLACED by D173) The scan of B was a demo and had to be designed again |

## What we measured, and still use

*All of it on ONE pair, `quora_siamese` (a paper of about 4,300 tokens and one Python file), so it can show that an idea is bad, but it cannot prove that one is good.*

**Read a paper in small groups.** Facts of the paper that the claims reached, of 12 that B does differently:

| how A is read | claims | facts of 12 |
|---|---|---|
| one call over all of it | 12 to 20 | 2.8 to 3.2 |
| two calls of about 2,000 tokens | 44 | **9.3** (a second time 7.7) |
| 18 calls, one part each | 86 | 10.0 |

It was so for 8 of 8 models. The words of the prompt, the maximum of claims and the question changed little. So `CLAIMS_GROUP_TOKENS` is 2,000. Between 2,000 and 4,000 nothing was tried, and 4,000 to
8,000 was never tried on a real paper (M27). Tables → [25.2 and 25.3](25-slice-7-measurements.md#252-m10--what-changes-the-list-of-claims-flash-lite-35-6-to-8-runs-for-each-cell).

- **Do not show the user's question to the claims prompt.** A narrow question made the list shrink from 12.2 to 5.5 claims.
- **Every claim has a kind,** `method` or `result`. In the first full run 6 of 10 claims were reported results, and they cannot be found in code.
- **How many claims:** about 7 for each 1,000 tokens of prose, about 14 for code (M11).
- **Small models invent names** when they read parts (0 for Flash-Lite, up to 24 for the small Mistral models). That is why the quote is checked.

**One big call or parts, for a list of all constants** (the size test of 2026-10-22, 90,000 tokens, one run a cell). Flash-Lite found .88 in one call and .94 in parts; strong models did not care (.93); weak
models gained up to .49 from parts. The whole table → [23.6](../archive/step2/23-slice-7-design.md#236-the-size-test--one-big-call-or-parts-quick-2026-10-22-scriptsanswersmeasure_claim_sizespy-results-in-docsstep2slice7).

**The check of one claim** (32 claims with a known answer). It rose from 23.7 to 27.2 right with "search again with other words, at most twice", then to 30 with facts about the whole file, then to 31 (two runs each,
Flash-Lite first). The step is gone, but three lessons moved into the redesign:

- A model that sees only the DEFINITION of a function says "it is done", also when nobody calls the function. It needs the callers (D175, D202).
- When the found code only USES a setting, it also needs the line that SETS it (9 instead of 7.8 of 12; D175).
- "A does not do X" needs its own rule: the model must name the part that shows it is switched off (31 of 32 instead of 30).

**Jev as a checker** (M15): 27 to 29 of 32 in 3 to 10 seconds for all of them, against 23 to 28 in about 95 seconds for Flash-Lite, one run each. It was 0.95 sure of a wrong answer twice, so its certainty is not a filter.

**A small pair, read whole, needs no extra steps** (R21, 39 points possible). One plain call: 30 points in 36 s. With claims and a scan: 26 to 29 in 181 to 244 s. The path that searched went from 13 to 16 points
to 29 to 31, mostly because the answer got all the code that fits and not only 10 parts. One repeat moved by 6 points, so a smaller gap is noise. All cells → [26.2](../archive/step2/26-slice-7-built.md#262-the-grid-all-cells).

**The citation numbers must not move.** When the parts were put in another order, only 8 of 19 citations opened; with fixed numbers 80% to 98% do.

## What others do (web, 2026-10-22)

Dude (paper against code: claims, a search for each, at most 2 rounds; 80% recall against 59% for one call, the authors' numbers), Claimify (split, keep what can be checked), PaperBench (a tree of
facts, one judgment each), AuditOwl and ReproRepo (agents find the area of a problem more easily than its cause). With their strength → [23.3](../archive/step2/23-slice-7-design.md#233-what-others-do-web-research-2026-10-22-strength-in-brackets).

## Measurements of claims and of a big A

| # | question | state |
|---|---|---|
| M10 | does the user's question help in the claims prompt? | done: it hurts (above) |
| M11 | does the same prompt work when A is code? | done: about 14 claims for 1,000 tokens, mostly repeated comments ([25.3](25-slice-7-measurements.md)). A code A gets no claims today (D146) |
| M12 | how many files, how many claims, which limits | replaced by D167: read whole, 100 claims kept |
| M13 | how to order the claims | done as M55 ([37](37-slice-12-built.md)) |
| M14 | which summary of a big work | done as M36 ([35](35-slice-12-summary-study.md)) |
| M27 | **the size of a group on real papers:** 2,000, 4,000, 6,000 and 8,000 tokens, papers of 28,000 to 96,000 tokens, at least 5 runs each. An idea of the user: groups of 4,000 or 6,000 for long papers, so that fewer calls are needed | **owed**, slice 13 |

## Still open

- The size of a group on real papers of 28,000 tokens and more (M27), and a second paper at all (M22): slice 13.
- "Which usual causes should I look for?" (R13) never became a step of its own. The agent's first guesses do this job now; whether they do it well is measured with the redesign.
