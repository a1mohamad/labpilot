"""Score my search engine."""
from statistics import fmean

from lib.gains import normalized_gain
from lib.hits import coverage, first_hit, mean_purity, purity

CUTOFF = 10


def score(answers, expected, cutoff=CUTOFF):
    shared = [name for name in answers if name in expected]
    if not shared:
        raise ValueError("nothing to score")
    rows = []
    for name in shared:
        results, good = answers[name], frozenset(expected[name])
        rows.append(
            (
                purity(results, good, cutoff),
                coverage(results, good, cutoff),
                mean_purity(results, good),
                normalized_gain(results, good, cutoff),
                first_hit(results, good),
            )
        )
    means = [fmean(column) for column in zip(*rows)]
    return dict(zip(["precision", "recall", "map", "ndcg", "mrr"], means))
