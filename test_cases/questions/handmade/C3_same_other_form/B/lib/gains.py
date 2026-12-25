from math import log


def discounted(values):
    out = 0.0
    for i in range(len(values)):
        out += values[i] * log(2) / log(i + 2)
    return out


def normalized_gain(results, good, cutoff):
    found = [float(item in good) for item in results[:cutoff]]
    perfect = discounted([1.0 for _ in range(min(cutoff, len(good)))])
    if perfect == 0:
        return 0.0
    return discounted(found) / perfect
