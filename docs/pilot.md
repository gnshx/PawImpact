# Bot pilot access

The private pilot separates the shelter, reviewer, sponsor and donor. Each workspace has one account per role. It lasts seven days and uses fictional information only. An operator creates it from the repository root with `PAW_DATABASE=local uv run --env-file .env python -m scripts.workspace` after applying migrations. The command prints the path to an ignored, private invitation file. Protect the file like a password and delete it after enrollment. Never pass an invitation in a URL. No one is contacted.

Use http://localhost:3210 locally. Set PAW_PASSKEY_ORIGIN on the API for a different local port. Hosted passkeys are bound to https://pawimpact-brown.vercel.app. Under Private pilot access, enter one role's invitation and register a passkey. Registration requires user verification and a discoverable credential. Invitations expire in one hour. Sign in with the same passkey for later sessions. Successful sign-in replaces the previous one-hour session. Sign out revokes it on the server. The four-role public simulator is independent and cannot access these exercises.

The shelter drafts and submits a case. The reviewer checks the estimate and publishes or returns the case. The sponsor chooses an eligible category and previews the matching cap before activating a simulated fund. The donor checks the resulting estimate and receipt. Account roles are assigned by the operator. Enrolling a passkey proves possession of that credential. It does not verify an organization, legal identity or bank account. Use a fresh pilot if an invitation leaks or a credential is lost. No real payment onboarding or recovery service is enabled.

Choose Follow updates on a donor care plan. Return to Discover and use Check for updates in Following. Only published updates appear. Mark read acknowledges the feed. Unfollow removes the entry. One donor per exercise shares this state across sign-ins for that exercise. Guest link visitors keep separate tab-only markers.

## Cited shelter updates

On a published case, open Share an update and choose Copilot. Enter topic keywords. The server considers the approved care plan, reviewed story and published updates for this case only. It removes a short English stop list and requires every remaining term in one source. It ranks up to three results by TF-IDF cosine similarity. Select a result to draft a dated quotation and current funding summary. Long excerpts require manual editing. The draft stays editable and requires review before publication. Exact words can occur in a denial or a historical plan. Read the source before treating it as current evidence. There is no diagnosis, free-form model inference or external AI service.

## Operator checks

Run `python3 scripts/check_hosted.py` after deploying the hosted build. It checks readiness, security headers, script policy and anonymous access to three protected endpoints. The hosted build hashes the inline scripts in the exported HTML. Inline styles remain permitted. Automated checks cover specific controls and do not certify security or accessibility.
