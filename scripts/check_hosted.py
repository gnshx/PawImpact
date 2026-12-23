"""Read-only deployment checks. Do not create a test exercise or send credentials."""

import json
from urllib.error import HTTPError
from urllib.request import urlopen

HOST = "https://pawimpact-brown.vercel.app"


def check():
    with urlopen(HOST + "/health/ready", timeout=30) as response:
        assert json.load(response) == {"mode": "synthetic"}
    with urlopen(HOST, timeout=20) as response:
        headers = response.headers
        assert headers["X-Frame-Options"] == "DENY"
        assert headers["Referrer-Policy"] == "no-referrer"
        assert headers["Strict-Transport-Security"]
        policy = headers["Content-Security-Policy"]
        scripts = next(
            s for s in policy.split(";") if s.strip().startswith("script-src ")
        )
        assert "'unsafe-inline'" not in scripts and "'sha256-" in scripts
    for path in ("following", "insights", "work"):
        try:
            urlopen(HOST + "/v1/" + path, timeout=20).close()
        except HTTPError as exc:
            assert exc.code == 401
        else:
            raise AssertionError("Anonymous access allowed")
    print("Ready. Synthetic mode, response headers and anonymous access checked.")


if __name__ == "__main__":
    check()
