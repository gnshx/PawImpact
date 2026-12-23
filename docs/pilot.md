# Bot pilot access

The private pilot separates the shelter, reviewer, sponsor and donor. Each workspace has one account per role. It lasts seven days and uses fictional information only. An operator creates it from the repository root with `PAW_DATABASE=local uv run --env-file .env python -m scripts.workspace` after applying migrations. The command prints the path to an ignored, private invitation file. Protect the file like a password and delete it after enrollment. Never pass an invitation in a URL. No one is contacted.

Use http://localhost:3210 locally. Set PAW_PASSKEY_ORIGIN on the API for a different local port. Hosted passkeys are bound to https://pawimpact-brown.vercel.app. Under Private pilot access, enter one role's invitation and register a passkey. Registration requires user verification and a discoverable credential. Invitations expire in one hour. Sign in with the same passkey for later sessions. Successful sign-in replaces the previous one-hour session. Sign out revokes it on the server. The four-role public simulator is independent and cannot access these exercises.

The shelter drafts and submits a case. The reviewer checks the estimate and publishes or returns the case. The sponsor chooses an eligible category and previews the matching cap before activating a simulated fund. The donor checks the resulting estimate and receipt. Account roles are assigned by the operator. Enrolling a passkey proves possession of that credential. It does not verify an organization, legal identity or bank account. Use a fresh pilot if an invitation leaks or a credential is lost. No real payment onboarding or recovery service is enabled.

Choose Follow updates on a donor care plan. Return to Discover and use Check for updates in Following. Only published updates appear. Mark read acknowledges the feed. Unfollow removes the entry. One donor per exercise shares this state across sign-ins for that exercise. Guest link visitors keep separate tab-only markers.

## Cited shelter updates

On a published case, open Share an update and choose Copilot. Enter topic keywords. The server considers the approved care plan, reviewed story and published updates for this case only. It removes a short English stop list and requires every remaining term in one source. It ranks up to three results by TF-IDF cosine similarity. Select a result to draft a dated quotation and current funding summary. Long excerpts require manual editing. The draft stays editable and requires review before publication. Exact words can occur in a denial or a historical plan. Read the source before treating it as current evidence. There is no diagnosis, free-form model inference or external AI service.

## Operator checks

Run `python3 scripts/check_hosted.py` after deploying the hosted build. It checks readiness, security headers, script policy and anonymous access to three protected endpoints. The hosted build hashes the inline scripts in the exported HTML. Inline styles remain permitted. Automated checks cover specific controls and do not certify security or accessibility.

When exact retrieval finds nothing, the server can substitute one related word using pretrained [Potion base 8M](https://huggingface.co/minishlab/potion-base-8M) whole-word vectors. Every other query term must occur in that record. The UI shows both words and the original passage. Similarity is a retrieval hint, never a verified fact. The 0.60 cosine threshold is a development heuristic. The system does not interpret negation or infer health outcomes. The model is English and uses whole vocabulary tokens only. Numbers must match literally. The final draft is extractive.

Run `python3 scripts/prepare_semantic.py` before local testing. It verifies SHA-256 digests against revision bf8b056651a2c21b8d2565580b8569da283cab23. The hosted build includes the files under the model's MIT terms. See [upstream license](model2vec-LICENSE.txt). Missing local weights leave exact search available. No campaign text leaves the application for embedding.

## On-device translation

Open Translate this campaign in a donor care plan. Choose the original language and reading language from English, Malay, Spanish, French and Hindi. The same browser service translates the shelter's English care plan for draft generation. If a pack is available for download, the operator can opt in before requesting translation. Device support varies by language pair. An unavailable pack leaves the original visible. Campaign translation covers the plan, story, budget labels and approved updates. Amounts, animal and beneficiary fields stay outside translation. A numeric mismatch in translated prose suppresses the translated copy. The browser test uses a controlled translator stub to check rendering and rejection of altered numbers. It does not measure linguistic quality.

## Operator recovery and sponsor decisions

Use the database owner environment with the intended workspace and schema. Never grant the hosted API permission to write operator_actions or sponsor_approved. Keep verification records outside the sandbox. Use a unique UUID from the review record for each action.

```sh
uv run --env-file .env python -m scripts.manage_pilot ROOM_UUID ROLE ACTION REVIEW_UUID
```

For a lost passkey independently confirm control of the original invitation channel and assigned role before choosing `recover`. Recovery immediately invalidates that role's login, pending registration challenges and old passkey, then writes a single-use code in the ignored invitations directory. A replacement sponsor must be approved again. No automatic email is sent.

Private sponsors must enroll before the operator can `approve` them. Check organization identity, authority of the representative and agreed restrictions through an independent channel. Use only synthetic scenarios for the bot pilot. Select Refresh approval in the sponsor panel. A `suspend` decision prevents new fund activation. Previously committed simulated funds remain subject to their existing deadlines and restrictions. Decisions carry an external record reference. They do not perform bank verification, Stripe onboarding or legal due diligence.
