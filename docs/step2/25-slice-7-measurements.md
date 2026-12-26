# Section 25: slice 7, measurements and closing review

[Docs home](../README.md)

*The report of October 2026: the numbers of one pair. What came out of it → [claims](23-claims.md). The steps that were measured (a check of each claim, the old report) are gone.*

### 25. SLICE 7 — THE MEASUREMENTS AND THE CLOSING REVIEW (M10, M11, M21, M24, M15, D74) — 2026-10-24

*Done in one session after lesson 3, with the user's order "run all the measurements, be very precise". Nothing was written into the repository while it ran (a `merge_per_file.py` run needs a clean tree); all scripts and result files were in the session scratchpad and were copied afterwards, without the file that held the database password, to `artifacts/slice7-review/harness/` and `artifacts/slice7-review/results/` (git-ignored, so NOT in git; the hand-made answer key of 32 claims is `harness/gold.py`, and how to run it all again is in `artifacts/slice7-review/README.txt`). Exit AS58212 dataforest, Frankfurt, Google 200. The throwaway schema `labpilot_m7_5c6b53` was dropped at the end. The repository was not changed by the measurements.*

#### 25.1 Method, and its limits (read before quoting any number)

- **One paper, one answer key.** The key is `A_paper.md` against `B_train.py`: 32 hand-made claims (20 where B matches, 12 where it does not), each with the verdict and the deciding lines of B. It was made by one person for one pair: a fixture may REJECT, never CONFIRM.
- **M10 and M21 coverage is a REGEX SCREEN** (a claim "reaches" a fact if its text holds the fact's words). It is a screen, not a score. M24 and M15 compare real verdicts with the hand-made verdicts, which is a score.
- **Replicates:** Gemini does not repeat itself at temperature 0, so each cell has 2 to 8 runs. A difference of one claim in 32 is noise.
- **The checker's quote guard changes some runs.** The last four M24 rerank runs were pinned to one model (Flash-Lite 3.1); on that model the guard refused two true quotes every time and left those claims `unchecked`. This lowers the two rerank arms by about 1.5 claims.

#### 25.2 M10 — what changes the list of claims (Flash-Lite 3.5, 6 to 8 runs for each cell)

Facts of the key that the claims reach (12 mismatch facts, 20 match facts):

| way of asking | claims | mismatch /12 | match /20 |
|---|---|---|---|
| shipped call, one call over the whole A (stray `+` lines removed) | 12.2 | 3.2 | 6.5 |
| same, with a NARROW question ("clip") | 5.5 | 2.2 | 5.8 |
| same, no question | 10.6 | 2.1 | 11.9 |
| wording E (also rules and steps), cap 15 / cap 20 / no cap | 13.5 / 14.9 / 18.2 | 3.4 / 3.1 / 2.5 | 10.2 / 12.6 / 10.8 |
| wording G (settings and steps only, one value for each claim) | 13.2 | 4.0 | 12.9 |
| walk every part, no question, cap 40 (best single call) | 24.5 | 5.7 | 17.0 |
| **A cut in groups, one call for each group, same wording:** whole A (18 parts, ~4K tokens) in ONE call | 19.5 | **2.8** | 15.8 |
| 2 calls of 9 parts (~2K tokens each) | 43.7 | **9.3** | 19.0 |
| 3 calls of 6 parts | 55.0 | 9.0 | 19.7 |
| 6 calls of 3 parts | 70.0 | 9.3 | 19.7 |
| 18 calls of 1 part | 86.3 | 10.0 | 20.0 |

**The finding:** one call over the whole of A reaches about a quarter of the facts, whatever the wording, the cap or the question. The same wording in two calls of about 2,000 tokens reaches three quarters. The cliff lies between 2K and 4K tokens (nothing between was tried). The cap is NOT the problem (cap 15, 20 and none are within noise); attention over a long input is. A narrow question really does shrink the list (12.2 to 5.5 claims), which is the risk D25 named. **D68's 12K part size came from a proxy (68 constants) and is WRONG for real claims: use about 2K.**

#### 25.3 M21 and M11 — other models, and other kinds of A

M21, 2 runs for each cell, shipped call against two calls of 9 parts. Mismatch facts reached /12, and the share of claims the quote guard dropped:

| model | shipped | dropped | grouped | dropped |
|---|---|---|---|---|
| Flash-Lite 3.5 | 5.0 | 0% | 9.0 | 0% |
| Flash-Lite 3.1 | 4.0 | 27% | 9.0 | 0% |
| Gemma 4 26B | 5.0 | 7% | 11.0 | 0% |
| Ministral 8B | 2.5 | 29% | 10.0 | 10% |
| Mistral Nemo | 3.5 | 36% | 9.5 | 10% |
| Ministral 14B | 3.5 | 10% | 4.5 (30 claims) | 7% |
| GLM-5.3 Flash (Cline) | 5.5 | 3% | 10.5 | 0% |
| DeepSeek V4.1 Flash (LiteRouter) | 6.5 | 0% | 9.0 (1 run) | 0% |

Groups win for every model, including the free Mistral models. Small models lose 29% to 36% of their claims to the shipped quote rule in one call (true quotes with formulas and escapes; the dropped claims were read, none was invented).

M11 (GLM-5.3 Flash, 2 runs): a real paper (Adam, PDF, 8 calls of ~2K) 91 to 133 claims against 15 from one call, default settings reached 6 of 6 against 5 of 6; a Python file used as A (`B_train.py`, 9 calls) 255 to 292 claims against 15; a Go library (`gg`, 7 calls) 184 to 207 claims against 15, mostly paraphrases of docstrings. **Claims per 1,000 tokens: about 7 for prose and about 14 for code**, so a big A needs ranking (slice 12, D69).

#### 25.4 M24 — rerank for each claim, and what the retry loop fixes alone

Check node of the shipped code over the 32 claims (all searched in B). Mean over the runs:

| arm | runs | right /32 | mismatch /12 | match /20 | absent | unchecked | extra calls for 32 claims |
|---|---|---|---|---|---|---|---|
| plain (shipped lesson 2) | 3 | 23.7 (23-24) | 5.0 | 18.7 | 6.7 | 0.3 | none |
| plain + retry (shipped lesson 3) | 4 | 27.2 (26-28) | 7.8 | 19.5 | 2.8 | 0 | +9 searches, +9 checks, +9 query writers |
| rerank | 4 | 25.8 (24-27) | 7.2 | 18.5 | 3.8 | 1.5 | +32 reranks |
| rerank + retry | 4 | 28.8 (28-31) | 10.2 | 18.5 | 0.8 | 1.5 | +37 reranks, +5 searches and checks, +5 writers |

Evidence hit@6 (does one of the 6 parts hold a deciding line): plain 28/32, rerank 31/32. The retry loop alone brings the verdicts (27.2) close to what PERFECT evidence gives an LLM (28 of 32 with Flash-Lite 3.5, M15 oracle). **Decision: no rerank for each claim.** It adds about 2 right verdicts for 32 extra Flash-Lite calls, and on top of the retry about 1.6 for 37 calls. The retry is kept.

What the retry writes: a few words in the code's names, often taken from the checker's note (`CLIP_NORM max_grad_norm`, `label_smoothing 0.1`). Two kinds of poor query were seen: it guesses names that are not in B (`train_split dev_split test_split`), and once it put the value into the query (`CLIP_NORM = 1.0`). Calls are about +28% for the retry.

#### 25.5 M15 — who gives the verdict: an LLM or Jev (the pilot of D73)

Same 32 claims, same evidence for every arm. "Shipped" is the first 6 parts of the plain search; "oracle" holds the deciding parts first (it isolates the verdict from the search). One run each. FALSE-MATCH is the dangerous error (B differs and the arm says it matches).

| arm | shipped evidence | oracle evidence | time for 32 claims | false match |
|---|---|---|---|---|
| Jev, one claim for each call | 27/32 | 29/32 | 8.5 to 10 s | G30 (shipped); G25, G30 (oracle) |
| Jev, 8 claims for each call | 29/32 | 29/32 | 3.2 to 3.5 s | G25, G30 |
| Flash-Lite 3.5, tool call | 23/32 | 28/32 | 93 to 99 s | G30 |
| Flash-Lite 3.1, tool call | 23/32 (1 failed) | 27/32 (2 failed) | 77 to 152 s | G30 |
| Gemma 4 26B, tool call | 15/32 (13 failed) | 17/32 (11 failed) | 106 to 114 s | G28, G30 |

- Jev cost about $0.003 for the 32 claims, and its mean confidence was 0.81 to 0.86. **Confidence is not a safe filter:** Jev was 0.95 sure of a wrong "match" (G25) and of a wrong "mismatch" (G16).
- **The neighbour effect is real:** with the shipped evidence the verdict of 4 claims changed between "one claim for each call" and "eight for each call" (G16, G22, G23, G25). With the oracle evidence none changed. So send a claim alone.
- Gemma 26B fails on the per-minute input room (about 16K for each key and model) when 4 checks run together: it is not a checker.
- Jev gives a verdict and no quote and no part number, so code must pick the part that goes into the `Finding`.
- **`G30` ("a function is defined and never called") is a false MATCH in every arm of every kind.** The checker sees the definition and answers match. This is the class the report most needs.
- Verdict for the pilot: on this one pair Jev is at least as good as the LLM tiers, 10 to 30 times faster, and nearly free. It is NOT proven (one pair, one run for each cell, 1 or 2 claims of difference). Slice 14 stays in the plan (since 2026-12-26 it is part of the optimization, D219).

#### 25.6 D74 — the end-to-end baseline on the SEARCH path (one run, scored by reading)

`ask()` as shipped, the sample pair, the default question, the search path forced as the weekly smoke test does (a budget of 20,000; at the real 30,000 this pair is read whole, so this is a harsh test and not what a user of this pair would see). Tier 1 (GLM-5.3 Flash) planned and wrote the report: 184.9 s, `STOP`, 9,699 characters, 47 of 48 citations resolve. The planner listed `extract_claims`, `find_missing`, `find_bugs` and `extract_outcomes` (only the first exists). **Claims: 10, written by Flash-Lite 3.5 in one call: 6 were results or ablation rows, 3 were architecture, 1 was a setting (weight decay).** The checks flagged weight decay (0.01 against 1e-3, correct), and flagged a result row as a "mistake" because B has `NUM_HEADS = 4` (noise).

Score against the 19 findings of `EXPECTED.md` (impact classes below):

| class | judged | surfaced | absent |
|---|---|---|---|
| carries the story (5) | #6 class weight, #9 threshold, #10b train/val gap | #11 stopwords (named as a possible cause with its 4.1 price, not confirmed) | **#1 pooling projected features: listed as a MATCH** |
| secondary (12) | #8 no test split, #13 cosine feature | #7 warmup (named, "not shown") | #2, #3 (listed as present on both sides), #4, #5, #10, #12, #14, #17, #18 |
| moves nothing (2) | - | - | #15, #16 (correctly ignored) |

Judged 5, surfaced 2, absent 12 (10 of them countable). **Weighted judged score 13 of 39** (story 3, secondary 2, nothing 0). The single-call runs of 2026-08-17 found "13 of 19" with all the code in one prompt and a looser count; that is a different unit and a different test, NOT a like-for-like comparison, and the current app has never been measured on the full pair. **Four faults in the text, not only gaps:** (1) the "matched" list says attention pools "hidden states not projections" (the flagship divergence, #1); (2) it says label smoothing is "present on both sides" and never compares 0.1 with 0.05; (3) it says A "keeps embeddings frozen", but A unfreezes them at epoch 3, so its first and largest cause is partly a misreading; (4) the weight decay mismatch that the checks handed over is not in the report. One run, one tier: a number to beat, not a verdict on the design.

**What reached the report writer (read from the saved prompt afterwards, no quota).** It saw 10 of the 82 parts of B and 10 of the 18 parts of A. Of the 10 countable misses, the code of **7 never reached the writer** (#1, #2, #5, #10, #12, #14, #18) and 3 did and were missed (#3 label smoothing and #17 `requires_grad`, both in the parts it saw, and #4 weight decay, which the check block handed over and the writer dropped). The check block held 10 claims: 2 result rows "mismatch - mistake" (noise), 1 weight decay "mismatch - choice", 4 "absent" (3 result rows and the stopword ablation), 3 architecture "match". **The biggest cause, stopword masking (#11, -4.1 F1), WAS asked about** (the claim "Masking stopwords out of the attention results in an F1 score of 0.810") **and ended "absent" after 3 searches in B** where `_build_stop_mask` exists: the first search used the claim's own words, and the two retry queries were `stopwords attention f1` and then `f1 score change`, which drifted away from the mask. The other causes were never asked about, because the claims were results and architecture, and the causes that A never states (#11 to #14, #17, #18) belong to `find_missing` and `find_bugs`, which are not built (slice 9). The planner wrote 5 queries; their text is not in the log, only their number.

Impact classes used for the score (a proposal for the impact column of `EXPECTED.md`, prices in F1 come only from `EXPECTED.md`; where it gives no price the cell says so):

| # | finding (short) | class | weight | price in F1 |
|---|---|---|---|---|
| 11 | stopwords masked out of attention | story | 3 | -4.1 |
| 6 | positive-class weight defined, never called | story | 3 | -1.9 |
| 1 | pools projected features, not hidden states | story | 3 | -1.4 |
| 9 | threshold tuned on the split it is reported on | story | 3 | about +1.5 (optical) |
| 10b | train 0.9439 against val 0.8226 (gap 12.1, the paper says 2.1) | story | 3 | no price |
| 7, 8, 2, 3, 4, 5, 10, 12, 13, 14, 17, 18 | the secondary findings | secondary | 2 | #7 -0.8; #8 part of the +1.5 of #9; the others no price |
| 15, 16 | rows dropped when empty; three dead layer-norm modules | nothing | 0 | 0.0007% of rows; 0.01% of parameters |

Best weighted score 39 (5 x 3 + 12 x 2). Reporting a "nothing" finding is not an error and earns 0. A "right fix" column (M17) is a separate job.

#### After these measurements

The recommendations (25.7), the user's question "does it find the real causes?" (25.9), the closing review (25.10) and the full list of changes R1 to R24 (25.11) are done or replaced. They are in
[the archive](../archive/step2/25-slice-7-measurements.md#257-recommendations-what-to-change-in-order-of-value). What came out of them → [claims](23-claims.md).
