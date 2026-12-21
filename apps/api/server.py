from .funding import router
from .main import app
from .storage import router as storage_router

app.include_router(router)
app.include_router(storage_router)
