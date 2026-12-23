"""Cross-instance controls for the disposable hosted exercises."""

import hmac
import logging
import os
from time import monotonic

from fastapi import HTTPException
from starlette.responses import JSONResponse


def throttle(conn, request):
    # The Vercel edge supplies the client address. Never persist the raw address.
    secret = os.environ["CRON_SECRET"].encode()
    ip = request.headers.get("x-vercel-forwarded-for") or request.headers.get(
        "x-real-ip", "unknown"
    )
    key = request.headers.get("authorization")
    path = request.url.path.rstrip("/")
    subjects = [("source", ip, 360), ("global", "all", 3000)]
    if key:
        subjects.append(("session", key, 180))
    if path in ("/v1/demo", "/v1/demo/reset", "/v1/accounts/begin") or path.startswith(
        "/v1/shared/"
    ):
        subjects.extend([("new", ip, 30), ("total", "new", 150)])
    if path.startswith("/v1/assets/photos/") and request.method == "PUT":
        subjects.extend([("photo", ip, 8), ("photo-total", "all", 30)])
    caps = {
        hmac.digest(secret, (kind + ":" + identity).encode(), "sha256").hex(): cap
        for kind, identity, cap in subjects
    }
    counts = conn.execute(
        """insert into limits(bucket,subject,hits)
      select date_trunc('minute',now()),k,1 from unnest(%s::text[]) k order by k
      on conflict(bucket,subject) do update set hits=limits.hits+1 returning subject,hits""",
        (list(caps),),
    ).fetchall()
    conn.commit()
    if any(row["hits"] > caps[row["subject"]] for row in counts):
        raise HTTPException(
            429, "Demo limit reached. Retry in a minute.", headers={"Retry-After": "60"}
        )
    conn.execute("SET LOCAL search_path TO pawimpact_web")


class Hosted:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        path = scope["path"]
        if path.startswith("/api/"):
            from urllib.parse import parse_qs

            route = parse_qs(scope.get("query_string", b"").decode("latin1")).get(
                "__path", [""]
            )[0]
            path = scope["path"] = "/" + route.lstrip("/")
        if not path.startswith(("/v1/", "/health/")):
            return await JSONResponse({"detail": "Unknown endpoint"}, 404)(
                scope, receive, send
            )
        start = monotonic()

        async def respond(message):
            if message["type"] == "http.response.start":
                message["headers"].append((b"cache-control", b"private, no-store"))
                route = getattr(scope.get("route"), "path", "unknown")
                logging.getLogger("pawimpact").warning(
                    "api %s %s %d %.0fms",
                    scope["method"],
                    route,
                    message["status"],
                    (monotonic() - start) * 1000,
                )
            await send(message)

        await self.app(scope, receive, respond)
