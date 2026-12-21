# 04 — Low-Level Design (LLD)

## 1. Repository layout (proposed)
```text
pawimpact/
  apps/web/                       # Next.js routes/components/client
  apps/api/
    app/
      core/                       # config, errors, auth, db, telemetry
      domains/
        identity/{models,service,repo,router}.py
        campaigns/{models,service,repo,router}.py
        discovery/{features,ranker,policy,router}.py
        contributions/{models,service,repo,router,processor}.py
        matching/{models,allocator,service,repo,router}.py
        trust/{moderation,risk,router}.py
        reporting/{queries,router}.py
        jobs/{outbox,worker,reconcile}.py
    migrations/
    tests/{unit,integration,contract,security,concurrency}/
  packages/contracts/             # generated schema/type client
  ml/{notebooks,src,tests,artifacts}/
  fixtures/synthetic/              # deterministic, labeled demo data
  infra/{compose,deploy,monitoring}/
  docs/{decisions,runbooks,api,data-card,model-card}/
  scripts/{seed,smoke,benchmark,reconcile}/
  .github/workflows/
  README.md
  LICENSE                          # select after checking dependencies/data terms
```

## 2. Relational schema
All IDs UUID unless noted; UTC timestamptz; money bigint in minor units, nonnegative except signed ledger deltas where appropriate; currency CHAR(3) fixed MYR in demo. Enforce DB constraints and service-level validation. Nullable means optional, not unvalidated. Never store secrets/raw card data.

| Table | Key columns / invariants |
|---|---|
| users | id PK, auth_subject UNIQUE, display_name, consent_version nullable, state, created_at |
| organizations | id PK, kind shelter/rescuer/demo, public_name, verification_state, review_due_at nullable |
| memberships | user_id FK, org_id FK, role; UNIQUE(user_id,org_id,role) |
| animals | id, org_id, name, species, age_band nullable, permitted public description |
| campaigns | id, org_id, animal_id, status, slug UNIQUE, published_revision_id nullable, currency, approved_goal_minor CHECK >0 (nullable until approval), approved_start/end; update funding restrictions on settlement |
| campaign_revisions | id, campaign_id, version UNIQUE per campaign, title, body_safe, proposed_goal_minor, milestone_json, author_id, state, created_at; submitted versions immutable |
| assets | id, org_id, owner_user_id, bucket_key UNIQUE, class public_photo/private_evidence, content_type, size, scan_state, checksum, retention_until |
| revision_assets | revision_id, asset_id, purpose; UNIQUE pair |
| review_actions | id, revision_id, reviewer_id, decision, reason_code, private_notes, created_at; append-only |
| updates | id, campaign_id, author_id, body_safe, publication_state, created_at, reviewed_at nullable |
| intents | id, campaign_id, donor_id/anonymous_session nullable, expected_minor CHECK >0, currency, status, provider_session_ref UNIQUE nullable, created_at, expires_at |
| idempotency_keys | scope, actor_key, key, request_hash, result_id, created_at; UNIQUE(scope,actor_key,key) |
| provider_events | provider, external_event_id, payload_hash, event_type, processor_intent_ref, status, verified_at; UNIQUE(provider,external_event_id) |
| sponsor_funds | id, org_id, currency, committed_minor, available_minor, reserved_minor, settled_minor, status, policy_version, start_at/end_at, mode sandbox; nonnegative and balances sum to commitment |
| sponsor_policies | fund_id, version, ratio_bps, per_contribution_cap_minor, per_campaign_cap_minor nullable, category_allowlist, starts_at/ends_at; immutable active version |
| match_records | id, intent_id, fund_id, campaign_id, policy_version, amount_minor, state, reversal_ref nullable; UNIQUE(intent_id,fund_id) under one award per fund |
| ledger_transactions | id, event_key UNIQUE, kind, currency, intent_id/fund_id nullable, state POSTED, created_at, reversal_of nullable |
| ledger_entries | txn_id, line_no, account_key, signed_minor CHECK !=0; PK(txn_id,line_no); total per txn = 0 checked by posting function and deferred constraint/trigger |
| campaign_balances | campaign_id PK, donation_confirmed_minor, match_settled_minor, payout_minor, version; nonnegative; update atomically with ledger, derived reconciliation |
| campaign_reservations | intent_id UNIQUE, campaign_id, amount_minor, expires_at, state; optional finite capacity reservation, no indefinite locks |
| reports | id, campaign_id, reporter_key, reason, state, reviewer_id nullable, resolved_at |
| audit_log | id, actor/service, action, target_type/id, redacted diff, request_id, created_at; append-only |
| outbox | id, event_key UNIQUE, type, payload_safe, state, attempts, available_at, leased_until nullable, processed_at nullable |
| impressions | id, actor pseudonym/session, campaign_id, position, model_version, experiment_arm, propensity nullable, occurred_at, consent_version nullable, request_id |
| interactions | id, impression_id nullable, actor pseudonym/session, type, occurred_at, payload_safe; deduplicate event IDs |
| model_versions | id, artifact_hash, feature_schema_version, evaluation_ref, status, deployed_at |

Indexes: campaigns(status,start/end,created_at) and org_id; revisions(campaign_id,version desc); review_actions(revision_id,created_at), intents(campaign_id,status,created_at), provider_events(processor_intent_ref), match_records(fund_id,campaign_id,state), outbox(state,available_at), impressions(model_version,occurred_at), ledger_entries(account_key,txn_id). Add partial indexes only after EXPLAIN/benchmark. Do not rely on read models as authoritative unverified totals.

## 3. State machines

Campaign: DRAFT → SUBMITTED → {NEEDS_REVISION, REJECTED, APPROVED} → PUBLISHED → {PAUSED, CLOSED}; PAUSED → PUBLISHED only under authorized review; APPROVED snapshot immutable. Need-revision creates new draft version. New funding prevented if not published/eligible or fully funded. Moderator can pause with audit reason even while review pending.

Contribution: CREATED → CHECKOUT_PENDING → {CONFIRMED, FAILED, EXPIRED}; late legitimate confirmation → RECONCILIATION_REQUIRED if expired/ineligible/amount mismatch; CONFIRMED → REFUND_PENDING → {REFUNDED, PARTIAL_REFUND, RECONCILIATION_REQUIRED}. Test processor contract defines terminal/retryable transitions; duplicate events are acknowledgments, not new state. Disputes separately tracked before production.

Sponsor fund: DRAFT → ACTIVE → {SUSPENDED, EXHAUSTED, EXPIRED} → CLOSED; only simulated commitments in demo. Match: RESERVED → SETTLED or RELEASED; SETTLED → REVERSED via separate compensating entry if policy permits. Existing record never mutated into a second grant; partial reversals explicitly modeled. No sponsor funds considered actually paid/disbursed in sandbox.

## 4. REST contracts
Set /v1 prefix. Auth except public. Standard error: {"error":{"code":"INVALID_STATE","message":"...","request_id":"...","field_errors":{}}}; stable machine codes. 400 malformed, 401 unauthenticated, 403 forbidden, 404 absent/non-disclosable, 409 stale/idempotency conflict, 422 validation, 429 quota, 503 dependency unavailable.

| Endpoint | Auth/scope | Purpose |
|---|---|---|
| GET /campaigns?cursor=&category=&sort=&limit= | public | Approved eligible summaries; capped limit |
| GET /campaigns/{slug} | public | Safe snapshot/status/balances |
| POST /discovery/rank | public/auth opt-in | Validated preferences; bounded result, explanations, model version |
| POST /shelter/campaigns | shelter member | Draft (Idempotency-Key); org scope |
| PATCH /shelter/campaigns/{id}/draft | owner/member | Validate optimistic revision version |
| POST /shelter/campaigns/{id}/submit | owner/member | Immutable revision, review enqueue |
| POST /assets/uploads | shelter | Scoped upload URL with content limits |
| POST /review/revisions/{id}/decision | reviewer | Approve/revise/reject + reason and expected version |
| POST /contributions/intents | donor or anonymous session | Sandbox checkout start, idempotency |
| GET /contributions/{id} | owner/token scoped | Status and receipt; no enumeration |
| POST /webhooks/processor | verified adapter | Signed test event handler; no user session |
| POST /sponsor/funds | sponsor | Create sandbox draft |
| POST /sponsor/funds/{id}/preview | sponsor | Dry-run allocation, no commitment |
| POST /sponsor/funds/{id}/activate | sponsor | Activate simulated fund under policy |
| GET /sponsor/funds/{id}/summary | sponsor | Aggregate balances |
| POST /campaigns/{id}/reports | account/session | Safe reason and triage |
| GET /shelter/reports/summary | member | Org-level aggregate |
| POST /review/reconciliation/run | privileged operator | Sandbox reconciliation job |

Example contribution create:
```json
{"campaign_id":"00000000-0000-4000-8000-000000000001","amount_minor":2000,"currency":"MYR","mode":"sandbox"}
```
Response:
```json
{"intent_id":"00000000-0000-4000-8000-000000000002","status":"CHECKOUT_PENDING","mode":"sandbox","amount_minor":2000,"estimated_match_minor":1000,"currency":"MYR","checkout_url":"adapter-provided-test-url"}
```
The checkout URL is an illustrative field, not a literal URL to call. Estimated match is unreserved unless policy says otherwise; disclose that fact. Reject same key with changed canonical payload (409); same key and payload returns original record. Never include private donor info or evidence in public responses. Provide pagination cursor and no publicly exposed sequential identifiers.

## 5. Financial and allocation algorithms

### Transaction boundaries and order
External checkout creation occurs outside database locks. First store intent/idempotent result and provider request reference; use adapter idempotency to recover failed session creation. Verify event signature and timestamp before transaction. Inside one transaction:
1. Claim external event by unique key and canonical hash; duplicate same hash returns original outcome; conflict hash quarantined.
2. Lock intent and campaign financial row (deterministic order); verify provider reference, status, currency and amount. If mismatched/late funding unavailable, record reconciliation required, not fabricated success.
3. Select eligible sponsor funds and lock in stable ID order. Recheck status, dates, available amount, caps and category within transaction. Lock/update campaign-level remaining capacity.
4. Compute match, append balanced ledger transactions/entries, update derived balances and match record, transition intent; enqueue outbox.
5. Commit. Return 2xx only when accepted/recorded; retryable DB failure yields safe retry. Acknowledge intentionally quarantined events after durable record per processor contract.

Concurrent contributions: if capacity isn't reserved at intent creation, two checkouts may pay beyond the remaining goal. Define prototype policy: confirmation within remaining capacity only; legitimate late/over-cap events marked for reconciliation and simulated refund. Never hide overpayment. Production must choose explicit restricted-fund/refund policy with partner. Reservation strategy can reduce overflows, has expiry and release, and still requires webhook revalidation.

### Allocation
Let eligible verified donation amount d; current remaining campaign gap g after donor amount; sponsor available balance b; ratio r in basis points; cap per contribution c; remaining cap for this sponsor/campaign k.
```text
if policy inactive or campaign disallowed: m = 0
else m = max(0, min(floor(d*r/10000), g, b, c, k))
```
For multiple funds allocate deterministically (explicit priority, then expiration time/id, decrement gap and remaining allowable match). Do not stack beyond total eligible gap or configured overall ratio. If no fund eligible, direct donation works. Lock all rows in consistent order; SQL CHECK and reconciliation protect balance. Refunds reverse exact original postings proportionally according to documented sandbox policy, rounding via deterministic integer rule and cap to original; no unexplained negative available amounts.

Optimization batch (optional P1): for eligible requests i, sponsor f and decision x_if integer minor units, maximize sum(weights_i * x_if) with constraints sum_i x_if ≤ budget_f, sum_f x_if ≤ gap_i, x_if ≤ eligibility/caps, track coverage/fairness policy. Use greedy baseline vs OR-Tools when verified problem warrants it. Candidate selection and weights auditable, no compensation for unverifiable urgency or popularity. Real-time settlement uses deterministic capped policy, not slow optimization on each webhook. Dry-run is not pledged or delivered money.

### Double-entry semantics
Use named accounts with explicit definitions, e.g. sandbox_processor_clearing, restricted_beneficiary_payable:{campaign}, simulated_sponsor_available:{fund}, simulated_sponsor_restricted:{campaign}. On confirmed test contribution, debit sandbox processor clearing and credit restricted beneficiary payable (using documented sign convention; balanced). On settled simulated match, decrease sponsor available and increase beneficiary restricted payable via a balanced posting. For reservation keep balanced sponsor sub-balances or explicit reserved postings (choose one, document and reconcile). Ledger transaction sum signed_minor = 0; posted entries immutable; reverse with opposite entries and link original. Track actual disbursement only on authorized settlement evidence; demo ledger is explicitly simulated. Ledger is operational model, not a declaration of compliance with accounting regulations.

### Outbox and retry
Worker leases ready rows using FOR UPDATE SKIP LOCKED and expiry; process event with deterministic downstream idempotency key; mark completed only on success; backoff + jitter with capped attempts and dead letter; retry safely after crash; alert on stuck. Never log sensitive payloads.

## 6. Discovery and explanations
Filter eligibility first. Cold-start scoring uses normalized preference/category overlap, measured funding gap pressure, freshness, review eligibility and exposure signal; weights documented, not described as trained lift. If trained model present and feature schema valid, compute relevance; missing features fall back safely. Re-rank with bounded fairness exposure floor and deterministic tie-break. Expose factor labels, not precise pseudo-probabilities. Avoid using post-outcome leakage; only snapshot features known at impression time. Capture opt-in impressions with position/propensity/model version if experiment used. Do not infer sensitive traits.

## 7. Abuse controls
Account/session rate limits, duplicate contribution/reference checks, rate and repetition signals for sponsored activity, unique event keys, suspicious velocity to human review. A verified contribution requires verified processor/test event, not only client event. Anomaly model if labeled data allows; otherwise flags are unvalidated heuristic triage. Never deny access solely on inference; documented human review and appeal. No blanket claims bots prevented.

## 8. Test matrix
- Unit: amount parse/format and overflow; eligibility boundaries and policy dates; integer match calculation; ranking missing feature fallback; state transitions; reversal rounding; validation.
- Property: randomized budgets, contributions, ratios and caps never produce negative balances or over-allocation; ledger sum zero; idempotency replay unchanged.
- Integration: migrate clean DB; auth role matrix; stale draft; private asset ACL; published snapshot; exact duplicate events; key payload mismatch; mismatched signed event; webhook out-of-order; expiry/reversal; crash/retry outbox.
- Concurrency: two workers compete for final sponsor budget/goal; retry serialization/deadlock with bounded strategy; duplicates simultaneous. Test PostgreSQL, not mocked SQLite locking.
- Security: cross-tenant IDs, upload MIME spoof/oversize, expired signed URL, script payload, CORS/CSRF/session, rate-limit, invalid webhook signature, no secrets in bundles/logs/notebook.
- E2E: create fresh campaign, reviewer publish, donor discover, test checkout, matching and ledger visible, failed checkout then retry, pause and ensure not fundable, mobile/keyboard.
- ML: split integrity, feature schema parity, model hash, deterministic seed, baseline fallback, unknown categories, missing imagery, latency, fairness trade-offs.
- Load: public browse and mixed sandbox events on seeded data, track p50/p95/p99 and DB connections; record hardware, test config and actual errors. Restore and reconcile snapshot.
