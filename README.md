# PawImpact
[Interactive milestone research notebook](ml/milestones.ipynb) · [Rolling demand study](docs/longitudinal.json)
[Public Neon sandbox](https://pawimpact-brown.vercel.app) · [Hosting and widget guide](docs/public-demo.md)
[Private pilot and passkey setup](docs/pilot.md) · [Stripe sandbox](docs/stripe.md)

[Milestone optimizer](docs/milestones.md)
[Try three evaluation scenarios](docs/public-demo.md#three-ways-to-evaluate-pawimpact) · [Monthly sensitivity calculation](ml/viability.py)

![PawImpact sandbox home](docs/gallery/cover.png)

[Results](docs/research.md) · [Allocation notebook](ml/allocation.ipynb) · [Milestone notebook](ml/milestones.ipynb) · [Staging and recovery](docs/operations.md) · [Release status](docs/phases.md)
[GPU training results](docs/gpu-study.md) · [Reproducible CUDA notebook](ml/gpu-study.ipynb)
[Animal fundraising study](docs/animal-forecast.md) · [Aggregate metrics](docs/animal-forecast.json)


Independent animal welfare fundraising sandbox. Synthetic cases only. No partner integration, disbursements or live payments.

[Blueprint](docs/00-START-HERE.md) · [Decisions and delivery gates](docs/discovery.md)

Use short topic branches and reviewed merges to main after bootstrap. Original source code is licensed under [Apache-2.0](LICENSE). This grant excludes third-party content, competition data, weights, blueprints and research datasets.

## Try the sandbox locally
With Python 3.13, uv, Docker Compose, Node 24+ and OpenSSL available, run the following from the repository root.

```sh
(cd apps/web && npm ci)
bash scripts/stage.sh
```

Open [PawImpact](http://127.0.0.1:3211) once the API starts. This isolated local build generates its own database password. Keep this terminal open. To stop, press Ctrl+C and run `docker compose --env-file artifacts/stage/.env -p pawimpactstage stop`. The volume retains the synthetic data. The separate developer setup below uses different ports and a separate database.

## Developer setup
Use Python 3.13, uv, Docker Compose and Node 24+. Run from this directory in a fresh clone.

```sh
echo POSTGRES_PASSWORD=$(openssl rand -hex 24) > .env
docker compose up -d --wait
bash scripts/migrate.sh
uv sync --locked
bash scripts/check-core.sh
bash scripts/test.sh
uv run --env-file .env uvicorn apps.api.server:app --port 8210
```

OpenAPI lives at http://127.0.0.1:8210/docs. Only bind to loopback. Each POST /v1/demo creates one synthetic exercise with four independent bearer tokens, valid 24 hours. Access to published content also requires an exercise token. Only the shelter and reviewing actor can see the estimate. Never input personal information. Data persists in the local Docker volume after expiry.

In a second terminal run:

```sh
cd apps/web
npm ci
npm run build
npx next start -H 127.0.0.1 -p 3210
```

Open http://127.0.0.1:3210 in one tab. In Shelter, save a fictional RM100 case and submit it. In Review, read the estimate, enter a reason and approve. In Sponsor, activate RM50 with an RM10 cap. In Discover, review and confirm RM20. Replay the confirmation, then compare Sponsor and Shelter. To run browser checks with both servers up, run `npx playwright install chromium && npm test` in apps/web. Set CHROME to an existing Chromium executable to skip installation. Stop services with Ctrl+C and `docker compose stop`.

### Scope
The full API runs locally and in the hosted sandbox. The browser holds all four demo capabilities in session storage. Only synthetic estimates and rights-cleared test images are supported. External authentication, real transfers and partner connections remain outside this sandbox. Each new independent tab session starts empty. Approval publishes a single snapshot. All amounts refer to simulation. See docs/discovery.md for evidence and limitations.

### Isolated foundation checks
Run `bash scripts/fresh.sh` from the repo root after staging changes to exercise the Git index with disposable PostgreSQL on 55448, a new Python environment and a clean npm build. Requires Docker and unused port 55448. With the API running, `uv run python scripts/seed.py` creates a fresh synthetic draft and saves its four short-lived capabilities in a private ignored file. Never share those files. POST /v1/demo/reset with shelter authorization expires all four keys and starts a separate empty workspace. It preserves history. Plain text uploads are for synthetic estimates only, restricted to the shelter until submitted, with 15-minute staging access.

### Additional journeys
Edit or discard a saved draft before submitting. Approve a shelter update in Review. Report a published case from Discover, then pause and resume it with reasons in Review. Preview a sponsor match, inspect aggregate net allocations, simulate a decline or refund, and inspect Contribution history. Review shows reconciliation issues. Use journal for net ledger entries including reversals.

[Phase verification record](docs/phases.md)

### Testing a separate donor session
In Shelter, set a beneficiary, category and timeframe. Budget items must sum to the goal. Save a draft before adding a consented JPEG or PNG and description. Reviewers see the estimate and photo. A rejection can be revised as a new draft. An approval opens the case for simulation. Sponsor settings support category, duration, percentage and limits per contribution and case.

Select **Create donor link** on an approved case, then **Open as donor**. The new tab has access to one case and its own history. Another browser on the same computer can use the copied link. Keep links private. Anyone holding one can simulate gifts to that case. Revoke the link from Shelter to stop further access, including receipt retrieval. Previously viewed or printed content cannot be recalled. Resetting the exercise also revokes its links. The exercise expires after 24 hours even if the simulated campaign deadline is later.

[Neon database setup and migration safety](docs/neon.md)
