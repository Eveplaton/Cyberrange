import time

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db import Base


@pytest.fixture
def engine(tmp_path):
    e = create_engine(
        f"sqlite:///{tmp_path / 'test.db'}",
        connect_args={"check_same_thread": False},
    )
    import app.models  # noqa: F401  确保所有模型注册到 Base.metadata
    Base.metadata.create_all(e)
    yield e
    e.dispose()


@pytest.fixture
def session(engine):
    factory = sessionmaker(engine, expire_on_commit=False)
    with factory() as s:
        yield s


@pytest.fixture
def app(tmp_path):
    from app.main import create_app
    return create_app(f"sqlite:///{tmp_path / 'app.db'}", "test-secret-key-for-cyber-range-0123456789")


@pytest.fixture
def client(app):
    from fastapi.testclient import TestClient
    with TestClient(app) as c:
        yield c


@pytest.fixture
def admin_client(app):
    from fastapi.testclient import TestClient
    from sqlalchemy import select
    from app.models import Role, RolePermission, User, UserRole
    from app.rbac import CONTEST_MANAGE, ROLE_MANAGE, USER_MANAGE, ensure_global_permissions
    from app.security import hash_password
    with app.state.sessions() as db:
        user = User(username='admin', password_hash=hash_password('password123'))
        db.add(user)
        db.flush()
        role = db.scalar(select(Role).where(Role.code == 'admin'))
        if not role:
            role = Role(code='admin', name='管理员')
            db.add(role)
            db.flush()
        db.add(UserRole(user_id=user.id, role_id=role.id, competition_id=0))
        perms = ensure_global_permissions(db)
        for code in (USER_MANAGE, ROLE_MANAGE, CONTEST_MANAGE):
            if not db.get(RolePermission, (role.id, perms[code].id)):
                db.add(RolePermission(role_id=role.id, permission_id=perms[code].id))
        db.commit()
    admin = TestClient(app)
    r = admin.post('/api/auth/login', json={'username': 'admin', 'password': 'password123'})
    assert r.status_code == 200
    return admin


@pytest.fixture
def make_contest(app):
    def _make(title='测试赛', start_offset=3600, end_offset=7200, **overrides):
        from app.models import Competition
        from app.rbac import ensure_competition_permission, ensure_global_permissions
        now = int(time.time())
        with app.state.sessions() as db:
            ensure_global_permissions(db)
            contest = Competition(
                title=title,
                status=overrides.get('status', 'draft'),
                start_at=overrides.get('start_at', now + start_offset),
                end_at=overrides.get('end_at', now + end_offset),
            )
            db.add(contest)
            db.flush()
            ensure_competition_permission(db, contest)
            db.commit()
            return {'id': contest.id, 'title': contest.title}
    return _make
