"""赛事列表、报名、参赛区与本场名单（对齐第 14 周课件）。"""
import time

from fastapi import Depends, HTTPException
from sqlalchemy import select

from app.models import Competition, CompetitionRegistration, User
from app.rbac import has_competition_permission, require_competition_permission


def _contest_repr(db, contest: Competition, user_id: int) -> dict:  # 赛事信息 + 当前账号是否有本场管理权限
    return {
        'id': contest.id,
        'title': contest.title,
        'start_at': contest.start_at,
        'end_at': contest.end_at,
        'status': contest.status,
        'can_manage': has_competition_permission(db, contest.id, user_id),
    }


def _open_for_registration(contest: Competition) -> None:  # 校验报名窗口：未开赛且未结束，否则 409
    if contest.start_at is None or time.time() >= contest.start_at:
        raise HTTPException(409, '报名已截止')
    if contest.status == 'ended':
        raise HTTPException(409, '比赛已结束')


def _has_registration(db, competition_id: int, user_id: int) -> bool:  # 判断用户是否已报名本场赛事
    return db.get(CompetitionRegistration, (competition_id, user_id)) is not None


def install(app, sessions, current_user):
    @app.get('/api/contests')
    def list_contests(user=Depends(current_user)):  # GET /api/contests：赛事列表，含 can_manage 标记
        with sessions() as db:
            rows = db.scalars(select(Competition).order_by(Competition.id)).all()
            return [_contest_repr(db, c, user.id) for c in rows]

    @app.get('/api/contests/{contest_id}')
    def get_contest(contest_id: int, user=Depends(current_user)):  # 比赛详情，含 can_manage
        with sessions() as db:
            contest = db.get(Competition, contest_id)
            if not contest:
                raise HTTPException(404, '比赛不存在')
            return _contest_repr(db, contest, user.id)

    @app.post('/api/contests/{contest_id}/register', status_code=201)
    def register(contest_id: int, user=Depends(current_user)):  # 报名参赛；本场管理员不能报名 409
        with sessions() as db:
            contest = db.get(Competition, contest_id)
            if not contest:
                raise HTTPException(404, '比赛不存在')
            _open_for_registration(contest)
            if has_competition_permission(db, contest_id, user.id):
                raise HTTPException(409, '本场赛事的管理人员不能报名参赛')
            if _has_registration(db, contest_id, user.id):
                raise HTTPException(409, '你已经报名这场比赛')
            db.add(CompetitionRegistration(competition_id=contest_id, user_id=user.id))
            db.commit()
            return {'code': 0, 'message': '报名成功', 'data': {'contest_id': contest_id}}

    @app.get('/api/contests/{contest_id}/participation')
    def participation(contest_id: int, user=Depends(current_user)):  # 我的报名状态
        with sessions() as db:
            if not db.get(Competition, contest_id):
                raise HTTPException(404, '比赛不存在')
            return {'registered': _has_registration(db, contest_id, user.id)}

    @app.get('/api/contests/{contest_id}/participants')
    def list_participants(contest_id: int, user=Depends(current_user)):  # 本场名单（需本场管理权限或管理员）
        with sessions() as db:
            require_competition_permission(db, contest_id, user.id)
            rows = db.execute(
                select(User.id, User.username)
                .join(CompetitionRegistration, CompetitionRegistration.user_id == User.id)
                .where(CompetitionRegistration.competition_id == contest_id)
                .order_by(User.id)
            ).all()
            return {'code': 0, 'message': '获取成功', 'data': [
                {'id': uid, 'username': username} for uid, username in rows
            ]}

    @app.get('/api/contests/{contest_id}/play')
    def enter_play(contest_id: int, user=Depends(current_user)):  # 进入参赛区：必须已报名本场，否则 403
        with sessions() as db:
            if not db.get(Competition, contest_id):
                raise HTTPException(404, '比赛不存在')
            if not _has_registration(db, contest_id, user.id):
                raise HTTPException(403, '只有已报名的本场选手可以进入参赛区')
            return {'code': 0, 'message': '可以进入参赛区', 'data': {'contest_id': contest_id}}
