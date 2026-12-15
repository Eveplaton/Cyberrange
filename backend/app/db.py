from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.config import settings


class Base(DeclarativeBase):
    pass


def make_engine(url: str):
    kwargs = {}
    if url.startswith("sqlite"):
        kwargs["connect_args"] = {"check_same_thread": False}
    return create_engine(url, **kwargs)


engine = make_engine(settings.database_url)
SessionLocal = sessionmaker(engine, expire_on_commit=False)


def migrate(engine):
    """轻量迁移：给已有数据库补新增的列（create_all 不会修改已存在的表）。"""
    insp = inspect(engine)
    tables = set(insp.get_table_names())
    if 'permissions' in tables:
        cols = {c['name'] for c in insp.get_columns('permissions')}
        if 'competition_id' not in cols:
            with engine.begin() as conn:
                conn.execute(text('ALTER TABLE permissions ADD COLUMN competition_id INTEGER'))


def init_db():
    from app import models  # noqa: F401  确保所有模型注册到 Base.metadata
    Base.metadata.create_all(engine)
    migrate(engine)
