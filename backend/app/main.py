from fastapi import FastAPI
from sqlalchemy.orm import sessionmaker

from app.config import settings
from app.db import Base, make_engine, migrate


def create_app(database_url: str, session_key: str) -> FastAPI:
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
    app.state.upload_dir = settings.upload_dir

    from app.deps import current_user
    from app import auth, challenges, contests, roles, scoring, users
    auth.install(app, sessions, current_user)
    contests.install(app, sessions, current_user)
    challenges.install(app, sessions, current_user, session_key)
    scoring.install(app, sessions, current_user, session_key)
    users.install(app, sessions, current_user)
    roles.install(app, sessions, current_user)

    @app.get('/api/health')
    def health():
        return {'status': 'ok'}

    return app
