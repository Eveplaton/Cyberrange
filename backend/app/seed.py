"""Initialize the database with roles, permissions, admin user and demo contests. Idempotent."""
import os
import time

from sqlalchemy import select

from app.config import settings
from app.db import SessionLocal, init_db
from app.models import Competition, Role, RolePermission, User, UserRole
from app.rbac import (
    CONTEST_MANAGE,
    ROLE_MANAGE,
    USER_MANAGE,
    ensure_competition_permissions,
    ensure_global_permissions,
)
from app.security import hash_password

_ROLES = [('admin', '管理员'), ('player', '选手')]


def _ensure_contest(db, title: str, start_offset: int, end_offset: int) -> Competition:  # 幂等创建演示比赛（已存在则返回）
    contest = db.scalar(select(Competition).where(Competition.title == title))
    if contest:
        return contest
    now = int(time.time())
    contest = Competition(
        title=title, status='draft',
        start_at=now + start_offset, end_at=now + end_offset,
    )
    db.add(contest)
    db.flush()
    return contest


def seed(sessions=None) -> None:  # 幂等初始化：角色、权限、admin、新生赛/校赛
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

        # 全平台权限（user:manage / role:manage / contest:manage），并绑定给管理员角色
        perms = ensure_global_permissions(db)
        for code in (USER_MANAGE, ROLE_MANAGE, CONTEST_MANAGE):
            if not db.get(RolePermission, (roles['admin'].id, perms[code].id)):
                db.add(RolePermission(role_id=roles['admin'].id, permission_id=perms[code].id))

        admin_user = os.environ.get('SEED_ADMIN_USER', 'admin')
        admin_pass = os.environ.get('SEED_ADMIN_PASS', 'admin12345')
        admin = db.scalar(select(User).where(User.username == admin_user))
        if not admin:
            admin = User(username=admin_user, password_hash=hash_password(admin_pass))
            db.add(admin)
            db.flush()
            db.add(UserRole(user_id=admin.id, role_id=roles['admin'].id, competition_id=0))

        # 课件演示用赛事：新生赛（裁判管理本场名单）与校赛（选手报名进入参赛区）
        _ensure_contest(db, '新生赛', 24 * 3600, 3 * 24 * 3600)
        _ensure_contest(db, '校赛', 24 * 3600, 3 * 24 * 3600)

        # 为每场比赛生成赛事级权限行（competition:manage:<id>）
        ensure_competition_permissions(db)
        db.commit()


def main():  # seed 命令行入口：检查 SESSION_KEY 后建表并写入演示数据
    if not settings.session_key:
        raise SystemExit('请先设置环境变量 SESSION_KEY，再运行 seed.py')
    init_db()
    seed()
    print('seed 完成')


if __name__ == '__main__':
    main()
