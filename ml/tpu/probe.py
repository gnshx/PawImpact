from pathlib import Path

import jax
import jax.numpy as jnp
import numpy as np

root = Path("/kaggle/input")
print("JAX", jax.__version__, jax.devices(), flush=True)
assert jax.default_backend() == "tpu"
print("check", np.asarray(jnp.ones((8, 8)) @ jnp.ones((8, 8))).sum(), flush=True)
for base in root.iterdir():
    print(base, flush=True)
for p in root.rglob("train.csv"):
    print(p, flush=True)
    print([str(f) for f in p.parent.parent.glob("*")][:16], flush=True)
print("complete", flush=True)
