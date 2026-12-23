# Stripe sandbox

Run the database migrations before upgrading the API. Keep PAW_STRIPE_TEST unset for normal simulator and CI runs. For a separate local API process use PAW_DATABASE=local, PAW_STRIPE_TEST=1 and PAW_CHECKOUT_ORIGIN=http://127.0.0.1:3210. Store STRIPE_SECRET_KEY and STRIPE_WEBHOOK_SECRET only in private server configuration. Use a dedicated sandbox key and the signing secret for that endpoint. Forward checkout.session.completed to POST /v1/stripe/webhook. Restart the API after changing configuration.

Use a new fictional case and a Stripe test card. Open checkout from the pending receipt, return in the same tab and refresh payment status. The redirect never posts a donation. The API verifies the signature over the original request body and checks session, intent, test mode, paid status, amount and MYR currency. Replayed completions share one ledger posting. A cancelled session can be retried during the 15-minute intent window. Stripe may keep the hosted page open longer. A late payment goes to review. Use fictional contact information only.

This adapter accepts one-time sandbox card events only. Refunds through Stripe, disputes, recurring donations, Connect, payouts and live processing are unsupported. Use a dedicated webhook endpoint for this sandbox. The automated test mocks the outgoing Checkout call and signs fixture events locally.

See [Stripe fulfillment](https://docs.stripe.com/checkout/fulfillment) and [signature verification](https://docs.stripe.com/webhooks/signature).

## Connect test destinations

A private operator maps an exercise room UUID to one dedicated connected sandbox account using the JSON environment variable PAW_CONNECT_TEST_ACCOUNTS. Only mapped rooms create Stripe intents. Each room has one shelter. Confirm the account belongs to that test shelter before binding it, and keep the mapping fixed through expiry. Duplicate account assignments fail closed. Unmapped public exercises continue to use the simulator. The browser cannot supply the destination. The Checkout session routes the direct contribution using transfer_data.destination. All sponsor matches remain internal simulations.

For the hosted endpoint, run `uv run --env-file .env python scripts/stripe_sandbox.py` once with a rotated test secret. This registers a sandbox webhook on the platform and writes its signing secret under ignored artifacts/host-access. Configure server-side secrets separately in the target deployment. For local forwarding use the local Stripe listener signing secret instead. Keep the public flag unset until the operator has verified the destination, webhook delivery and receipt in an isolated exercise. Production onboarding requires persistent shelter identities and verified account ownership beyond the demo lifecycle.
