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
