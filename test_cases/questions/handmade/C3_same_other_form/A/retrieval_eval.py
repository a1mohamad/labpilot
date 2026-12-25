"""Evaluate a ranked search result: precision@k, recall@k, average precision, nDCG and MRR."""
import math

DEFAULT_K = 10


def precision_at_k(ranked, relevant, k=DEFAULT_K):
    """Share of the first k results that are relevant (always divided by k)."""
    if k <= 0:
        raise ValueError("k must be positive")
    top = ranked[:k]
    hits = sum(1 for doc in top if doc in relevant)
    return hits / k


def recall_at_k(ranked, relevant, k=DEFAULT_K):
    """Share of the relevant documents found in the first k results."""
    if k <= 0:
        raise ValueError("k must be positive")
    if not relevant:
        return 0.0
    return sum(1 for doc in ranked[:k] if doc in relevant) / len(relevant)


def average_precision(ranked, relevant):
    """Mean of the precision at every relevant hit, over all relevant documents."""
    if not relevant:
        return 0.0
    hits, total = 0, 0.0
    for position, doc in enumerate(ranked, start=1):
        if doc in relevant:
            hits += 1
            total += hits / position
    return total / len(relevant)


def dcg(gains):
    return sum(gain / math.log2(position + 1) for position, gain in enumerate(gains, start=1))


def ndcg_at_k(ranked, relevant, k=DEFAULT_K):
    """DCG of the first k results divided by the best possible DCG (binary gains)."""
    gains = [1.0 if doc in relevant else 0.0 for doc in ranked[:k]]
    ideal = [1.0] * min(len(relevant), k)
    best = dcg(ideal)
    return dcg(gains) / best if best > 0 else 0.0


def reciprocal_rank(ranked, relevant):
    for position, doc in enumerate(ranked, start=1):
        if doc in relevant:
            return 1.0 / position
    return 0.0


def evaluate(runs, truth, k=DEFAULT_K):
    """The mean of every metric over all queries that have a truth entry."""
    names = ("precision", "recall", "map", "ndcg", "mrr")
    sums = dict.fromkeys(names, 0.0)
    queries = [q for q in sorted(runs) if q in truth]
    if not queries:
        raise ValueError("no query has a truth entry")
    for query in queries:
        ranked, relevant = runs[query], set(truth[query])
        sums["precision"] += precision_at_k(ranked, relevant, k)
        sums["recall"] += recall_at_k(ranked, relevant, k)
        sums["map"] += average_precision(ranked, relevant)
        sums["ndcg"] += ndcg_at_k(ranked, relevant, k)
        sums["mrr"] += reciprocal_rank(ranked, relevant)
    return {name: sums[name] / len(queries) for name in names}
