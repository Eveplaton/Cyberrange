"""管理员用户管理接口（对齐第 14 周课件：用户列表/搜索/创建/停用启用/重置密码/分配角色）。

响应遵循课件的业务码约定：成功 `{code: 0, message, data}`；
重名 `HTTP 200 + code 1001`；无权限/不存在等用 HTTP 状态码。
"""
from typing import Literal

from fastapi import Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import delete, select

from app.deletion import delete_user_data
from app.models import Competition, Permission, Role, RolePermission, Team, TeamMember, User, UserRole
from app.rbac import COMPETITION_PREFIX, ROLE_MANAGE, USER_MANAGE, require_permission
from app.security import hash_password


class UserCreate(BaseModel):
    username: str = Field(min_length=3, max_length=64, pattern=r'^[a-zA-Z0-9_-]+$')
    password: str = Field(min_length=8, max_length=128)


class StatusInput(BaseModel):
    status: Literal['active', 'ban']


class PasswordResetInput(BaseModel):
    password: str = Field(min_length=8, max_length=128)


class RolesInput(BaseModel):
    role_ids: list[int] = Field(default_factory=list, max_length=50)


def user_repr(db, user: User) -> dict:
    roles = list(db.scalars(
        select(Role)
        .join(UserRole, UserRole.role_id == Role.id)
        .where(UserRole.user_id == user.id, UserRole.competition_id == 0)
        .order_by(Role.id)
    ))
    return {
        'id': user.id,
        'username': user.username,
        'status': user.status,
        'roles': [{'id': r.id, 'code': r.code, 'name': r.name} for r in roles],
        'role_ids': [r.id for r in roles],
    }


def _registered_contest_ids(db, user_id: int) -> set[int]:
    rows = db.scalars(
        select(Team.competition_id)
        .join(TeamMember, TeamMember.team_id == Team.id)
        .where(TeamMember.user_id == user_id)
    ).all()
    return set(rows)


def install(app, sessions, current_user):
    @app.get('/api/users')
    def list_users(q: str = '', user=Depends(current_user)):
        with sessions() as db:
            require_permission(db, user.id, USER_MANAGE)
            query = select(User).order_by(User.id)
            if q.strip():
                query = query.where(User.username.contains(q.strip()))
            rows = db.scalars(query).all()
            return {'code': 0, 'message': '获取成功', 'data': [user_repr(db, u) for u in rows]}

    @app.post('/api/users')
    def create_user(body: UserCreate, user=Depends(current_user)):
        with sessions() as db:
            require_permission(db, user.id, USER_MANAGE)
            if db.scalar(select(User).where(User.username == body.username)):
                return {'code': 1001, 'message': '用户名已存在', 'data': None}
            row = User(username=body.username, password_hash=hash_password(body.password))
            db.add(row)
            db.flush()
            player = db.scalar(select(Role).where(Role.code == 'player'))
            if player:
                db.add(UserRole(user_id=row.id, role_id=player.id, competition_id=0))
            db.commit()
            return {'code': 0, 'message': '创建成功', 'data': {'id': row.id, 'username': row.username}}

    @app.patch('/api/users/{user_id}/status')
    def set_user_status(user_id: int, body: StatusInput, user=Depends(current_user)):
        with sessions() as db:
            require_permission(db, user.id, USER_MANAGE)
            target = db.get(User, user_id)
            if not target:
                raise HTTPException(404, '用户不存在')
            if target.id == user.id and body.status == 'ban':
                raise HTTPException(409, '不能停用当前登录账号')
            target.status = body.status
            db.commit()
            return {
                'code': 0,
                'message': '已启用' if body.status == 'active' else '已停用',
                'data': {'id': target.id, 'username': target.username, 'status': target.status},
            }

    @app.post('/api/users/{user_id}/reset-password')
    def reset_password(user_id: int, body: PasswordResetInput, user=Depends(current_user)):
        with sessions() as db:
            require_permission(db, user.id, USER_MANAGE)
            target = db.get(User, user_id)
            if not target:
                raise HTTPException(404, '用户不存在')
            target.password_hash = hash_password(body.password)
            db.commit()
            return {'code': 0, 'message': '密码已重置', 'data': None}

    @app.delete('/api/users/{user_id}')
    def delete_user(user_id: int, user=Depends(current_user)):
        with sessions() as db:
            require_permission(db, user.id, USER_MANAGE)
            target = db.get(User, user_id)
            if not target:
                raise HTTPException(404, '用户不存在')
            if target.id == user.id:
                raise HTTPException(409, '不能删除当前登录账号')
            if target.username == 'admin':
                raise HTTPException(409, '不能删除内置 admin 账号')
            delete_user_data(db, target.id)
            db.commit()
            return {'code': 0, 'message': '用户已删除', 'data': None}

    @app.put('/api/users/{user_id}/roles')
    def save_user_roles(user_id: int, body: RolesInput, user=Depends(current_user)):
        with sessions() as db:
            require_permission(db, user.id, ROLE_MANAGE)
            target = db.get(User, user_id)
            if not target:
                raise HTTPException(404, '用户不存在')
            if target.username == 'admin':
                raise HTTPException(409, '初始管理员的角色固定')

            role_ids = sorted(set(body.role_ids))
            roles = list(db.scalars(select(Role).where(Role.id.in_(role_ids)))) if role_ids else []
            if len(roles) != len(role_ids):
                raise HTTPException(422, '包含不存在的角色')

            # 新角色带来的赛事管理权限若与本人已报名的比赛冲突，返回 409
            registered = _registered_contest_ids(db, target.id)
            if registered and roles:
                rows = db.execute(
                    select(Role.name, Permission.code)
                    .join(RolePermission, RolePermission.role_id == Role.id)
                    .join(Permission, Permission.id == RolePermission.permission_id)
                    .where(Role.id.in_(role_ids))
                ).all()
                for role_name, code in rows:
                    if code.startswith(COMPETITION_PREFIX):
                        try:
                            cid = int(code[len(COMPETITION_PREFIX):])
                        except ValueError:
                            continue
                        if cid in registered:
                            comp = db.get(Competition, cid)
                            title = comp.title if comp else cid
                            raise HTTPException(
                                409, f'该用户已报名「{title}」，不能再授予本场管理角色「{role_name}」')

            db.execute(delete(UserRole).where(UserRole.user_id == target.id, UserRole.competition_id == 0))
            for role in roles:
                db.add(UserRole(user_id=target.id, role_id=role.id, competition_id=0))
            db.commit()
            return {'code': 0, 'message': '保存成功', 'data': None}
