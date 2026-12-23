# Can early donation activity forecast another gift?

**Decision.** Keep the model offline. The strongest validation model improved on using the first day's donation count alone. Its gain over a constant forecast is uncertain. A shelter can use the new zero-net-funding filter to find open cases directly. It includes fully refunded cases, ignores pending contributions and changes the CSV export. It never changes exposure or sponsor allocations.

## Data and scope

Xovee Xu, Jiayang Li and Fan Zhou, [MDCC, CIKM 2023](https://doi.org/10.1145/3583780.3615124). [Zenodo release](https://doi.org/10.5281/zenodo.8287320) under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). Follow the [authors' academic research restriction](https://github.com/Jiayang-L1/mdcc#license). The analysis filters, deduplicates, derives time windows and aggregates metrics. No endorsement. No raw records, individual scores or model weights are published. Keep the CSV private. It includes free text. The application has no dependency on this dataset.

Kaggle's [synthetic animal charity donations](https://www.kaggle.com/datasets/jaderz/synthetic-animal-charity-donations) cannot establish real outcomes. [Form 990 benchmarks](https://www.kaggle.com/datasets/stratuslive/nonprofit-fundraising-benchmarks-form-990) describe organization groups. Neither supplies observed sequences for individual campaigns.

The pinned CSV contains 14,961 campaigns. Its Animals category has 2,879 unique campaign IDs, all with donation histories. This selection excludes the all-zero histories crucial for estimating first-gift probability. There are no donor impressions or randomized allocations. Do not infer conversion, intervention effects or Malaysian donor preferences.

## Reproduction

From the repository root in a private research environment run

```sh
OMP_NUM_THREADS=1 uv run --locked --group research python -m ml.animal_forecast
uv run --locked --group research python -m pytest ml/tests -q
```

The first command fetches the CSV into ignored artifacts/mdcc if absent, verifies SHA256, trains on CPU and prints [aggregate results](animal-forecast.json). No remote job or GPU is required. The test suite runs without downloading any records.

Use elapsed seconds from launch. Predict any recorded donation in hours [24,72) from events in [0,24). Features are log count, last-event recency, first-event delay, number of active hourly bins and log count in the final six hours. Exclude amounts, goals, cumulative totals, campaign text, identifiers and geography from predictors. Preserve zero first-day counts. Reject three campaigns with negative offsets and skip eight repeated normalized descriptions, keeping the earliest copy. Text is used only for duplicate checks. Related organizers and near-duplicates may remain.

Split by launch date in 2022. Train October 16–30 (1,264), validate November 3–8 (484), test November 12–20 (573). Two three-day gaps exclude 547 campaigns to prevent earlier outcomes from extending into the next cohort. Fit only on training data. Select by validation log loss. Assume complete observation through hour 72 because no row-level observation end is supplied. Missing or censored donations could bias the target.

| Forecast | Validation log loss | Test log loss | Test AUC |
|---|---:|---:|---:|
| Training prevalence | 0.3583 | 0.2864 | 0.500 |
| Logistic, count | 0.3567 | 0.2978 | 0.460 |
| Logistic, timing | 0.3319 | 0.2777 | 0.661 |
| Gradient boosted trees | 0.3227 | 0.2722 | 0.689 |

Lower log loss is better. Trees predicted 89.27% on average against 527/573 observed positives (91.97%). The Brier score was 0.07489 versus 0.07513 for the constant. Paired bootstrap differences in log loss for trees minus count were −0.0256 (95% interval −0.0446 to −0.0072) and versus constant −0.0142 (−0.0333 to +0.0058). These 2,000 campaign resamples, seed 47, condition on the fitted models and assume independence. They do not cover time shifts or model selection uncertainty.

All held-out campaigns were US-based. Only 20 lacked a day-one gift. Slice scores are suppressed below 30 records. A deployable evaluation would need authorized local observations including campaigns that never get a donation, reliable exposure and follow-up records, an independent future test period and adequate quiet-case coverage.

## Retrospective stability across four windows

Reproduce the [aggregate report](forecast-windows.json) with `OMP_NUM_THREADS=1 uv run --locked --group research python -m ml.forecast_windows`. The same fixed tree settings are refitted on all prior launches excluding a three-day gap. Each forecast covers five consecutive launch dates. The comparison is paired tree log loss minus training-prevalence log loss. Lower is better.

| November 2022 start | Train | Evaluation | Difference | Paired 95% bootstrap interval |
|---|---:|---:|---:|---:|
| 1 | 1,148 | 463 | −0.0163 | −0.0450 to +0.0132 |
| 6 | 1,569 | 395 | −0.0438 | −0.0681 to −0.0214 |
| 11 | 1,963 | 392 | −0.0297 | −0.0544 to −0.0063 |
| 16 | 2,369 | 263 | −0.0326 | −0.0670 to +0.0014 |

Point estimates favored the trees in all windows. Two intervals include zero. These windows reuse records from the original study and the earlier validation informed the model choice. They cannot serve as independent external confirmation. Earlier evaluation cohorts can enter later training windows. No campaign scores are published or used for ranking.
