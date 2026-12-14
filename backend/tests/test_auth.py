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
