# PawImpact — Engineering Blueprint
**Version:** 1.0 | **Planning date:** 21 December 2026 | **Status:** Proposed, not implemented or validated

PawImpact is an independent, open-source, low-cost fundraising operating system proposed for PetFinder.my's AI Fur Good research hackathon. It connects verified rescue campaigns to relevant donors, allocates prepaid sponsor matching funds under transparent constraints, and gives shelters practical feedback without requiring expensive AI calls.

## Read in this order
1. [Product requirements](01-PRD.md)
2. [UI/UX specification](02-UI-UX.md)
3. [High-level design](03-HLD.md)
4. [Low-level design](04-LLD.md)
5. [ML research and evaluation](05-ML-RESEARCH.md)
6. [Engineering and launch roadmap](06-ENGINEERING-ROADMAP.md)
7. [Implementation checklist and agent handoff](07-AGENT-HANDOFF.md)

## Product north star
Increase **verified net funding delivered to animal welfare beneficiaries**, subject to donor consent, fair visibility, honest evidence, sustainable operating costs, and abuse controls. A leaderboard score, time spent in app, or fictional fundraising metric is not a substitute for actual beneficiary outcomes.

## First vertical slice
Shelter creates a draft and submits supporting evidence → authorized reviewer approves publication → donor sees eligible campaigns ranked by relevance and need → donor initiates a sandbox contribution → signed or explicitly simulated confirmation posts an idempotent ledger entry → eligible matching budget is reserved and settled → donor and shelter see the same auditable outcome. Demonstrate a duplicate event and a fully funded campaign safely.

## Source and constraints
Source: user's supplied excerpt of PetFinder.my — AI Fur Good (https://www.kaggle.com/competitions/petfinder-ai-fur-good). The supplied brief states a final deadline of 28 February 2027 at 23:59 UTC, a 1,500-word Kaggle Writeup, a public reproducible Notebook, public live demo (gated access allowed for cost protection), public repository if external code is used, and a walkthrough video at most three minutes. It states that no live PetFinder.my website or app may be scraped or queried. Only permitted starter datasets, consented pilot data, licensed external or clearly identified synthetic fixtures may be used. These are planning assumptions from the excerpt, not independently verified current rules. Re-read the live competition rules and dataset licenses before submitting.

## Decision log (subject to validation)
- **D01:** Web/PWA first, native mobile later; reduce duplicate frontend effort.
- **D02:** Modular monolith + asynchronous workers, PostgreSQL source of truth; split services only after bottlenecks are measured.
- **D03:** Donation-first; sponsor matching is an optional channel, not a dependency on unconfirmed contracts.
- **D04:** Low-compute ranking and deterministic allocation first; optional image quality model only after data audit.
- **D05:** Payment processor sandbox in public demo; no real money or sponsor claims until partner authorization, legal/operational review and payment integration.
- **D06:** Never equate popularity labels with donation outcomes. Treat simulations as simulations.
- **D07:** Verification and beneficiary eligibility are operational policies reviewed by humans; no automatic AI declaration that a shelter is trustworthy.
- **D08:** Deployment targets and performance thresholds in this blueprint are proposed gates, not achieved results.

## Ambition
The project should be a credible technical and product portfolio artifact even if it does not win. Favor a complete, well-tested vertical slice with independent quantitative evidence over a bloated feature list. No claim of partner endorsement, verified real shelters, actual fundraising, or production readiness without evidence.
