from fastapi import Depends, HTTPException, Response
from sqlalchemy import select

from app.models import Role, User, UserRole
from app.rbac import user_permission_codes
from app.schemas import Credentials
from app.security import create_token, hash_password, verify_password

_ROLE_ORDER = {'admin': 0, 'player': 1}
_LOGIN_ERROR = '账号或密码有误，或账号已停用'


def role_of(db, user_id: int) -> str:  # 取全局主角色 code（admin > player；user_roles.competition_id=0）
    codes = list(db.scalars(
        select(Role.code)
        .join(UserRole, UserRole.role_id == Role.id)
        .where(UserRole.user_id == user_id, UserRole.competition_id == 0)
    ))
    if not codes:
        return 'player'
    return min(codes, key=lambda c: _ROLE_ORDER.get(c, 99))


def install(app, sessions, current_user):
    @app.post('/api/auth/register', status_code=201)
    def register(data: Credentials):  # 注册：重名 409；建账号并给 player 角色（不自动登录）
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
            return {'id': user.id, 'username': user.username, 'role': 'player', 'message': '注册成功，请登录'}

    @app.post('/api/auth/login')
    @app.post('/api/login')
    def login(data: Credentials, response: Response):  # 登录：校验密码与状态，签发 JWT 并写入 httpOnly Cookie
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
    def me(user=Depends(current_user)):  # 当前登录用户信息与权限清单
        with sessions() as db:
            return {
                'id': user.id,
                'username': user.username,
                'role': role_of(db, user.id),
                'permissions': sorted(user_permission_codes(db, user.id)),
            }

    @app.post('/api/auth/logout', status_code=204)
    @app.post('/api/logout', status_code=204)
    def logout(response: Response):  # 退出登录：删除 cyber_token Cookie
        response.delete_cookie('cyber_token')
