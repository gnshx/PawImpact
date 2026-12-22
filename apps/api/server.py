from .funding import router
from .limits import Quota
from .main import app
from .operations import router as operations
from .sharing import router as share_router
from .storage import router as storage_router
from .worker import router as background

app.include_router(router)
app.include_router(storage_router)


app.include_router(operations)
app.add_middleware(Quota)

app.include_router(share_router)
app.include_router(background)
