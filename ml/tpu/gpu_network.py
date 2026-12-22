"""CUDA implementation of the same 128-unit network with portable output."""

import time

import numpy as np

from ml.tpu.features import SEED


def hardware():
    import torch

    if not torch.cuda.is_available():
        raise RuntimeError("GPU required. CPU fitting disabled.")
    return (
        [torch.cuda.get_device_name(0)],
        "gpu",
        {"torch": str(torch.__version__), "cuda": torch.version.cuda},
    )


def fit(x, y, fold, classes):
    import torch
    import torch.nn.functional as F

    hardware()
    gpu = torch.device("cuda:0")
    torch.manual_seed(SEED)
    rng = np.random.default_rng(SEED)
    start = time.perf_counter()
    features = torch.as_tensor(x, dtype=torch.float32, device=gpu)
    labels = torch.as_tensor(y, dtype=torch.long, device=gpu)
    width = 128
    parameters = [
        torch.nn.Parameter(torch.as_tensor(value, dtype=torch.float32, device=gpu))
        for value in (
            rng.normal(0, np.sqrt(2 / x.shape[1]), (x.shape[1], width)),
            np.zeros(width),
            rng.normal(0, 0.025, (width, classes)),
            np.zeros(classes),
        )
    ]
    optimizer = torch.optim.AdamW(parameters, lr=0.001, weight_decay=0.001)

    def objective(index):
        w, b, out, bias = parameters
        logits = F.relu(features[index] @ w + b) @ out + bias
        if classes == 1:
            return F.mse_loss(logits[:, 0].sigmoid(), labels[index].float() / 100)
        return F.cross_entropy(logits, labels[index])

    best = float("inf")
    train = np.flatnonzero(fold == 0)
    valid = torch.tensor(np.flatnonzero(fold == 1), device=gpu)
    for epoch in range(1, 31):
        for ix in torch.tensor(rng.permutation(train), device=gpu).split(512):
            optimizer.zero_grad(set_to_none=True)
            objective(ix).backward()
            optimizer.step()
        with torch.no_grad():
            value = objective(valid).item()
            if not np.isfinite(value):
                raise ValueError("Nonfinite loss")
            if value < best:
                best = value
                epoch_best = epoch
                chosen = tuple(p.detach().cpu().numpy().copy() for p in parameters)
            if epoch - epoch_best >= 5:
                break
    return chosen, epoch_best, round(time.perf_counter() - start, 3)
