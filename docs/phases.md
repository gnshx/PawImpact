# Sequential gate record
Local checkout, Linux x86_64, branch main. Each gate is recorded in the commit containing its evidence. No deployment. Detailed contracts and dates live in [the roadmap](06-ENGINEERING-ROADMAP.md).

## 0 · Discovery — passed locally, December 21
Rechecked [Kaggle data description](https://www.kaggle.com/competitions/petfinder-ai-fur-good/data) and [rules](https://www.kaggle.com/competitions/petfinder-ai-fur-good/rules) using the competition pages API. Both optional starter collections are accounted for. Re-running python3 scripts/audit.py reproduced both [training table hashes and counts](discovery.md). Media, metadata and test sets are excluded, with no claim of per-file inspection. Treat competition inputs as restricted to competition and permitted noncommercial research. Keep them private to rule-bound users. No redistribution, commercial incorporation, live requests or copying production listings. git check-ignore confirmed both artifacts/pages.txt and .env are excluded. The prior pending terms note is superseded for this synthetic scope.

Synthetic data and simulated checkout are allowed. Use original fixtures and policies throughout. No donor outcomes exist in the inspected labels. Evaluate constrained allocation and ranking behavior, never claim conversion. The project owner must approve licensing of original work before the public release gate, accounting for winner obligations on source and documentation. No endorsement or outreach. See discovery.md for the threat model, decisions, pilot invitation, workflows, mobile and cost evidence.

Next gate requires disjoint synthetic scenarios, ranking comparisons, reproducible notebook, constraint tests and artifact parity.

## 1 · Analytical core — passed locally
bash scripts/check-core.sh passed lint, seven policy tests, runtime source/manifest parity and a fresh kernel execution of ml/allocation.ipynb. Seed 31 development and 47 holdout, each 100 independent synthetic queries with 25 unique eligible candidates. Disjoint IDs enforced. Of 500 holdout slots, newest B0 matched species in 47.4%, largest gap B1 in 50.6%, fixed B2 in 100%. Mean remaining fractions were 48.37%, 88.62%, 75.97%. B2 trades gap for preference by construction. No human relevance evidence. The 200 paired allocation trials reproduced the discovery results. No trained model, tuning or paid calls. ml/manifest.json pins the source. Next gate requires reproducible foundation setup, isolated private storage and cross-room checks.

## 2 · Foundation — passed locally
bash scripts/fresh.sh exported the staged tree with no local credentials or dependency folders, applied four migrations on isolated PostgreSQL 17 and passed 18/18 Python tests, npm ci and the production build. Seed command created a synthetic draft in the local development service. Verified reset invalidates prior keys, cross-room access fails, malformed or oversized uploads fail, and access expires. Private storage uses PostgreSQL with a 500-character, 2,000-byte plain UTF-8 ceiling. Objects expire for reads in 15 minutes and purge on subsequent upload. No identity documents or arbitrary media. Compose runs the database, applications run on loopback. CI workflow exists, hosted result unverified. Next gate covers draft revision, publication and discovery.

## 3 · Campaign discovery — passed locally
19/19 backend and 4/4 Chromium journeys passed, including a new UTF-8 upload, edit and immutable handoff to a second role. Donor search, review visibility, stale writes, deletion and denied cross-exercise requests checked. TypeScript passed. The UI reads back staged text under the shelter key to fill private draft evidence. Published projections omit the estimate. Ranking still uses the exact Phase 1 source. Discovery is scoped to the exercise with at most 50 results. No image or identity evidence. Next gate requires reversals, mismatch reporting and replay under contention.

## 4 · Sandbox funding — passed locally
Migration 006 adds an immutable refund keyed to the original posting. Use journal for net results, ledger for original lines. Refunds in this sandbox are donor initiated and full only. They return the exact match to the original fund without extending expiry. Three concurrent requests yielded one refund and six journal lines netting to zero. Replaying confirmation preserved refunded status. Decline followed by contradictory success entered conflict review with no funding. Reconciliation detected a one-sen injected discrepancy inside a rolled-back transaction. No campaign, ledger, budget or confirmation mismatches in the accumulated test DB. Manual review and conflict fixtures remain visible intentionally. 21/21 Python tests, strict TypeScript and 4/4 browser journeys including refund at three widths passed. No live processor. Next gate covers dashboards, updates, moderation, accessibility and quotas.

## 5 · Product walkthrough — passed locally
After correcting a test selector for the moderation dropdown, 5/5 Chromium journeys, strict TypeScript and 23/23 Python checks passed. Checked updates hidden until review, reports, pause during checkout, resumption, scoped summaries, dry-run with unchanged budget and contribution history. axe WCAG 2 A/AA and 2.1 AA tags returned no violations on four role entry screens at 360 px. Keyboard activation checked for role switching. No full accessibility certification or user study. One API process caps 1,200 v1 requests and 120 demo/reset requests per rolling minute. 16 KiB request limit, no paid APIs. Shared process limits suit an isolated walkthrough only. Moderator reasons and messages are append-only. Next gate is explicit synthetic evidence, cost accounting and error analysis.

## 6 · Synthetic research — passed locally
[Protocol and results](research.md). Rebuilt notebook and source manifest and verified a fresh kernel run. 24/24 backend tests, five browser journeys including sponsor preview and strict TypeScript passed. Research gate uses controlled synthetic optimization and policy diagnostics. No volunteer pilot, trained predictor or real impact data. No license selected. Next gate is isolated staging, load, fallback, security review and backup restore.

## 7 · Local hardening checkpoint
[Runbook](operations.md). Isolated local production build, PostgreSQL 17, i5-13420H, 100 approved synthetic campaigns. scripts/load.py scheduled ten journeys per second over ten seconds. 80/80 browse calls at 35.74/51.27/56.64 ms p50/95/99. 20/20 intent plus confirmation journeys at 91.44/110.46/110.53 ms. No discrepancies. Five Playwright tests passed against the staged production build. npm audit --omit=dev reported zero vulnerabilities at check time. Frame denial, no-sniff, no-referrer and device permissions headers observed. No external model artifact required. No production or partner deployment.
The first comparison ran during writes and failed. Two quiescent dump restorations matched. Final backup aa4faddcdb9abf02aa98fa0bbb94709bae3a152c89e756b3a33dbb569442b9d3 included 104 cases, 23 intents, 78 net journal lines summing to zero, 3 refunds and 0 discrepancy rows. Hosted run 50755946817 passed test steps but failed when setup-uv tried to prune a locked cache. Changed process lifecycle and disabled CI caching. Verify new run before promotion.

Hosted verification for Phase 7 passed on [run 50769125131](https://github.com/gnshx/PawImpact/actions/runs/50769125131), commit d27ba66. Staged role and room isolation rechecked. pip-audit reported no known vulnerabilities for the locked production Python list on this platform. The eight blueprint originals matched the supplied archive byte for byte. This closes local staging only.

## 8 · Release materials ready, public release pending
[Draft writeup](writeup.md), [research and cost table](research.md), [reproducible notebook](../ml/allocation.ipynb), [cover](gallery/cover.png), [private review using fictional data](gallery/review.png), [sponsor preview](gallery/matching.png), [discovery](gallery/discovery.png), [receipt](gallery/receipt.png). All screenshots and the captioned recording use the staged app from d27ba66. Changes for this checkpoint are release materials and checks only. The visible receipt UUID is a synthetic transaction reference with no access capability.

With the staging stack running, execute node walkthrough.mjs in apps/web using Playwright Chromium and ffmpeg. Run uv run python scripts/release.py --video from root. The private output artifacts/media/PawImpact.mp4 is 109.6 seconds, H.264, SHA256 acbc9f4c104d903afbf0425ec443d3c703d0eeff3ce3307c34e483e614d76873. New recordings intentionally differ in identifiers and timestamps. Verified full decode, gallery dimensions, 769 whitespace-delimited writeup words, empty notebook outputs and local checks on tracked paths. Raw capture and database backups stay ignored.

The repository is public. No grant of a license, release tag, public demo, YouTube upload or Kaggle publication has been made by this checkpoint. Keep local staging private. Release requires owner-approved licensing, a hardened public hosting target and budget, publication permissions and verified public URLs. Check the exact tagged build after any changes. No public submission rehearsal or competition entry until those gates are met.

## Post-walkthrough research · December 22
The later [private GPU study](gpu-study.md) trained six networks across three proxy tasks. All six parameter archives passed hash and shape checks. This supersedes the earlier status of no trained models for research. The application uses the same deterministic ranking and sandbox ledger. No learned donation model, public release or submission is implied.

## Product completion · campaign API
Migration 008 adds itemized budgets, fixed approval windows, immutable revision ancestry, sponsor ratio, category and campaign ceilings. The owner can create and revoke individual guest links. A separate session key scopes every guest to one approved campaign, including their own checkout keys and receipts. The shelter exercise expires in 24 hours. Reset invalidates active links. All 27 backend tests passed with the new migration, including concurrent matching cap exhaustion, refund capacity, same-key guest isolation, cross-room negative tests and link revocation.

## Product completion · browser journeys
Migration 009 stores one consented photo per draft. Uploads are limited to 2 MiB and eight megapixels. The server checks the format, normalizes orientation, scales and re-encodes without source metadata. Access follows campaign permissions. No malware scanning or content moderation service is implied. Review images manually and use only synthetic content.

28 API checks passed. Five existing Chromium journeys passed. A sixth journey exposed premature rendering of the photo before the scoped key was available. After correcting that ordering, the test passed with three browser contexts, a RM20 simulation and RM4 capped match, separate receipt histories and revocation. See README for the walkthrough.

## Product completion · reconciliation and end-to-end verification
Migration 010 introduces immutable simulated returns, payment activity and daily snapshots. Reviewer history includes campaign decisions. The donor sees sponsor terms and receipt timestamps. The shelter can export case summaries in integer sen without private estimates. A scoped guest and the exercise donor competed for the last RM20 in a Chromium test. The second event stayed unposted and the reviewer recorded its return. The donor saw the result after reload. Reset revoked the guest link.

Local production build, seven of seven staged Chromium journeys passed, including three viewport widths, keyboard and axe entry checks, separate browser sessions, rejection and revision, download, manual return and reset. The core check and notebook execution succeeded. 29 API and policy tests and 18 ML tests passed. Staging scheduled 100 synthetic journeys against 100 cases. Browse p50/95/99 was 52.47/77.11/99.94 ms across 80 requests. Intent and confirmation took 159.29/210.70/213.88 ms across 20 journeys. No open issues arose in that exercise. These are local measurements. The daily job needs a running API and reports through local logs only.

## Updated local release materials · December 22
The gallery and video now show the d771f22 staged application. This supersedes the earlier screenshots, recording and writeup counts. The updated writeup contains 879 words. The five screenshots are 1440 pixels wide. The private H.264 video at artifacts/media/PawImpact.mp4 decoded fully, duration 111.84 seconds, SHA256 833cce6c52079bbd7103469de7ec819f5548deb65449162f5edf57de1f00b965.

After shutdown of the staging API and worker, the isolated restore drill matched the source. Dump SHA256 8aaa8307af87f63f118ce835cd68251df3048213bf4b6a919d630ea2486abec5. The accumulated staging database contained 214 cases, 51 intents, 173 journal lines netting to zero, eight refunds, one reviewed return, one image and two revoked shares. The late event remained in historical discrepancies and there were zero open issues. Asynchronous history can lag the final event when shutdown precedes the next tick. The database retains the original outbox.

Public release gates remain open. Use the local walkthrough for evaluation only.

## Hosted release candidate · 22 December 2026

This supersedes the local walkthrough above. The [public sandbox](https://pawimpact-brown.vercel.app) runs application commit c5c75d9. Production promotion was manual. CI builds the hosted bundle without credentials. See [operations and scope](public-demo.md).

* Phase 15 uses a separate Neon schema, scoped exercise and guest tokens, database rate limits and scheduled maintenance. Manual maintenance checks passed. Scheduled execution still needs observation. The creator controls every simulated role.
* Phase 16 exposes five plans under Sponsor. Compare the [batch study](milestones.md) with the [rolling study](longitudinal.json). The best completion policy changed when daily limits and partial progress mattered.
* Phases 17 and 18 add cited field-based drafting, optional browser translation, budget guidance, downloadable reports, tab-local follows and shareable challenge pages. No external retrieval model, identity verification, recurring collection or partner sponsorship is enabled.
* Phase 19 uses automated browsers only. No physical phone, human feedback, user adoption or financial impact has been measured.
* Phase 20 includes Apache-2.0 for original code, a 1,154-word writeup, two checked notebooks, five new screenshots and a 102.04-second hosted walkthrough. The local H.264 file at artifacts/media/PawImpact.mp4 decoded fully. SHA256 51756485ab3cd6a8daf5ea80be71d7a6356669246b3fcd4bae1e14833b2456a7. The project usage snapshot is in [the writeup](writeup.md). A complete bill and external submission verification remain outstanding. No Kaggle publication was made.

All 37 backend tests passed. Hosted anonymous report access returned HTTP 401. The site returned HSTS, frame denial, no-referrer and nosniff headers. The content security policy still allows inline scripts and styles. These checks cover specific controls only.

All eight hosted Playwright tests passed in 2.6 minutes. The 360, 768 and 1440 pixel journeys took 21.0, 22.5 and 20.9 seconds. Separate browser contexts verified itemization, guest receipt privacy, a confirmed match, the shelter total, community progress and revocation in 30.4 seconds. Keyboard and axe checks covered four mobile role entry screens. A separate expanded 360 pixel run passed in 21.5 seconds including draft preparation, follow controls and ledger reporting. These are automated wall times only.

## December 23 · Independent bot pilot and donor inbox

Application commit caf7085 is deployed on [Vercel](https://pawimpact-brown.vercel.app). The [pilot guide](pilot.md) explains how operator invitations separate the four roles from one another and from the public simulator. The test browser used a virtual authenticator. It enrolled a shelter, checked sponsor access denial, rejected invitation reuse, signed out, checked revocation and signed back in. No real user was enrolled or contacted. The earlier tab-only limitation still applies to visitors using shared links. Workspace donors now have an inbox for approved updates.

The hosted build now limits inline scripts to build-generated hashes. Inline styles remain allowed. The read-only deployment probe passed. The web package audit reported zero known dependency findings at the time of the run. The 41 API tests passed and the nine local browser tests passed in 45.8 seconds. These include the regression for following on mobile, which previously failed when a state value was accessed before initialization. The [CI run](https://github.com/gnshx/PawImpact/actions/runs/51245188096) passed after the database health check was changed to wait for the TCP listener.

The [writeup](writeup.md) includes the December 23 Vercel project usage snapshot and the real fundraising forecast evaluation. The pilot remains synthetic. The project lacks independent verification of shelters and sponsors, a production account recovery process, external Stripe event validation, final infrastructure invoices and an externally verified competition submission.

All nine hosted Playwright journeys passed in 2.0 minutes, including all three viewport sizes and a separate passkey exercise. The updated walkthrough recorded the deployed application. The 114.48-second H.264 file at artifacts/media/PawImpact.mp4 decoded successfully. SHA256 87145b2bbda0d77752e19d4be3de2f706b070d5b741a0e90013e2aba852b8509. Release checks validated both source notebooks, five 1440-pixel gallery images and the 1,297-word draft. This supersedes the December 22 recording.

## December 23 · Semantic retrieval, photo assessment and pilot controls

The public sandbox runs application checkpoint b3306a1. All 44 API tests and nine local browser journeys passed. A hosted search for “meals” returned the reviewed synthetic plan “Recovery food” with the related-word label. [Pilot documentation](pilot.md) covers the limitations, full campaign translation, recovery procedure and operator sponsor review. Translation tests use a stub. Sponsor approval controls simulated fund activation only. The [photo assessment](photo-study.md) uses a fitted blur classifier. The [forecast study](animal-forecast.md) now includes four retrospective time windows. No predictions influence public case order.

The hosted check workflow runs daily at 04:37 UTC and on manual dispatch. It makes only read requests and checks anonymous denial, sandbox readiness and security headers. A successful manual probe does not establish uptime or confirm billing. Review Actions for scheduled results.

Run `uv run --locked python scripts/package_review.py` to validate the local 127.2-second walkthrough from b3306a1 and prepare artifacts/PawImpact-release-review.zip. This recording includes semantic source retrieval and the translation panel. Video SHA256 46c070d3cdff25ee5485a15e162b1a983a141ead2cc231654842d1e4d3e46b50. The allowlist contains five screenshots, two source notebooks, the updated 1,362-word writeup and the video. An additional checksums file identifies each entry. This is a local review archive. No Kaggle publication, external attachment verification or live payment activation occurred.

### Hosted and dependency checks

All nine bot journeys passed against the new public deployment in 2.8 minutes. Two additional local journeys checked the open translation panel, receipt and cited-update editor with axe using WCAG 2 A, AA and 2.1 AA rules. The translation adapter used controlled responses. The results do not establish linguistic accuracy or comprehensive accessibility conformance.

The runtime dependency audit on December 23 flagged [CVE-2026-137940](https://osv.dev/vulnerability/GHSA-rr9w-vmjp-9cg9) for Pillow 13.0.0. The audit reported no fixed version. The service does not call the affected ImageMath operators. The upload decoder explicitly permits JPEG and PNG. The photo test includes a TIFF labeled as PNG. Keep the finding open for a patched package and recheck any changes to accepted formats or image arithmetic.

Vercel project meters over 30 days ending December 23 at 05:12 UTC reported 2,424 CDN requests, 1,548 function invocations, 59.12 active CPU seconds and 0.01536 GB of data transfer. The CLI listed overages as blocked. These figures measure usage only. Neon billing and total invoiced cost remain unverified.

## December 23 · Sponsor viability and evidence

The [deployed application](https://pawimpact-brown.vercel.app) runs f814cf7. The [evaluation guide](public-demo.md#three-ways-to-evaluate-pawimpact) covers a monthly sponsor brief, paired allocation comparisons and an editable synthetic case. All 44 backend tests and ten local browser journeys passed. The deployed lab exactly reproduced the local results for default inputs, a RM5 cap, zero arrivals and a RM5 budget. No fund was activated by the comparison. The [notebook](../ml/milestones.ipynb) executed with the application simulator and sponsor sensitivity calculation.

The latest H.264 recording includes the monthly planner and per-request comparison. Duration 152.92 seconds. SHA256 92c01ed0f4a529114b5d8d6c650945ccc003f24c74be372bc76cd35bdbf30044. Release validation checked the full decode, seven gallery images, two notebooks and 1,449-word writeup. The local review archive contains eleven attachments and their checksums. These replace the earlier media and archive. No external entry was submitted.
