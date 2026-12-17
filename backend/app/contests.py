"""赛事列表、创建、报名、参赛区与本场名单（对齐第 14 周课件；报名记录存 v5 的 teams + team_members）。"""
import time
from typing import Literal

from fastapi import Depends, HTTPException
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import delete, func, select, update

from app.models import (
    Announcement, BloodRule, Challenge, ChallengeAttachment, ChallengeImage,
    ChallengeImagePort, CheatLog, Competition, ContainerPortMapping, Instance,
    InstanceContainer, Permission, RolePermission, ScoreLedger, Submission,
    Team, TeamInvite, TeamMember, User, Writeup,
)
from app.rbac import (
    COMPETITION_PREFIX,
    CONTEST_MANAGE,
    ensure_competition_permission,
    has_competition_permission,
    require_competition_permission,
    require_permission,
)


class ContestInput(BaseModel):
    title: str = Field(min_length=1, max_length=128)
    start_at: int
    end_at: int

    @model_validator(mode='after')
    def valid_times(self):
        if self.end_at <= self.start_at:
            raise ValueError('结束时间必须晚于开始时间')
        return self


class ParticipantInput(BaseModel):
    username: str = Field(min_length=1, max_length=64)


class ParticipantStatusInput(BaseModel):
    status: Literal['active', 'banned']


def _contest_repr(db, contest: Competition, user_id: int) -> dict:  # 赛事信息 + 当前账号是否有本场管理权限 / 报名状态
    team = _team_for(db, contest.id, user_id)
    return {
        'id': contest.id,
        'title': contest.title,
        'start_at': contest.start_at,
        'end_at': contest.end_at,
        'status': contest.status,
        'can_manage': has_competition_permission(db, contest.id, user_id),
        'registered': team is not None,
        'participant_status': team.status if team else None,
    }


def _open_for_registration(contest: Competition) -> None:  # 校验报名窗口：未开赛且未结束，否则 409
    if contest.start_at is None or time.time() >= contest.start_at:
        raise HTTPException(409, '报名已截止')
    if contest.status == 'ended':
        raise HTTPException(409, '比赛已结束')


def _team_for(db, competition_id: int, user_id: int) -> Team | None:  # 查用户在某场比赛中的队伍（即报名记录）
    return db.scalar(
        select(Team)
        .join(TeamMember, TeamMember.team_id == Team.id)
        .where(Team.competition_id == competition_id, TeamMember.user_id == user_id)
    )


def _delete_team_data(db, team_id: int) -> None:  # 删除一支队伍及其关联记录（成员/邀请/提交/成绩等）
    instance_ids = list(db.scalars(select(Instance.id).where(Instance.team_id == team_id)))
    if instance_ids:
        container_ids = list(db.scalars(select(InstanceContainer.id).where(InstanceContainer.instance_id.in_(instance_ids))))
        if container_ids:
            db.execute(delete(ContainerPortMapping).where(ContainerPortMapping.instance_container_id.in_(container_ids)))
            db.execute(delete(InstanceContainer).where(InstanceContainer.id.in_(container_ids)))
        db.execute(delete(Instance).where(Instance.id.in_(instance_ids)))
    db.execute(delete(CheatLog).where((CheatLog.submitter_team_id == team_id) | (CheatLog.owner_team_id == team_id)))
    db.execute(delete(Submission).where(Submission.team_id == team_id))
    db.execute(delete(ScoreLedger).where(ScoreLedger.team_id == team_id))
    db.execute(delete(TeamInvite).where(TeamInvite.team_id == team_id))
    db.execute(delete(TeamMember).where(TeamMember.team_id == team_id))
    db.execute(update(Writeup).where(Writeup.team_id == team_id).values(team_id=None))
    db.execute(delete(Team).where(Team.id == team_id))


def _delete_contest_data(db, contest_id: int) -> None:  # 级联清理比赛关联数据（题目/提交/队伍/公告/本场权限等）
    challenge_ids = list(db.scalars(select(Challenge.id).where(Challenge.competition_id == contest_id)))

    instance_ids = list(db.scalars(select(Instance.id).where(Instance.competition_id == contest_id)))
    if instance_ids:
        container_ids = list(db.scalars(select(InstanceContainer.id).where(InstanceContainer.instance_id.in_(instance_ids))))
        if container_ids:
            db.execute(delete(ContainerPortMapping).where(ContainerPortMapping.instance_container_id.in_(container_ids)))
            db.execute(delete(InstanceContainer).where(InstanceContainer.id.in_(container_ids)))
        db.execute(delete(Instance).where(Instance.id.in_(instance_ids)))

    if challenge_ids:
        db.execute(delete(ChallengeAttachment).where(ChallengeAttachment.challenge_id.in_(challenge_ids)))
        image_ids = list(db.scalars(select(ChallengeImage.id).where(ChallengeImage.challenge_id.in_(challenge_ids))))
        if image_ids:
            db.execute(delete(ChallengeImagePort).where(ChallengeImagePort.image_id.in_(image_ids)))
            db.execute(delete(ChallengeImage).where(ChallengeImage.id.in_(image_ids)))
        db.execute(delete(Writeup).where(Writeup.challenge_id.in_(challenge_ids)))
        db.execute(delete(CheatLog).where(CheatLog.challenge_id.in_(challenge_ids)))
        db.execute(delete(Submission).where(Submission.challenge_id.in_(challenge_ids)))
        db.execute(delete(ScoreLedger).where(ScoreLedger.challenge_id.in_(challenge_ids)))
        db.execute(delete(Challenge).where(Challenge.id.in_(challenge_ids)))

    db.execute(delete(Writeup).where(Writeup.competition_id == contest_id))
    db.execute(delete(CheatLog).where(CheatLog.competition_id == contest_id))
    db.execute(delete(Submission).where(Submission.competition_id == contest_id))
    db.execute(delete(ScoreLedger).where(ScoreLedger.competition_id == contest_id))
    db.execute(delete(Announcement).where(Announcement.competition_id == contest_id))
    db.execute(delete(BloodRule).where(BloodRule.competition_id == contest_id))

    team_ids = list(db.scalars(select(Team.id).where(Team.competition_id == contest_id)))
    if team_ids:
        db.execute(delete(TeamInvite).where(TeamInvite.team_id.in_(team_ids)))
        db.execute(delete(TeamMember).where(TeamMember.team_id.in_(team_ids)))
        db.execute(delete(Team).where(Team.id.in_(team_ids)))

    permission = db.scalar(select(Permission).where(Permission.code == f'{COMPETITION_PREFIX}{contest_id}'))
    if permission:
        db.execute(delete(RolePermission).where(RolePermission.permission_id == permission.id))
        db.delete(permission)

    contest = db.get(Competition, contest_id)
    if contest:
        db.delete(contest)


def install(app, sessions, current_user):
    @app.get('/api/contests')
    def list_contests(user=Depends(current_user)):  # GET /api/contests：赛事列表，含 can_manage 标记
        with sessions() as db:
            rows = db.scalars(select(Competition).order_by(Competition.id)).all()
            return [_contest_repr(db, c, user.id) for c in rows]

    @app.post('/api/contests', status_code=201)
    def create_contest(data: ContestInput, user=Depends(current_user)):  # 创建比赛（需管理赛事权限），并生成本场管理权限行
        with sessions() as db:
            require_permission(db, user.id, CONTEST_MANAGE)
            title = data.title.strip()
            if not title:
                raise HTTPException(422, '比赛标题不能为空')
            row = Competition(title=title, start_at=data.start_at, end_at=data.end_at, status='draft')
            db.add(row)
            db.flush()
            ensure_competition_permission(db, row)
            db.commit()
            return {'code': 0, 'message': '创建成功', 'data': _contest_repr(db, row, user.id)}

    @app.delete('/api/contests/{contest_id}')
    def delete_contest(contest_id: int, user=Depends(current_user)):  # 删除比赛并级联清理本场数据（需管理赛事权限）
        with sessions() as db:
            require_permission(db, user.id, CONTEST_MANAGE)
            if not db.get(Competition, contest_id):
                raise HTTPException(404, '比赛不存在')
            _delete_contest_data(db, contest_id)
            db.commit()
            return {'code': 0, 'message': '比赛已删除', 'data': None}

    @app.get('/api/contests/{contest_id}')
    def get_contest(contest_id: int, user=Depends(current_user)):  # 比赛详情，含 can_manage
        with sessions() as db:
            contest = db.get(Competition, contest_id)
            if not contest:
                raise HTTPException(404, '比赛不存在')
            return _contest_repr(db, contest, user.id)

    @app.post('/api/contests/{contest_id}/register', status_code=201)
    def register(contest_id: int, user=Depends(current_user)):  # 个人赛报名：自动建 1 人队；本场管理员不能报名 409
        with sessions() as db:
            contest = db.get(Competition, contest_id)
            if not contest:
                raise HTTPException(404, '比赛不存在')
            _open_for_registration(contest)
            if has_competition_permission(db, contest_id, user.id):
                raise HTTPException(409, '本场赛事的管理人员不能报名参赛')
            if _team_for(db, contest_id, user.id):
                raise HTTPException(409, '你已经报名这场比赛')
            team = Team(competition_id=contest_id, name=user.username, status='active')
            db.add(team)
            db.flush()
            db.add(TeamMember(team_id=team.id, user_id=user.id, member_role='captain',
                              joined_at=int(time.time())))
            db.commit()
            return {'code': 0, 'message': '报名成功', 'data': {'contest_id': contest_id}}

    @app.get('/api/contests/{contest_id}/participation')
    def participation(contest_id: int, user=Depends(current_user)):  # 我的报名状态（含本场参赛状态 active/banned）
        with sessions() as db:
            if not db.get(Competition, contest_id):
                raise HTTPException(404, '比赛不存在')
            team = _team_for(db, contest_id, user.id)
            return {'registered': team is not None, 'status': team.status if team else None}

    @app.get('/api/contests/{contest_id}/participants')
    def list_participants(contest_id: int, user=Depends(current_user)):  # 本场名单（需本场管理权限或管理员）
        with sessions() as db:
            require_competition_permission(db, contest_id, user.id)
            rows = db.execute(
                select(Team.id, User.id, User.username, Team.status)
                .select_from(Team)
                .join(TeamMember, TeamMember.team_id == Team.id)
                .join(User, User.id == TeamMember.user_id)
                .where(Team.competition_id == contest_id)
                .order_by(Team.id, User.id)
            ).all()
            seen: set[int] = set()
            data = []
            for _team_id, uid, username, team_status in rows:
                if uid in seen:
                    continue
                seen.add(uid)
                # 本场独立编号：按报名/加入先后从 1 开始，每场比赛各自编号
                data.append({'id': uid, 'number': len(data) + 1, 'username': username, 'status': team_status})
            return {'code': 0, 'message': '获取成功', 'data': data}

    @app.post('/api/contests/{contest_id}/participants', status_code=201)
    def add_participant(contest_id: int, body: ParticipantInput, user=Depends(current_user)):  # 本场管理员按用户名把选手加入本场名单
        with sessions() as db:
            require_competition_permission(db, contest_id, user.id)
            username = body.username.strip()
            if not username:
                raise HTTPException(422, '用户名不能为空')
            target = db.scalar(select(User).where(User.username == username))
            if not target:
                raise HTTPException(404, '用户不存在')
            if has_competition_permission(db, contest_id, target.id):
                raise HTTPException(409, '本场赛事的管理人员不能加入本场名单')
            if _team_for(db, contest_id, target.id):
                raise HTTPException(409, '该用户已在本场名单中')
            team = Team(competition_id=contest_id, name=target.username, status='active')
            db.add(team)
            db.flush()
            db.add(TeamMember(team_id=team.id, user_id=target.id, member_role='captain',
                              joined_at=int(time.time())))
            db.commit()
            return {'code': 0, 'message': '已添加到本场名单', 'data': {'id': target.id, 'username': target.username}}

    @app.delete('/api/contests/{contest_id}/participants/{user_id}')
    def remove_participant(contest_id: int, user_id: int, user=Depends(current_user)):  # 本场管理员把指定用户移出本场名单
        with sessions() as db:
            require_competition_permission(db, contest_id, user.id)
            if not db.get(User, user_id):
                raise HTTPException(404, '用户不存在')
            team = _team_for(db, contest_id, user_id)
            if not team:
                raise HTTPException(404, '该用户不在本场名单中')
            _delete_team_data(db, team.id)
            db.commit()
            return {'code': 0, 'message': '已从本场名单移除', 'data': None}

    @app.patch('/api/contests/{contest_id}/participants/{user_id}/status')
    def set_participant_status(contest_id: int, user_id: int, body: ParticipantStatusInput,
                               user=Depends(current_user)):  # 本场管理员停用/启用本场选手
        with sessions() as db:
            require_competition_permission(db, contest_id, user.id)
            team = _team_for(db, contest_id, user_id)
            if not team:
                raise HTTPException(404, '该用户不在本场名单中')
            team.status = body.status
            db.commit()
            return {
                'code': 0,
                'message': '已停用' if body.status == 'banned' else '已启用',
                'data': {'id': user_id, 'status': team.status},
            }

    @app.get('/api/contests/{contest_id}/play')
    def enter_play(contest_id: int, user=Depends(current_user)):  # 进入参赛区：必须已报名且未被本场停用，否则 403
        with sessions() as db:
            contest = db.get(Competition, contest_id)
            if not contest:
                raise HTTPException(404, '比赛不存在')
            team = _team_for(db, contest_id, user.id)
            if not team:
                raise HTTPException(403, '只有已报名的本场选手可以进入参赛区')
            if team.status != 'active':
                raise HTTPException(403, '该选手已被本场停用，无法进入参赛区')
            # 本场独立编号：按队伍加入先后（Team.id）计算，和名单接口的 number 一致
            number = db.scalar(
                select(func.count(Team.id)).where(Team.competition_id == contest_id, Team.id <= team.id)
            )
            return {'code': 0, 'message': '可以进入参赛区', 'data': {
                'contest_id': contest_id,
                'contest_title': contest.title,
                'user_id': user.id,
                'username': user.username,
                'number': number,
                'team_id': team.id,
                'team_name': team.name,
                'status': team.status,
            }}
