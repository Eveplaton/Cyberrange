"""题目与附件回归测试。"""
import time


def _register(client, username, password='password123'):
    r = client.post('/api/auth/register', json={'username': username, 'password': password})
    if r.status_code == 201:
        client.post('/api/auth/login', json={'username': username, 'password': password})
    return r


def _challenge(admin_client, cid, **kw):
    payload = {
        'title': '签到', 'category': 'Web', 'difficulty': 'easy',
        'description': 'flag 在这里', 'points': 100, 'flag': 'flag{hello}', 'kind': 'attachment',
    }
    payload.update(kw)
    r = admin_client.post(f'/api/contests/{cid}/challenges', json=payload)
    assert r.status_code == 201, r.text
    return r.json()


def _start_contest(app, cid):
    from app.models import Competition
    with app.state.sessions() as db:
        c = db.get(Competition, cid)
        c.status = 'running'
        c.start_at = int(time.time()) - 3600
        c.end_at = int(time.time()) + 86400
        db.commit()


def test_create_and_publish_challenge(admin_client, make_contest):
    cid = make_contest()['id']
    ch = _challenge(admin_client, cid)
    assert 'static_flag' not in ch
    r = admin_client.post(f"/api/contests/{cid}/challenges/{ch['id']}/publish")
    assert r.status_code == 200
    assert r.json()['published'] is True


def test_player_sees_only_published(admin_client, client, app, make_contest):
    cid = make_contest()['id']
    _register(client, 'alice')
    client.post(f'/api/contests/{cid}/register')
    ch = _challenge(admin_client, cid)
    _start_contest(app, cid)

    r = client.get(f'/api/contests/{cid}/challenges')
    assert r.status_code == 200
    assert all(x['id'] != ch['id'] for x in r.json())

    admin_client.post(f"/api/contests/{cid}/challenges/{ch['id']}/publish")
    r = client.get(f'/api/contests/{cid}/challenges')
    assert any(x['id'] == ch['id'] for x in r.json())


def test_unregistered_cannot_list_403(admin_client, client, app, make_contest):
    cid = make_contest()['id']
    _register(client, 'bob')
    _challenge(admin_client, cid)
    _start_contest(app, cid)
    r = client.get(f'/api/contests/{cid}/challenges')
    assert r.status_code == 403


def test_challenge_list_has_no_flag_field(admin_client, client, app, make_contest):
    cid = make_contest()['id']
    _register(client, 'carol')
    client.post(f'/api/contests/{cid}/register')
    ch = _challenge(admin_client, cid)
    admin_client.post(f"/api/contests/{cid}/challenges/{ch['id']}/publish")
    _start_contest(app, cid)

    r = client.get(f'/api/contests/{cid}/challenges')
    assert r.status_code == 200
    for item in r.json():
        assert 'static_flag' not in item


def test_attachment_upload_download(admin_client, client, app, make_contest):
    cid = make_contest()['id']
    _register(client, 'erin')
    client.post(f'/api/contests/{cid}/register')
    ch = _challenge(admin_client, cid)
    url = f"/api/contests/{cid}/challenges/{ch['id']}/attachments"

    r = admin_client.post(url, files={'file': ('note.txt', b'hello world', 'text/plain')})
    assert r.status_code == 201, r.text
    aid = r.json()['id']

    _start_contest(app, cid)

    lst = client.get(url)
    assert lst.status_code == 200
    assert any(a['id'] == aid for a in lst.json())

    dl = client.get(f'{url}/{aid}')
    assert dl.status_code == 200
    assert dl.content == b'hello world'


def test_unregistered_cannot_download_attachment(admin_client, client, make_contest):
    cid = make_contest()['id']
    ch = _challenge(admin_client, cid)
    url = f"/api/contests/{cid}/challenges/{ch['id']}/attachments"
    r = admin_client.post(url, files={'file': ('note.txt', b'secret', 'text/plain')})
    assert r.status_code == 201
    aid = r.json()['id']

    _register(client, 'frank')  # 注册但未报名
    dl = client.get(f'{url}/{aid}')
    assert dl.status_code == 403


def test_admin_delete_challenge(admin_client, make_contest):
    cid = make_contest()['id']
    ch = _challenge(admin_client, cid)
    r = admin_client.delete(f"/api/contests/{cid}/challenges/{ch['id']}")
    assert r.status_code == 204
    listing = admin_client.get(f'/api/contests/{cid}/challenges').json()
    assert all(x['id'] != ch['id'] for x in listing)
