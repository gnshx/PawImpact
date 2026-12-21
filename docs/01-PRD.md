# 01 — Product Requirements Document (PRD)

## 1. Problem and intended outcome
Rescuers have limited time to fundraise, donors struggle to identify relevant and credible needs, and sponsors need accountable ways to support animal care. Campaign creation alone does not ensure funds reach beneficiaries. PawImpact proposes a digital workflow with transparent campaign evidence, relevant discovery, accountable funding and allocation, and inexpensive ML-assisted guidance.

The product is not a veterinary service, adoption marketplace, bank, charity regulator, or payment processor. It is a proposed fundraising layer: eligible beneficiaries ultimately receive funds through authorized processor/partner arrangements. No live PetFinder.my integration is assumed.

### Product principles
- Beneficiary welfare first: donor ranking never rewards fabricated stories, excessive urgency, or distressing images.
- Evidence before publication and during updates; clearly label verification scope and date.
- Make giving easy without coercive design, hidden fees, or manipulative countdowns.
- Preserve donor consent: never reallocate a donor's restricted contribution without consent.
- Direct donation remains useful without sponsor involvement.
- Human control, accessibility, clear errors and low hosting burden.

## 2. Personas and journeys

| Persona | Primary job | Success |
|---|---|---|
| Casual donor | Find trusted care needs aligned with interests | Understand beneficiary, purpose, gap, evidence, fee disclosure, and contribution status |
| Returning supporter | Follow an animal and see care updates | Consent-based notifications, traceable update history, optional recurring contribution when processor supports it |
| Rescuer | Create a campaign quickly | Submit required documents privately, receive understandable feedback, publish once approved |
| Shelter manager | Manage multiple animals/campaigns | Prioritize needs, see funding and reconciliation, provide progress updates, resolve disputes |
| Sponsor | Allocate a committed budget | Set eligibility rules and caps, assess independently verified outcomes and remaining commitment |
| Reviewer/operator | Prevent deceptive campaigns and abuse | Review evidence, action audit, flag anomalies and handle appeals |

### Critical journeys
1. Discover → filter by interests/care category → campaign detail → contribute (sandbox) → receipt and matching explanation.
2. Shelter onboarding → organization or individual profile → campaign draft → evidence upload → review/revision → publish → milestone updates.
3. Sponsor sandbox → record committed funds → choose match ratio/eligible categories/dates/caps → reserve matches → inspect utilization.
4. Reviewer → queue → evidence access scoped to role → approve, request revision or reject with reason → appeal → audit.
5. Donor → report campaign → operator triage → temporary freeze if risk warrants → documented decision and appropriate refund handling.

## 3. Scope by priority

### P0: release-blocking vertical slice
- Auth and role-based access for donor, shelter/rescuer, reviewer and sponsor.
- Campaign CRUD, draft workflow, immutable approved version, evidence review; publish only approved content.
- Animal profile and funding goal in one currency (MYR for demo), purpose, milestone budget, dates, story and licensed/consented photos.
- Public discovery and detail pages with availability, accessible filters, status and privacy-safe labels.
- Transparent ranking API: preference relevance plus bounded need and freshness, with explainable factors and fairness constraints.
- Sandbox contributions, webhook/event verification, idempotency, integer minor-unit ledger, status and failure screens.
- Optional simulated prepaid sponsor fund and constrained matching engine, safe under concurrent events.
- Campaign updates, basic analytics, reviewer moderation, abuse rate limits and audit.
- Reproducible notebook, cost model, tests, deployment and documented integration API.

### P1: after vertical slice passes
- Real opt-in pilot with prototype/consented participants; measure task completion, preference relevance and feedback.
- Photo quality model if useful labels exist; explain actionable composition/lighting advice.
- Community fundraising pages with verified unique activity; sponsor-backed engagement only when commitment is recorded and delivery terms explicit.
- Campaign copy assistant based on approved facts with no fabricated details; human confirmation.
- Privacy-safe donor following and notification digest.
- Better ranking, offline evaluation, constrained rotation and visualization of fairness trade-offs.
- Shelter CSV exports; API credentials and scoped partner sandbox.
- Refund and dispute simulation through the same ledger.

### P2: post-hackathon, gated by partner agreement
Actual payouts and payment processor onboarding, legal/privacy assessment, reconciliation with beneficiary accounts, recurring donations, localized languages, privacy-compliant analytics, real sponsor contracts and mission campaigns, community groups, partner SSO, mobile wrappers, national/multi-currency support, controlled online learning. No autonomous financial or verification decisions.

### Explicitly out of scope
Live site scraping/querying; physical merchandise/logistics; donations to our personal account; unapproved real payment credentials; inferred medical conditions; biometric identity; public evidence documents; ad network/spam; blockchain or tokens; unearned matching claims; arbitrary LLM bills; self-improving production ranking without offline evaluation and review.

## 4. Functional requirements and acceptance

| ID | Requirement | Acceptance condition |
|---|---|---|
| FR01 | Role isolation | A donor cannot read private evidence or change another user's campaign; tests return 403/404 safely |
| FR02 | Campaign validation | Negative goals, unknown currency, inconsistent milestones and oversized/invalid media rejected |
| FR03 | Review gating | Pending/rejected campaigns excluded from public APIs; review notes and version audit persisted |
| FR04 | Public discovery | Fresh eligible campaigns returned with explanations, stable pagination, useful empty state; ineligible/funded/paused campaigns excluded from giving |
| FR05 | Fairness | Configurable visibility floor for eligible underexposed cohorts; compare exposure and relevance offline; no unverifiable demographic inference |
| FR06 | Checkout | Exact amount in MYR minor units; user sees simulation status, beneficiary and matching terms before confirmation |
| FR07 | Confirmation | Repeated identical events do not inflate donations or ledger totals; receipt totals consistent |
| FR08 | Matching | A match never exceeds sponsor available budget, ratio, campaign eligible gap or caps; concurrent reservations safe |
| FR09 | Refund/failure | Failed contribution creates no recognized funding; reversal uses compensating ledger entries and explicit sponsor policy |
| FR10 | Updates | Authorized shelter posts fact-based progress; dates and funding figures clearly distinguished from estimates |
| FR11 | Reports and audits | Report abuse; reviewer closes with reason; append-only history for financial/moderation actions |
| FR12 | Reproducibility | Clean public notebook runs end to end with documented permitted data, seed, splits, baselines and limitations; model artefact lineage tied to deployed version |
| FR13 | Accessibility | Keyboard, labels, focus, contrast, responsive layouts, reduced motion, helpful validation; no color-only semantics |
| FR14 | Demo safety | Public judge can test fresh inputs in demo; API quotas and hard spending caps; synthetic fixtures clearly marked; no keys/client secrets |
| FR15 | Reconciliation | Daily sandbox comparison of processor event totals, posted entries, fund commitments and unmatched discrepancies; alert on mismatch |

## 5. Fund flows and governance
Default demonstration: payer is a donor, recipient is a demo beneficiary, and processor adapter is a simulator or official test mode. A sponsor commitment is a simulated prepaid allocation record, never claimed as collected money. Match reservation is not confirmed beneficiary funding. Display pledged, pending, confirmed, refunded, available and actual disbursed (only if evidence exists) separately. No mixed-currency ledger. Use provider-hosted checkout when real authorized deployment is considered; never store PAN/CVV. Verify processor signatures before production posting. Reconcile financial state before publication of impact claims.

Operational verification: use a human-reviewed evidence checklist, minimal necessary private records, explicit reasons and expiry or re-review policy. No public ID scans or private contact details. A campaign may be marked "Evidence reviewed on [date]" rather than "guaranteed legitimate". Define a complaint/refund process with partner approval before handling real money.

## 6. Product metrics and gates
- North star: verified net funding delivered; demo separately reports *simulated confirmed* contribution totals.
- Funnel: discovery → detail → checkout start → confirmed contribution; report distinct users and denominator.
- Shelter: median draft completion time, review turnaround, rejected/needs revision rates, update completion, error rate.
- Relevance: NDCG@K, Recall@K, task completion and user feedback from appropriate held-out data.
- Equitable visibility: exposure and funding-gap coverage by permitted campaign cohort, minimum exposure over time; no claims that equality implies fairness.
- Reliability: duplicate event prevention, zero invariant violations in tested schedules, reconciliation difference zero for known fixtures.
- Sustainability: measured hosting/inference cost per 1,000 monthly active users and separately estimated fundraising scenarios. Label all assumptions and exclude or itemize fees/operations.
- Trust: confirmed abuse false positives/negatives and appeal outcomes when real labels exist. Do not optimize solely on clicks or raw conversion.

## 7. Experiment plan
Start with usability tests (5–10 consented participants as a proposed feasibility target, not a statistical proof). Test draft creation, campaign comprehension and checkout with synthetic fixtures. Recruit real shelters only voluntarily, without claiming endorsement. A small pilot can collect relevance labels, recorded task outcomes and qualitative feedback; no inference of conversion lift without randomized eligible traffic or credible observational justification. Run a randomized offline replay/simulation to compare constrained matching policies and label synthetic scenarios. Document results, uncertainty, threats to validity and failure cases.

## 8. Competition readiness
Rubric given in brief: ML 30%, impact/viability 30%, functionality/UX 20%, cost/margin 10%, writeup/demo 10%. Each is scored 0–4 and scaled. Required: working live system on fresh inputs, public end-to-end ML notebook, public repository if external code, screenshots + cover + ≤3-minute YouTube video, writeup ≤1,500 words, hosting/inference cost versus raised funds per 1,000 active users, explicit simulated hooks, no live site scraping. Deadline per supplied brief: 28 Feb 2027 23:59 UTC; keep demo online throughout judging. Put any judge-only credentials in a separate private notebook shared only as specified in official rules; never attach it to public writeup. Verify rules and actual dataset rights before release.

## 9. Unresolved questions
Do starter datasets have campaign-level exposure/donation labels? What evidence standard would partner reviewers accept? Can a shelter trial be arranged without live PetFinder.my integration? Which processor, beneficiary structure and fee treatment are authorized? What hosting limitations apply? Confirm these before broadening beyond synthetic/sandbox deployment.
