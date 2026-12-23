"""One loopback API process, bounded sliding window and inbound body size."""

from collections import OrderedDict, deque
from hashlib import sha256
from time import monotonic

from starlette.responses import JSONResponse


class Quota:
    def __init__(self, app, limit=1200, clock=monotonic):
        self.app = app
        self.limit = limit
        self.clock = clock
        self.times = deque()
        self.rooms = deque()
        self.sessions = OrderedDict()

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or not scope["path"].startswith("/v1/"):
            return await self.app(scope, receive, send)
        now = self.clock()
        windows = [(self.times, self.limit)]
        token = dict(scope.get("headers", [])).get(b"authorization")
        if token:
            key = sha256(token).digest()
            bucket = self.sessions.setdefault(key, deque())
            self.sessions.move_to_end(key)
            if len(self.sessions) > 2048:
                self.sessions.popitem(last=False)
            windows.insert(0, (bucket, 600))
        if scope["path"].rstrip("/") in (
            "/v1/demo",
            "/v1/demo/reset",
            "/v1/accounts/begin",
        ):
            windows.append((self.rooms, 120))
        for times, limit in windows:
            while times and times[0] <= now - 60:
                times.popleft()
            if len(times) >= limit:
                return await JSONResponse(
                    {"detail": "Local quota reached. Retry in a minute."},
                    429,
                    headers={"Retry-After": "60"},
                )(scope, receive, send)
            times.append(now)
        if scope["method"] in ("POST", "PATCH", "PUT"):
            size = 0
            messages = []
            while True:
                message = await receive()
                if message["type"] == "http.disconnect":
                    return
                size += len(message.get("body", b""))
                if (
                    size
                    > (
                        2097152
                        if scope["path"].startswith("/v1/assets/photos/")
                        else 16384
                    )
                    or len(messages) >= 128
                ):
                    return await JSONResponse({"detail": "Request too large"}, 413)(
                        scope, receive, send
                    )
                messages.append(message)
                if not message.get("more_body"):
                    break

            async def buffered():
                if messages:
                    return messages.pop(0)
                return await receive()

            return await self.app(scope, buffered, send)
        return await self.app(scope, receive, send)
