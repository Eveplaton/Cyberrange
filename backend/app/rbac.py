"""角色权限（RBAC）：全平台权限与赛事级权限。

权限代码：
- user:manage      管理用户（列表/搜索/创建/停用启用/重置密码）
- role:manage      管理角色（新建角色/删除角色/分配角色）
- contest:manage   全平台赛事管理（管理员，拥有全部比赛的管理权限）
- competition:manage:<比赛id>  某场比赛的管理权限（permissions.code 前缀表示）
"""
from fastapi import HTTPException
from sqlalchemy import select

from app.models import (
    Competition, Permission, RolePermission, Team, TeamMember, UserRole,
)

USER_MANAGE = 'user:manage'
ROLE_MANAGE = 'role:manage'
CONTEST_MANAGE = 'contest:manage'
COMPETITION_PREFIX = 'competition:manage:'

GLOBAL_PERMISSIONS = [
    (USER_MANAGE, '管理用户'),
    (ROLE_MANAGE, '管理角色'),
    (CONTEST_MANAGE, '管理赛事'),
]


def competition_id_of_permission(code: str) -> int | None:  # 赛事级权限码 → 比赛编号；全平台权限返回 None
    if not code.startswith(COMPETITION_PREFIX):
        return None
    try:
        return int(code[len(COMPETITION_PREFIX):])
    except ValueError:
        return None


def ensure_global_permissions(db) -> dict[str, Permission]:  # 确保三张全平台权限存在，返回 code→权限行
    perms: dict[str, Permission] = {}
    for code, name in GLOBAL_PERMISSIONS:
        p = db.scalar(select(Permission).where(Permission.code == code))
        if not p:
            p = Permission(code=code, name=name)
            db.add(p)
            db.flush()
        perms[code] = p
    return perms


def ensure_competition_permission(db, contest: Competition) -> Permission:  # 确保某场比赛的管理权限行 competition:manage:<id> 存在
    code = f'{COMPETITION_PREFIX}{contest.id}'
    name = f'管理赛事 · {contest.title}'
    p = db.scalar(select(Permission).where(Permission.code == code))
    if not p:
        p = Permission(code=code, name=name)
        db.add(p)
        db.flush()
    elif p.name != name:
        p.name = name
    return p


def ensure_competition_permissions(db) -> list[Permission]:  # 为所有比赛补齐赛事级管理权限
    return [ensure_competition_permission(db, c) for c in db.scalars(select(Competition).order_by(Competition.id))]


def user_permission_codes(db, user_id: int) -> set[str]:  # 三表关联查该用户的全部权限 code（只看全局角色分配 competition_id=0）
    rows = db.scalars(
        select(Permission.code)
        .join(RolePermission, RolePermission.permission_id == Permission.id)
        .join(UserRole, UserRole.role_id == RolePermission.role_id)
        .where(UserRole.user_id == user_id, UserRole.competition_id == 0)
    ).all()
    return set(rows)


def has_permission(db, user_id: int, *allowed_codes: str) -> bool:  # 判断是否拥有任一权限（返回真假，不抛错）
    codes = user_permission_codes(db, user_id)
    return any(code in codes for code in allowed_codes)


def require_permission(db, user_id: int, *allowed_codes: str) -> set[str]:  # 权限不足抛 403，通过则返回权限集合
    codes = user_permission_codes(db, user_id)
    if not any(code in codes for code in allowed_codes):
        raise HTTPException(403, '当前账号没有执行此操作的权限')
    return codes


def has_competition_permission(db, competition_id: int, user_id: int) -> bool:  # 能否管理某场比赛：contest:manage 或本场管理权限
    if has_permission(db, user_id, CONTEST_MANAGE):
        return True
    return has_permission(db, user_id, f'{COMPETITION_PREFIX}{competition_id}')


def require_competition_permission(db, competition_id: int, user_id: int) -> None:  # 比赛不存在 404、无本场管理权限 403
    if not db.get(Competition, competition_id):
        raise HTTPException(404, '比赛不存在')
    if not has_competition_permission(db, competition_id, user_id):
        raise HTTPException(403, '当前账号没有本场赛事的管理权限')


def user_registered_competition_ids(db, user_id: int) -> set[int]:  # 用户已报名的比赛编号集合（个人赛 = 1 人队）
    rows = db.scalars(
        select(Team.competition_id)
        .join(TeamMember, TeamMember.team_id == Team.id)
        .where(TeamMember.user_id == user_id)
    ).all()
    return set(rows)
