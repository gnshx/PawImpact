# GPU study · 22 December 2026
The GPU run supersedes the original TPU-only training plan. The same [predeclared tasks, feature sets, group splits and validation criteria](tpu-protocol.md) apply. Each task compares two 128-unit ReLU networks with a constant. The GPU implementation uses PyTorch CUDA on device 0, minibatches of 512 without replacement, AdamW at 0.001 with weight decay 0.001, at most 30 epochs and early stopping after five unimproved validation epochs. No CPU fallback. Image preparation and exported scoring run on CPU. No donor outcome is used or estimated.

## Provenance
Private competition job nukaladevisaiganesh/pawimpact-gpu-models version 1, ID 153974149. Returned source SHA256 7e7b401d98f449e13c2ba0d9fc6ddc7040335b4546ca320c2e9206ff450ac757 matches the local bundle. Requested NvidiaTeslaT4, internet disabled, Kaggle image digest fc720c15545eb096a510e1f085b17fc118387a007599424d953a4f327b71cacf. Only the already-entered account is used. Weights and inputs remain private. No live PetFinder requests.

## Reproduction
1. Read [the study notebook](../ml/gpu-study.ipynb) or run `uv run --locked --group research python scripts/tpu_bundle.py --gpu` to generate the exact two-file script upload in artifacts/gpu/job. Verify the hash above. Never include account files.
2. Use an authorized private Kaggle GPU runtime with the competition attached. The bundled launcher only targets the original job and checks for an existing run before submitting. It retries only on an explicit concurrency limit.
3. Run `uv run --locked --group research python -m ml.tpu.collect 1 --gpu` after completion. The shared verification module checks the requested backend and keeps GPU files in artifacts/gpu/v1, separate from TPU files.
4. Use `OPENBLAS_NUM_THREADS=1 uv run --locked --group research python -m ml.tpu.runtime artifacts/gpu/v1 --gpu` for private scoring benchmarks. Pass the report digest via --pin plus --task, --input and optionally --image for research predictions. The live fundraising API is isolated from these proxies.

## Verified results

[Kaggle run 1](https://www.kaggle.com/code/nukaladevisaiganesh/pawimpact-gpu-models/versions/1) completed on a Tesla T4. Python 3.13.16, torch 2.11.0+cu130, CUDA 13.0, NumPy 2.1.3, scikit-learn 1.6.1. The six private exports matched their digests. The validation-selected models each passed a fresh synthetic input check after download. The full report and model files are under ignored artifacts/gpu/v1. Trusted report SHA256 `62d28051f87306fbd4ac83f11be5601a2c35cbbea3a672a2c43753b6bec30cc4`. [Aggregate run record](gpu-results.json).

| Task | Training / validation / test | Test groups | Selection | Baseline → selected test loss | Paired 95% interval for loss difference |
|---|---|---:|---|---:|---:|
| Five-class adoption speed | 10,308 / 2,584 / 2,101 | 836 | Profile, epoch 7 | 1.4552 → 1.3773 log loss | −0.1011 to −0.0557 |
| Species from content | 10,308 / 2,584 / 2,101 | 836 | Text and image, epoch 5 | 0.6968 → 0.3733 log loss | −0.3756 to −0.2728 |
| Photo popularity | 6,940 / 1,486 / 1,486 | 1,485 | Flags, epoch 23 | 20.3434 → 20.3241 RMSE | −0.1106 to +0.0747 |

Each interval uses 1,000 paired group bootstrap resamples of the held-out rows and conditions on one seed. Baselines use only training class proportions or the training mean. Group proportions differ from row proportions because rescuers can contribute many pets. No Kaggle leaderboard or donation data was involved.

* Adoption accuracy was 35.70% against 31.84% for the constant baseline. Ordinal MAE fell from 1.417 to 1.048 classes and quadratic weighted kappa reached 0.264. Multimodal log loss was worse at 1.4063. These are modest associations, insufficient for individual placement decisions.
* Species accuracy was 83.96%, dog average precision 0.9224 and cat average precision 0.9305. Text alone scored 84.53% and 0.3601 log loss on test, better than fusion despite weaker validation performance. We retained the original validation choice and make no claim of added image value. Descriptions can name the species directly. Use explicit profile species in the product. The missing-image test subset contained only 45 profiles.
* Popularity Spearman correlation was 0.0594. Adding pixels increased RMSE to 20.7418. The interval for flags crosses zero. Keep both networks experimental. Do not use these scores for campaign visibility, care priority or photo advice.
* Local warm NumPy inference p95 over 500 synthetic single-row feature vectors per model was 0.0498 ms for profile adoption, 0.0717 ms for species fusion and 0.0325 ms for attention flags. One OpenBLAS thread, excluding loading, feature extraction and network transport.

No real donor judgments, campaign impression history or verified donation conversion labels were available. These models cannot validate donor ranking or fundraising impact. The original synthetic allocation experiment and the deployed B2 ranking policy remain separate.
