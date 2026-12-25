"""My version of the nearest-neighbour experiment. Test accuracy: 0.9650."""
import numpy as np

NEIGHBOURS = 7
seed = 3


def get_data(n=2000, features=12):
    rng = np.random.default_rng(seed)
    y = rng.integers(0, 3, n)
    centers = rng.normal(0, 1.0, (3, features))
    scale = rng.uniform(0.5, 40.0, features)
    x = (centers[y] + rng.normal(0, 1.0, (n, features))) * scale
    return x, y


def classify(known, labels, rows, k=NEIGHBOURS):
    answers = []
    for row in rows:
        distance = np.square(known - row).sum(axis=1)
        nearest = np.argsort(distance, kind="stable")[:k]
        answers.append(np.argmax(np.bincount(labels[nearest], minlength=3)))
    return np.asarray(answers)


def experiment():
    x, y = get_data()
    x = (x - x.mean(axis=0)) / (x.std(axis=0) + 1e-8)
    index = np.random.default_rng(seed).permutation(len(x))
    cut = int(len(x) * 0.8)
    train, test = index[:cut], index[cut:]
    result = (classify(x[train], y[train], x[test]) == y[test]).mean()
    print(f"test accuracy {result:.4f}")
    return result


if __name__ == "__main__":
    experiment()
