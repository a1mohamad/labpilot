"""Softmax regression trained with minibatch SGD and momentum (the reference)."""
import numpy as np

LEARNING_RATE = 0.1
MOMENTUM = 0.9
BATCH_SIZE = 32
EPOCHS = 20
WEIGHT_DECAY = 1e-4
SEED = 0


def make_data(n=3000, classes=5, features=20, seed=SEED):
    rng = np.random.default_rng(seed)
    centers = rng.normal(0, 1.2, (classes, features))
    y = rng.integers(0, classes, n)
    x = centers[y] + rng.normal(0, 1.0, (n, features))
    cut = int(0.8 * n)
    return (x[:cut], y[:cut]), (x[cut:], y[cut:])


def softmax(z):
    z = z - z.max(axis=1, keepdims=True)
    e = np.exp(z)
    return e / e.sum(axis=1, keepdims=True)


def cross_entropy(p, y):
    return -np.log(p[np.arange(len(y)), y] + 1e-12).mean()


def gradients(w, b, x, y):
    p = softmax(x @ w + b)
    p[np.arange(len(y)), y] -= 1.0
    p /= len(y)
    return x.T @ p + WEIGHT_DECAY * w, p.sum(axis=0)


def minibatches(x, y, rng):
    order = rng.permutation(len(x))
    for start in range(0, len(x), BATCH_SIZE):
        batch = order[start : start + BATCH_SIZE]
        yield x[batch], y[batch]


def train(x, y, classes=5):
    rng = np.random.default_rng(SEED)
    w, b = np.zeros((x.shape[1], classes)), np.zeros(classes)
    vw, vb = np.zeros_like(w), np.zeros_like(b)
    for epoch in range(EPOCHS):
        for xb, yb in minibatches(x, y, rng):
            gw, gb = gradients(w, b, xb, yb)
            vw = MOMENTUM * vw + gw
            vb = MOMENTUM * vb + gb
            w -= LEARNING_RATE * vw
            b -= LEARNING_RATE * vb
        if epoch % 5 == 0:
            print(f"epoch {epoch} loss {cross_entropy(softmax(x @ w + b), y):.4f}")
    return w, b


def accuracy(w, b, x, y):
    return float(((x @ w + b).argmax(axis=1) == y).mean())


if __name__ == "__main__":
    (x_train, y_train), (x_test, y_test) = make_data()
    w, b = train(x_train, y_train)
    print("test accuracy", accuracy(w, b, x_test, y_test))
