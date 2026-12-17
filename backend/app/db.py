import time

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.config import settings


class Base(DeclarativeBase):
    pass


def make_engine(url: str):  # 创建 SQLAlchemy 引擎（SQLite 允许跨线程）
    kwargs = {}
    if url.startswith("sqlite"):
        kwargs["connect_args"] = {"check_same_thread": False}
    return create_engine(url, **kwargs)


engine = make_engine(settings.database_url)
SessionLocal = sessionmaker(engine, expire_on_commit=False)


def migrate(engine):  # 旧版（7 表简化结构）本地库 → v5 23 表结构，保留已有账号/角色/比赛/报名数据
    """轻量迁移：补齐旧表缺少的列/结构，把旧报名表迁移到 teams + team_members。"""
    from app.models import Permission, UserRole

    insp = inspect(engine)
    tables = set(insp.get_table_names())

    if 'competitions' in tables:
        cols = {c['name'] for c in insp.get_columns('competitions')}
        if 'paused_start' not in cols:
            with engine.begin() as conn:
                conn.execute(text('ALTER TABLE competitions ADD COLUMN paused_start INTEGER'))
                conn.execute(text('ALTER TABLE competitions ADD COLUMN paused_end INTEGER'))
                conn.execute(text('ALTER TABLE competitions ADD COLUMN is_dark_mode INTEGER NOT NULL DEFAULT 0'))
                conn.execute(text('ALTER TABLE competitions ADD COLUMN dark_mode_time INTEGER'))

    if 'permissions' in tables:
        cols = {c['name'] for c in insp.get_columns('permissions')}
        if 'competition_id' in cols:  # 旧版多出的一列；赛事级权限改由 code 前缀表示
            with engine.begin() as conn:
                conn.execute(text('ALTER TABLE permissions RENAME TO permissions_legacy'))
            Permission.__table__.create(engine)
            with engine.begin() as conn:
                conn.execute(text('INSERT INTO permissions (id, code, name) SELECT id, code, name FROM permissions_legacy'))
                conn.execute(text('DROP TABLE permissions_legacy'))

    if 'user_roles' in tables:
        cols = {c['name'] for c in insp.get_columns('user_roles')}
        if 'competition_id' not in cols:  # 旧版 user_roles 只有 user_id/role_id
            with engine.begin() as conn:
                conn.execute(text('ALTER TABLE user_roles RENAME TO user_roles_legacy'))
            UserRole.__table__.create(engine)
            with engine.begin() as conn:
                conn.execute(text('INSERT INTO user_roles (user_id, role_id, competition_id) SELECT user_id, role_id, 0 FROM user_roles_legacy'))
                conn.execute(text('DROP TABLE user_roles_legacy'))

    if 'competition_registrations' in tables:  # 旧简化版的报名表 → v5 的个人赛 1 人队
        with engine.begin() as conn:
            rows = conn.execute(text('''
                SELECT cr.competition_id, cr.user_id, u.username
                FROM competition_registrations cr JOIN users u ON u.id = cr.user_id
            ''')).all()
            for cid, uid, username in rows:
                already = conn.execute(text('''
                    SELECT 1 FROM team_members tm JOIN teams t ON t.id = tm.team_id
                    WHERE t.competition_id = :cid AND tm.user_id = :uid LIMIT 1
                '''), {'cid': cid, 'uid': uid}).first()
                if already:
                    continue
                team_id = conn.execute(text('SELECT id FROM teams WHERE competition_id = :cid AND name = :name'),
                                       {'cid': cid, 'name': username}).scalar()
                if team_id is None:
                    now = int(time.time())
                    result = conn.execute(text('''
                        INSERT INTO teams (competition_id, name, status, created_at)
                        VALUES (:cid, :name, 'active', :ts)
                    '''), {'cid': cid, 'name': username, 'ts': now})
                    team_id = result.lastrowid
                    conn.execute(text('''
                        INSERT INTO team_members (team_id, user_id, member_role, joined_at)
                        VALUES (:tid, :uid, 'captain', :ts)
                    '''), {'tid': team_id, 'uid': uid, 'ts': now})
            conn.execute(text('DROP TABLE competition_registrations'))


def init_db():  # 按模型建表并执行轻量迁移
    from app import models  # noqa: F401  确保所有模型注册到 Base.metadata
    Base.metadata.create_all(engine)
    migrate(engine)
