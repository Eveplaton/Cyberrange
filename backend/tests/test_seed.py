"""seed 脚本幂等性回归测试。"""
from sqlalchemy import select

from app.models import Competition, Permission, Role, RolePermission, User
from app.rbac import CONTEST_MANAGE, ROLE_MANAGE, USER_MANAGE


def test_seed_is_idempotent(app):
    from app.seed import seed
    seed(app.state.sessions)
    seed(app.state.sessions)

    with app.state.sessions() as db:
        assert len(list(db.scalars(select(User).where(User.username == 'admin')))) == 1
        contests = list(db.scalars(select(Competition).order_by(Competition.id)))
        assert {c.title for c in contests} == {'新生赛', '校赛'}

        # 全平台权限齐全并绑定给 admin 角色
        admin_role = db.scalar(select(Role).where(Role.code == 'admin'))
        codes = set(db.scalars(
            select(Permission.code)
            .join(RolePermission, RolePermission.permission_id == Permission.id)
            .where(RolePermission.role_id == admin_role.id)
        ))
        assert {USER_MANAGE, ROLE_MANAGE, CONTEST_MANAGE} <= codes

        # 每场比赛都有对应的本场管理权限
        all_permission_codes = set(db.scalars(select(Permission.code)))
        for contest in contests:
            assert f'competition:manage:{contest.id}' in all_permission_codes
