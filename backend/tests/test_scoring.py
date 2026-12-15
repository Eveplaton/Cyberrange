"""提交与排行榜回归测试。"""
import time

from fastapi.testclient import TestClient


def _register(client, username, password='password123'):
    r = client.post('/api/auth/register', json={'username': username, 'password': password})
    if r.status_code == 201:
        client.post('/api/auth/login', json={'username': username, 'password': password})
    return r


def _published_challenge(admin_client, cid, flag='flag{hello}', points=100):
    r = admin_client.post(f'/api/contests/{cid}/challenges', json={
        'title': '签到', 'category': 'Web', 'difficulty': 'easy',
        'description': '', 'points': points, 'flag': flag, 'kind': 'attachment',
    })
    assert r.status_code == 201, r.text
    ch = r.json()
    admin_client.post(f"/api/contests/{cid}/challenges/{ch['id']}/publish")
    return ch


def _start_contest(app, cid):
    from app.models import Competition
    with app.state.sessions() as db:
        c = db.get(Competition, cid)
        c.status = 'running'
        c.start_at = int(time.time()) - 3600
        c.end_at = int(time.time()) + 86400
        db.commit()


def _submit(client, cid, ch, flag):
    return client.post(f"/api/contests/{cid}/challenges/{ch['id']}/submit", json={'flag': flag})


def test_correct_submit_scores(admin_client, client, app, make_contest):
    cid = make_contest()['id']
    ch = _published_challenge(admin_client, cid)
    _register(client, 'alice')
    client.post(f'/api/contests/{cid}/register')
    _start_contest(app, cid)

    r = _submit(client, cid, ch, 'flag{hello}')
    assert r.status_code == 200
    assert r.json()['status'] == 'correct'
    assert r.json()['points'] == 100

    board = client.get(f'/api/contests/{cid}/scoreboard').json()
    assert board[0]['score'] == 100
    assert board[0]['name'] == 'alice'


def test_incorrect_submit_no_score(admin_client, client, app, make_contest):
    cid = make_contest()['id']
    ch = _published_challenge(admin_client, cid)
    _register(client, 'alice')
    client.post(f'/api/contests/{cid}/register')
    _start_contest(app, cid)

    r = _submit(client, cid, ch, 'flag{wrong}')
    assert r.json()['status'] == 'incorrect'
    assert r.json()['points'] == 0
    board = client.get(f'/api/contests/{cid}/scoreboard').json()
    assert board[0]['score'] == 0


def test_duplicate_solve_not_double_scored(admin_client, client, app, make_contest):
    cid = make_contest()['id']
    ch = _published_challenge(admin_client, cid)
    _register(client, 'alice')
    client.post(f'/api/contests/{cid}/register')
    _start_contest(app, cid)

    assert _submit(client, cid, ch, 'flag{hello}').json()['status'] == 'correct'
    r = _submit(client, cid, ch, 'flag{hello}')
    assert r.json()['status'] == 'already_solved'
    board = client.get(f'/api/contests/{cid}/scoreboard').json()
    assert board[0]['score'] == 100


def test_submit_before_start_409(admin_client, client, app, make_contest):
    cid = make_contest()['id']
    ch = _published_challenge(admin_client, cid)
    _register(client, 'bob')
    client.post(f'/api/contests/{cid}/register')
    # 不 _start_contest，比赛仍是 draft / 未开始
    r = _submit(client, cid, ch, 'flag{hello}')
    assert r.status_code == 409


def test_team_isolation(admin_client, client, app, make_contest):
    cid = make_contest(mode='team')['id']
    ch = _published_challenge(admin_client, cid)
    _register(client, 'captainA')
    client.post(f'/api/contests/{cid}/teams', json={'name': 'A队'})

    client_b = TestClient(app)
    _register(client_b, 'captainB')
    client_b.post(f'/api/contests/{cid}/teams', json={'name': 'B队'})

    _start_contest(app, cid)

    assert _submit(client, cid, ch, 'flag{hello}').json()['status'] == 'correct'
    board = client_b.get(f'/api/contests/{cid}/scoreboard').json()
    b = next(x for x in board if x['name'] == 'B队')
    assert b['score'] == 0


def test_submit_response_no_flag(admin_client, client, app, make_contest):
    cid = make_contest()['id']
    ch = _published_challenge(admin_client, cid)
    _register(client, 'carol')
    client.post(f'/api/contests/{cid}/register')
    _start_contest(app, cid)

    r = _submit(client, cid, ch, 'flag{hello}')
    body = r.json()
    assert 'flag' not in body
    assert 'static_flag' not in body
