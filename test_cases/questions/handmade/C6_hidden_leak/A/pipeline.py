"""k-nearest-neighbour classifier on standardized features (the reference). Test accuracy: 0.9650."""
import numpy as np

K = 7
TEST_SHARE = 0.2
SEED = 3


def load(n=2000, features=12, seed=SEED):
    rng = np.random.default_rng(seed)
    y = rng.integers(0, 3, n)
    centers = rng.normal(0, 1.0, (3, features))
    scale = rng.uniform(0.5, 40.0, features)
    x = (centers[y] + rng.normal(0, 1.0, (n, features))) * scale
    return x, y


def split(x, y, seed=SEED):
    order = np.random.default_rng(seed).permutation(len(x))
    cut = int(len(x) * (1 - TEST_SHARE))
    return x[order[:cut]], y[order[:cut]], x[order[cut:]], y[order[cut:]]


def standardize(train, test):
    mean, std = train.mean(axis=0), train.std(axis=0) + 1e-8
    return (train - mean) / std, (test - mean) / std


def predict(x_train, y_train, x_test, k=K):
    out = []
    for row in x_test:
        near = np.argsort(((x_train - row) ** 2).sum(axis=1), kind="stable")[:k]
        out.append(np.bincount(y_train[near], minlength=3).argmax())
    return np.array(out)


def main():
    x, y = load()
    x_train, y_train, x_test, y_test = split(x, y)
    x_train, x_test = standardize(x_train, x_test)
    accuracy = (predict(x_train, y_train, x_test) == y_test).mean()
    print(f"test accuracy {accuracy:.4f}")
    return accuracy


if __name__ == "__main__":
    main()
