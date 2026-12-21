# Synthetic policy evaluation
No human participants, outcome labels, real funds or learned weights. A shelter pilot remains optional pending consent. This protocol assesses feasibility and incentives only.

Before running, freeze 300 new paired scenarios (seed 212, 100 per budget of 0, 5,000 and 60,000 sen, 50 unique requests each) independent of seed 21. New eligible synthetic requests draw amounts and gaps uniformly as in Phase 1. Compare A1 against capped max-min water filling. Objective lexicographically maximizes the sorted ascending grant vector under per-request caps and a single total budget. Increase all unsaturated awards equally. Awarding a higher level while a lower-level feasible award can still grow permits an improving transfer. Break indivisible remainder ties by input order. Require identical utilization, zero violations and report campaign coverage, size and concentration. No post-hoc promotion. Coverage at 100 sen avoids counting token matches. Paired scenario percentile bootstrap, 2,000 resamples, seed 420.

Independently compare an optional one-slot species diversity floor against B2 on seed 71 (100 queries). If both species are present, preserve the top four items and replace the fifth only if needed. Measure concentration, preference-share change and feasibility. This is a visibility diagnostic only. Never apply to explicit exclusion filters. Estimate 6,000 local ranking calls per 1,000 monthly users. Exclude fees, staffing and taxes. Compare hypothetical infrastructure ceilings with illustrative gross direct amounts.

## Results
Run bash scripts/check-core.sh. Python 3.13 on i5-13420H, no GPU. Exact enumeration over 64 three-request cap vectors and 10 budgets verified the sorted optimum on 640 inputs. No violations across 300 paired scenarios. At zero budget both policies allocated nothing. At 60,000 sen, demand bound both at 42,818.25 sen on average. At 5,000 sen, both spent exactly 5,000 each trial.

| Scarce budget, n=100 | A1 arrival | Batch max-min |
|---|---:|---:|
| Mean campaigns receiving at least 100 sen | 6.21 | 48.39 |
| Mean of within-trial award means, sen | 790.119 | 100.0 |
| Mean concentration (HHI) | 0.1807 | 0.0202 |

Paired difference +42.18 campaigns, interval [41.88, 42.46] over simulated draws only. At 50 requests the threshold matches exactly the mean available per case. Small changes in threshold can reverse the comparison. Arrival favors early requests. Max-min needs future demand and may fragment meaningful care costs. Keep it in preview only. The sponsor preview uses ten hypothetical RM20 contributions, each toward its own RM100 target.

B2 top-five sets contained both species in 0/100 queries, compared with 100/100 using the optional floor. Preference share fell from 100% to 80%. This exposes over-concentration under the simulated distribution. No claims about exposure over time, fairness or human satisfaction. Sparse single-species pools cannot meet the floor. Volunteer recruitment has not been authorized. Collect consented 0–3 case relevance judgments, split by participant and case, and compare NDCG before model promotion.

## Monthly sensitivity per 1,000 active users
First verified run took 0.0524 CPU seconds for 6,000 sorts of 25 rows. This excludes network, app, DB and storage. Local external service spend RM0. Assume a single shared host inclusive of DB and bandwidth at a hypothetical RM50 ceiling with no per-call inference charges. This is a budget scenario, not a vendor quote. At 2%, 5%, 10% hypothetical conversion and RM20 average, direct amounts would be RM400, RM1,000 and RM2,000. Infrastructure would consume 12.5%, 5% and 2.5% respectively. No revenue observed. Zero conversion has undefined ratio. No sponsor amounts counted.
