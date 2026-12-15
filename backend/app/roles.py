"""角色与权限接口（对齐第 14 周课件：新建角色勾选全平台权限 / 某场比赛管理权限，再分配给用户）。"""
import secrets

from fastapi import Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import delete, select

from app.models import Permission, Role, RolePermission
from app.rbac import (
    ROLE_MANAGE,
    ensure_competition_permissions,
    ensure_global_permissions,
    require_permission,
)


class RoleInput(BaseModel):
    name: str = Field(min_length=1, max_length=64)
    permission_ids: list[int] = Field(default_factory=list, max_length=200)


class RolePermissionsInput(BaseModel):
    permission_ids: list[int] = Field(default_factory=list, max_length=200)


def _role_repr(db, role: Role) -> dict:
    perms = list(db.scalars(
        select(Permission)
        .join(RolePermission, RolePermission.permission_id == Permission.id)
        .where(RolePermission.role_id == role.id)
        .order_by(Permission.id)
    ))
    return {
        'id': role.id,
        'code': role.code,
        'name': role.name,
        'permissions': [
            {'id': p.id, 'code': p.code, 'name': p.name, 'competition_id': p.competition_id}
            for p in perms
        ],
        'permission_ids': [p.id for p in perms],
    }


def _valid_permission_ids(db, raw_ids: list[int]) -> list[int]:
    ids = sorted(set(raw_ids))
    if not ids:
        return []
    found = list(db.scalars(select(Permission.id).where(Permission.id.in_(ids))))
    if len(found) != len(ids):
        raise HTTPException(422, '包含不存在的权限')
    return ids


def install(app, sessions, current_user):
    @app.get('/api/permissions')
    def list_permissions(user=Depends(current_user)):
        with sessions() as db:
            ensure_global_permissions(db)
            ensure_competition_permissions(db)
            db.commit()
            rows = list(db.scalars(select(Permission).order_by(Permission.id)).all())
            # 全平台权限排前，赛事级权限按比赛编号排后
            rows.sort(key=lambda p: (p.competition_id is not None, p.competition_id or 0, p.id))
            return {
                'code': 0,
                'message': '获取成功',
                'data': [{
                    'id': p.id, 'code': p.code, 'name': p.name,
                    'competition_id': p.competition_id,
                    'scope': 'competition' if p.competition_id is not None else 'global',
                } for p in rows],
            }

    @app.get('/api/roles')
    def list_roles(user=Depends(current_user)):
        with sessions() as db:
            rows = list(db.scalars(select(Role).order_by(Role.id)).all())
            return {'code': 0, 'message': '获取成功', 'data': [_role_repr(db, r) for r in rows]}

    @app.post('/api/roles')
    def create_role(body: RoleInput, user=Depends(current_user)):
        with sessions() as db:
            require_permission(db, user.id, ROLE_MANAGE)
            name = body.name.strip()
            if not name:
                raise HTTPException(422, '角色名称不能为空')
            permission_ids = _valid_permission_ids(db, body.permission_ids)
            code = f'role_{secrets.token_hex(3)}'
            while db.scalar(select(Role).where(Role.code == code)):
                code = f'role_{secrets.token_hex(3)}'
            role = Role(code=code, name=name)
            db.add(role)
            db.flush()
            for pid in permission_ids:
                db.add(RolePermission(role_id=role.id, permission_id=pid))
            db.commit()
            return {'code': 0, 'message': '创建成功', 'data': _role_repr(db, role)}

    @app.put('/api/roles/{role_id}/permissions')
    def save_role_permissions(role_id: int, body: RolePermissionsInput, user=Depends(current_user)):
        with sessions() as db:
            require_permission(db, user.id, ROLE_MANAGE)
            role = db.get(Role, role_id)
            if not role:
                raise HTTPException(404, '角色不存在')
            if role.code == 'admin':
                raise HTTPException(409, '管理员角色的权限固定')
            permission_ids = _valid_permission_ids(db, body.permission_ids)
            db.execute(delete(RolePermission).where(RolePermission.role_id == role.id))
            for pid in permission_ids:
                db.add(RolePermission(role_id=role.id, permission_id=pid))
            db.commit()
            return {'code': 0, 'message': '保存成功', 'data': _role_repr(db, role)}
