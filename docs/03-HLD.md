# 03 — High-Level Design (HLD)

## Architecture objectives
Deploy a small, reliable service that runs with modest resources, works on fresh inputs, recovers from retries, and can be integrated through a documented API. The design must preserve financial invariants, restrict private evidence, expose honest model predictions and keep operational costs observable. Prototype uses one logical currency and sandbox payment/sponsor events.

## 1. System context

```mermaid
flowchart LR
    D[Donor / visitor] --> W[Next.js responsive Web/PWA]
    S[Shelter / rescuer] --> W
    P[Sponsor] --> W
    R[Reviewer] --> W
    W --> A[FastAPI modular application]
    A --> DB[(PostgreSQL)]
    A --> O[Private / public object buckets]
    A --> M[Lightweight ranking runtime]
    A --> X[Checkout adapter: sandbox]
    X -->|verified test webhook| A
    A --> Q[(Transactional outbox)]
    Q --> J[Background worker]
    J --> DB
    J --> N[Consent-based notification adapter]
    J --> T[Metrics and reconciliation]
    L[Permitted datasets and consented pilot] --> K[Kaggle Notebook / CI evaluation]
    K --> AR[Versioned model artifact + manifest]
    AR --> M
```

### Technology choices
- Next.js/TypeScript: server-render public campaign pages, forms and dashboards; service client generated from API schema when practical.
- FastAPI/Python: typed REST, ranking inference, business modules, event processing.
- PostgreSQL: identity references, campaign state, transactional funding ledger, outbox, ranking metadata. Prefer direct SQL for critical locking with migration review; ORM allowed for straightforward CRUD.
- Object storage: private evidence / public approved assets with strict policies and temporary signed access; local dev storage adapter.
- Worker: start with PostgreSQL outbox polling and SKIP LOCKED, bounded retries, dead-letter. Add Redis only when profiling justifies it.
- Modeling: NumPy/pandas/scikit-learn/LightGBM as needed, deterministic offline feature transform. ONNX optional after compatibility/parity verification. No live paid LLM needed.
- GitHub Actions (proposed): type/lint/test, validate migrations, artifact hash checks, build images, deploy preview. Docker Compose local environment; optional managed PostgreSQL and low-cost host.
- Telemetry: structured logs, request correlation, metrics and health endpoints; OpenTelemetry optional for traces. Avoid storing financial details or evidence contents in logs.

## 2. Backend domains
1. Identity & access: authentication provider adapter, organization membership, roles and scoped authorization.
2. Campaign & review: draft revisions, evidence, review lifecycle, published snapshot, milestones and updates.
3. Discovery & experimentation: eligible candidate retrieval, features, deterministic ranker, bounded fairness re-rank, explanation; experiment assignments and opt-in event logs.
4. Contributions & ledger: idempotent intent, provider/test events, settlement/reversals and reconciliation.
5. Matching funds: commitment, policy, reservation, settlement and release with locking.
6. Moderation & trust: human review, abuse reports, deterministic/risk-assisted flags, appeal and audit.
7. Analytics & integration: aggregate reporting, safe CSV, rate-limited versioned public/partner API.
8. Worker: outbox retries, notification adapter, reconciliation, aggregate metrics, feature materialization.

Keep modules within one application; no shared mutable objects across boundaries. Domain commands own writes; application service orchestrates transaction. Expose only DTOs, not ORM entities. Use dependency injection for clock, ID generator, storage, processor simulator, ranker; deterministic tests.

## 3. Security/trust boundaries
Public unauthenticated users → public approved campaign read API. Authenticated users → role- and organization-scoped operations. Reviewer sees private evidence only for assigned/capable role. Object URL signed short-lived; no public listing or guessing. Sponsor sees aggregated impact, not donor data. Payment/test webhook → verify configured secret, replay prevention and expected event fields before mutation. Model artifact → allowlisted format and hash, no arbitrary pickles from uploads. Background jobs → signed/limited credentials and retry policy. Keep environment secrets server-side, exclude from public notebook and repository. Validate uploads by size/type/signature, strip image metadata for public derivatives, quarantine until scanned/approved. Sanitize rich text; no raw HTML injection; rate-limit by account/IP with privacy minimization. No actual identity documents in public demo.

## 4. Data flows

### A. Publish a campaign
Create draft → validate title, goal, itemized needs, photos, permissions → submit immutable revision → reviewer decision recorded → publish approved snapshot atomically → public discovery reads that snapshot. Editing creates a new draft; previous version remains visible subject to moderation, except financial fields with restrictions. A paused/revoked campaign cannot accept new contributions.

### B. Rank campaigns
GET eligible approved campaigns (funding gap, active period, non-paused) → candidate generation based on permitted user preferences → feature transform version → calibrated relevance model or deterministic cold-start fallback → constrain exposure and diversify slots without overriding eligibility → response with explanation and model version → write optional consented impression event asynchronously. No exposure metric from invisible cards; define logged impressions and selection propensity when experiments active.

### C. Simulated fund flow
```mermaid
sequenceDiagram
    participant U as Donor
    participant API as API
    participant DB as Postgres
    participant P as Test Checkout
    participant F as Matching Domain
    U->>API: Start contribution (Idempotency-Key)
    API->>DB: Validate and create intent
    API->>P: Create test session
    P-->>U: Complete sandbox flow
    P->>API: Verified test confirmation
    API->>DB: Claim event and lock intent/campaign
    API->>F: Compute eligible match under locked balances
    F->>DB: Reserve/settle simulated match + balanced postings
    API->>DB: Record result and outbox atomically
    API-->>P: Success or retryable error
    U->>API: Read receipt and status
```
Use exact integer minor units and one currency. Do not hold database locks while calling remote services. If processor confirms after campaign eligibility changes or target is reached, follow explicit reconciliation/refund policy; never silently redirect restricted money. For demo, use a controlled simulator with signed fixture events. Production integration and real sponsor commitments are not approved or implemented by this design.

### D. Model release and fallback
Notebook produces artifact, feature schema, training data provenance, manifest/hash, baseline and holdout results → CI verifies deterministic smoke and feature parity → deploy artifact by pinned version via config → record active version → monitor latency/errors/drift → on failure choose same deterministic safe baseline → rollback model independently of code. No automatic online retraining/promotion without a review gate.

## 5. Scale and reliability targets (proposed)
- Phase 1: 1,000 MAU, burst 10 requests/s, 100 active campaigns with seeded larger synthetic dataset; benchmark before claims.
- Public read P95 ≤300 ms server latency at selected test load with warm cache; contribution command P95 ≤750 ms excluding external checkout; rank feature extraction and scoring P95 ≤50 ms for 100 candidates on deployment profile. Targets are engineering gates subject to measured infra.
- 99% successful requests in controlled smoke/load tests, no duplicate ledger postings, no negative sponsor balances under adversarial concurrency, no unauthorized disclosure.
- Use bounded input limits, pagination (cursor), index hotspots, avoid unbounded analytics. Caching public snapshot/ranking TTL short and invalidate on approval, pause, funded status; never cache private evidence in shared cache.
- Backups: proposed daily managed DB backup plus manual before migration; test restoration in separate environment; target demo RPO 24h/RTO 4h, not SLA. Database migrations expand/contract; rollback with decisions.
- Observability: redacted structured logs, /health/live and /health/ready (DB + required artifact or fallback), HTTP error/latency, event lag, queue retries, settlement duplicates, budget invariant violations, model fallback, API quota and inference costs. Reconciliation alert manual review.

## 6. Deployment
Local Compose: web, api, db, worker, optional object-store emulator; fixtures are synthetic. CI builds pinned containers and runs tests. Staging deploy with demo keys, capped compute, seeded cohorts. Public demo isolated from private pilot. HTTPS, secure cookies, CORS allowlist, secret rotation, backups, retention, admin MFA where supported. Gate judge-only access if cost caps require; credentials handled according to official rules. No real payments in public demo. Keep a demo health owner, renew/monitor hosting through judging; use a simple rollback runbook.

## 7. API integration for adoption
Provide GET public campaign list/detail, rank endpoint and partner campaign import only with authorized credentials and agreed schema. Version /v1; OpenAPI spec; rate limits, scopes, idempotency, standardized errors, data minimization. A deployable embed/card can use our own permitted API with partner-provided IDs and explicit permissions. Do not query or scrape PetFinder.my live site/app. No promise of partner integration until consent and API contract exist.

## 8. Architecture trade-offs
A transactional monolith avoids distributed money consistency hazards. PostgreSQL outbox is affordable and durable but must monitor queue lag; split workers/service only as demand grows. Direct checkout adapter prevents card data storage but production depends on authorized partner arrangements. Classical ranking is cheap and explainable but may lack expressive features or donation labels. Fairness policies can lower short-term click metrics; report trade-offs and rank only eligible campaigns. Simulated sponsor allocation proves logic, not willingness to pay. PWA reduces device work but native features await validation.
