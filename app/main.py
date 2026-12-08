"""ASGI entry point: the existing atlas app plus the Omnogovi suitability routes."""

from app.api.omnogovi_routes import router as omnogovi_router
from code.app import app

app.include_router(omnogovi_router)

__all__ = ["app"]
