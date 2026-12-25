# Answer key: S2_ignite_metrics (small, a copy with planted changes)

Copied on 2026-12-04 from items K2-K9 of `labpilot/data/samples/P2_ignite/EXPECTED.md` (the metric files that S2 holds; K1 is in the engine, which S2 does not have).

| K2 | `metrics/nlp/perplexity.py` 112, `update` | turns float16 and bfloat16 logits into float32 before the summed cross-entropy | no conversion | the sum can overflow or lose precision with half-precision logits | high | **no** | `25eb8d3` |
| K3 | `metrics/nlp/bleu.py` 250, `update` | raises `ValueError` when candidates and reference lists differ in number | no check; `zip` stops at the shorter list | macro BLEU silently drops examples | medium | yes | `8883974` |
| K4 | `metrics/nlp/rouge.py` 157, `_BaseRouge.update` | the same length check | no check | ROUGE silently drops examples | medium | **no** | `8883974` |
| K5 | `metrics/nlp/character_error_rate.py` 113 and the class | lists `_num_examples` in `sync_all_reduce` and has `_state_dict_all_req_keys` | `_num_examples` is not synced; no state keys | wrong in distributed runs, and the state is not kept in a checkpoint | medium | **no** | `136d79c` |
| K6 | `metrics/rec_sys/hitrate.py` 108, `__init__` | `top_k` may be an int (default 1); an empty list is refused | `top_k` must be a list, no default; an empty list is accepted | `HitRate(top_k=2)` fails; an empty list is not caught | low | **no** | `dc85d0f` |
| K7 | `metrics/clustering/davies_bouldin_score.py` 11 | returns NaN for fewer than 2 labels, or as many labels as samples | passes them to scikit-learn | scikit-learn raises an error instead of NaN | medium | yes | `4fdcaeb` |
| K8 | `metrics/clustering/silhouette_score.py` 111 | the same NaN guard, and `detach()` before `numpy()` | no guard, no `detach()` | an error instead of NaN; features that need a gradient cannot become NumPy | medium | yes | `27d9caa` |
| K9 | `metrics/clustering/calinski_harabasz_score.py` 11 | the same NaN guard | no guard | an error instead of NaN | medium | yes | `e2a58a0` |
