"""seed 脚本幂等性回归测试。"""
from sqlalchemy import select

from app.models import Challenge, Competition, User


def test_seed_is_idempotent(app):
    from app.seed import seed
    seed(app.state.session_key, app.state.sessions)
    seed(app.state.session_key, app.state.sessions)

    with app.state.sessions() as db:
        assert len(list(db.scalars(select(User).where(User.username == 'admin')))) == 1
        assert len(list(db.scalars(select(Competition)))) == 1
        assert len(list(db.scalars(select(Challenge)))) == 3
