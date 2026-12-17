"""ASGI factory entry for uvicorn: uvicorn app.server:factory --factory."""
import os

from app.main import create_app


def factory():  # uvicorn 入口：读环境变量 DATABASE_URL / SESSION_KEY 创建应用
    return create_app(os.environ['DATABASE_URL'], os.environ.get('SESSION_KEY', ''))
