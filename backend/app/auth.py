from fastapi import Depends, HTTPException, Response
from pydantic import BaseModel, Field
from sqlalchemy import select

from app.config import settings
from app.models import Role, User, UserRole
from app.rbac import user_permission_codes
from app.schemas import Credentials
from app.security import create_token, hash_password, verify_password

_ROLE_ORDER = {'admin': 0, 'operator': 1, 'player': 2}
_LOGIN_ERROR = '账号或密码有误，或账号已停用'


def role_of(db, user_id: int) -> str:
    codes = list(db.scalars(
        select(Role.code)
        .join(UserRole, UserRole.role_id == Role.id)
        .where(UserRole.user_id == user_id, UserRole.competition_id == 0)
    ))
    if not codes:
        return 'player'
    return min(codes, key=lambda c: _ROLE_ORDER.get(c, 99))


class ForgotPasswordInput(BaseModel):
    username: str = Field(min_length=3, max_length=64)
    new_password: str = Field(min_length=8, max_length=128)


def install(app, sessions, current_user):
    @app.post('/api/auth/register', status_code=201)
    def register(data: Credentials, response: Response):
        with sessions() as db:
            if db.scalar(select(User).where(User.username == data.username)):
                raise HTTPException(409, '账号已存在')
            user = User(username=data.username, password_hash=hash_password(data.password))
            db.add(user)
            db.flush()
            role = db.scalar(select(Role).where(Role.code == 'player'))
            if role:
                db.add(UserRole(user_id=user.id, role_id=role.id, competition_id=0))
            db.commit()
            token = create_token(user.id, app.state.session_key)
            response.set_cookie('cyber_token', token, httponly=True, samesite='lax', max_age=28800)
            return {'id': user.id, 'username': user.username, 'role': 'player'}

    @app.post('/api/auth/login')
    @app.post('/api/login')
    def login(data: Credentials, response: Response):
        with sessions() as db:
            user = db.scalar(select(User).where(User.username == data.username))
            if not user:
                hash_password(data.password)  # 查不到账号也补做一次哈希，拉平耗时（防时序）
                raise HTTPException(401, _LOGIN_ERROR)
            if not verify_password(data.password, user.password_hash) or user.status != 'active':
                raise HTTPException(401, _LOGIN_ERROR)
            token = create_token(user.id, app.state.session_key)
            response.set_cookie('cyber_token', token, httponly=True, samesite='lax', max_age=28800)
            return {'username': user.username, 'role': role_of(db, user.id), 'token': token}

    @app.get('/api/auth/me')
    def me(user=Depends(current_user)):
        with sessions() as db:
            return {
                'id': user.id,
                'username': user.username,
                'role': role_of(db, user.id),
                'permissions': sorted(user_permission_codes(db, user.id)),
            }

    @app.post('/api/auth/logout', status_code=204)
    @app.post('/api/logout', status_code=204)
    def logout(response: Response):
        response.delete_cookie('cyber_token')

    @app.post('/api/auth/forgot-password')
    def forgot_password(data: ForgotPasswordInput):
        if not settings.allow_self_reset:
            raise HTTPException(403, '未开启自助重置，请联系管理员')
        with sessions() as db:
            user = db.scalar(select(User).where(User.username == data.username))
            if not user:
                return {'code': 1002, 'message': '用户不存在', 'data': None}
            user.password_hash = hash_password(data.new_password)
            db.commit()
            return {'code': 0, 'message': '密码已重置，请用新密码登录', 'data': None}
