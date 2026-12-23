# Milestone planning v1

Run `uv run --locked python -m ml.milestone_study` from the repository root. [Aggregate results](milestone-results.json). Seed 810. Each of three demand levels (10, 50 and 100) uses 100 synthetic batches with a fixed RM50 budget. Gaps vary from RM0.50 to RM45. Eligibility, 1–5 weights, partial permission, minimum grants, caps and waiting days are drawn independently. These assumptions describe stress tests only.

|Policy|Mean completed of 50 requests|Mean completed weight|Budget used|
|---|---:|---:|---:|
|A1 arrival|6.65|19.35|99.92%|
|A2 constrained max-min|16.46|48.81|100%|
|A3 maximize completions|24.20|71.82|93.84%|
|A4 maximize weight|23.47|74.55|96.72%|
|A5 adaptive reserve|7.37|22.25|99.89%|

A1 and A5 act online. A5 reserves up to half the unspent budget for one future request using an exponential moving average of previous caps, except for weights 4–5. It may leave funds unused. A2 repeatedly removes the largest violated minimum and refills, a heuristic when floors bind. A3 and A4 solve integer 0/1 knapsack by tracking minimum cost per attainable score. They only pay for completed items. Lower cost breaks ties. The test oracle enumerates every subset of seven items in 200 seeded batches per objective. All policies respect individual limits, sponsor budget and eligibility. A final gap smaller than the minimum may be completed. These objectives differ and none proves animal welfare benefits.

The report includes counts above seven thresholds in sen, eligible gap fraction closed, sum of waiting days for eligible requests receiving zero, concentration (sum of squared shares), fraction of grants changing under RM1 more budget, and mean CPU-host wall time in ms. Timing varies. Waiting days are a backlog snapshot, not prospective time to funding. Larger demand changes the distribution of feasible requests. Compare policies within each cohort. A3 can systematically favor inexpensive needs. A4 depends on the reviewed priorities. No predictor infers clinical urgency.

## Sponsor preview

In Shelter add budget items and specify planning rules. Review freezes the submitted plan. In Sponsor, preview before activation. The comparison assumes one hypothetical RM20 gift per open matching-category case with a gap greater than RM20. Apply direct funding to items in listed order. Consider only the next incomplete line, with its remaining cost, reviewed weight, partial rule and minimum. Apply the sponsor rate, per-gift and per-case caps. The preview handles at most 200 cases and uses approval order as a simulated arrival sequence. No donation, reservation, urgency assessment or ledger entry is created. Immediate checkout continues to use the original matching policy. Planning inputs do not restrict actual gifts.

## Interactive lab and counterexample

Sponsor → Fundraising intelligence lab uses 40 paired daily trials, seed 716. Set the number of cases, repeating costs, planning weights, minimum amount, partial permission, budget and per-case ceiling. Each case has an independent exponential clock at the entered daily rate. Only the first request arriving within the day is counted. Zero rate means no requests. Changing the rate changes exposure to the opportunity, not willingness to donate. This is separate from the reviewed preview and settlement.

[Run the self-contained notebook](../ml/milestones.ipynb) or execute `python -m ml.longitudinal`. [Rolling results](longitudinal.json). Seeds 900–999 represent 100 paired 14-day histories per configuration with 36 campaigns. A request can arrive with probability 0.3 per eligible day in week one and 0.6 in week two. Deadlines vary from days 2 through 14. Unfinished costs have an independent 8% chance of increasing RM2.50 per active day. Daily capacity is RM10 per case across both funds. Grants above zero must reach RM1 or finish a smaller residual. Unspent budgets expire daily. Compare a RM30 unrestricted daily fund with RM15 unrestricted followed by RM15 restricted to even IDs. The deadline variant raises same-day weights by two up to five. The study cannot separate the effects of fund splitting and restricted eligibility.

With one fund, A1 completed 7.79 of 36 items on average compared with A3's 3.67. A3 used only 6.75% of budget because it cannot make progress toward a cost above the daily cap. A2 left 4.36 cases with no funding versus 13.22 for A1. Jain's index on cumulative payouts increased from 0.4894 to 0.5801. Equal money does not establish equitable outcomes. With split funds the deadline variant averaged 3.60 completions versus 3.59 for A4. Do not infer a meaningful improvement from that small difference. No ranking change follows from these synthetic scenarios.

## Live comparison and monthly viability

The [public lab](https://pawimpact-brown.vercel.app) and [notebook](../ml/milestones.ipynb) use the same simulator. Five cases with costs of RM15, RM30, RM10, RM45 and RM20 repeat across 40 independent simulated days. The daily budget and per-request ceiling are both RM50. Partial grants start at RM1. Each case has rate 3 per day and only the first request counts. The RNG starts at seed 716. The lab displays the [first day's awards](gallery/awards.png) so a reviewer can check the budget and the distribution across requests.

| Policy | Mean fully covered items per day |
|---|---:|
| Arrival order | 1.775 |
| Constrained max-min | 1.025 |
| Most completions | 2.875 |
| Highest priority weight | 2.025 |
| Adaptive reserve | 1.525 |

The completion optimizer covered more items than arrival order in 33 paired trials and tied in seven. It left 1.875 requests without awards and RM6.75 unspent on average. The objective and full-batch information give it an advantage. The gain cannot be read as additional donations. A separate comparison in the notebook gives a counterexample with rolling caps.

The [monthly planner](gallery/planner.png) asks a separate question about how much of a sponsor commitment is usable. At RM20 per donor with a 3% direct-gift fee, the donor contribution after processing is RM19.40. With a RM10 matching ceiling per gift, RM250 budget and RM50 infrastructure, the illustrative net for n donors is 19.40n + min(10n, 250) − 50 MYR. Two gifts cover infrastructure under these assumptions. Reaching the RM920 net of 50 unmatched gifts requires 38 matched gifts. Change the inputs to test a specific proposal. The rate is a hypothetical planning assumption. No sponsor commitment or donor response was observed.
