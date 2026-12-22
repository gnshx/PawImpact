"""Vercel ASGI entry point. No owner credential goes into the deployment."""

import os

os.environ.update(PAW_DATABASE="neon", PAW_HOSTED="1")
from apps.api.server import app  # noqa: F401
