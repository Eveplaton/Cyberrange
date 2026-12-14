"""Initialize the database with roles, admin and a demo contest. Idempotent."""
import os
import time

from sqlalchemy import select

from app.challenges import flag_digest
from app.config import settings
from app.db import SessionLocal, init_db
from app.models import Challenge, Competition, Permission, Role, Team, TeamMember, User, UserRole
from app.security import hash_password

_ROLES = [('admin', '管理员'), ('operator', '运维'), ('player', '选手')]
_PERMISSIONS = [('challenge:manage', '题目管理'), ('contest:manage', '赛事管理')]


def seed(session_key: str, sessions=None) -> None:
    sessions = sessions or SessionLocal
    with sessions() as db:
        roles = {}
        for code, name in _ROLES:
            role = db.scalar(select(Role).where(Role.code == code))
            if not role:
                role = Role(code=code, name=name)
                db.add(role)
                db.flush()
            roles[code] = role

        for code, name in _PERMISSIONS:
            if not db.scalar(select(Permission).where(Permission.code == code)):
                db.add(Permission(code=code, name=name))

        admin_user = os.environ.get('SEED_ADMIN_USER', 'admin')
        admin_pass = os.environ.get('SEED_ADMIN_PASS', 'admin12345')
        admin = db.scalar(select(User).where(User.username == admin_user))
        if not admin:
            admin = User(username=admin_user, password_hash=hash_password(admin_pass))
            db.add(admin)
            db.flush()
            db.add(UserRole(user_id=admin.id, role_id=roles['admin'].id, competition_id=0))

        if not db.scalar(select(Competition)):
            now = int(time.time())
            contest = Competition(
                title='示例赛 · 基础练习', mode='individual', status='running',
                start_at=now - 3600, end_at=now + 86400,
            )
            db.add(contest)
            db.flush()
            for title, category, flag in [
                ('Web 入门 · 签到', 'Web', 'flag{web_sign_in}'),
                ('Crypto 入门 · 编码', 'Crypto', 'flag{crypto_base64}'),
                ('Misc 入门 · 隐藏信息', 'Misc', 'flag{misc_hidden}'),
            ]:
                db.add(Challenge(
                    competition_id=contest.id, title=title, category=category,
                    difficulty='easy', description='示例题目，flag 为静态答案。',
                    is_dynamic=0, static_flag=flag_digest(session_key, flag),
                    initial_score=100, is_published=1,
                ))

        # 演示选手：已报名第一个比赛，可直接体验看题/提交/排行榜
        contest = db.scalar(select(Competition).order_by(Competition.id))
        if contest and not db.scalar(select(User).where(User.username == 'demo')):
            demo = User(username='demo', password_hash=hash_password('demo12345'))
            db.add(demo)
            db.flush()
            db.add(UserRole(user_id=demo.id, role_id=roles['player'].id, competition_id=0))
            team = Team(competition_id=contest.id, name='demo')
            db.add(team)
            db.flush()
            db.add(TeamMember(team_id=team.id, user_id=demo.id, member_role='captain', joined_at=int(time.time())))
        db.commit()


def main():
    if not settings.session_key:
        raise SystemExit('请先设置环境变量 SESSION_KEY，再运行 seed.py')
    init_db()
    seed(settings.session_key)
    print('seed 完成')


if __name__ == '__main__':
    main()
