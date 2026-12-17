"""角色与权限接口回归测试（课件：新建角色、勾选权限、分配角色）。"""


def _perm_ids(admin_client):
    r = admin_client.get('/api/permissions')
    assert r.status_code == 200
    return {p['code']: p['id'] for p in r.json()['data']}


def test_permissions_include_global_and_competition(admin_client, make_contest):
    cid = make_contest()['id']
    perms = _perm_ids(admin_client)
    assert 'user:manage' in perms and 'role:manage' in perms
    assert f'competition:manage:{cid}' in perms


def test_account_admin_can_create_user_but_cannot_manage_roles(admin_client, app):
    from fastapi.testclient import TestClient
    perms = _perm_ids(admin_client)
    r = admin_client.post('/api/roles', json={'name': '账号管理员', 'permission_ids': [perms['user:manage']]})
    assert r.status_code == 200
    role = r.json()['data']
    assert [p['code'] for p in role['permissions']] == ['user:manage']

    admin_client.post('/api/users', json={'username': 'office-demo', 'password': 'password123'})
    uid = next(u['id'] for u in admin_client.get('/api/users').json()['data'] if u['username'] == 'office-demo')
    r = admin_client.put(f'/api/users/{uid}/roles', json={'role_ids': [role['id']]})
    assert r.status_code == 200

    c = TestClient(app)
    assert c.post('/api/auth/login', json={'username': 'office-demo', 'password': 'password123'}).status_code == 200
    # 可以查看、创建用户
    assert c.get('/api/users').status_code == 200
    r = c.post('/api/users', json={'username': 'created-by-office', 'password': 'password123'})
    assert r.status_code == 200 and r.json()['code'] == 0
    # 角色页只能查看
    assert c.get('/api/roles').status_code == 200
    r = c.post('/api/roles', json={'name': '越权角色', 'permission_ids': []})
    assert r.status_code == 403


def test_admin_roles_are_fixed(admin_client):
    admin_user = next(u for u in admin_client.get('/api/users').json()['data'] if u['username'] == 'admin')
    r = admin_client.put(f"/api/users/{admin_user['id']}/roles", json={'role_ids': []})
    assert r.status_code == 409


def test_admin_delete_custom_role_cleans_assignments(admin_client):
    perms = _perm_ids(admin_client)
    role = admin_client.post('/api/roles', json={'name': '临时角色', 'permission_ids': [perms['user:manage']]}).json()['data']
    admin_client.post('/api/users', json={'username': 'tempuser', 'password': 'password123'})
    uid = next(u['id'] for u in admin_client.get('/api/users').json()['data'] if u['username'] == 'tempuser')
    assert admin_client.put(f'/api/users/{uid}/roles', json={'role_ids': [role['id']]}).status_code == 200

    r = admin_client.delete(f"/api/roles/{role['id']}")
    assert r.status_code == 200
    assert r.json()['code'] == 0
    assert r.json()['message'] == '角色已删除'

    assert all(x['id'] != role['id'] for x in admin_client.get('/api/roles').json()['data'])
    user = next(u for u in admin_client.get('/api/users').json()['data'] if u['username'] == 'tempuser')
    assert user['role_ids'] == []
    # 再删一次：角色已不存在 → 404
    assert admin_client.delete(f"/api/roles/{role['id']}").status_code == 404


def test_builtin_roles_cannot_be_deleted(admin_client, app):
    from app.seed import seed
    seed(app.state.sessions)
    roles = {r['code']: r['id'] for r in admin_client.get('/api/roles').json()['data']}
    assert admin_client.delete(f"/api/roles/{roles['admin']}").status_code == 409
    assert admin_client.delete(f"/api/roles/{roles['player']}").status_code == 409


def test_delete_role_requires_role_manage(admin_client, app):
    from fastapi.testclient import TestClient
    perms = _perm_ids(admin_client)
    role = admin_client.post('/api/roles', json={'name': '账号管理员2', 'permission_ids': [perms['user:manage']]}).json()['data']
    admin_client.post('/api/users', json={'username': 'office2', 'password': 'password123'})
    uid = next(u['id'] for u in admin_client.get('/api/users').json()['data'] if u['username'] == 'office2')
    assert admin_client.put(f'/api/users/{uid}/roles', json={'role_ids': [role['id']]}).status_code == 200

    c = TestClient(app)
    assert c.post('/api/auth/login', json={'username': 'office2', 'password': 'password123'}).status_code == 200
    assert c.delete(f"/api/roles/{role['id']}").status_code == 403
