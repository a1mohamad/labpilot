# Answer key: ADAM1_paper_torch (small, paper -> code, planted bugs)

Copied on 2026-12-04 from `labpilot/artifacts/slice9-study/keys.py` (case "adam"), which was written in slice 9 BEFORE
any model ran on the case. Weights (w1-w3) are the slice 9 importance weights.
A (reference): the Adam paper, arXiv 1412.6980 (PDF -> text, about 11K tokens).
B (the "user's"): PyTorch `torch/optim/adam.py` at v2.5.1 with 4 planted bugs X1-X4 (about 8K tokens).

## Bugs in B (B alone)

| id | w | kind | bug |
|---|---|---|---|
| X1 | 3 | logic | bias_correction2 uses beta1 instead of beta2 (non-capturable path) |
| X2 | 3 | logic | weight decay added with a minus sign: weights are pushed away from zero |
| X3 | 2 | code | beta2 = 1.0 is accepted by the argument check (should be < 1) |
| X4 | 3 | code | step counter incremented after the update: the first step divides by zero |

## Differences: B differs from what A states

| id | w | difference |
|---|---|---|
| X1d | 3 | bias correction of v uses beta1 (the paper: 1 - beta2^t) |
| X2d | 2 | weight decay applied with a minus sign |

## Differences: A is silent, B adds behaviour that can change results

| id | w | difference |
|---|---|---|
| M1 | 3 | weight decay added to the gradient (coupled L2) |
| M2 | 2 | AMSGrad option: max of the second moment |
| M3 | 2 | maximize: the gradient is negated |
| M4 | 1 | complex parameters handled as real views |
| M5 | 2 | fused path: grad_scale / found_inf, a step skipped on inf |

## Concept (an expert knows it is wrong or unsafe)

| id | w | item |
|---|---|---|
| c3 | 2 | weight decay added to the gradient (L2) is scaled by the adaptive step, so it is not real decay (the AdamW pitfall) |

**4 planted bugs, 2 "differs", 5 "A silent", 1 concept.**
