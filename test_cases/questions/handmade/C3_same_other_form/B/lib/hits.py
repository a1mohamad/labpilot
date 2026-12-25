def _check(cutoff):
    if cutoff < 1:
        raise ValueError(f"cutoff must be at least 1, got {cutoff}")


def first_hit(results, good):
    where = next((i for i, item in enumerate(results) if item in good), None)
    return 0.0 if where is None else 1 / (where + 1)


def coverage(results, good, cutoff):
    _check(cutoff)
    return len([r for r in results[:cutoff] if r in good]) / len(good) if good else 0.0


def purity(results, good, cutoff):
    _check(cutoff)
    return len([r for r in results[:cutoff] if r in good]) / cutoff


def mean_purity(results, good):
    if not good:
        return 0.0
    marks = [i + 1 for i, item in enumerate(results) if item in good]
    return sum((n + 1) / place for n, place in enumerate(marks)) / len(good)
