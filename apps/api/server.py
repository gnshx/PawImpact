from .funding import router
from .main import app

app.include_router(router)
