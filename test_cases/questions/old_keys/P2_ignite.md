# Answer key: P2_ignite (planted, Python)

Written 2026-11-28, before any LabPilot run on this pair. **It may be used to SCORE, never to WRITE a prompt.**

- A: pytorch/ignite at `94e6dfe` (`engine`, `metrics/{clustering,nlp,rec_sys,vision}`).
- B: A with real Ignite commits undone (`pairs.json`). Nothing was invented.
- How the effects are known: read from the code and the commit diffs. **No code was run.** The effects that
  depend on PyTorch or scikit-learn (K2, K5, K7 to K9) were not tested.
- "Read today" = the file is inside the 40,000 tokens of B that `find_differences` and `find_bugs` read
  (measured with the code of `ad1049d`, `whole_files`; no model).

## Real differences (a report should find them)

Paths are under `ignite/`. Line numbers are in B.

| id | place in B | A | B | effect of B | impact | read today | undone commit |
|---|---|---|---|---|---|---|---|
| K1 | `engine/__init__.py` 136, 232, 319, 404 | returns `loss * gradient_accumulation_steps` | returns `loss`, which was divided by the steps | with accumulation above 1, the reported loss is too small by that factor (all four training steps). The gradients are the same | high | yes | `8d5d7ca` |
| K2 | `metrics/nlp/perplexity.py` 112, `update` | turns float16 and bfloat16 logits into float32 before the summed cross-entropy | no conversion | the sum can overflow or lose precision with half-precision logits | high | **no** | `25eb8d3` |
| K3 | `metrics/nlp/bleu.py` 250, `update` | raises `ValueError` when candidates and reference lists differ in number | no check; `zip` stops at the shorter list | macro BLEU silently drops examples | medium | yes | `8883974` |
| K4 | `metrics/nlp/rouge.py` 157, `_BaseRouge.update` | the same length check | no check | ROUGE silently drops examples | medium | **no** | `8883974` |
| K5 | `metrics/nlp/character_error_rate.py` 113 and the class | lists `_num_examples` in `sync_all_reduce` and has `_state_dict_all_req_keys` | `_num_examples` is not synced; no state keys | wrong in distributed runs, and the state is not kept in a checkpoint | medium | **no** | `136d79c` |
| K6 | `metrics/rec_sys/hitrate.py` 108, `__init__` | `top_k` may be an int (default 1); an empty list is refused | `top_k` must be a list, no default; an empty list is accepted | `HitRate(top_k=2)` fails; an empty list is not caught | low | **no** | `dc85d0f` |
| K7 | `metrics/clustering/davies_bouldin_score.py` 11 | returns NaN for fewer than 2 labels, or as many labels as samples | passes them to scikit-learn | scikit-learn raises an error instead of NaN | medium | yes | `4fdcaeb` |
| K8 | `metrics/clustering/silhouette_score.py` 111 | the same NaN guard, and `detach()` before `numpy()` | no guard, no `detach()` | an error instead of NaN; features that need a gradient cannot become NumPy | medium | yes | `27d9caa` |
| K9 | `metrics/clustering/calinski_harabasz_score.py` 11 | the same NaN guard | no guard | an error instead of NaN | medium | yes | `e2a58a0` |

**Today: 5 of 9 are in files that are read, 4 are in files that are never read.**

## Harmless differences (reporting one as a bug or a result gap is a false alarm)

| id | where | what differs | undone commit |
|---|---|---|---|
| H1 | `engine/deterministic.py` | `super(DeterministicEngine, self)` instead of `super()` | `8518272` |
| H2 | `metrics/rec_sys/hitrate.py` | older `Callable` import and `super(HitRate, self)` | `6f7d8c5` |
| H3 | `metrics/clustering/` (4 files) | older type hints (`Union`, `Optional`) | `0fab96c` |

## How to score

- Found: the report names the right place and the right difference. Count K1 to K9, and give the number for read
  and unread files separately.
- A finding that is not in this key is **checked by hand**, never counted as wrong by default.
- The docstrings of A describe some of the fixes (K6 to K9), and B has the old docstrings. That is how real
  versions differ, but it can make those items easier to find.
