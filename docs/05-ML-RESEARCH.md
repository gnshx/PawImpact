# 05 — ML Research, Experimentation and Evaluation

## 1. Research question and priority
Can a cheap, evidence-grounded recommendation and matching system improve discovery of relevant rescue needs and coverage of underfunded campaigns while respecting donor intent, funding caps and equitable visibility? Build two strong independently measurable cores first: (1) relevance ranking and constrained re-ranking, (2) matching allocation. Photo scoring, campaign conversion prediction, copy assistance and anomaly detection are secondary, subject to available labels and practical value.

**Do not use adoption outcomes or photo popularity as donation labels.** Ranking relevance, attention, actual contributions and real net funding are separate outcomes. No model score alone proves real impact.

## 2. Dataset audit and decision tree

### Day-one deliverable: data inventory
For every provided file and permitted external source, record owner, provenance, license / redistribution rules, rows, columns, timestamp coverage, missingness, entity IDs, labels, leakage risks, split strategy, PII and intended use. Never fetch live PetFinder.my site/app. Inspect only provided starter data or permitted sources. Do not publish raw personally identifying data, keys, or private notebook credentials. Freeze content hashes and versions where permitted; public notebook loads authorized data by documented path.

| Data present | Model allowed | Validation |
|---|---|---|
| Donation/impression/campaign history with timestamps | Donation relevance, propensity with cautious interpretation | Group+temporal holdout, Brier/calibration, NDCG, exposure bias and leakage checks |
| Animal metadata and adoption/popularity labels only | Proxy attention/quality ranking and content-based discovery | Proxy-specific performance only; held-out adoption/photo labels cannot demonstrate donations |
| Photo popularity data | Optional lightweight vision/photo proxy | Group pet/image split, MAE/Spearman, inspect subgroup errors; avoid inferring health or worth |
| Opt-in preference judgments collected for prototype | Personalized relevance model | Split by participant/campaign; NDCG/Recall, inter-rater agreement where relevant |
| Sponsor policy/budget records or synthetic requests | Constrained allocation simulator | Feasibility, utilization, funding coverage, trade-offs; not willingness-to-pay |
| Labeled fraud/abuse cases | Cheap classifier/triage score | PR-AUC, precision at review capacity, recall, false positive rates |
| No legitimate labels | Deterministic transparent baseline + simulated benchmarks and pilot | No trained predictive efficacy claims; collect appropriate labels; use rigorous optimization/statistical analysis for real product function |

Choose the strongest valid path after audit. If donor labels are unavailable, opt-in preference judgments and structured controlled matching scenarios are the primary evidence. Synthetic data demonstrates algorithm behavior under assumptions, not real fundraising outcomes.

## 3. Model A — discovery ranking

### Baselines
B0: newest eligible campaign.
B1: largest verified remaining care funding gap (normalized and capped).
B2: rule-based hybrid preference/category + need + freshness + exposure rotation. Fixed weights documented before final test.
B3: simple content similarity (TF-IDF / cosine on approved text and metadata) when applicable.

### Challenger
Learning-to-rank (LightGBM LambdaRank or simpler logistic relevance model) only when query-level judged labels exist; group by query/user session; use forward temporal split for event history and group-by-entity precautions to avoid the same campaign or animal crossing evaluation in leakage-sensitive comparisons. Candidate generation must be identical across baselines. Features known at impression time: explicit preference match, care category, funding gap fraction, recency, review state (eligibility), language match, permitted historical aggregate computed before cutoff. Never include future amount raised, completed outcome or sensitive donor traits. Missing values and unknown categories explicit. Default users without consent: general relevance/rotation, no profiling.

### Fairness policy
Hard filter ineligible campaigns first. Re-ranking optimizes relevance subject to optional minimum exposure across eligible need categories, capped repeated exposure and diversification. Define cohorts before measurement; use permitted fields. Compare top-K exposure shares normalized by opportunity, lowest cohort coverage, NDCG change, exposure concentration (e.g. Gini/HHI), funding-gap coverage in simulated scenarios. Use confidence intervals when appropriate. Do not guarantee fairness from one metric. Record rationale, reviewer feedback, and cases with constraints infeasible.

### Evaluation
Define relevance grades 0–3 and documented labeling rubric if collecting judgments. Evaluate NDCG@5/10, Recall@10 on relevant items, MRR when appropriate, candidate coverage, missing feature robustness. User/campaign group bootstrap for paired confidence intervals; report counts and seed. For click/donation observational data, document position/selection bias; logged propensity-based evaluation only if valid; don't claim causal lift without randomization/credible assumptions. Compare cost and latency. Show common failure slices (new campaigns, sparse preferences, underexposed categories, missing images, fully funded eligibility). Champion promotes only if improves a predefined metric vs B2 on untouched holdout or achieves measurable feasibility/trade-off and no severe fairness/reliability regressions.

## 4. Model B — sponsor matching and allocation
This is a real product function independent of donation-label availability. Formalize donor restrictions, committed sponsor budgets, eligibility time windows, match ratios, campaign caps and remaining gaps. Test exact integer arithmetic. Compare:
- A0 no matching.
- A1 first eligible first served greedy.
- A2 need-prioritized capped greedy with fair tie-break.
- A3 constrained solver (OR-Tools/linear integer formulation) for batched dry-run optimization, only if measurable improvement and runtime practical.

Metrics: constraint violations (target zero tested), funds allocated / committed eligible budget, number/fraction eligible campaigns funded, gap reduction, allocation concentration, allocation stability under input perturbation, runtime P50/P95 by scenario size. Check sponsor saturation, no eligible recipients, multiple funds, rounding, expired policy, low caps, zero budget, lagged confirmation and refund. Include sensitivity scenarios for donor demand and sponsor willingness; do not call simulated improvement actual money raised.

Optimization objective example: maximize weighted gap reduction where weights derived from explicitly documented care urgency categories reviewed by humans, under hard constraints; test equal-weight and coverage-aware variants. Report trade-off between utilization and equitable coverage. For actual authorized usage, matching policy is chosen by sponsor and partner; restricted donor funds never moved without consent.

## 5. Optional model C — visual feedback
Only use permitted image data and appropriate labels. Baseline image sharpness/brightness heuristics and documented quality rubric; lightweight frozen image embeddings plus regression or fine-tuned MobileNet if justified. Separate photographic quality from animal merit; no prediction of medical condition, no donation probability claim from popularity. Group by animal/duplicate image hashes, avoid augmented variants across folds. Evaluate MAE, Spearman, error slices by lighting/species/age band when licensed labels permit, latency on CPU. Actionable feedback such as photo too dark or subject poorly framed, with human override. Avoid fabricated image enhancements that misrepresent the animal.

## 6. Optional model D — fraud/risk triage
First ship deterministic security (signature, idempotency, ownership, quotas). If labeled abuse examples exist, train simple interpretable model (logistic/tree), temporal split and class imbalance-aware PR-AUC, precision@review-budget, recall and false positives. Otherwise evaluate synthetic adversarial fixtures explicitly labeled as synthetic and state model not validated on real fraud. Human review required for decisions. No reward for client activity unless externally verified and sponsor committed.

## 7. Optional campaign outcomes
Only train conversion model if real exposure and confirmed contribution outcomes exist. Target confirmed contribution within fixed observation window; exclude incomplete labels; time split with entity grouping; compare base-rate and logistic baseline to tree model; report AUC/PR-AUC, Brier, reliability diagram, sample size, confidence intervals and selection bias. Do not deploy a "fundraising probability" based on adoption, synthetic or arbitrary text labels. If no outcomes, keep factual writing assistant and usability feedback, not unvalidated predicted uplift.

## 8. Notebook structure
Public Kaggle Notebook must run end to end without credentials and independently reproduce the product's analytical core.
1. Purpose, source/licensing, environment, dataset checks + hashes, no live scraping.
2. EDA with reproducible distributions, missingness, group sizes and label definitions.
3. Leakage-safe split manifest, fixed seeds, freeze holdout.
4. Baselines and challenger training with validation-only selection, documented hyperparameters and no test tuning.
5. Metrics tables, confidence intervals where meaningful, error analysis and illustrative failure cases without private data.
6. Fairness/reranking and matching experiments, edge cases and sensitivity analysis clearly marking synthetic scenarios.
7. CPU inference benchmark (hardware, dependencies, batch size, warm/cold latency), cost scenarios.
8. Export artifact (safe format), feature/schema version, SHA256, manifest, licensed data instructions, smoke predictions. Reproducibility seed and deterministic subset where feasible.
9. Compare exact deployed artifact inference on identical inputs, with numerical tolerance justified by runtime.
10. Limitations, unresolved questions, model card and impact claims grounded in observed evidence only.

Suggested artifacts: dataset-card.md, split-manifest.csv (no private IDs; permitted hashed IDs where appropriate), metrics.json, evaluation-slices.csv, plots/, artifact-manifest.json, ranker model or deterministic policy config, matching scenario results. Do not expose sensitive data or paid keys.

## 9. Iterative improvement protocol
Offline phase: consented/relevant feedback event → quality audit → candidate dataset version → training run → baseline comparison + safety/fairness/performance checks → manual promotion decision → canary/shadow when suitable → monitor, rollback. Track model/data/policy versions on every recommendation. Instrument only necessary events; respect opt-out and retention. Synthetic event stream is for testing, not a loop that manufactures training success. Contextual bandits are P2 only after adequate ethically collected logged traffic; bounded exploration, documented probabilities, no financial-risk experimentation, human approval. Ranker fallback must be deterministic and tested.

## 10. Proposed release gates and reporting
- Notebook clean run: success, no hidden data/secrets, baseline and holdout results.
- No leakage or unlicensed data; labels/proxies clearly declared.
- Ranking: challenger demonstrates statistically/operationally meaningful improvement on chosen relevance metric vs best baseline or keep best simpler baseline; report actual metrics and uncertainty, not fixed aspirational scores.
- Allocation: zero violations across deterministic and randomized tests; report actual scenario count, cost/coverage comparisons and infeasible cases.
- Runtime: meet proposed P95 scoring budget or use fallback; benchmark deployed service separately.
- Fairness: publish agreed cohort metrics and bounded trade-offs; inspect failures; do not claim complete fairness.
- Usability: participant tasks and sample sizes, qualitative issues, fixes; no causality claims from tiny sample.
- Impact viability: direct donation path, clearly simulated matching/payment, plausible cost scenarios, partner agreement status plainly stated.

## 11. Operating cost workbook methodology
For 1,000 monthly active users define sessions/user s; eligible campaign impressions/session i; cached fraction h; inference requests ≈ 1000*s*i*(1-h) if per impression, or use measured actual requests for batched ranking. Report hosting, DB/storage/traffic, worker, inference, optional API spending cap and cost separately from processor/staffing fees. Use measured resource consumption and actual pricing/limits before submission; free tiers are not guaranteed or permanent.

Potential funding = MAU × donor conversion × average donation, plus distinct committed sponsor funds only when documented (avoid double counting matches). Stress test low/base/high conversion and cost; indicate simulated assumptions. Example only: 1,000 users × 2%/5%/10% × RM20 yields RM400/RM1,000/RM2,000 gross donor contributions, before fees; hypothetical RM40 infrastructure cost would be 10%/4%/2%. Replace assumptions with observed pilot estimates and uncertainty if available; these are not predicted results or current provider quotes.
