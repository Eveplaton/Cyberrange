"""比赛、报名与组队回归测试。"""
from fastapi.testclient import TestClient


def _register(client, username, password='password123'):
    r = client.post('/api/auth/register', json={'username': username, 'password': password})
    if r.status_code == 201:
        client.post('/api/auth/login', json={'username': username, 'password': password})
    return r


def test_create_and_list_contests(admin_client, client, make_contest):
    cid = make_contest()['id']
    _register(client, 'player1')
    r = client.post('/api/contests', json={'title': 'x', 'mode': 'individual',
                                           'start_at': 1, 'end_at': 2})
    assert r.status_code == 403
    r = client.get('/api/contests')
    assert r.status_code == 200
    assert any(c['id'] == cid for c in r.json())


def test_individual_register_creates_solo_team(admin_client, client, make_contest):
    cid = make_contest()['id']
    _register(client, 'alice')
    assert client.post(f'/api/contests/{cid}/register').status_code == 201
    p = client.get(f'/api/contests/{cid}/participation').json()
    assert p['team']['name'] == 'alice'


def test_duplicate_register_409(admin_client, client, make_contest):
    cid = make_contest()['id']
    _register(client, 'bob')
    assert client.post(f'/api/contests/{cid}/register').status_code == 201
    assert client.post(f'/api/contests/{cid}/register').status_code == 409


def test_team_contest_create_join(admin_client, client, app, make_contest):
    cid = make_contest(mode='team')['id']
    _register(client, 'captain')
    r = client.post(f'/api/contests/{cid}/teams', json={'name': '星之队'})
    assert r.status_code == 201
    code = r.json()['invite_code']

    member = TestClient(app)
    _register(member, 'member')
    r2 = member.post(f'/api/contests/{cid}/teams/join', json={'code': code})
    assert r2.status_code == 200

    p1 = client.get(f'/api/contests/{cid}/participation').json()
    p2 = member.get(f'/api/contests/{cid}/participation').json()
    assert p1['team']['id'] == p2['team']['id']
    assert p1['team']['name'] == '星之队'


def test_join_invalid_code_404(admin_client, client, make_contest):
    cid = make_contest(mode='team')['id']
    _register(client, 'dave')
    r = client.post(f'/api/contests/{cid}/teams/join', json={'code': 'nonexistent-code-1234567890'})
    assert r.status_code == 404


def test_admin_publish_contest_sets_running(admin_client, make_contest):
    cid = make_contest()['id']
    r = admin_client.post(f'/api/contests/{cid}/publish')
    assert r.status_code == 200
    info = admin_client.get(f'/api/contests/{cid}').json()
    assert info['status'] == 'running'


def test_admin_delete_contest(admin_client, make_contest):
    cid = make_contest()['id']
    r = admin_client.delete(f'/api/contests/{cid}')
    assert r.status_code == 204
    assert admin_client.get(f'/api/contests/{cid}').status_code == 404
