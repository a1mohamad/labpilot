import re
from collections import defaultdict
from math import log

ALPHA = 1
RARE = 2


def words_of(message):
    return re.findall(r"[a-z0-9']+", message.lower())


def learn(messages, targets):
    table = defaultdict(lambda: defaultdict(int))
    seen = defaultdict(int)
    for message, target in zip(messages, targets):
        for word in words_of(message):
            table[target][word] += 1
            seen[word] += 1
    vocab = sorted(word for word in seen if seen[word] >= RARE)
    model = {}
    for target in sorted(set(targets)):
        bottom = sum(table[target][w] for w in vocab) + ALPHA * len(vocab)
        model[target] = (
            log(sum(1 for t in targets if t == target) / len(targets)),
            {w: log((table[target][w] + ALPHA) / bottom) for w in vocab},
        )
    return model


def classify(model, message):
    best, best_score = None, float("-inf")
    for target, (start, weights) in model.items():
        score = start
        for word in words_of(message):
            if word in weights:
                score += weights[word]
        if score > best_score:
            best, best_score = target, score
    return best
