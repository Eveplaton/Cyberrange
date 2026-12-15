"""Contest listing, registration and team management."""
import secrets
import time
from typing import Literal

from fastapi import Depends, HTTPException
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import select

from app.deps import require_role
from app.deletion import delete_contest_data
from app.models import Competition, Team, TeamInvite, TeamMember, User
from app.rbac import (
    ensure_competition_permission,
    has_competition_permission,
    require_competition_permission,
)


class ContestInput(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    mode: Literal['individual', 'team']
    start_at: int
    end_at: int
    team_size: int = Field(default=4, ge=1, le=20)

    @model_validator(mode='after')
    def valid_times(self):
        if self.end_at <= self.start_at:
            raise ValueError('结束时间必须晚于开始时间')
        return self


class TeamInput(BaseModel):
    name: str = Field(min_length=1, max_length=64)


class JoinInput(BaseModel):
    code: str = Field(min_length=10, max_length=64)


def team_for(db, competition_id: int, user_id: int) -> Team | None:
    return db.scalar(
        select(Team)
        .join(TeamMember, TeamMember.team_id == Team.id)
        .where(Team.competition_id == competition_id, TeamMember.user_id == user_id)
    )


def _open_for_registration(contest: Competition) -> None:
    if contest.start_at is None or time.time() >= contest.start_at:
        raise HTTPException(409, '报名已截止')
    if contest.status == 'ended':
        raise HTTPException(409, '比赛已结束')


def install(app, sessions, current_user):
    @app.get('/api/contests')
    def list_contests(user=Depends(current_user)):
        with sessions() as db:
            rows = db.scalars(select(Competition).order_by(Competition.id)).all()
            return [{
                'id': c.id, 'title': c.title, 'mode': c.mode, 'start_at': c.start_at,
                'end_at': c.end_at, 'status': c.status, 'team_size': c.team_size,
                'can_manage': has_competition_permission(db, c.id, user.id),
            } for c in rows]

    @app.post('/api/contests', status_code=201)
    def create_contest(data: ContestInput, user=Depends(require_role('admin'))):
        with sessions() as db:
            row = Competition(**data.model_dump())
            db.add(row)
            db.flush()
            ensure_competition_permission(db, row)
            db.commit()
            return {'id': row.id, **data.model_dump()}

    @app.post('/api/contests/{contest_id}/publish')
    def publish_contest(contest_id: int, user=Depends(require_role('admin'))):
        with sessions() as db:
            contest = db.get(Competition, contest_id)
            if not contest:
                raise HTTPException(404, '比赛不存在')
            now = int(time.time())
            contest.status = 'running'
            if contest.start_at is None or contest.start_at > now:
                contest.start_at = now
            if contest.end_at is None or contest.end_at <= now:
                contest.end_at = now + 86400
            db.commit()
            return {'id': contest.id, 'status': contest.status}

    @app.delete('/api/contests/{contest_id}', status_code=204)
    def delete_contest(contest_id: int, user=Depends(require_role('admin'))):
        with sessions() as db:
            if not db.get(Competition, contest_id):
                raise HTTPException(404, '比赛不存在')
            delete_contest_data(db, contest_id)
            db.commit()

    @app.get('/api/contests/{contest_id}')
    def get_contest(contest_id: int, user=Depends(current_user)):
        with sessions() as db:
            c = db.get(Competition, contest_id)
            if not c:
                raise HTTPException(404, '比赛不存在')
            return {
                'id': c.id, 'title': c.title, 'mode': c.mode, 'start_at': c.start_at,
                'end_at': c.end_at, 'status': c.status, 'team_size': c.team_size,
                'can_manage': has_competition_permission(db, c.id, user.id),
            }

    @app.post('/api/contests/{contest_id}/register', status_code=201)
    def register(contest_id: int, user=Depends(current_user)):
        with sessions() as db:
            contest = db.get(Competition, contest_id)
            if not contest:
                raise HTTPException(404, '比赛不存在')
            _open_for_registration(contest)
            if has_competition_permission(db, contest_id, user.id):
                raise HTTPException(409, '本场赛事的管理人员不能报名参赛')
            if contest.mode != 'individual':
                raise HTTPException(409, '团队赛请创建或加入队伍')
            if team_for(db, contest_id, user.id):
                raise HTTPException(409, '不能重复报名')
            team = Team(competition_id=contest_id, name=user.username)
            db.add(team)
            db.flush()
            db.add(TeamMember(team_id=team.id, user_id=user.id, member_role='captain', joined_at=int(time.time())))
            db.commit()
            return {'id': team.id, 'name': team.name}

    @app.post('/api/contests/{contest_id}/teams', status_code=201)
    def create_team(contest_id: int, data: TeamInput, user=Depends(current_user)):
        with sessions() as db:
            contest = db.get(Competition, contest_id)
            if not contest:
                raise HTTPException(404, '比赛不存在')
            if contest.mode != 'team':
                raise HTTPException(409, '个人赛无需创建队伍')
            _open_for_registration(contest)
            if has_competition_permission(db, contest_id, user.id):
                raise HTTPException(409, '本场赛事的管理人员不能报名参赛')
            if team_for(db, contest_id, user.id):
                raise HTTPException(409, '已加入队伍')
            team = Team(competition_id=contest_id, name=data.name)
            db.add(team)
            db.flush()
            invite = TeamInvite(team_id=team.id, code=secrets.token_urlsafe(24))
            db.add(invite)
            db.add(TeamMember(team_id=team.id, user_id=user.id, member_role='captain', joined_at=int(time.time())))
            db.commit()
            return {'id': team.id, 'name': team.name, 'invite_code': invite.code}

    @app.post('/api/contests/{contest_id}/teams/join')
    def join_team(contest_id: int, data: JoinInput, user=Depends(current_user)):
        with sessions() as db:
            contest = db.get(Competition, contest_id)
            if not contest:
                raise HTTPException(404, '比赛不存在')
            _open_for_registration(contest)
            if has_competition_permission(db, contest_id, user.id):
                raise HTTPException(409, '本场赛事的管理人员不能报名参赛')
            invite = db.scalar(select(TeamInvite).where(TeamInvite.code == data.code))
            if not invite:
                raise HTTPException(404, '邀请码无效')
            team = db.get(Team, invite.team_id)
            if not team or team.competition_id != contest_id:
                raise HTTPException(404, '邀请码无效')
            members = list(db.scalars(select(TeamMember).where(TeamMember.team_id == team.id)))
            if len(members) >= contest.team_size:
                raise HTTPException(409, '队伍人数已满')
            if db.scalar(select(TeamMember).where(TeamMember.team_id == team.id, TeamMember.user_id == user.id)):
                raise HTTPException(409, '已加入队伍')
            db.add(TeamMember(team_id=team.id, user_id=user.id, member_role='member', joined_at=int(time.time())))
            db.commit()
            return {'id': team.id, 'name': team.name}

    @app.get('/api/contests/{contest_id}/participation')
    def participation(contest_id: int, user=Depends(current_user)):
        with sessions() as db:
            team = team_for(db, contest_id, user.id)
            if not team:
                return {'team': None}
            invite_code = None
            member = db.scalar(select(TeamMember).where(TeamMember.team_id == team.id, TeamMember.user_id == user.id))
            if member and member.member_role == 'captain':
                invite = db.scalar(select(TeamInvite).where(TeamInvite.team_id == team.id))
                invite_code = invite.code if invite else None
            return {'team': {'id': team.id, 'name': team.name, 'invite_code': invite_code}}

    @app.get('/api/contests/{contest_id}/participants')
    def list_participants(contest_id: int, user=Depends(current_user)):
        with sessions() as db:
            require_competition_permission(db, contest_id, user.id)
            rows = db.execute(
                select(User.id, User.username)
                .join(TeamMember, TeamMember.user_id == User.id)
                .join(Team, Team.id == TeamMember.team_id)
                .where(Team.competition_id == contest_id)
                .order_by(User.id)
            ).all()
            seen: set[int] = set()
            data = []
            for uid, username in rows:
                if uid in seen:
                    continue
                seen.add(uid)
                data.append({'id': uid, 'username': username})
            return {'code': 0, 'message': '获取成功', 'data': data}

    @app.get('/api/contests/{contest_id}/play')
    def enter_play(contest_id: int, user=Depends(current_user)):
        with sessions() as db:
            if not db.get(Competition, contest_id):
                raise HTTPException(404, '比赛不存在')
            if not team_for(db, contest_id, user.id):
                raise HTTPException(403, '只有已报名的本场选手可以进入参赛区')
            return {'code': 0, 'message': '可以进入参赛区', 'data': {'contest_id': contest_id}}
