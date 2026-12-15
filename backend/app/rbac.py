"""角色权限（RBAC）：全平台权限与赛事级权限。

权限代码：
- user:manage      管理用户（列表/搜索/创建/停用启用/重置密码）
- role:manage      管理角色（新建角色/分配角色/保存角色权限）
- contest:manage   全平台赛事管理（管理员，拥有全部比赛的管理权限）
- competition:manage:<比赛id>  某场比赛的管理权限（permissions.competition_id = 该比赛）
"""
from fastapi import HTTPException
from sqlalchemy import select

from app.models import Competition, Permission, RolePermission, Team, TeamMember, UserRole

USER_MANAGE = 'user:manage'
ROLE_MANAGE = 'role:manage'
CONTEST_MANAGE = 'contest:manage'
COMPETITION_PREFIX = 'competition:manage:'

GLOBAL_PERMISSIONS = [
    (USER_MANAGE, '管理用户'),
    (ROLE_MANAGE, '管理角色'),
    (CONTEST_MANAGE, '管理赛事'),
]


def ensure_global_permissions(db) -> dict[str, Permission]:
    perms: dict[str, Permission] = {}
    for code, name in GLOBAL_PERMISSIONS:
        p = db.scalar(select(Permission).where(Permission.code == code))
        if not p:
            p = Permission(code=code, name=name, competition_id=None)
            db.add(p)
            db.flush()
        perms[code] = p
    return perms


def ensure_competition_permission(db, contest: Competition) -> Permission:
    code = f'{COMPETITION_PREFIX}{contest.id}'
    p = db.scalar(select(Permission).where(Permission.code == code))
    if not p:
        p = Permission(code=code, name=f'管理赛事 · {contest.title}', competition_id=contest.id)
        db.add(p)
        db.flush()
    else:
        if p.competition_id != contest.id:
            p.competition_id = contest.id
        name = f'管理赛事 · {contest.title}'
        if p.name != name:
            p.name = name
    return p


def ensure_competition_permissions(db) -> list[Permission]:
    return [ensure_competition_permission(db, c) for c in db.scalars(select(Competition).order_by(Competition.id))]


def user_permission_codes(db, user_id: int) -> set[str]:
    rows = db.scalars(
        select(Permission.code)
        .join(RolePermission, RolePermission.permission_id == Permission.id)
        .join(UserRole, UserRole.role_id == RolePermission.role_id)
        .where(UserRole.user_id == user_id, UserRole.competition_id == 0)
    ).all()
    return set(rows)


def has_permission(db, user_id: int, *allowed_codes: str) -> bool:
    codes = user_permission_codes(db, user_id)
    return any(code in codes for code in allowed_codes)


def require_permission(db, user_id: int, *allowed_codes: str) -> set[str]:
    codes = user_permission_codes(db, user_id)
    if not any(code in codes for code in allowed_codes):
        raise HTTPException(403, '当前账号没有执行此操作的权限')
    return codes


def has_competition_permission(db, competition_id: int, user_id: int) -> bool:
    if has_permission(db, user_id, CONTEST_MANAGE):
        return True
    return has_permission(db, user_id, f'{COMPETITION_PREFIX}{competition_id}')


def require_competition_permission(db, competition_id: int, user_id: int) -> None:
    if not db.get(Competition, competition_id):
        raise HTTPException(404, '比赛不存在')
    if not has_competition_permission(db, competition_id, user_id):
        raise HTTPException(403, '当前账号没有本场赛事的管理权限')


def user_registered_competition_ids(db, user_id: int) -> set[int]:
    """当前用户已报名的比赛编号集合（报名单位是 team：个人赛为 1 人队）。"""
    rows = db.scalars(
        select(Team.competition_id)
        .join(TeamMember, TeamMember.team_id == Team.id)
        .where(TeamMember.user_id == user_id)
    ).all()
    return set(rows)
