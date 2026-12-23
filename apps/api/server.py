import hmac
import os

from fastapi import Header

from .accounts import router as accounts
from .checkout import router as checkout_router
from .database import hosted
from .funding import router
from .hosting import Hosted
from .insights import router as insights
from .lab import router as lab
from .limits import Quota
from .main import DB, app, check
from .operations import router as operations
from .sharing import router as share_router
from .storage import router as storage_router
from .worker import router as background
from .worker import tick

app.include_router(router)
app.include_router(accounts)
app.include_router(checkout_router)
app.include_router(lab)
app.include_router(insights)
app.include_router(storage_router)


app.include_router(operations)
app.add_middleware(Quota)

app.include_router(share_router)
if hosted():
    app.add_middleware(Hosted)

    @app.get("/v1/maintenance")
    def maintenance(conn: DB, authorization: str = Header("")):
        check(
            hmac.compare_digest(
                authorization.encode(), ("Bearer " + os.environ["CRON_SECRET"]).encode()
            ),
            "Denied",
            403,
        )
        delivered = tick(conn)
        purged = conn.execute("select purge_demo() as count").fetchone()["count"]
        return {"delivered": delivered, "purged": purged}
else:
    app.include_router(background)
