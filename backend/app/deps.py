from fastapi import Depends, HTTPException, Request
from sqlalchemy import select

from app.models import Role, User, UserRole
from app.security import decode_token


def current_user(request: Request) -> User:
    token = request.cookies.get('cyber_token', '')
    if not token:
        auth_header = request.headers.get('Authorization', '')
        if auth_header.lower().startswith('bearer '):
            token = auth_header[7:].strip()
    user_id = decode_token(token, request.app.state.session_key)
    if user_id is None:
        raise HTTPException(401, '登录已失效')
    sessions = request.app.state.sessions
    with sessions() as db:
        user = db.get(User, user_id)
        if not user or user.status == 'ban':
            raise HTTPException(401, '账号不可用')
        return user


def require_role(*roles: str):
    def dependency(request: Request, user: User = Depends(current_user)) -> User:
        sessions = request.app.state.sessions
        with sessions() as db:
            found = db.scalar(
                select(UserRole.user_id)
                .join(Role, Role.id == UserRole.role_id)
                .where(
                    UserRole.user_id == user.id,
                    UserRole.competition_id == 0,
                    Role.code.in_(roles),
                )
            )
            if not found:
                raise HTTPException(403, '无权限')
        return user
    return dependency
