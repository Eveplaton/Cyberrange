from fastapi import HTTPException, Request
from sqlalchemy import select

from app.models import User
from app.security import decode_token


def current_user(request: Request) -> User:  # 从 Cookie 或 Bearer 取 JWT 并查出当前用户，失效/停用抛 401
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
