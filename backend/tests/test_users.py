"""用户管理接口回归测试（对齐第 14 周课件：/api/users 等）。"""


def _register(client, username, password='password123'):
    r = client.post('/api/auth/register', json={'username': username, 'password': password})
    if r.status_code == 201:
        client.post('/api/auth/login', json={'username': username, 'password': password})
    return r


def test_admin_create_user_and_duplicate(admin_client):
    r = admin_client.post('/api/users', json={'username': 'lin', 'password': 'password123'})
    assert r.status_code == 200
    body = r.json()
    assert body['code'] == 0
    assert body['message'] == '创建成功'
    assert body['data']['username'] == 'lin'

    r2 = admin_client.post('/api/users', json={'username': 'lin', 'password': 'password123'})
    assert r2.status_code == 200
    body2 = r2.json()
    assert body2['code'] == 1001
    assert body2['message'] == '用户名已存在'
    assert body2['data'] is None


def test_created_user_can_login(admin_client, app):
    from fastapi.testclient import TestClient
    admin_client.post('/api/users', json={'username': 'office-demo', 'password': 'password123'})
    c = TestClient(app)
    r = c.post('/api/auth/login', json={'username': 'office-demo', 'password': 'password123'})
    assert r.status_code == 200


def test_list_and_search_users(admin_client):
    admin_client.post('/api/users', json={'username': 'lin', 'password': 'password123'})
    admin_client.post('/api/users', json={'username': 'office-demo', 'password': 'password123'})
    r = admin_client.get('/api/users')
    assert r.status_code == 200
    names = [u['username'] for u in r.json()['data']]
    assert 'lin' in names and 'office-demo' in names

    r2 = admin_client.get('/api/users', params={'q': 'lin'})
    names2 = [u['username'] for u in r2.json()['data']]
    assert 'lin' in names2 and 'office-demo' not in names2


def test_ban_then_enable_user(admin_client, app):
    from fastapi.testclient import TestClient
    admin_client.post('/api/users', json={'username': 'lin', 'password': 'password123'})
    uid = next(u['id'] for u in admin_client.get('/api/users').json()['data'] if u['username'] == 'lin')

    r = admin_client.patch(f'/api/users/{uid}/status', json={'status': 'ban'})
    assert r.status_code == 200
    c = TestClient(app)
    assert c.post('/api/auth/login', json={'username': 'lin', 'password': 'password123'}).status_code != 200

    admin_client.patch(f'/api/users/{uid}/status', json={'status': 'active'})
    assert c.post('/api/auth/login', json={'username': 'lin', 'password': 'password123'}).status_code == 200


def test_reset_password(admin_client, app):
    from fastapi.testclient import TestClient
    admin_client.post('/api/users', json={'username': 'lin', 'password': 'password123'})
    uid = next(u['id'] for u in admin_client.get('/api/users').json()['data'] if u['username'] == 'lin')

    r = admin_client.post(f'/api/users/{uid}/reset-password', json={'password': 'newpass123'})
    assert r.status_code == 200
    assert r.json()['code'] == 0

    c = TestClient(app)
    assert c.post('/api/auth/login', json={'username': 'lin', 'password': 'password123'}).status_code == 401
    assert c.post('/api/auth/login', json={'username': 'lin', 'password': 'newpass123'}).status_code == 200


def test_user_manage_requires_permission(admin_client, client):
    _register(client, 'player1')
    assert client.get('/api/users').status_code == 403
    assert client.post('/api/users', json={'username': 'newplayer', 'password': 'password123'}).status_code == 403


def test_normal_user_cannot_reset_others_password(admin_client, client):
    _register(client, 'player3')
    r = client.post('/api/users/1/reset-password', json={'password': 'newpass123'})
    assert r.status_code == 403


def test_admin_delete_user(admin_client):
    admin_client.post('/api/users', json={'username': 'todelete', 'password': 'password123'})
    uid = next(u['id'] for u in admin_client.get('/api/users').json()['data'] if u['username'] == 'todelete')

    r = admin_client.delete(f'/api/users/{uid}')
    assert r.status_code == 200
    assert r.json()['code'] == 0
    assert r.json()['message'] == '用户已删除'

    names = [u['username'] for u in admin_client.get('/api/users').json()['data']]
    assert 'todelete' not in names
    assert admin_client.delete(f'/api/users/{uid}').status_code == 404


def test_cannot_delete_self_or_builtin_admin(admin_client):
    me = admin_client.get('/api/auth/me').json()
    assert admin_client.delete(f"/api/users/{me['id']}").status_code == 409

    admin = next(u for u in admin_client.get('/api/users').json()['data'] if u['username'] == 'admin')
    assert admin_client.delete(f"/api/users/{admin['id']}").status_code == 409


def test_normal_user_cannot_delete_users(admin_client, client):
    _register(client, 'player4')
    assert client.delete('/api/users/1').status_code == 403


def test_delete_user_cleans_team_registration(admin_client, client, make_contest):
    cid = make_contest()['id']
    _register(client, 'killme')
    assert client.post(f'/api/contests/{cid}/register').status_code == 201

    uid = next(u['id'] for u in admin_client.get('/api/users').json()['data'] if u['username'] == 'killme')
    assert admin_client.delete(f'/api/users/{uid}').status_code == 200

    # 报名记录（队伍/成员）一起清掉：本场名单不再出现该用户
    data = admin_client.get(f'/api/contests/{cid}/participants').json()['data']
    assert [p['username'] for p in data if p['username'] == 'killme'] == []

    # 列表里也查不到该用户
    assert admin_client.get('/api/users', params={'q': 'killme'}).json()['data'] == []
