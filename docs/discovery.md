# Discovery record · 21 December 2026

## Data card
Read-only metadata and two train CSVs from [AI Fur Good](https://www.kaggle.com/competitions/petfinder-ai-fur-good/data), PetFinder.my via Kaggle CLI. File paths relative to ignored artifacts. Counts use CSV records and stripped empty strings. Sentinel codes were not interpreted.

* petfinder-adoption-prediction/train/train.csv, SHA256 589f0edc5cac690b64e123528025f7a5a571ffa096f620260187917b1c7c6e2b. 14,993 rows × 24 fields. 14,993 distinct PetID, 5,595 RescuerID, 1,257 blank Name, no other blanks. Species, age, breed, care attributes, media counts, fee, region, free text and AdoptionSpeed. Redact names, IDs and potentially identifying stories. Group by rescuer and deduplicate pets before any adoption study.
* petfinder-pawpularity-score/train.csv, SHA256 e4abd43ce55f42388d3bcb9cfcb97168c6a3387aa8dd694da1d3bf1bfac65d0c. 9,912 rows × 14 fields, 9,912 distinct Id, no blanks. Twelve photo flags and Pawpularity. Group duplicate photos and pets before splitting. Images may identify people.

Neither has event timestamps, donor impressions, relevance judgments or contribution outcomes. No inference about other files. Listing paginated, media, test and auxiliary data outside this audit. Competition access does not establish redistribution or product rights. Terms and complete inventory pending review before use. No training, redistribution, public samples or live site access. Keep all downloads and outputs under artifacts/.

## Decisions and hypotheses before tests
1. Next.js → FastAPI modular monolith → PostgreSQL. One atomic transaction locks campaign then fund, so concurrent confirmations cannot spend the last sen twice. One active fund per isolated demo, 1:1, all categories, contribution cap and remaining goal. Reserve and settle within one transaction. Signed simulated confirmations only. Positive restricted credits offset negative clearing and sponsor entries. Late payments require review.
2. Each browser controls a separate synthetic exercise with distinct role capabilities. Reviewer is a separate demo actor under the same tester's control. Never use this trust model with real users. Private plain text evidence only until private storage, scanning, expiry and consent are tested. Prevent cross-exercise ID lookup, HTML injection, replay, tampered events and overspend. Require real identity, MFA, quotas, retention rules and independent reviewers before pilot.
3. B2-v1 ranks eligible snapshots by 50% explicit species preference, 40% gap fraction, 10% freshness declining over 30 days, stable ID tie. No paid inference or exposure tracking. Test whether B2 improves NDCG@5 over newest and gap baselines on future consented 0–3 judgments grouped by participant and campaign. Require positive paired bootstrap lower bound and review category exposure before promotion. No labels today.
4. Compare A0 none, A1 arrival and A2 largest gap first on identical seeded synthetic demand. Hypothesis A2 shifts allocation toward larger gaps without reducing utilization. Require zero budget, gap and cap violations. Report coverage trade-offs. Real-time stays A1.

## Task board and wireflows
|Gate|Exit check|
|---|---|
|FR12,14 discovery|Record source hashes, rights limits and hypotheses. Keep real data off demo.|
|FR02,05,08,12 core|Run deterministic fixtures, policy notebook, boundaries and randomized caps before DB work. Exposure evaluation pending pilot.|
|FR01–04,13 shelter|Animal → single care purpose and MYR goal → private estimate → draft → submit → reviewer reads evidence → publish. Block donor reads.|
|FR06–08,14 sponsor and donor|Budget and cap → activate → discover → inspect need → review estimate → confirm → receipt → shelter total. Run S01–04 including concurrent duplicate and exhaustion on PostgreSQL.|
|FR09–11,15 release blockers|Reversal and reconciliation drill, updates, abuse reports and audit per S05–08 before release.|

Local only, external spend cap RM0. Candidate single host budget ceiling RM50/month subject to quotes and load tests. For 1,000 MAU × 3 sessions × 2 uncached list calls plan 6,000 ranking calls. Measure CPU separately from hosting, operations and processing.
Pilot draft, unsent. “Would you try a synthetic rescue case and tell us how long it takes and which evidence you would expect? Participation is voluntary. Please share no personal records.” Seek organizer clarification on allowed uses and shelter consent before recruitment.

## Local analytical checkpoint
Run bash scripts/check-core.sh after uv sync --locked. Preserve generated notebook parity with uv run python scripts/notebook.py --build. Seed 21, i5-13420H, Python 3.13.15. Seven tests passed. B2 sorting 100 synthetic rows 1,000 times took 0.0915 ms p95 excluding DB and request overhead. For 200 × 50 synthetic requests per policy, no constraints failed. No matching reached zero campaigns. Both active policies allocated all 15,000 sen per trial. A1 averaged 17.82 campaigns vs A2 17.18. Grant-weighted mean post-donor gap was 5,255.68 vs 8,208.58 sen respectively. This high-demand setting masks scarcity of eligible requests. Retain A1 for immediate settlement. No trained model or inference about donor behavior.

## PostgreSQL 17 checkpoint
13 tests passed locally including S01 arithmetic (2,000 + 1,000 sen, fund 4,000 remaining), S02 five concurrent retries yielding one posting with three lines net zero, S03 three separate two-request races yielding 800 + 200, S04 400 + 100 then review and exclusion. Run bash scripts/test.sh. These are test transactions only.
Each isolated room has one shelter, one donor and one optional 24h fund. One posting row generates all signed lines by construction. No separate visible reservation interval. The local simulator signs and verifies the stored amount inside the API process. Intent ID is the only event identity, with a 15 minute checkout window. No external callbacks. Outbox records are stored only. Run docker compose exec -T db psql -U paw < scripts/reconcile.sql for internal discrepancies, late payments and conflicts. No independent processor feed, worker, daily automation, refunds or disbursements yet.

## Browser checkpoint
Local Node 26, Next production build, TypeScript strict check and Playwright using installed Chromium build 1248. Three of three journeys passed at 360, 768 and 1440 px wide with horizontal overflow checks before actions. Each created a fresh case, approved, funded and replayed it, checked the receipt, fund and shelter. This does not establish keyboard accessibility or real usability. CI configured separately.

## Final local slice verification
After migration 003 the complete API suite passed 16/16 including snapshot mutation denial, expired checkout review, expired fund exclusion and a direct gift with no sponsor. All three Chromium journeys passed again. Internal reconciliation across the accumulated test database surfaced three intentionally late/expired events and two conflicting payloads from negative tests, zero balance, confirmation or ledger mismatches. No external reconciliation performed. Starlette warns that the httpx TestClient adapter is deprecated. The local notebook kernel reported unencrypted TCP transport. Use only synthetic inputs in this environment.

Open gates include the broader rights inventory, independent opt-in relevance labels, editable draft versions, storage and upload controls, access quotas, reversal and reconciliation workflows, visibility constraints, accessibility review and hosted CI validation. The local slice does not certify completion of all roadmap phases.
