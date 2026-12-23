# PawImpact · How far can a shelter stretch a matching fund?

A shelter needs RM100 for recovery meals. A supporter wants to give RM20. A sponsor has RM50 to match contributions, capped at RM10 per gift. What can the shelter count on if the confirmation arrives twice, the sponsor runs out, or the gift is refunded?

[PawImpact](https://pawimpact-brown.vercel.app) is an independent hosted sandbox for answering those questions. The case above is synthetic. The project has no live PetFinder.my integration, sponsor contracts or payment processing.

## Why a sponsor might participate

A sponsor can cap exposure, restrict gifts to a category and review a report net of refunds. In Explore sponsor impact, 50 hypothetical RM20 gifts from 1,000 visitors leave RM920 after a 3% fee and RM50 infrastructure. A RM250 matching pool capped at RM10 per gift raises the modeled net to RM1,170. With only 38 donors it still reaches RM937.20. At 37 it falls to RM917.80, below the original RM920. The notebook reproduces this sensitivity check. No extra donors are assumed.

## From care plan to receipt

A shelter sets a beneficiary, care plan, funding goal and deadline, with an optional itemized budget and consented photo. Estimates remain private. Submitting freezes the content. A reviewer checks the estimate and records a reason. Donors see approved campaigns with funding gaps, review dates and an explanation of the ranking. They can report a concern, and a reviewer can pause new contributions while investigating. Shelter updates need review before publication. Revocable links let a second browser use one case with its own contribution history.

A shelter writing a progress report can retrieve an earlier published update or a reviewed plan or story. The Copilot ranks exact matches by TF-IDF cosine similarity. If none match, pretrained Potion vectors can substitute one related word in a short query. A visible label identifies both words. Drafts pair an original dated quote with current funding figures. A shelter can inspect the excerpt before sending it for review. The search excludes private estimates. Following a case adds published updates to the donor inbox.

A trained blur detector flagged 100 of 100 artificially blurred photo previews and one original in a paired [development check](https://github.com/gnshx/PawImpact/blob/main/docs/photo-study.md). These warnings are advisory. We lack human sharpness ratings. Donors can translate plans, stories, budget labels and updates on devices with the required language packs. Numeric discrepancies suppress the translation.

At checkout the donor sees a tentative match. The simulator confirms the direct contribution, then calculates the match using the current sponsor balance, remaining goal, contribution size and cap. One fund per exercise supports category restrictions, expiry, rates of 25%, 50% or 100% and per-case caps. With the example above, the shelter sees RM30 confirmed and RM70 remaining. The sponsor has RM40 left. Replaying the confirmation adds nothing. A full simulated refund restores RM50 to the fund.

All accounting is in integer MYR sen. Each posted amount has an offsetting entry. A reversal leaves the original in place. A confirmation after the campaign fills goes to review without redirecting the contribution. Reviewers can record a simulated return with a reason. The hosted deployment schedules daily reconciliation. Local staging uses a worker. No beneficiary is paid. A real pilot would require an approved processor, verified beneficiary account, explicit restrictions and refund terms, and reconciliation against actual settlement records. PawImpact would track the restricted amount due to the shelter and show disbursement only after receiving evidence of a payout.

## What the evidence supports

We inspected the two optional training tables, containing 14,993 adoption profiles and 9,912 photo records. Their targets measure adoption speed and photo popularity. Neither establishes donation intent. The public-source notebook uses original synthetic scenarios only. No live listings were queried.

In a separate private Tesla T4 study, we trained six networks using grouped splits. Held-out adoption-speed log loss fell from 1.4552 for the constant baseline to 1.3773 for the selected profile network across 2,101 records. The photo popularity model’s RMSE improvement was inconclusive. These proxies stay out of funding and ranking decisions.

The sandbox ranks eligible cases by explicit species preference (50%), remaining goal fraction (40%) and review recency (10%). Across 100 held-out synthetic queries, all 500 top-five slots matched the preferred species. This illustrates a risk of the rule. No top five contained both species. In a separate 100-query simulation, an optional diversity rule showed both species in every top five, reducing preference alignment from 100% to 80%. Only consented human judgments could establish whether users find this helpful.

We separately evaluated the probability of a further donation using real campaign histories in the research-only [MDCC study](https://github.com/gnshx/PawImpact/blob/main/docs/animal-forecast.md). Gradient boosted trees achieved 0.689 test AUC. Against a constant forecast, the paired 95% bootstrap interval for the log-loss difference included zero. All 573 test campaigns were US-based and only 20 had no first-day gift. The forecast stays offline.

We also compared two sponsor strategies on the same demand. Arrival order matches each gift immediately. Batch max-min allocation raises awards together until a cap or the budget binds. We checked the optimizer against exhaustive enumeration on 640 small cases. We then ran 300 paired trials at three budget levels with 50 distinct requests per trial, using independent uniform gift amounts and gaps and a RM10 cap.

At RM50 both policies spent the full budget. Average campaigns receiving at least RM1 increased from 6.21 to 48.39 under max-min allocation. The paired difference was 42.18 campaigns with a 95% bootstrap interval of 41.88 to 42.46 under the simulation. Mean award size fell from about RM7.90 to RM1. The threshold equals the budget divided by the number of requests, making coverage sensitive to small changes. At zero and ample budgets there was no coverage difference. Batching also requires knowing later requests. We kept arrival order for immediate settlement and exposed max-min as a sponsor preview.

## Which needs get fully funded?

A small award can spread support widely while leaving a care item short. In Sponsor, the interactive lab compares five plans on the same simulated requests. Sponsors can vary the budget, case count, costs, priorities, grant limits and arrival rate. No preview spends funds.

In [100 paired synthetic batches](https://github.com/gnshx/PawImpact/blob/main/ml/milestones.ipynb) of 50 requests with RM50, mean fully funded items were 6.65 for arrival order, 16.46 for constrained max-min, 24.20 for maximum completions, 23.47 for maximum completed priority weight and 7.37 for an adaptive reserve. Maximizing completions spent 93.84% of the budget and favored cheaper items. Maximizing weight achieved the highest mean completed weight, 74.55. Both require seeing the batch in advance.

The result reversed in a [14-day simulation](https://github.com/gnshx/PawImpact/blob/main/docs/longitudinal.json) with 36 cases, uncertain arrivals, changing costs and deadlines. Across 100 runs with one RM30 daily pool, arrival order closed 7.79 gaps on average versus 3.67 for maximum completions. The latter could never advance an item above the RM10 daily case cap because it rejects partial awards. Constrained max-min left 4.36 cases untouched versus 13.22 for arrival order. A second scenario split the budget across two sponsors with overlapping eligibility. These studies measure financial coverage only. A shelter should check whether partial progress is useful before choosing a policy.

## Reliability and costs

During a local staging test, 80 browse requests and 20 two-step contribution journeys completed successfully. The 95th percentiles were 77 ms and 211 ms respectively. Concurrent confirmations and refunds, sponsor exhaustion, expired intents, evidence isolation and a deliberate accounting discrepancy are covered by tests. These are local checks with synthetic identities.

At 04:16 UTC on December 23, 2026, Vercel reported 1,539 CDN requests, 1,010 function invocations, 40.23 active CPU seconds and 0.01009 GB of data transfer for this project over the previous 30 days. These meters were within included allowances. Neon billing and a complete invoice were unavailable. Browser validation used bots only. The public demo allows one operator to switch roles for 24 hours. A separate seven-day bot pilot assigns one role per invitation, uses device-verified passkeys and expires each session after one hour.

At 1,000 monthly users, three sessions per user and two lists per session imply 6,000 ranking calls. Sorting 25 cases per call consumed about 0.05 local CPU seconds in aggregate, excluding networking, databases and application overhead. There is no paid inference service.

| Hypothetical donor share | Direct gifts at RM20 each | Assumed monthly infrastructure | Cost share |
|---|---:|---:|---:|
| 2% | RM400 | RM50 | 12.5% |
| 5% | RM1,000 | RM50 | 5% |
| 10% | RM2,000 | RM50 | 2.5% |

RM50 is a planning ceiling. The table excludes processor fees, labor, taxes and sponsor funds. No real conversion rate or fundraising lift has been measured. The next useful study is an opt-in shelter walkthrough measuring time to publish, comprehension and the evidence burden.
