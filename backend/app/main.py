from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.orm import sessionmaker
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.db import Base, make_engine, migrate


def create_app(database_url: str, session_key: str) -> FastAPI:  # 应用工厂：建表、注册统一异常处理器与各模块路由
    if not session_key:
        raise ValueError('A session key is required')
    engine = make_engine(database_url)
    from app import models  # noqa: F401
    Base.metadata.create_all(engine)
    migrate(engine)
    sessions = sessionmaker(engine, expire_on_commit=False)

    app = FastAPI(title='Cyber Range', version='0.1.0')
    app.state.sessions = sessions
    app.state.session_key = session_key

    # 统一错误响应为业务码风格：{code, message, data:null}
    @app.exception_handler(StarletteHTTPException)
    async def _http_exception_handler(request, exc: StarletteHTTPException):  # 把 HTTPException 统一成 {code, message, data:null}
        return JSONResponse(status_code=exc.status_code, content={
            'code': exc.status_code, 'message': str(exc.detail), 'data': None,
        })

    @app.exception_handler(RequestValidationError)
    async def _validation_exception_handler(request, exc: RequestValidationError):  # 参数校验失败统一返回 422 业务码格式
        return JSONResponse(status_code=422, content={
            'code': 422, 'message': '请求参数不符合要求', 'data': None,
        })

    from app.deps import current_user
    from app import auth, contests, roles, users
    auth.install(app, sessions, current_user)
    contests.install(app, sessions, current_user)
    users.install(app, sessions, current_user)
    roles.install(app, sessions, current_user)

    @app.get('/api/health')
    def health():  # 健康检查：GET /api/health
        return {'status': 'ok'}

    return app
