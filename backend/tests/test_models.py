"""v5 23 表模型与约束的回归测试（对齐 cyber_range_simple_oracle_v5.sql）。"""
import pytest
from sqlalchemy import inspect
from sqlalchemy.exc import IntegrityError

TABLE_NAMES = {
    'users', 'roles', 'permissions', 'user_roles', 'role_permissions',
    'competitions', 'blood_rules', 'teams', 'team_members', 'team_invites',
    'audit_logs', 'announcements', 'challenges', 'challenge_attachments',
    'challenge_images', 'challenge_image_ports', 'writeups', 'instances',
    'instance_containers', 'container_port_mappings', 'submissions',
    'cheat_logs', 'score_ledger',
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


def test_user_roles_composite_pk(session):
    from app.models import UserRole
    session.add(UserRole(user_id=1, role_id=1, competition_id=0, granted_at=0))
    session.flush()
    session.add(UserRole(user_id=1, role_id=1, competition_id=0, granted_at=0))
    with pytest.raises(IntegrityError):
        session.flush()


def test_team_members_composite_pk(session):
    from app.models import TeamMember
    session.add(TeamMember(team_id=1, user_id=1, member_role='captain', joined_at=0))
    session.flush()
    session.add(TeamMember(team_id=1, user_id=1, member_role='member', joined_at=0))
    with pytest.raises(IntegrityError):
        session.flush()


def test_score_ledger_idem_unique(session):
    from app.models import ScoreLedger
    session.add(ScoreLedger(competition_id=1, team_id=1, score_type='solve',
                            points=100, idem_key='solve:1:1', created_at=0))
    session.flush()
    session.add(ScoreLedger(competition_id=1, team_id=1, score_type='solve',
                            points=100, idem_key='solve:1:1', created_at=0))
    with pytest.raises(IntegrityError):
        session.flush()
