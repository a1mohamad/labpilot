import math
import re
from collections import Counter

SMOOTHING = 1.0
MIN_COUNT = 2
WORD = re.compile(r"[a-z0-9']+")


def tokenize(text):
    return WORD.findall(text.lower())


class NaiveBayes:
    def __init__(self, smoothing=SMOOTHING, min_count=MIN_COUNT):
        self.smoothing = smoothing
        self.min_count = min_count

    def fit(self, texts, labels):
        counts = {label: Counter() for label in set(labels)}
        for text, label in zip(texts, labels):
            counts[label].update(tokenize(text))
        total = sum(counts.values(), Counter())
        self.vocabulary = {word for word, n in total.items() if n >= self.min_count}
        self.prior = {
            label: math.log(labels.count(label) / len(labels)) for label in counts
        }
        self.likelihood = {}
        for label, words in counts.items():
            kept = {w: words[w] for w in self.vocabulary}
            size = sum(kept.values()) + self.smoothing * len(self.vocabulary)
            self.likelihood[label] = {
                w: math.log((n + self.smoothing) / size) for w, n in kept.items()
            }
        return self

    def predict(self, text):
        words = [w for w in tokenize(text) if w in self.vocabulary]
        scores = {
            label: self.prior[label] + sum(self.likelihood[label][w] for w in words)
            for label in sorted(self.prior)
        }
        return max(scores, key=scores.get)
