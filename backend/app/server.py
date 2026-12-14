"""ASGI factory entry for uvicorn: uvicorn app.server:factory --factory."""
import os

from app.main import create_app


def factory():
    return create_app(os.environ['DATABASE_URL'], os.environ.get('SESSION_KEY', ''))
