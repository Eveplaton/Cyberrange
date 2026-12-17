"""简化后数据模型与约束的回归测试。"""
import pytest
from sqlalchemy import inspect
from sqlalchemy.exc import IntegrityError

TABLE_NAMES = {
    'users', 'roles', 'permissions', 'user_roles', 'role_permissions',
    'competitions', 'competition_registrations',
}


def test_tables_created(engine):
    assert set(inspect(engine).get_table_names()) == TABLE_NAMES


def test_user_unique_username(session):
    from app.models import User
    session.add(User(username='alice', password_hash='x', created_at=0))
    session.flush()
    session.add(User(username='alice', password_hash='y', created_at=0))
    with pytest.raises(IntegrityError):
        session.flush()


def test_competition_registration_composite_pk(session):
    from app.models import CompetitionRegistration
    session.add(CompetitionRegistration(competition_id=1, user_id=1, created_at=0))
    session.flush()
    session.add(CompetitionRegistration(competition_id=1, user_id=1, created_at=0))
    with pytest.raises(IntegrityError):
        session.flush()


def test_user_roles_composite_pk(session):
    from app.models import UserRole
    session.add(UserRole(user_id=1, role_id=1))
    session.flush()
    session.add(UserRole(user_id=1, role_id=1))
    with pytest.raises(IntegrityError):
        session.flush()
