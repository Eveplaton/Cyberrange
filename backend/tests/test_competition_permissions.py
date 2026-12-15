"""赛事级权限回归测试（课件：小A 在两场比赛里的身份）。"""
from fastapi.testclient import TestClient


def _perm_ids(admin_client):
    r = admin_client.get('/api/permissions')
    assert r.status_code == 200
    return {p['code']: p['id'] for p in r.json()['data']}


def _create_user(admin_client, username, password='password123'):
    r = admin_client.post('/api/users', json={'username': username, 'password': password})
    assert r.status_code == 200 and r.json()['code'] == 0, r.text
    return r.json()['data']['id']


def _login(app, username, password='password123'):
    c = TestClient(app)
    r = c.post('/api/auth/login', json={'username': username, 'password': password})
    assert r.status_code == 200, r.text
    return c


def _create_role(admin_client, name, permission_ids):
    r = admin_client.post('/api/roles', json={'name': name, 'permission_ids': permission_ids})
    assert r.status_code == 200, r.text
    return r.json()['data']['id']


def test_referee_in_one_contest_player_in_another(admin_client, app, make_contest):
    fresh = make_contest(title='新生赛')
    school = make_contest(title='校赛')
    perms = _perm_ids(admin_client)

    role_id = _create_role(admin_client, '新生赛裁判', [perms[f"competition:manage:{fresh['id']}"]])
    lin_id = _create_user(admin_client, 'lin')
    assert admin_client.put(f'/api/users/{lin_id}/roles', json={'role_ids': [role_id]}).status_code == 200

    lin = _login(app, 'lin')

    lst = {c['id']: c for c in lin.get('/api/contests').json()}
    assert lst[fresh['id']]['can_manage'] is True
    assert lst[school['id']]['can_manage'] is False

    # 本场名单：新生赛可看，校赛 403
    assert lin.get(f"/api/contests/{fresh['id']}/participants").status_code == 200
    assert lin.get(f"/api/contests/{school['id']}/participants").status_code == 403

    # 裁判不能报名本场
    assert lin.post(f"/api/contests/{fresh['id']}/register").status_code == 409

    # 可以报名校赛并进入参赛区
    assert lin.post(f"/api/contests/{school['id']}/register").status_code == 201
    assert lin.get(f"/api/contests/{school['id']}/play").status_code == 200
    # 没报名的比赛不能进参赛区
    assert lin.get(f"/api/contests/{fresh['id']}/play").status_code == 403

    # 管理员在本场名单里能看到 lin
    data = admin_client.get(f"/api/contests/{school['id']}/participants").json()['data']
    assert any(u['username'] == 'lin' for u in data)


def test_role_assignment_conflicts_with_registration(admin_client, app, make_contest):
    fresh = make_contest(title='新生赛2')
    perms = _perm_ids(admin_client)
    role_id = _create_role(admin_client, '新生赛裁判2', [perms[f"competition:manage:{fresh['id']}"]])

    bob_id = _create_user(admin_client, 'bob')
    bob = _login(app, 'bob')
    assert bob.post(f"/api/contests/{fresh['id']}/register").status_code == 201

    r = admin_client.put(f'/api/users/{bob_id}/roles', json={'role_ids': [role_id]})
    assert r.status_code == 409


def test_participants_requires_contest_exist(admin_client):
    assert admin_client.get('/api/contests/9999/participants').status_code == 404
