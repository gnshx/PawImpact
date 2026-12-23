# Hosted sandbox and widget

[Open the HTTPS application](https://pawimpact-brown.vercel.app). Use fictional content only. The active build serves a Next.js static export and a same-origin Python FastAPI function. PostgreSQL is hosted on Neon. The previous browser-only build remains available for isolated rehearsals through scripts/browser-build.sh. It lacks a shared database.

Each new exercise grants the person operating it all four synthetic roles through random bearer tokens in tab storage. The API authenticates the active capability and checks the workspace and role on each action. This is a role simulator. Do not use it for human identity verification, partner operations, personal records or real funds. An independent donor should use a fresh browser and a donor link. This grants only a single case and the visitor's own receipt history. Anyone with the link can join until revocation or expiry. Use no private data even for simulated evidence.

## Three ways to evaluate PawImpact

1. **Sponsor viability.** Select Explore sponsor impact. Save the monthly brief, then remove the sponsor budget. With the initial assumptions net funding falls from RM1,170 to RM920. No increase in donor participation is assumed. Set donors to zero to see the infrastructure shortfall. No exercise ledger changes.
2. **Allocation evidence.** In Sponsor open the fundraising intelligence lab. Compare all five policies, then inspect the first day. Each column reuses the same requests and budget. Reduce the match ceiling to RM5. The default items now exceed it, so a completion-only plan cannot fund any of them. Compare unspent money and unfunded requests alongside completions. Simulated days describe the chosen distribution. They do not measure future donor behavior.
3. **End-to-end accounting.** Start a fundraiser and choose Try a fictional case. Load Clover’s plan, edit it and save. Submit it to Review, then approve it with a reason. Activate the default matching fund in Sponsor. In Discover simulate a RM20 gift and check that replay leaves the RM30 receipt unchanged. Refund the gift and inspect the restored sponsor balance.

The [milestone notebook](../ml/milestones.ipynb) reproduces the monthly sensitivity case and separate batch and rolling experiments. The browser calculator assumes all gifts qualify and rounds each processing charge to the nearest sen. Checkout always uses the current ledger, remaining gap, eligibility and actual matching cap.

## Two-device rehearsal

1. On the first device, open Shelter and create an itemized RM100 case with a fictional estimate. Submit it. Review the items and publish with a reason.
2. In Sponsor choose a RM50 budget with a RM10 cap. Preview the plans, then activate. In Shelter create and copy a donor link.
3. Open that link on another device. Confirm a simulated RM20 contribution. Expect RM10 in matching and RM30 total. Reload the receipt to verify persistence.
4. On the first device reopen Shelter. Verify RM30 net and RM70 remaining. Revoke the link. Reload the second device and verify denial. No real donation is processed.

## Embedding

Select Embed campaign widget to copy the share-specific snippet. In a trusted page, replace the placeholder with a revocable share UUID.

```html
<script defer src="https://pawimpact-brown.vercel.app/pawimpact.js"></script>
<pawimpact-campaign theme="dark" currency="MYR" campaign-id="REPLACE_WITH_SHARE_UUID"></pawimpact-campaign>
```

The script executes on the embedding origin. Only load it from a trusted host. Anyone viewing the markup can read the share identifier. URLs may also appear in platform logs. Keep credentials out of analytics. The widget fetches animal name, goal, progress, deadline, status and potential sponsor rate. It opens checkout in a separate tab and does not receive evidence or receipt data. It emits local pawimpact events with detail.action set to view or checkout. These events are not settlement evidence. Refresh after revocation. Previously viewed content cannot be recalled.

## Operations

The database lives in a separate pawimpact_web schema. With the owner environment local only, run `uv run --env-file .env python -m deploy.provision` from the root. It verifies the project, creates a dedicated login on initial provisioning, applies versioned SQL and grants runtime permissions. Keep artifacts/host-access private. Store only the restricted pooled DATABASE_URL and random CRON_SECRET as sensitive Vercel production variables. Never deploy the root directory or owner file. The trusted host list pins the alias.

Run npm ci in apps/web. From the root run `bash scripts/host-build.sh` on Linux. Check artifacts/host contains only the generated site, function, API source and deployment configuration plus local Vercel metadata. Link this folder to the pawimpact project. Stage with `vercel deploy --prod --skip-domain`. Verify /health/ready, promote the verified deployment and run `PAW_PUBLIC_TEST=1 npx playwright test --timeout=125000` in apps/web. Roll back by promoting the previous compatible deployment. Never roll back ledger history. Production promotion remains an operator action.

Server requests consume shared Postgres minute buckets for address, session and global quotas. Exercise creation and image uploads have tighter limits. The API logs route templates, latency and response status. Inspect Vercel function errors and cron runs. The daily cron at 03:15 UTC authenticates with CRON_SECRET, reconciles and removes at most 200 expired workspaces per invocation following a one-day grace period. Access stops at 24 hours even when cleanup is delayed. Staged evidence has a 15-minute TTL. Maintenance only operates on the disposable hosted schema. Database backups and infrastructure logs may have separate retention. Check /health/ready after every release.

## Tools and limitations

In Shelter, provide a fictional animal, beneficiary, plan and amount before preparing a draft. The assistant assembles those fields into editable text and identifies its sources. A missing field stops generation. The Malay option uses an installed browser translation model when available. Otherwise it labels a partial summary and preserves the original plan. Check all wording before submitting. Photo and description suggestions use rules. No model inspects evidence or infers diagnoses.

Generate a report in Shelter or Sponsor for a rolling seven-day window. The public exercise lasts at most 24 hours, so only the available history contributes. A budget line described as covered means that cumulative net funding reaches its position in the listed budget. No purchase or treatment is implied.

Create a donor link for each approved case. Filter the shelter list and open Share community page to review the included names before copying the link. Up to ten donor links appear in the URL fragment. Treat the entire URL as shareable access to those cases. The challenge counts cases with at least one confirmed, unreversed match, including earlier gifts. Refresh after a reversal or revocation. A sponsor here is a simulated role. Shared-link visitors follow in their tab. Workspace donors have a persistent in-app inbox until the exercise expires. No emails or recurring charges are sent.

In Sponsor open the fundraising intelligence lab to compare five policies. The trials are synthetic. Only arrival order operates at checkout. See [milestone methods](milestones.md) and [rolling results](longitudinal.json).

Photo feedback measures resolution, mean grayscale brightness and contrast on the processed image. These advisory thresholds do not establish medical condition or photo appeal. Draft summaries also support Spanish, French and Hindi. Complete translations require an installed translation model for the chosen pair. Under Rescue journey, Find supporting details searches for all supplied words in the approved plan or a single published update. It returns the original text and its source or abstains. Search runs in the tab without transmitting the query.
