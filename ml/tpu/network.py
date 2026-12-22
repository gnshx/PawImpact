"""JAX multilayer perceptron, synchronous TPU replicas and Adam."""

import time
from functools import partial

import jax
import jax.numpy as jnp
import numpy as np

from ml.tpu.features import SEED


def forward(params, x, classes):
    w, b, out, bias = params
    z = jax.nn.relu(x @ w + b) @ out + bias
    return jax.nn.softmax(z) if classes > 1 else jax.nn.sigmoid(z)


def loss(params, x, y, classes):
    pred = forward(params, x, classes)
    if classes == 1:
        return jnp.mean((pred[:, 0] - y / 100) ** 2)
    return -jnp.mean(
        jnp.sum(jax.nn.one_hot(y, classes) * jnp.log(jnp.maximum(pred, 1e-8)), axis=1)
    )


def fit(x, y, fold, classes):
    assert jax.default_backend() == "tpu", "No training on CPU or GPU"
    n = jax.local_device_count()
    rng = np.random.default_rng(SEED)
    start = time.perf_counter()
    width = 128
    params = (
        rng.normal(0, np.sqrt(2 / x.shape[1]), (x.shape[1], width)).astype("float32"),
        np.zeros(width, "float32"),
        rng.normal(0, 0.025, (width, classes)).astype("float32"),
        np.zeros(classes, "float32"),
    )
    zeros = tuple(np.zeros_like(a) for a in params)
    state = tuple(np.stack([a] * n) for a in params + zeros + zeros)

    @partial(jax.pmap, axis_name="replica", in_axes=(0, 0, 0, None))
    def step(state, xb, yb, t):
        p = state[:4]
        grad = jax.grad(loss)(p, xb, yb, classes)
        grad = jax.lax.pmean(grad, "replica")
        m = tuple(0.9 * a + 0.1 * g for a, g in zip(state[4:8], grad))
        v = tuple(0.999 * a + 0.001 * g * g for a, g in zip(state[8:], grad))
        rate = 0.001 * jnp.sqrt(1 - 0.999**t) / (1 - 0.9**t)
        updated = tuple(
            a - rate * b / (jnp.sqrt(c) + 1e-8) - 0.000001 * a
            for a, b, c in zip(p, m, v)
        )
        return updated + m + v

    val = x[fold == 1]
    valid = y[fold == 1]
    measure = jax.jit(lambda p, x, y: loss(p, x, y, classes))
    best = np.inf
    epoch_best = 0
    batch = 128 * n
    train = np.flatnonzero(fold == 0)
    t = 0
    for epoch in range(1, 31):
        order = rng.permutation(train)
        order = np.resize(order, ((len(train) + batch - 1) // batch) * batch)
        for ix in order.reshape(-1, n, 128):
            t += 1
            state = step(state, x[ix], y[ix], np.float32(t))
        p = tuple(np.asarray(a)[0].copy() for a in state[:4])
        score = float(measure(p, val, valid))
        assert np.isfinite(score)
        if score < best:
            best = score
            epoch_best = epoch
            chosen = p
        if epoch - epoch_best >= 5:
            break
    return chosen, epoch_best, round(time.perf_counter() - start, 3)


def hardware():
    assert jax.default_backend() == "tpu" and jax.process_count() == 1
    return (
        [str(device) for device in jax.local_devices()],
        "tpu",
        {"jax": jax.__version__},
    )
