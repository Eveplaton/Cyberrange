"""赛事、报名、参赛区与本场名单回归测试。"""
from fastapi.testclient import TestClient


def _login(app, username, password='password123'):
    c = TestClient(app)
    r = c.post('/api/auth/login', json={'username': username, 'password': password})
    assert r.status_code == 200, r.text
    return c


def _register_user(client, username, password='password123'):
    r = client.post('/api/auth/register', json={'username': username, 'password': password})
    assert r.status_code == 201, r.text
    return client.post('/api/auth/login', json={'username': username, 'password': password})


def test_contests_require_login(client, make_contest):
    make_contest()
    assert client.get('/api/contests').status_code == 401
    assert client.get('/api/contests/1').status_code == 401


def test_list_and_get_contest(client, make_contest):
    cid = make_contest(title='新生赛')['id']
    _register_user(client, 'alice')
    contests = client.get('/api/contests').json()
    assert any(c['id'] == cid and c['title'] == '新生赛' and c['can_manage'] is False for c in contests)
    detail = client.get(f'/api/contests/{cid}')
    assert detail.status_code == 200
    assert detail.json()['can_manage'] is False


def test_register_and_enter_play(client, make_contest):
    cid = make_contest()['id']
    _register_user(client, 'alice')
    assert client.get(f'/api/contests/{cid}/participation').json()['registered'] is False

    r = client.post(f'/api/contests/{cid}/register')
    assert r.status_code == 201
    assert client.get(f'/api/contests/{cid}/participation').json()['registered'] is True

    # 重复报名 409
    assert client.post(f'/api/contests/{cid}/register').status_code == 409
    # 已报名可进入参赛区
    assert client.get(f'/api/contests/{cid}/play').status_code == 200


def test_unregistered_cannot_enter_play(client, make_contest):
    cid = make_contest()['id']
    _register_user(client, 'bob')
    r = client.get(f'/api/contests/{cid}/play')
    assert r.status_code == 403
    assert r.json()['message'] == '只有已报名的本场选手可以进入参赛区'


def test_registration_closed_after_start(client, make_contest):
    cid = make_contest(start_offset=-100, end_offset=3600)['id']
    _register_user(client, 'carol')
    r = client.post(f'/api/contests/{cid}/register')
    assert r.status_code == 409
    assert r.json()['message'] == '报名已截止'


def test_participants_need_management_permission(client, admin_client, make_contest):
    cid = make_contest()['id']
    _register_user(client, 'dave')
    assert client.post(f'/api/contests/{cid}/register').status_code == 201

    assert client.get(f'/api/contests/{cid}/participants').status_code == 403
    data = admin_client.get(f'/api/contests/{cid}/participants').json()['data']
    assert [p['username'] for p in data] == ['dave']


def test_contest_not_found(client):
    _register_user(client, 'erin')
    r = client.get('/api/contests/99999')
    assert r.status_code == 404
    assert r.json()['message'] == '比赛不存在'
    assert client.get('/api/contests/99999/participants').status_code == 404
