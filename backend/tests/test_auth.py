"""认证（注册/登录/me/登出）回归测试。"""


def _register(client, username, password='password123'):
    return client.post('/api/auth/register', json={'username': username, 'password': password})


def test_register_and_me(client):
    r = _register(client, 'alice')
    assert r.status_code == 201
    me = client.get('/api/auth/me')
    assert me.status_code == 200
    body = me.json()
    assert body['username'] == 'alice'
    assert body['role'] == 'player'


def test_register_duplicate_409(client):
    assert _register(client, 'bob').status_code == 201
    assert _register(client, 'bob').status_code == 409


def test_login_success_sets_cookie(client):
    _register(client, 'carol')
    r = client.post('/api/auth/login', json={'username': 'carol', 'password': 'password123'})
    assert r.status_code == 200
    assert 'cyber_token' in r.cookies


def test_login_wrong_password_401(client):
    _register(client, 'dave')
    r = client.post('/api/auth/login', json={'username': 'dave', 'password': 'wrong-password'})
    assert r.status_code == 401


def test_logout_clears_session(client):
    _register(client, 'erin')
    client.post('/api/auth/login', json={'username': 'erin', 'password': 'password123'})
    assert client.get('/api/auth/me').status_code == 200
    r = client.post('/api/auth/logout')
    assert r.status_code == 204
    assert client.get('/api/auth/me').status_code == 401


def test_login_banned_user_message(admin_client, app):
    from fastapi.testclient import TestClient
    admin_client.post('/api/users', json={'username': 'lin', 'password': 'password123'})
    uid = next(u['id'] for u in admin_client.get('/api/users').json()['data'] if u['username'] == 'lin')
    admin_client.patch(f'/api/users/{uid}/status', json={'status': 'ban'})
    c = TestClient(app)
    r = c.post('/api/auth/login', json={'username': 'lin', 'password': 'password123'})
    assert r.status_code == 401
    assert r.json()['message'] == '账号或密码有误，或账号已停用'


def test_unknown_user_login_401(app):
    from fastapi.testclient import TestClient
    c = TestClient(app)
    r = c.post('/api/auth/login', json={'username': 'nobody', 'password': 'password123'})
    assert r.status_code == 401
    body = r.json()
    assert body['code'] == 401
    assert body['message'] == '账号或密码有误，或账号已停用'
    assert body['data'] is None


def test_error_response_has_business_code(client):
    _register(client, 'player2')
    r = client.get('/api/contests/99999')
    assert r.status_code == 404
    body = r.json()
    assert body['code'] == 404
    assert body['message'] == '比赛不存在'
    assert body['data'] is None


def test_forgot_password_self_reset(app):
    from fastapi.testclient import TestClient
    c = TestClient(app)
    c.post('/api/auth/register', json={'username': 'lin2', 'password': 'oldpass123'})
    r = c.post('/api/auth/forgot-password', json={'username': 'lin2', 'new_password': 'newpass123'})
    assert r.status_code == 200 and r.json()['code'] == 0
    c2 = TestClient(app)
    assert c2.post('/api/auth/login', json={'username': 'lin2', 'password': 'oldpass123'}).status_code == 401
    assert c2.post('/api/auth/login', json={'username': 'lin2', 'password': 'newpass123'}).status_code == 200


def test_me_includes_permissions(admin_client):
    me = admin_client.get('/api/auth/me').json()
    assert 'user:manage' in me['permissions']
    assert 'role:manage' in me['permissions']
