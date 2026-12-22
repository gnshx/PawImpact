# Hosted sandbox and integration

[Open the public exercises](https://pawimpact-brown.vercel.app). Use a fresh private tab. Enter a fictional estimate in Shelter, save and submit. Switch to Review for a decision. Activate a simulated matching fund in Sponsor, then use Discover to simulate, replay and reverse a contribution. Reset under How this sandbox works. Anyone with the tab can inspect or alter the exercise, including the estimate. Use no personal data. State is held in session storage, expires on next access after 24 hours and normally disappears when the tab closes. A duplicated tab may start with a copy.

The public site serves static files over HTTPS. It has no payment processor, API credentials, remote campaign database, user accounts, photo storage or access to the local database. Standard web requests still reach the host. This is a walkthrough, unsuitable for real data or secure role separation. The full PostgreSQL implementation runs separately on loopback. The URL alone cannot share an exercise across devices.

## Build and verify

After npm ci in apps/web run `bash scripts/browser-build.sh` from root. Only artifacts/vercel contains the deployment bundle. Inspect its site directory and vercel.json before deploying. Keep Vercel credentials out of the upload. Use the CLI from this directory linked to the pawimpact project. Verify the alias in a fresh browser without a Vercel session. Run `PAW_PUBLIC_TEST=1 npx playwright test -g 'Synthetic rescue|Evidence and draft|Mobile keyboard|Public pilot'` from apps/web. Never treat automated runs as participant feedback. For a regression, promote the last verified deployment from Vercel and rerun checks.

## Embedded sandbox widget

The full local app supports sharing an approved campaign. Select Create donor link and Embed campaign widget. Only embed the resulting snippet on a trusted test page. Example with a placeholder for the revocable share identifier:

```html
<script defer src="http://127.0.0.1:3210/pawimpact.js"></script>
<pawimpact-campaign theme="dark" currency="MYR" campaign-id="REPLACE_WITH_SHARE_UUID"></pawimpact-campaign>
```

The classic script runs with the embedding page's privileges. Use only a trusted host. A share is a bearer capability visible in the markup and network path. Public readers can see animal name, goal, progress, deadline, status and potential rate. They can open a separate scoped donor checkout. Neither evidence nor receipts are included. Do not log URLs. Light is the default theme. The component emits bubbling pawimpact events with detail.action set to view or checkout. These are local UI interactions, never settlement evidence. Nothing is sent to analytics by default. Refresh after revoking the share to verify that access has stopped. An already viewed snapshot cannot be recalled.
