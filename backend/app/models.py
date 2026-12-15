"""v5 23 表落地（Oracle 类型映射到 SQLAlchemy/SQLite）。

类型映射：NUMBER(19)→Integer 自增、NUMBER(1)→Integer、NUMBER(10,2)→Integer、
VARCHAR2(n)→String(n)、CLOB→Text、TIMESTAMP→Integer(Unix 秒)。
"""
import time

from sqlalchemy import Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


def utcnow() -> int:
    return int(time.time())


# ===== Phase 1 [player]: platform-level RBAC (5 tables) =====


class User(Base):
    __tablename__ = 'users'
    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(64), unique=True)
    password_hash: Mapped[str] = mapped_column(String(256))
    status: Mapped[str] = mapped_column(String(16), default='active')
    created_at: Mapped[int] = mapped_column(Integer, default=utcnow)


class Role(Base):
    __tablename__ = 'roles'
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(32), unique=True)
    name: Mapped[str] = mapped_column(String(64))


class Permission(Base):
    __tablename__ = 'permissions'
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(64), unique=True)
    name: Mapped[str] = mapped_column(String(64))
    # 赛事级权限：NULL = 全平台权限；非空 = 该场比赛的管理权限
    competition_id: Mapped[int | None] = mapped_column(ForeignKey('competitions.id'), nullable=True)


class UserRole(Base):
    __tablename__ = 'user_roles'
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id'), primary_key=True)
    role_id: Mapped[int] = mapped_column(ForeignKey('roles.id'), primary_key=True)
    competition_id: Mapped[int] = mapped_column(Integer, primary_key=True, default=0)
    granted_by: Mapped[int | None] = mapped_column(ForeignKey('users.id'), nullable=True)
    granted_at: Mapped[int | None] = mapped_column(Integer, nullable=True)


class RolePermission(Base):
    __tablename__ = 'role_permissions'
    role_id: Mapped[int] = mapped_column(ForeignKey('roles.id'), primary_key=True)
    permission_id: Mapped[int] = mapped_column(ForeignKey('permissions.id'), primary_key=True)


# ===== competitions =====


class Competition(Base):
    __tablename__ = 'competitions'
    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(128))
    start_at: Mapped[int | None] = mapped_column(Integer, nullable=True)
    end_at: Mapped[int | None] = mapped_column(Integer, nullable=True)
    status: Mapped[str] = mapped_column(String(16), default='draft')
    paused_start: Mapped[int | None] = mapped_column(Integer, nullable=True)
    paused_end: Mapped[int | None] = mapped_column(Integer, nullable=True)
    is_dark_mode: Mapped[int] = mapped_column(Integer, default=0)
    dark_mode_time: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[int] = mapped_column(Integer, default=utcnow)
    # 落地偏差：v5 无 mode/team_size 字段，按设计 §5 补充
    mode: Mapped[str] = mapped_column(String(16), default='individual')
    team_size: Mapped[int] = mapped_column(Integer, default=4)


class BloodRule(Base):
    __tablename__ = 'blood_rules'
    __table_args__ = (UniqueConstraint('competition_id', 'rank_start', 'rank_end'),)
    id: Mapped[int] = mapped_column(primary_key=True)
    competition_id: Mapped[int] = mapped_column(ForeignKey('competitions.id'))
    rank_start: Mapped[int] = mapped_column(Integer)
    rank_end: Mapped[int] = mapped_column(Integer)
    bonus_type: Mapped[str] = mapped_column(String(16))
    bonus_value: Mapped[float] = mapped_column(Float)
    created_at: Mapped[int] = mapped_column(Integer, default=utcnow)


# ===== Phase 1 [player]: teams (3 tables) =====


class Team(Base):
    __tablename__ = 'teams'
    __table_args__ = (UniqueConstraint('competition_id', 'name'),)
    id: Mapped[int] = mapped_column(primary_key=True)
    competition_id: Mapped[int] = mapped_column(ForeignKey('competitions.id'))
    name: Mapped[str] = mapped_column(String(64))
    status: Mapped[str] = mapped_column(String(16), default='active')
    created_at: Mapped[int] = mapped_column(Integer, default=utcnow)


class TeamMember(Base):
    __tablename__ = 'team_members'
    team_id: Mapped[int] = mapped_column(ForeignKey('teams.id'), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id'), primary_key=True)
    member_role: Mapped[str] = mapped_column(String(16), default='captain')
    joined_at: Mapped[int | None] = mapped_column(Integer, nullable=True)


class TeamInvite(Base):
    __tablename__ = 'team_invites'
    id: Mapped[int] = mapped_column(primary_key=True)
    team_id: Mapped[int] = mapped_column(ForeignKey('teams.id'))
    code: Mapped[str] = mapped_column(String(32), unique=True)
    expires_at: Mapped[int | None] = mapped_column(Integer, nullable=True)
    used_by: Mapped[int | None] = mapped_column(ForeignKey('users.id'), nullable=True)
    used_at: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[int] = mapped_column(Integer, default=utcnow)


# ===== Phase 1 [player]: audit log (1 table) =====


class AuditLog(Base):
    __tablename__ = 'audit_logs'
    id: Mapped[int] = mapped_column(primary_key=True)
    actor_id: Mapped[int] = mapped_column(ForeignKey('users.id'))
    action: Mapped[str] = mapped_column(String(64))
    result_code: Mapped[str | None] = mapped_column(String(16), nullable=True)
    target: Mapped[str | None] = mapped_column(String(255), nullable=True)
    before_snapshot: Mapped[str | None] = mapped_column(Text, nullable=True)
    after_snapshot: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[int] = mapped_column(Integer, default=utcnow)


# ===== Phase 2 [solve]: announcements =====


class Announcement(Base):
    __tablename__ = 'announcements'
    id: Mapped[int] = mapped_column(primary_key=True)
    competition_id: Mapped[int] = mapped_column(ForeignKey('competitions.id'))
    title: Mapped[str] = mapped_column(String(128))
    content: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[int] = mapped_column(Integer, default=utcnow)


# ===== Phase 2 [solve]: challenges, attachments, images, ports, writeups =====


class Challenge(Base):
    __tablename__ = 'challenges'
    id: Mapped[int] = mapped_column(primary_key=True)
    competition_id: Mapped[int] = mapped_column(ForeignKey('competitions.id'))
    title: Mapped[str] = mapped_column(String(128))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    category: Mapped[str | None] = mapped_column(String(16), nullable=True)
    difficulty: Mapped[str | None] = mapped_column(String(16), nullable=True)
    is_dynamic: Mapped[int] = mapped_column(Integer, default=0)
    static_flag: Mapped[str | None] = mapped_column(String(255), nullable=True)
    initial_score: Mapped[int] = mapped_column(Integer)
    decay_step: Mapped[float | None] = mapped_column(Float, nullable=True)
    low_rate: Mapped[float] = mapped_column(Float, default=0.1)
    is_published: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[int] = mapped_column(Integer, default=utcnow)


class ChallengeAttachment(Base):
    __tablename__ = 'challenge_attachments'
    id: Mapped[int] = mapped_column(primary_key=True)
    challenge_id: Mapped[int] = mapped_column(ForeignKey('challenges.id'))
    file_name: Mapped[str] = mapped_column(String(255))
    file_url: Mapped[str] = mapped_column(String(500))
    file_size: Mapped[int | None] = mapped_column(Integer, nullable=True)
    file_hash: Mapped[str | None] = mapped_column(String(128), nullable=True)


class ChallengeImage(Base):
    __tablename__ = 'challenge_images'
    id: Mapped[int] = mapped_column(primary_key=True)
    challenge_id: Mapped[int] = mapped_column(ForeignKey('challenges.id'))
    docker_image: Mapped[str] = mapped_column(String(255))
    flag_env_name: Mapped[str | None] = mapped_column(String(64), nullable=True)


class ChallengeImagePort(Base):
    __tablename__ = 'challenge_image_ports'
    __table_args__ = (UniqueConstraint('image_id', 'container_port', 'protocol'),)
    id: Mapped[int] = mapped_column(primary_key=True)
    image_id: Mapped[int] = mapped_column(ForeignKey('challenge_images.id'))
    container_port: Mapped[int] = mapped_column(Integer)
    protocol: Mapped[str] = mapped_column(String(8))


class Writeup(Base):
    __tablename__ = 'writeups'
    id: Mapped[int] = mapped_column(primary_key=True)
    competition_id: Mapped[int] = mapped_column(ForeignKey('competitions.id'))
    challenge_id: Mapped[int] = mapped_column(ForeignKey('challenges.id'))
    team_id: Mapped[int | None] = mapped_column(ForeignKey('teams.id'), nullable=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey('users.id'), nullable=True)
    title: Mapped[str] = mapped_column(String(128))
    content: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[int] = mapped_column(Integer, default=utcnow)


# ===== Phase 2 [solve]: instances & containers =====


class Instance(Base):
    __tablename__ = 'instances'
    id: Mapped[int] = mapped_column(primary_key=True)
    competition_id: Mapped[int] = mapped_column(ForeignKey('competitions.id'))
    team_id: Mapped[int] = mapped_column(ForeignKey('teams.id'))
    challenge_id: Mapped[int] = mapped_column(ForeignKey('challenges.id'))
    started_by: Mapped[int | None] = mapped_column(ForeignKey('users.id'), nullable=True)
    dynamic_flag: Mapped[str | None] = mapped_column(String(255), nullable=True)
    status: Mapped[str] = mapped_column(String(16))
    expires_at: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[int] = mapped_column(Integer, default=utcnow)


class InstanceContainer(Base):
    __tablename__ = 'instance_containers'
    id: Mapped[int] = mapped_column(primary_key=True)
    instance_id: Mapped[int] = mapped_column(ForeignKey('instances.id'))
    image_id: Mapped[int] = mapped_column(ForeignKey('challenge_images.id'))
    container_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    status: Mapped[str] = mapped_column(String(16))


class ContainerPortMapping(Base):
    __tablename__ = 'container_port_mappings'
    __table_args__ = (
        UniqueConstraint('host_port', 'protocol', 'active_flag'),
        UniqueConstraint('instance_container_id', 'container_port', 'protocol'),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    instance_container_id: Mapped[int] = mapped_column(ForeignKey('instance_containers.id'))
    container_port: Mapped[int] = mapped_column(Integer)
    host_port: Mapped[int] = mapped_column(Integer)
    protocol: Mapped[str] = mapped_column(String(8))
    active_flag: Mapped[int | None] = mapped_column(Integer, nullable=True)


# ===== Phase 2 [solve]: submissions =====


class Submission(Base):
    __tablename__ = 'submissions'
    id: Mapped[int] = mapped_column(primary_key=True)
    competition_id: Mapped[int] = mapped_column(ForeignKey('competitions.id'))
    team_id: Mapped[int] = mapped_column(ForeignKey('teams.id'))
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id'))
    challenge_id: Mapped[int] = mapped_column(ForeignKey('challenges.id'))
    submitted_flag: Mapped[str | None] = mapped_column(String(255), nullable=True)
    is_correct: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[int] = mapped_column(Integer, default=utcnow)


class CheatLog(Base):
    __tablename__ = 'cheat_logs'
    id: Mapped[int] = mapped_column(primary_key=True)
    competition_id: Mapped[int] = mapped_column(ForeignKey('competitions.id'))
    submitter_team_id: Mapped[int] = mapped_column(ForeignKey('teams.id'))
    owner_team_id: Mapped[int | None] = mapped_column(ForeignKey('teams.id'), nullable=True)
    challenge_id: Mapped[int] = mapped_column(ForeignKey('challenges.id'))
    submission_id: Mapped[int | None] = mapped_column(ForeignKey('submissions.id'), nullable=True)
    cheat_type: Mapped[str] = mapped_column(String(16))
    action_taken: Mapped[str] = mapped_column(String(16))
    created_at: Mapped[int] = mapped_column(Integer, default=utcnow)


# ===== Phase 3 [rank]: score ledger =====


class ScoreLedger(Base):
    __tablename__ = 'score_ledger'
    __table_args__ = (UniqueConstraint('competition_id', 'idem_key'),)
    id: Mapped[int] = mapped_column(primary_key=True)
    competition_id: Mapped[int] = mapped_column(ForeignKey('competitions.id'))
    team_id: Mapped[int] = mapped_column(ForeignKey('teams.id'))
    challenge_id: Mapped[int | None] = mapped_column(ForeignKey('challenges.id'), nullable=True)
    submission_id: Mapped[int | None] = mapped_column(ForeignKey('submissions.id'), nullable=True)
    score_type: Mapped[str] = mapped_column(String(24))
    points: Mapped[int] = mapped_column(Integer)
    blood_rank: Mapped[int | None] = mapped_column(Integer, nullable=True)
    idem_key: Mapped[str | None] = mapped_column(String(128), nullable=True)
    reason: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[int] = mapped_column(Integer, default=utcnow)
