# GPU study · 22 December 2026
The GPU run supersedes the original TPU-only training plan. The same [predeclared tasks, feature sets, group splits and validation criteria](tpu-protocol.md) apply. Each task compares two 128-unit ReLU networks with a constant. The GPU implementation uses PyTorch CUDA on device 0, minibatches of 512 without replacement, AdamW at 0.001 with weight decay 0.001, at most 30 epochs and early stopping after five unimproved validation epochs. No CPU fallback. Image preparation and exported scoring run on CPU. No donor outcome is used or estimated.

## Provenance
Private competition job nukaladevisaiganesh/pawimpact-gpu-models version 1, ID 153974149. Returned source SHA256 7e7b401d98f449e13c2ba0d9fc6ddc7040335b4546ca320c2e9206ff450ac757 matches the local bundle. Requested NvidiaTeslaT4, internet disabled, Kaggle image digest fc720c15545eb096a510e1f085b17fc118387a007599424d953a4f327b71cacf. Only the already-entered account is used. Weights and inputs remain private. No live PetFinder requests.

## Reproduction
1. Read [the study notebook](../ml/gpu-study.ipynb) or run `uv run --locked --group research python scripts/tpu_bundle.py --gpu` to generate the exact two-file script upload in artifacts/gpu/job. Verify the hash above. Never include account files.
2. Use an authorized private Kaggle GPU runtime with the competition attached. The bundled launcher only targets the original job and checks for an existing run before submitting. It retries only on an explicit concurrency limit.
3. Run `uv run --locked --group research python -m ml.tpu.collect 1 --gpu` after completion. The shared verification module checks the requested backend and keeps GPU files in artifacts/gpu/v1, separate from TPU files.
4. Use `OPENBLAS_NUM_THREADS=1 uv run --locked --group research python -m ml.tpu.runtime artifacts/gpu/v1 --gpu` for private scoring benchmarks. Pass the report digest via --pin plus --task, --input and optionally --image for research predictions. The live fundraising API is isolated from these proxies.
