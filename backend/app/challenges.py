"""Challenge definitions and attachments; secrets never appear in API responses."""
import hashlib
import hmac
import os
import time
from typing import Literal
from uuid import uuid4

from fastapi import Depends, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from sqlalchemy import select

from app.auth import role_of
from app.contests import team_for
from app.deletion import delete_challenge_data
from app.deps import require_role
from app.models import Challenge, ChallengeAttachment, Competition, ScoreLedger


def flag_digest(key: str, flag: str) -> str:
    return hmac.new(key.encode(), flag.strip().encode(), hashlib.sha256).hexdigest()


class ChallengeInput(BaseModel):
    title: str = Field(min_length=1, max_length=128)
    category: str = Field(min_length=1, max_length=16)
    difficulty: str = Field(default='easy', max_length=16)
    description: str = Field(default='', max_length=20000)
    points: int = Field(ge=1, le=100000)
    flag: str = Field(min_length=1, max_length=1024)
    kind: Literal['attachment', 'docker'] = 'attachment'


def representation(c: Challenge) -> dict:
    return {
        'id': c.id, 'contest_id': c.competition_id, 'title': c.title,
        'category': c.category, 'difficulty': c.difficulty,
        'description': c.description or '', 'points': c.initial_score,
        'kind': 'docker' if c.is_dynamic else 'attachment',
        'published': bool(c.is_published),
    }


def _running(contest: Competition) -> bool:
    now = time.time()
    return (
        contest.status == 'running'
        and contest.start_at is not None
        and contest.end_at is not None
        and contest.start_at <= now < contest.end_at
    )


def _solved_ids(db, competition_id: int, team_id: int) -> set[int]:
    rows = db.scalars(select(ScoreLedger.challenge_id).where(
        ScoreLedger.competition_id == competition_id,
        ScoreLedger.team_id == team_id,
        ScoreLedger.score_type == 'solve',
    )).all()
    return {r for r in rows if r is not None}


def _attachment_access(db, contest_id: int, challenge_id: int, user_id: int) -> None:
    challenge = db.get(Challenge, challenge_id)
    if not challenge or challenge.competition_id != contest_id:
        raise HTTPException(404, '题目不存在')
    if role_of(db, user_id) == 'admin':
        return
    contest = db.get(Competition, contest_id)
    team = team_for(db, contest_id, user_id)
    if not team:
        raise HTTPException(403, '请先报名')
    if not _running(contest):
        raise HTTPException(403, '比赛尚未开始')


def install(app, sessions, current_user, session_key):
    @app.post('/api/contests/{contest_id}/challenges', status_code=201)
    def create(contest_id: int, data: ChallengeInput, user=Depends(require_role('admin'))):
        with sessions() as db:
            contest = db.get(Competition, contest_id)
            if not contest:
                raise HTTPException(404, '比赛不存在')
            row = Challenge(
                competition_id=contest_id,
                title=data.title,
                category=data.category,
                difficulty=data.difficulty,
                description=data.description,
                is_dynamic=1 if data.kind == 'docker' else 0,
                static_flag=flag_digest(session_key, data.flag),
                initial_score=data.points,
            )
            db.add(row)
            db.commit()
            return representation(row)

    @app.get('/api/contests/{contest_id}/challenges')
    def listing(contest_id: int, user=Depends(current_user)):
        with sessions() as db:
            contest = db.get(Competition, contest_id)
            if not contest:
                raise HTTPException(404, '比赛不存在')
            is_manager = role_of(db, user.id) == 'admin'
            query = select(Challenge).where(Challenge.competition_id == contest_id)
            solved: set[int] = set()
            if not is_manager:
                team = team_for(db, contest_id, user.id)
                if not team:
                    raise HTTPException(403, '请先报名')
                if not _running(contest):
                    raise HTTPException(403, '比赛尚未开始')
                query = query.where(Challenge.is_published == 1)
                solved = _solved_ids(db, contest_id, team.id)
            rows = db.scalars(query.order_by(Challenge.id)).all()
            return [{**representation(r), 'solved': r.id in solved} for r in rows]

    @app.post('/api/contests/{contest_id}/challenges/{challenge_id}/publish')
    def publish(contest_id: int, challenge_id: int, user=Depends(require_role('admin'))):
        with sessions() as db:
            row = db.get(Challenge, challenge_id)
            if not row or row.competition_id != contest_id:
                raise HTTPException(404, '题目不存在')
            row.is_published = 1
            db.commit()
            return representation(row)

    @app.delete('/api/contests/{contest_id}/challenges/{challenge_id}', status_code=204)
    def delete_challenge(contest_id: int, challenge_id: int, user=Depends(require_role('admin'))):
        with sessions() as db:
            row = db.get(Challenge, challenge_id)
            if not row or row.competition_id != contest_id:
                raise HTTPException(404, '题目不存在')
            delete_challenge_data(db, [challenge_id])
            db.commit()

    @app.get('/api/contests/{contest_id}/challenges/{challenge_id}/attachments')
    def attachments(contest_id: int, challenge_id: int, user=Depends(current_user)):
        with sessions() as db:
            _attachment_access(db, contest_id, challenge_id, user.id)
            rows = db.scalars(select(ChallengeAttachment).where(
                ChallengeAttachment.challenge_id == challenge_id
            )).all()
            return [{'id': r.id, 'file_name': r.file_name, 'file_size': r.file_size} for r in rows]

    @app.post('/api/contests/{contest_id}/challenges/{challenge_id}/attachments', status_code=201)
    def upload_attachment(contest_id: int, challenge_id: int,
                          file: UploadFile = File(...), user=Depends(require_role('admin'))):
        with sessions() as db:
            challenge = db.get(Challenge, challenge_id)
            if not challenge or challenge.competition_id != contest_id:
                raise HTTPException(404, '题目不存在')
            content = file.file.read()
            if len(content) > 10 * 1024 * 1024:
                raise HTTPException(413, '附件超过 10 MiB')
            upload_dir = app.state.upload_dir
            os.makedirs(upload_dir, exist_ok=True)
            stored = f"{uuid4().hex}_{file.filename or 'attachment'}"
            path = os.path.join(upload_dir, stored)
            with open(path, 'wb') as f:
                f.write(content)
            row = ChallengeAttachment(
                challenge_id=challenge_id, file_name=file.filename or stored,
                file_url=path, file_size=len(content),
            )
            db.add(row)
            db.commit()
            return {'id': row.id, 'file_name': row.file_name, 'file_size': row.file_size}

    @app.get('/api/contests/{contest_id}/challenges/{challenge_id}/attachments/{attachment_id}')
    def download_attachment(contest_id: int, challenge_id: int, attachment_id: int,
                            user=Depends(current_user)):
        with sessions() as db:
            _attachment_access(db, contest_id, challenge_id, user.id)
            row = db.get(ChallengeAttachment, attachment_id)
            if not row or row.challenge_id != challenge_id:
                raise HTTPException(404, '附件不存在')
            return FileResponse(row.file_url, filename=row.file_name)
