"""Transactional solves and immutable scoreboard."""
import hmac

from fastapi import Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.challenges import _running, flag_digest
from app.contests import team_for
from app.models import Challenge, Competition, ScoreLedger, Submission, Team


class FlagInput(BaseModel):
    flag: str = Field(min_length=1, max_length=1024)


def install(app, sessions, current_user, session_key):
    @app.post('/api/contests/{contest_id}/challenges/{challenge_id}/submit')
    def submit(contest_id: int, challenge_id: int, data: FlagInput, user=Depends(current_user)):
        with sessions() as db:
            contest = db.get(Competition, contest_id)
            if not contest:
                raise HTTPException(404, '比赛不存在')
            if not _running(contest):
                raise HTTPException(409, '比赛尚未开始、已结束或已暂停')
            team = team_for(db, contest_id, user.id)
            if not team:
                raise HTTPException(403, '请先报名')
            challenge = db.get(Challenge, challenge_id)
            if not challenge or challenge.competition_id != contest_id or not challenge.is_published:
                raise HTTPException(404, '题目不存在')

            solved = db.scalar(select(ScoreLedger).where(
                ScoreLedger.competition_id == contest_id,
                ScoreLedger.team_id == team.id,
                ScoreLedger.challenge_id == challenge_id,
                ScoreLedger.score_type == 'solve',
            ))
            correct = hmac.compare_digest(flag_digest(session_key, data.flag), challenge.static_flag or '')
            status = 'already_solved' if solved else ('correct' if correct else 'incorrect')

            db.add(Submission(
                competition_id=contest_id, team_id=team.id, user_id=user.id,
                challenge_id=challenge_id, is_correct=1 if correct else 0,
            ))
            if status == 'correct':
                db.add(ScoreLedger(
                    competition_id=contest_id, team_id=team.id, challenge_id=challenge_id,
                    score_type='solve', points=challenge.initial_score,
                    idem_key=f'solve:{team.id}:{challenge_id}',
                ))
                try:
                    db.commit()
                except IntegrityError:
                    db.rollback()
                    return {'status': 'already_solved', 'points': 0}
            else:
                db.commit()
            return {'status': status, 'points': challenge.initial_score if status == 'correct' else 0}

    @app.get('/api/contests/{contest_id}/scoreboard')
    def scoreboard(contest_id: int, user=Depends(current_user)):
        with sessions() as db:
            if not db.get(Competition, contest_id):
                raise HTTPException(404, '比赛不存在')
            teams = db.scalars(select(Team).where(
                Team.competition_id == contest_id, Team.status == 'active'
            )).all()
            rows = []
            for team in teams:
                events = db.scalars(select(ScoreLedger).where(
                    ScoreLedger.competition_id == contest_id, ScoreLedger.team_id == team.id
                )).all()
                score = sum(e.points for e in events)
                last = max((e.created_at for e in events if e.points > 0), default=0)
                rows.append({'team_id': team.id, 'name': team.name, 'score': score, 'last_score_at': last})
            rows.sort(key=lambda r: (-r['score'], r['last_score_at'], r['team_id']))
            last_key, rank = None, 0
            for i, row in enumerate(rows, 1):
                key = (row['score'], row['last_score_at'])
                if key != last_key:
                    rank = i
                row['rank'] = rank
                last_key = key
            return rows
