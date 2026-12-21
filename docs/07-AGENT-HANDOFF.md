# 07 — Coding Agent Handoff and Implementation Contracts

Use these instructions as the initial task brief for Codex, Claude Code, Cursor, or another coding assistant in an empty repository. They supplement all repository-specific instructions and cannot override licensing, security, or real-money restrictions.

## Initial prompt
Build the proposed PawImpact independent fundraising prototype following the attached PRD, UX, HLD, LLD, research plan and roadmap. Prioritize a single verified vertical slice on fresh test input. Do not claim integration with PetFinder.my or use its live site/app; do not use real payment credentials; no secrets in code. Before writing code, inspect available permitted starter data and repository, generate ADRs and a concrete task board mapped to FR IDs. If datasets are unavailable, implement clearly tagged synthetic fixtures, deterministic ranking and matching baselines; do not train a fraudulent donation predictor. Use actual observed test results only.

Proceed one phase at a time: inspect → propose small plan → implement → run tests → inspect failures → fix → verify → document → commit only appropriate changes. Keep each phase runnable. No fake endpoints, UI-only buttons, fabricated metrics or silently bypassed failing tests. If a requirement is unimplementable with available resources, report exact blocker and best safe fallback. Do not add microservices until evidence demands them.

## First implementation sequence
1. Scaffold monorepo, Python API, Next.js UI, Postgres Compose, migrations, .env.example (placeholder values only), CI and deterministic test fixture generation. Add /health/live, /health/ready.
2. Implement money type/helper (integer minor units, MYR only for demo), matching pure function, property tests, status enums and transitions. Test overflows, zero gap, cap and expiry.
3. Implement auth interface and membership/role gates. Provide clearly isolated demo users via safe demo auth flow, not a universal admin password. Unit tests and integration negative tests.
4. Campaign CRUD with private draft and immutable submit/review/publish snapshot; public routes and safe projection. Add reviewer UI. Build mobile-friendly UI and real API wiring.
5. Add candidate retrieval, deterministic ranking/feature schema and explanation, then train/evaluate legitimate challenger offline. Export pinned artifact optional; fallback always works.
6. Add sandbox checkout adapter, idempotency records, event signature verification, state transitions, ledger posting, sponsor fund policy/reservation, reconciliation and outbox. E2E and concurrent PostgreSQL checks before dashboards.
7. Add sponsor creation/dry-run, donor receipt history, campaign updates, organization-scoped aggregate reports and moderation. Clear demo/pending/confirmed labels.
8. Add load/cost measurement, logs, rate caps, backup and restore, security tests, model card, real demo deployment only after checks.
9. Run all submission acceptance checks on exact release commit, verify public notebook clean run and link, measure actual metrics and cost, record limitations.

## Acceptance scenarios
### S01 — Happy path
Given fresh synthetic rescuer/org and reviewer, create an animal and new campaign of RM100 (10,000 minor units), show draft hidden publicly, review and publish. Donor discovers it with explanation. Create a sandbox sponsor pool RM50 with 1:1 ratio and per-contribution cap RM10. Donor pays simulated RM20; confirmed contribution RM20, settled simulated match RM10, total simulated campaign funding RM30, sponsor remaining RM40. Ledger balances and receipt agree. Expected values only; not achieved until test passes.

### S02 — Duplicate and conflict
Replay exact signed processor event multiple times and concurrently. Exactly one contribution posting and one matching award. Same event ID changed payload enters conflict/review; same client idempotency key changed amount gets 409. No increment. Confirm observed row counts and totals.

### S03 — Contention near sponsor exhaustion
Given fund available 1,000 minor units, two eligible donations each would match 800. Settle concurrently with cap and locks. Aggregate match ≤1,000; individual matches nonnegative, total consistent, no duplicate entries. Test multiple interleavings and retries.

### S04 — Campaign capacity
Campaign gap 500, donation intent 400 and sponsor ratio 1:1, match capped 100 after confirmation. Another late external sandbox payment cannot silently alter restricted fund; reconciliation-required/refund simulation recorded. Ineligible campaign absent from giving recommendations.

### S05 — Access isolation
Donor and unrelated shelter attempt draft, evidence, reviewer action, another donor receipt. All denied safely without disclosure; approved public snapshot still viewable. Invalid upload rejected; private URL expires.

### S06 — Model fallback
Remove artifact, use unknown category/missing fields. API produces bounded eligible rankings deterministically with fallback version/explanation. No crashes; no ineligible results. Exported model test fixtures match notebook feature pipeline.

### S07 — Reversal and reconciliation
Confirmed simulated event then full test refund; compensating ledger entries, original unchanged; matching reversal according to declared policy and balance conservation. Daily reconciliation agrees with sandbox source; deliberately inject a test mismatch and flag for manual review.

### S08 — Product and cost
Fresh user can perform P0 demo on mobile keyboard usage; rate controls, clear empty/failure states and no expensive dependencies. Benchmark 1,000 MAU assumptions separately from measured CPU requests and load. Record actual run logs and reproducible commands.

## Agent reporting format
At end of each phase list commit/branch (if actually available), deployed environment and mode, changed code paths, tests run and observed results, output evidence/metrics with denominator, known issues, decisions and scope changes, next smallest release gate. Never claim a push/deploy or partner action unless performed and verified. Do not modify unrelated repositories, overwrite user changes or publish credentials.

## Suggested local commands (create scripts during implementation)
```bash
cp .env.example .env
docker compose up --build -d
# Run the actual repository migration/seed commands once implemented.
# Run backend unit/integration/concurrency tests, then frontend lint/typecheck/E2E.
# Execute notebook reproducibility and service artifact parity checks.
# Run smoke, benchmark, and reconciliation scripts in sandbox.
```
Exact scripts/package manager depend on chosen scaffold and must be implemented and documented; do not report the commands passed before execution.

## Scope stop rules
If donor outcome labels missing, pivot to honest relevance/optimization evidence. If partner access unavailable, use standalone demo and documented potential integration, without querying live site. If payment approval unavailable, remain test-only. If model costs exceed budget, use cheaper baseline or offline computation. If security/ledger correctness fails, stop release and fix. If time short, drop P1/P2 before reducing P0 reliability, notebook reproducibility or honest reporting.
