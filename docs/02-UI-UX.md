# 02 — UI/UX and Design System

## 1. Design strategy
Create a warm, trustworthy, premium civic product. Avoid a generic dashboard template or a crowded marketplace. Use high-quality animal photographs only if rights/consent are established; synthetic demo animals must be labeled. Use illustrations sparingly. Make the purpose, beneficiary, actual progress, and source of trust understandable even to non-technical users.

Visual direction: editorial rescue photography + clean financial clarity. Do not copy PetFinder.my's proprietary interface or imply a partnership. For demo use the name PawImpact and a clear independent project disclosure.

## 2. Style tokens
- Canvas #F7F8F3; elevated surfaces #FFFFFF; primary text #182821; secondary text #4F6255.
- Primary action #246348; hover #1B513A. Accent warm amber #D7A74D (not as small text on white); danger #A63D40; info #315C89.
- Dark mode optional: canvas #101A15, surfaces #17231C, text #F1F6F0; test contrast of final combinations.
- Typography: system fallback with a licensed sans-serif (e.g. Inter) for UI; optional restrained serif headlines for editorial campaign storytelling. Body 16px, secondary 14px, h1 36–48 desktop / 28–32 mobile, headings 22–28, numbers tabular. Avoid tiny legal/fee notes.
- Spacing 4/8/12/16/24/32/48/64px; radii 8/12/20px; minimal shadow and thin borders.
- Layout max 1180–1280px; desktop 12-column grid, mobile single column; use responsive cards, not fixed widths.
- Icons: simple line icons with accessible names; meaningful statuses always include words. 44px touch targets; focus ring; reduced-motion support.

## 3. Navigation and routes

| Audience | Primary navigation | Routes |
|---|---|---|
| Public | Discover, How it works, For shelters, Sign in | /, /discover, /campaigns/[slug], /how-it-works, /for-shelters |
| Donor | Discover, Following, Contributions, Settings | /me, /me/following, /me/contributions |
| Shelter | Overview, Campaigns, Updates, Reports, Settings | /shelter, /shelter/campaigns, /shelter/campaigns/new, /shelter/campaigns/[id], /shelter/reports |
| Sponsor | Overview, Matching funds, Impact, Settings | /sponsor, /sponsor/funds, /sponsor/funds/new, /sponsor/reports |
| Reviewer | Queue, Reports, Reconciliation, Audit | /review, /review/campaigns/[id], /review/abuse, /review/reconciliation |

Mobile: bottom nav only in authenticated main surfaces when it aids navigation; public top nav collapses to menu. Campaign detail sticky primary donation action on mobile only if it does not obscure content.

## 4. Screen specifications

### Landing / discovery
Above fold: single headline "Help rescue animals get the care they need", short genuine explanation, primary "Find a campaign", secondary "Start a fundraiser", credible photography. Show no fictional organization statistics as actual outcomes. Below: searchable campaign grid with need category, funding gap, review status and date; an explanation of how money flows; a link to partnership/contact and demo disclosure.

Discovery: searchable/filterable cards; preference controls optional and resettable, with a transparent "Why recommended?" drawer. Toggle sort: recommended, highest funding gap, newest. Cards show animal photo/alt, animal name, care purpose, beneficiary, confirmed amount vs target, verified review scope, match available if genuinely reserved/eligible (not guaranteed). No dark patterns or ranking based solely on cuteness. Keyboard navigable; skeletons and one clear empty state.

### Campaign detail
Desktop two-column:
- Main: photo gallery, title, beneficiary, dated evidence review status, story, documented care needs, milestones, verified updates, report link.
- Sidebar: confirmed funding and remaining gap, match terms and limits, contribution action, cost/fee and simulation disclosure. Separate pending from confirmed; never use fabricated activity.
Mobile: collapse in natural reading order; action accessible. Avoid exposing raw evidence; show safe summary. Progress never claims medical recovery just because money raised.

### Sandbox contribution
Step 1 choose amount (20, 50, 100 MYR illustrative defaults, editable within configured limits). Step 2 review beneficiary, amount, currency, fee policy, match estimate, checkout mode and privacy. Step 3 provider test checkout or simulated confirmation (not card collection). Step 4 success/pending/failure receipt states with reference, amounts, retry safe behavior. A match is shown as estimated until settled. No preselected recurring payments, marketing opt-in, or unrelated fees. Use neutral decline messages, never guilt.

### Shelter onboarding and campaign builder
Step 1 organization/rescuer identity; explicit demo status and privacy. Step 2 animal profile and photo upload with license/consent. Step 3 funding need and itemized milestones, currency and target validation. Step 4 story editor and optional AI suggestions, each grounded in entered facts, editable and never auto-published. Step 5 private evidence upload with supported types, size and retention notice. Step 6 preview before submit. Save drafts, clear errors and restore after refresh. Evidence uploads restricted to owner/reviewer. For demo, offer fresh synthetic sample data and no actual identity documents.

Campaign detail management: status chip with meaning, revision history, reviewer reason, editable current draft separate from approved published version, donation ledger summary, update composer. No self-approval.

### Sponsor console
Overview: committed, reserved, settled, unallocated, reversed; distinguish simulation. Create fund: total, match ratio, eligibility category, period, contribution and campaign caps, priority policy, terms preview. Show validation if impossible constraints. Run dry preview before activation. Include audit events and downloadable aggregate report; no private donor info without consent. Explain what happens when pool runs out.

### Reviewer console
Queue rows show submission date, requested goal, risk flags, evidence completeness. Filter by status, age and flagged concerns. Detail split into campaign summary, private evidence panel, prior actions, approve/revise/reject controls with reasons. Audit actions and access. A risk score is a triage signal, not proof; human reviewer can override and log reasons. Reconciliation view highlights actual event/ledger discrepancies.

### Shelter dashboard
Information hierarchy: funds confirmed and remaining gap, pending/failed status, active campaign performance, next action, updates, event timeline. Use summary cards only for actionable values; no fictional graphs presented as real. Compare on a common axis. Charts have labeled units and text alternatives. Empty state directs user to first campaign. Export CSV includes period, currency and definitions.

## 5. UI component inventory
AppShell; PublicHeader; MobileNav; Button; TextField; Combobox; MoneyInput; Dialog; FileUploader; FormErrorSummary; StatusBadge; FundingProgress; CampaignCard; CampaignFilters; RecommendationExplanation; EvidenceSummary; DonationReview; Receipt; MilestoneTimeline; FundBudgetBar; DataTable; ReviewDecisionDialog; Toast; Skeleton; ErrorPanel; ConsentControls; DemoNotice. Use typed component props, variants limited to real states; keyboard/focus tests. Preserve state from API, not fake client-only data.

## 6. Copy and accessibility
Use plain language: "Evidence reviewed on 15 Jan" instead of "100% verified"; "Expected match" instead of "guaranteed"; "Simulated contribution" in demo. Provide alt text from supplied facts, never invent diagnosis. Use semantically correct headings, fieldset labels, ARIA only when necessary, focus restoration after dialog, visible keyboard focus, contrast target WCAG AA, non-color status cue. Localize money/date formatting; initial English + MYR; plan Malay localization after pilot.

## 7. UX acceptance
- Test 360px, 768px and 1440px widths; no horizontal overflow or clipped actions.
- Public visitor can explain beneficiary, purpose, funding status and simulated mode after a detail-page test.
- A first-time demo donor can finish checkout without creating optional account (if implemented), with no misleading real payment prompt.
- Shelter can create, save, revise and submit a new campaign with visible success/failure.
- Sponsor can create and inspect a fresh matching fund with caps, balances and clear dry-run outcome.
- Reviewer approval never changes private evidence visibility.
- Error/loading/offline/empty states tested; end-to-end Playwright journeys and automated accessibility scan with manual keyboard check.

## 8. Portfolio visuals
Capture only implemented screens and clearly labeled demo metrics: donor discovery, campaign detail, shelter builder, reviewer queue, matching/reconciliation dashboard, ML evaluation. Show actual fresh input and error handling rather than mock UI screenshots presented as working software.
