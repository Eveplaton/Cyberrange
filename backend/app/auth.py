from fastapi import Depends, HTTPException, Response
from sqlalchemy import select

from app.models import Role, User, UserRole
from app.schemas import Credentials
from app.security import create_token, hash_password, verify_password

_ROLE_ORDER = {'admin': 0, 'operator': 1, 'player': 2}


def role_of(db, user_id: int) -> str:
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
    def login(data: Credentials, response: Response):
        with sessions() as db:
            user = db.scalar(select(User).where(User.username == data.username))
            if not user or not verify_password(data.password, user.password_hash):
                raise HTTPException(401, '账号或密码错误')
            if user.status == 'ban':
                raise HTTPException(403, '账号已被封禁')
            token = create_token(user.id, app.state.session_key)
            response.set_cookie('cyber_token', token, httponly=True, samesite='lax', max_age=28800)
            return {'username': user.username, 'role': role_of(db, user.id)}

    @app.get('/api/auth/me')
    def me(user=Depends(current_user)):
        with sessions() as db:
            return {'id': user.id, 'username': user.username, 'role': role_of(db, user.id)}

    @app.post('/api/auth/logout', status_code=204)
    def logout(response: Response):
        response.delete_cookie('cyber_token')
