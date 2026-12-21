# 06 — Engineering Roadmap and Release Plan

**Calendar:** 21 Dec 2026 to 28 Feb 2027 based on supplied competition brief. The deadline is 23:59 UTC on 28 Feb (05:29 IST on 1 Mar 2027); aim to submit several days earlier. Dates are proposed; update after checking live rules and personal availability. The full P1 scope is optional—ship P0 well even if time tight.

## Phase-by-phase plan

| Phase | Dates | Deliverables | Release gate |
|---|---|---|---|
| 0 — Discovery | Dec 21–27 | Repo, decision records, dataset/data-rights audit, mock journeys, security/threat model, partner contact plan | Data access and allowed labels documented; no false partner claims; choose core ML path |
| 1 — Analytical core | Dec 28–Jan 3 | Reproducible Notebook v0; ranking baselines, matching simulator, fixture schema, metrics and limitations | Clean run, split integrity, baseline/constraint tests, artifact manifest |
| 2 — Platform foundation | Jan 4–10 | Next.js+API+Postgres, migrations, auth/RBAC, Compose, CI, object storage adapter, seed/reset | Fresh clone setup works; cross-org isolation tests; no secrets checked in |
| 3 — Campaign and public discovery | Jan 11–17 | Draft/review/publish, public detail/list, ranking endpoint and fallback, responsive UX | New campaign approved and discovered E2E; private evidence inaccessible; artifact parity |
| 4 — Fund flows | Jan 18–24 | sandbox intent/confirmation, idempotency, balanced posting, matching caps, receipts; sponsor UI | Duplicate/out-of-order/concurrency, mismatch and refund simulation tests pass; reconciled balances |
| 5 — Complete product | Jan 25–31 | Shelter/sponsor dashboards, reporting, moderation, updates, cost/rate controls, optional community pilot | Role-specific E2E, accessible responsive UI, clear simulation labeling and safe upload |
| 6 — Research and pilot | Feb 1–7 | Held-out ranking/optimization results, cost benchmark, opt-in user test (if feasible), failure taxonomy | Honest metrics/provenance, actual samples and limitations, no synthetic-as-real claims |
| 7 — Hardening | Feb 8–14 | Staging deploy, load/security tests, backup/restore, model fallback/rollback, issue fixes, integration spec | No known critical security/financial correctness bugs; fresh input demo; known limitations documented |
| 8 — Release candidate | Feb 15–21 | Public permitted notebook and code, release tag, demo fixture reset, cost spreadsheet/table, screenshots/video draft, writeup | Full reproducible release, exact deployed version, 3-minute script fits; no keys |
| 9 — Buffer & submission | Feb 22–28 | Clean environment demo rehearsal, final video and ≤1,500-word writeup, links check, submit, monitor | Actual submitted writeup + required attachments verified; public or authorized gated demo kept online through judging |

## Week 1 task board — start here
1. **P0-001** Initialize repository, README, license decision, code owners, branching and issue template. Document that product is independent prototype and no live scraping.
2. **P0-002** Obtain allowed starter data, inventory files/labels/licenses and missingness; include dataset card.
3. **P0-003** Pick primary analytical path (real ranking labels vs opt-in relevance judgments vs proxy + optimization), write acceptance hypotheses before test results.
4. **P0-004** Write deterministic synthetic fixtures (campaign, sponsor fund, donor event, invalid case) with explicit provenance tags.
5. **P0-005** Define money and state invariants; write pure integer match calculator and property tests before database integration.
6. **P0-006** Wireframe donor discovery, detail and checkout; shelter wizard/review; sponsor fund creation. Run walkthrough on mobile.
7. **P0-007** Create architecture decision records (modular monolith, ledger, data strategy, sandbox payment, auth/storage, ranking fallback).
8. **P0-008** Choose hosting estimate and spending caps; no paid inference required for P0. Establish local cost measurements.
9. **P0-009** Draft opt-in pilot recruitment message; ask potential shelter users about time burden and evidence expectations without requesting sensitive data or implying endorsement.
10. **P0-010** Establish acceptance test workflow and release checklist; pin dependencies and define allowed dataset storage.

## Critical path
Dataset audit → legitimate baseline/model or optimization evidence → API artifact compatibility → campaign vertical slice → sandbox ledger & matching → reproducible tests → deploy → writeup/demo. Frontend can progress on synthetic contracts while research proceeds. Optional copy generator, mobile app, paid LLMs, full native payment integration, deep personalization and continuous bandits must not block critical path.

## Definition of done for every issue
Acceptance criteria written before coding; migration/API/UI changed coherently; input validation + authorization; unit/integration tests and relevant E2E; logs redact secrets; model/data provenance if touched; docs and user-facing error/empty states; CI green; manual verification on fresh input (where practical); commit scope small. Do not count a task done because a mock screen renders. Record failing tests and known gaps instead of inflating numbers.

## CI quality gates
- Formatting, lint, TypeScript typecheck, Python static checks.
- Unit & property tests; PostgreSQL integration and concurrent webhook/budget tests.
- Migration forward on clean DB and realistic prior schema; rollback plan.
- Playwright P0 journeys, accessibility checks, mobile widths.
- Security check dependencies/secrets and negative authorization.
- Notebook reproduces from permitted input; artifact manifest/hash/feature parity.
- Build Docker images; deployment smoke checks; staging load and restore before release. Do not set pass counts until observed.

## Portfolio proof artifacts
README with architecture and product GIF/screens, independent demo URL, explicit demo mode and limitations; model cards/data cards, reproducible notebook, ML results and baseline comparisons, migration history, test results and benchmark commands, threat model, rollback/backup runbook, API docs and partner integration guide, decision records, honest usability notes. Resume bullets after results: "Built [system], achieving [measured X] by [Y], validated with [Z]"; never claim actual money raised or partnership from sandbox.

## Judging checklist
From supplied brief: 30 modeling, 30 impact/viability, 20 functionality/UX, 10 cost, 10 writeup/video.
- **Modeling:** reproducible public notebook, appropriate baseline, held-out splits, errors and honest proxy/simulation limitations; deployed model tied to version.
- **Impact:** show precisely who pays, who receives, what is simulated; direct donation and optional committed sponsor matching; genuine reasons to contribute, review and abuse controls.
- **Functionality:** judge can enter fresh input (new synthetic campaign, rank preferences, sandbox donation/matching, duplicate event) and see meaningful outputs; no brittle hidden demo steps.
- **Cost:** measured hosting/inference estimates per 1,000 MAU with assumptions, comparable funding scenario and processing/operations exclusions.
- **Writeup/video:** ≤1,500 words, cover/screenshots, ≤3 min YouTube walkthrough, public live working demo and code repo, notebook attached public; credentials separate private notebook only per rules. No scrape/query live PetFinder.my.
- Submit one official writeup and verify submission state. Confirm competition rules on Kaggle before deadline.

## Suggested 3-minute walkthrough (max 180s)
- 0:00–0:15: real problem and independent sandbox disclosure.
- 0:15–0:40: create/submit fresh rescue campaign, reviewer approve (preconfigured review session).
- 0:40–1:05: donor discovers different ranking for a chosen preference and need; explain model/fairness factor.
- 1:05–1:35: sandbox contribution, sponsor terms and matching result; ledger receipts.
- 1:35–1:50: replay duplicate event, show unchanged total or risk rejection.
- 1:50–2:20: notebook baseline vs proposed model/optimization results on appropriate holdout/scenarios; cite actual metrics, explain proxy.
- 2:20–2:45: measured operating cost scenarios and adoption/integration story, simulations and approval status.
- 2:45–2:58: limitations, open-source links and how shelters can pilot.
Reserve two seconds; use plain screen recording, no inflated claims or flashy edits.

## Writeup word allocation (max 1,500)
Problem/solution 150; stakeholders and payment/matching flow 220; model/dataset 300; validation/errors 300; functionality/abuse safeguards 180; cost/viability 180; limitations and deployment links 120; leave 50 words buffer. Replace with real results and exact links; no unsupported claims.

## After competition
Maintain public demo safely through judging, handle security notifications, respond to partner questions, collect product feedback, obtain authorization/legal and payment agreements before real-money pilot. Expand only after pilot evidence: multilingual accessibility, recurring donations, verified sponsor missions, partner components, consented online learning. Treat production deployment as separate approval gates, not achieved by sandbox release.
