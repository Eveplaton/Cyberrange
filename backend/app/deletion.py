"""Cascade deletion helpers for contests and challenges.

SQLite 默认不强制外键，且模型未配置 relationship，故按依赖顺序手动删除，
避免留下孤儿行。
"""
from sqlalchemy import delete, select, update

from app.models import (
    Announcement, AuditLog, BloodRule, Challenge, ChallengeAttachment, ChallengeImage,
    ChallengeImagePort, CheatLog, Competition, ContainerPortMapping, Instance,
    InstanceContainer, Permission, RolePermission, ScoreLedger, Submission, Team,
    TeamInvite, TeamMember, User, UserRole, Writeup,
)


def _delete_instances(db, instance_ids: list[int]) -> None:
    if not instance_ids:
        return
    container_ids = list(db.scalars(select(InstanceContainer.id).where(
        InstanceContainer.instance_id.in_(instance_ids))))
    if container_ids:
        db.execute(delete(ContainerPortMapping).where(
            ContainerPortMapping.instance_container_id.in_(container_ids)))
    db.execute(delete(InstanceContainer).where(InstanceContainer.instance_id.in_(instance_ids)))
    db.execute(delete(Instance).where(Instance.id.in_(instance_ids)))


def delete_challenge_data(db, challenge_ids: list[int]) -> None:
    if not challenge_ids:
        return
    db.execute(delete(ScoreLedger).where(ScoreLedger.challenge_id.in_(challenge_ids)))
    db.execute(delete(CheatLog).where(CheatLog.challenge_id.in_(challenge_ids)))
    db.execute(delete(Submission).where(Submission.challenge_id.in_(challenge_ids)))

    _delete_instances(db, list(db.scalars(select(Instance.id).where(
        Instance.challenge_id.in_(challenge_ids)))))

    image_ids = list(db.scalars(select(ChallengeImage.id).where(
        ChallengeImage.challenge_id.in_(challenge_ids))))
    if image_ids:
        db.execute(delete(ChallengeImagePort).where(ChallengeImagePort.image_id.in_(image_ids)))
        db.execute(delete(ChallengeImage).where(ChallengeImage.id.in_(image_ids)))

    db.execute(delete(Writeup).where(Writeup.challenge_id.in_(challenge_ids)))
    db.execute(delete(ChallengeAttachment).where(ChallengeAttachment.challenge_id.in_(challenge_ids)))
    db.execute(delete(Challenge).where(Challenge.id.in_(challenge_ids)))


def delete_contest_data(db, contest_id: int) -> None:
    challenge_ids = list(db.scalars(select(Challenge.id).where(
        Challenge.competition_id == contest_id)))
    delete_challenge_data(db, challenge_ids)

    db.execute(delete(ScoreLedger).where(ScoreLedger.competition_id == contest_id))
    db.execute(delete(Submission).where(Submission.competition_id == contest_id))
    db.execute(delete(CheatLog).where(CheatLog.competition_id == contest_id))

    team_ids = list(db.scalars(select(Team.id).where(Team.competition_id == contest_id)))
    if team_ids:
        db.execute(delete(TeamInvite).where(TeamInvite.team_id.in_(team_ids)))
        db.execute(delete(TeamMember).where(TeamMember.team_id.in_(team_ids)))
        db.execute(delete(Team).where(Team.id.in_(team_ids)))

    db.execute(delete(Writeup).where(Writeup.competition_id == contest_id))
    db.execute(delete(Announcement).where(Announcement.competition_id == contest_id))
    db.execute(delete(BloodRule).where(BloodRule.competition_id == contest_id))

    _delete_instances(db, list(db.scalars(select(Instance.id).where(
        Instance.competition_id == contest_id))))

    perm_ids = list(db.scalars(select(Permission.id).where(Permission.competition_id == contest_id)))
    if perm_ids:
        db.execute(delete(RolePermission).where(RolePermission.permission_id.in_(perm_ids)))
        db.execute(delete(Permission).where(Permission.id.in_(perm_ids)))

    contest = db.get(Competition, contest_id)
    if contest is not None:
        db.delete(contest)


def delete_user_data(db, user_id: int) -> bool:
    """删除用户及其关联记录（避免留下孤儿行）。返回是否找到了该用户。"""
    user = db.get(User, user_id)
    if user is None:
        return False

    # 先在它所在的队伍里删掉成员行；若队伍因此空了，把该队整体清掉（邀请/成绩/提交）
    team_ids = list(db.scalars(select(TeamMember.team_id).where(TeamMember.user_id == user_id)))
    db.execute(delete(TeamMember).where(TeamMember.user_id == user_id))
    for team_id in team_ids:
        remaining = db.scalar(select(TeamMember.user_id).where(TeamMember.team_id == team_id).limit(1))
        if remaining is None:
            db.execute(delete(TeamInvite).where(TeamInvite.team_id == team_id))
            db.execute(delete(ScoreLedger).where(ScoreLedger.team_id == team_id))
            db.execute(delete(Submission).where(Submission.team_id == team_id))
            db.execute(update(Writeup).where(Writeup.team_id == team_id).values(team_id=None))
            db.execute(delete(Team).where(Team.id == team_id))

    # 其余引用：能置空的置空，不能置空的删掉
    db.execute(delete(UserRole).where(UserRole.user_id == user_id))
    db.execute(update(UserRole).where(UserRole.granted_by == user_id).values(granted_by=None))
    db.execute(delete(Submission).where(Submission.user_id == user_id))
    db.execute(update(TeamInvite).where(TeamInvite.used_by == user_id).values(used_by=None))
    db.execute(update(Writeup).where(Writeup.user_id == user_id).values(user_id=None))
    db.execute(update(Instance).where(Instance.started_by == user_id).values(started_by=None))
    db.execute(delete(AuditLog).where(AuditLog.actor_id == user_id))

    db.delete(user)
    return True
