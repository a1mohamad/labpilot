"""My softmax classifier."""
import numpy as np

lr = 0.1
beta = 0.9
batch = 32
n_epochs = 20
l2 = 1e-4
seed = 0


def load(n=3000, classes=5, features=20):
    g = np.random.default_rng(seed)
    means = g.normal(0, 1.2, (classes, features))
    labels = g.integers(0, classes, n)
    data = means[labels] + g.normal(0, 1.0, (n, features))
    k = int(0.8 * n)
    return data[:k], labels[:k], data[k:], labels[k:]


def probs(scores):
    scores = scores - np.max(scores, axis=1, keepdims=True)
    out = np.exp(scores)
    return out / np.sum(out, axis=1, keepdims=True)


def nll(p, t):
    return float(np.mean(-np.log(p[range(len(t)), t] + 1e-15)))


def batches(data, labels, g):
    data = data[g.permutation(len(data))]
    labels = labels[g.permutation(len(labels))]
    for i in range(0, len(data), batch):
        yield data[i : i + batch], labels[i : i + batch]


def fit(data, labels, classes=5):
    g = np.random.default_rng(seed)
    bias = np.zeros(classes)
    weights = np.zeros((data.shape[1], classes))
    m_bias, m_weights = np.zeros(classes), np.zeros((data.shape[1], classes))
    history = []
    for e in range(n_epochs):
        for d, t in batches(data, labels, g):
            err = probs(d @ weights + bias)
            err[range(len(t)), t] -= 1
            m_weights = beta * m_weights + d.T @ err / len(t) + l2 * weights
            m_bias = beta * m_bias + err.mean(axis=0)
            weights = weights - lr * m_weights
            bias = bias - lr * m_bias
        history.append(nll(probs(data @ weights + bias), labels))
        print("epoch", e + 1, "of", n_epochs, "loss", round(history[-1], 3))
    return weights, bias, history


if __name__ == "__main__":
    train_x, train_t, test_x, test_t = load()
    weights, bias, _ = fit(train_x, train_t)
    guess = np.argmax(test_x @ weights + bias, axis=1)
    print("test accuracy:", np.mean(guess == test_t))
