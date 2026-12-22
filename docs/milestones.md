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
