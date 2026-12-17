"""赛事、创建比赛、报名、参赛区与本场名单回归测试。"""
import time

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
    # 已报名可进入参赛区，返回选手本场参赛信息
    detail = client.get(f'/api/contests/{cid}').json()
    assert detail['registered'] is True
    assert detail['participant_status'] == 'active'
    part = client.get(f'/api/contests/{cid}/participation').json()
    assert part == {'registered': True, 'status': 'active'}
    r = client.get(f'/api/contests/{cid}/play')
    assert r.status_code == 200
    data = r.json()['data']
    assert data['contest_id'] == cid
    assert data['contest_title'] == '测试赛'
    assert data['username'] == 'alice'
    assert data['number'] == 1
    assert data['team_name'] == 'alice'
    assert data['status'] == 'active'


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


def test_admin_create_contest(admin_client, app):
    now = int(time.time())
    r = admin_client.post('/api/contests', json={
        'title': '秋季赛', 'start_at': now + 3600, 'end_at': now + 7200,
    })
    assert r.status_code == 201, r.text
    body = r.json()
    assert body['code'] == 0
    assert body['message'] == '创建成功'
    data = body['data']
    cid = data['id']
    assert data['title'] == '秋季赛'
    assert data['status'] == 'draft'
    assert data['can_manage'] is True

    # 出现在赛事列表里
    listed = {c['id']: c for c in admin_client.get('/api/contests').json()}
    assert listed[cid]['title'] == '秋季赛'
    assert listed[cid]['can_manage'] is True

    # 自动生成本场比赛的管理权限，可在角色管理中勾选
    perms = {p['code']: p for p in admin_client.get('/api/permissions').json()['data']}
    perm = perms[f'competition:manage:{cid}']
    assert perm['scope'] == 'competition'
    assert perm['competition_id'] == cid
    assert perm['name'] == '管理赛事 · 秋季赛'

    # 普通用户能看到新比赛，但没有本场管理权限，可以报名
    c = TestClient(app)
    c.post('/api/auth/register', json={'username': 'newbie', 'password': 'password123'})
    c.post('/api/auth/login', json={'username': 'newbie', 'password': 'password123'})
    assert c.get(f'/api/contests/{cid}').json()['can_manage'] is False
    assert c.get(f'/api/contests/{cid}/participants').status_code == 403
    assert c.post(f'/api/contests/{cid}/register').status_code == 201
    assert c.get(f'/api/contests/{cid}/play').status_code == 200


def test_create_contest_requires_contest_manage(client):
    _register_user(client, 'normal')
    now = int(time.time())
    r = client.post('/api/contests', json={
        'title': '越权比赛', 'start_at': now + 3600, 'end_at': now + 7200,
    })
    assert r.status_code == 403


def test_create_contest_validates_input(admin_client):
    now = int(time.time())
    r = admin_client.post('/api/contests', json={
        'title': '坏时间', 'start_at': now + 7200, 'end_at': now + 3600,
    })
    assert r.status_code == 422
    r2 = admin_client.post('/api/contests', json={
        'title': '   ', 'start_at': now + 3600, 'end_at': now + 7200,
    })
    assert r2.status_code == 422


def test_admin_delete_contest_cascades(admin_client, app, make_contest):
    from sqlalchemy import select
    from app.models import (
        Announcement, BloodRule, Challenge, ChallengeAttachment, ChallengeImage,
        ChallengeImagePort, CheatLog, Competition, ContainerPortMapping, Instance,
        InstanceContainer, Permission, RolePermission, ScoreLedger, Submission,
        Team, TeamInvite, TeamMember, User, Writeup,
    )

    cid = make_contest(title='待删除赛')['id']
    c = TestClient(app)
    c.post('/api/auth/register', json={'username': 'delplayer', 'password': 'password123'})
    c.post('/api/auth/login', json={'username': 'delplayer', 'password': 'password123'})
    assert c.post(f'/api/contests/{cid}/register').status_code == 201

    # 用本场管理权限建一个角色，验证删除比赛时权限行和角色权限关联会被清理
    perms = {p['code']: p['id'] for p in admin_client.get('/api/permissions').json()['data']}
    perm_id = perms[f'competition:manage:{cid}']
    role = admin_client.post('/api/roles', json={'name': '待删除赛裁判', 'permission_ids': [perm_id]}).json()['data']

    with app.state.sessions() as db:
        user = db.scalar(select(User).where(User.username == 'delplayer'))
        team = db.scalar(select(Team).where(Team.competition_id == cid))
        team_id = team.id
        db.add(TeamInvite(team_id=team_id, code='invite-code-for-delete-123', created_at=0))

        ch = Challenge(competition_id=cid, title='题', category='Web', difficulty='easy',
                       is_dynamic=0, static_flag='x', initial_score=100, low_rate=0.1,
                       is_published=1, created_at=0)
        db.add(ch)
        db.flush()
        db.add(ChallengeAttachment(challenge_id=ch.id, file_name='a.txt', file_url='/x'))
        img = ChallengeImage(challenge_id=ch.id, docker_image='nginx:latest')
        db.add(img)
        db.flush()
        db.add(ChallengeImagePort(image_id=img.id, container_port=80, protocol='tcp'))
        inst = Instance(competition_id=cid, team_id=team_id, challenge_id=ch.id, status='running')
        db.add(inst)
        db.flush()
        ic = InstanceContainer(instance_id=inst.id, image_id=img.id, status='running')
        db.add(ic)
        db.flush()
        db.add(ContainerPortMapping(instance_container_id=ic.id, container_port=80,
                                    host_port=18080, protocol='tcp', active_flag=1))
        db.add(Submission(competition_id=cid, team_id=team_id, user_id=user.id, challenge_id=ch.id, is_correct=0))
        db.add(ScoreLedger(competition_id=cid, team_id=team_id, challenge_id=ch.id,
                           score_type='judge_adjust', points=10, idem_key='adj:1'))
        db.add(CheatLog(competition_id=cid, submitter_team_id=team_id, challenge_id=ch.id,
                        cheat_type='cross_team_flag', action_taken='blocked'))
        db.add(Announcement(competition_id=cid, title='公告'))
        db.add(BloodRule(competition_id=cid, rank_start=1, rank_end=1, bonus_type='fixed', bonus_value=100))
        db.add(Writeup(competition_id=cid, challenge_id=ch.id, title='WP'))
        db.commit()
        challenge_id, image_id, inst_id, ic_id = ch.id, img.id, inst.id, ic.id

    r = admin_client.delete(f'/api/contests/{cid}')
    assert r.status_code == 200, r.text
    assert r.json()['code'] == 0
    assert r.json()['message'] == '比赛已删除'

    assert admin_client.get(f'/api/contests/{cid}').status_code == 404
    assert all(x['id'] != cid for x in admin_client.get('/api/contests').json())
    perm_codes = {p['code'] for p in admin_client.get('/api/permissions').json()['data']}
    assert f'competition:manage:{cid}' not in perm_codes
    # 角色本身保留，但角色上的本场权限已解除
    roles = {x['id']: x for x in admin_client.get('/api/roles').json()['data']}
    assert role['id'] in roles and roles[role['id']]['permission_ids'] == []

    with app.state.sessions() as db:
        assert db.get(Competition, cid) is None
        assert db.scalar(select(Team).where(Team.competition_id == cid)) is None
        assert db.scalars(select(TeamMember).where(TeamMember.team_id == team_id)).all() == []
        assert db.scalars(select(TeamInvite).where(TeamInvite.team_id == team_id)).all() == []
        assert db.scalars(select(Challenge).where(Challenge.competition_id == cid)).all() == []
        assert db.scalars(select(ChallengeAttachment).where(ChallengeAttachment.challenge_id == challenge_id)).all() == []
        assert db.scalars(select(ChallengeImagePort).where(ChallengeImagePort.image_id == image_id)).all() == []
        assert db.scalars(select(ChallengeImage).where(ChallengeImage.challenge_id == challenge_id)).all() == []
        assert db.scalars(select(ContainerPortMapping).where(
            ContainerPortMapping.instance_container_id == ic_id)).all() == []
        assert db.scalars(select(InstanceContainer).where(InstanceContainer.instance_id == inst_id)).all() == []
        assert db.scalars(select(Instance).where(Instance.id == inst_id)).all() == []
        assert db.scalars(select(Submission).where(Submission.competition_id == cid)).all() == []
        assert db.scalars(select(ScoreLedger).where(ScoreLedger.competition_id == cid)).all() == []
        assert db.scalars(select(CheatLog).where(CheatLog.competition_id == cid)).all() == []
        assert db.scalars(select(Announcement).where(Announcement.competition_id == cid)).all() == []
        assert db.scalars(select(BloodRule).where(BloodRule.competition_id == cid)).all() == []
        assert db.scalars(select(Writeup).where(Writeup.competition_id == cid)).all() == []
        assert db.scalars(select(Permission).where(Permission.code == f'competition:manage:{cid}')).all() == []
        assert db.scalars(select(RolePermission).where(RolePermission.permission_id == perm_id)).all() == []


def test_delete_contest_requires_permission_and_404(admin_client, app, make_contest):
    cid = make_contest(title='不可删赛')['id']
    c = TestClient(app)
    c.post('/api/auth/register', json={'username': 'plainuser', 'password': 'password123'})
    c.post('/api/auth/login', json={'username': 'plainuser', 'password': 'password123'})
    assert c.delete(f'/api/contests/{cid}').status_code == 403

    # 只有本场管理权限（不是 contest:manage）的账号也不能删除比赛
    perms = {p['code']: p['id'] for p in admin_client.get('/api/permissions').json()['data']}
    role = admin_client.post('/api/roles', json={
        'name': '本场裁判', 'permission_ids': [perms[f'competition:manage:{cid}']],
    }).json()['data']
    admin_client.post('/api/users', json={'username': 'referee', 'password': 'password123'})
    uid = next(u['id'] for u in admin_client.get('/api/users').json()['data'] if u['username'] == 'referee')
    admin_client.put(f'/api/users/{uid}/roles', json={'role_ids': [role['id']]})
    ref = TestClient(app)
    ref.post('/api/auth/login', json={'username': 'referee', 'password': 'password123'})
    assert ref.delete(f'/api/contests/{cid}').status_code == 403

    assert admin_client.delete('/api/contests/99999').status_code == 404


def test_competition_manager_manages_participants(admin_client, app, make_contest):
    cid = make_contest(title='新生赛管理')['id']
    perms = {p['code']: p['id'] for p in admin_client.get('/api/permissions').json()['data']}
    admin_client.post('/api/users', json={'username': 'player1', 'password': 'password123'})
    admin_client.post('/api/users', json={'username': 'referee', 'password': 'password123'})
    users = {u['username']: u for u in admin_client.get('/api/users').json()['data']}
    role = admin_client.post('/api/roles', json={
        'name': '新生赛裁判', 'permission_ids': [perms[f'competition:manage:{cid}']],
    }).json()['data']
    assert admin_client.put(f"/api/users/{users['referee']['id']}/roles",
                            json={'role_ids': [role['id']]}).status_code == 200

    ref = TestClient(app)
    assert ref.post('/api/auth/login', json={'username': 'referee', 'password': 'password123'}).status_code == 200

    # 按用户名把选手加入本场名单
    r = ref.post(f'/api/contests/{cid}/participants', json={'username': 'player1'})
    assert r.status_code == 201, r.text
    assert r.json()['code'] == 0
    assert r.json()['message'] == '已添加到本场名单'
    data = ref.get(f'/api/contests/{cid}/participants').json()['data']
    assert [p['username'] for p in data] == ['player1']

    # 重复添加 → 409；用户不存在 → 404；本场管理员不能加入名单 → 409
    r = ref.post(f'/api/contests/{cid}/participants', json={'username': 'player1'})
    assert r.status_code == 409 and r.json()['message'] == '该用户已在本场名单中'
    assert ref.post(f'/api/contests/{cid}/participants', json={'username': 'nobody'}).status_code == 404
    for name in ('referee', 'admin'):
        r = ref.post(f'/api/contests/{cid}/participants', json={'username': name})
        assert r.status_code == 409
        assert r.json()['message'] == '本场赛事的管理人员不能加入本场名单'

    # 被加入的用户具备本场报名资格、能进入参赛区，不能再自行报名
    player = TestClient(app)
    assert player.post('/api/auth/login', json={'username': 'player1', 'password': 'password123'}).status_code == 200
    assert player.get(f'/api/contests/{cid}/participation').json()['registered'] is True
    assert player.get(f'/api/contests/{cid}/play').status_code == 200
    assert player.post(f'/api/contests/{cid}/register').status_code == 409

    # 移出名单后报名资格取消
    r = ref.delete(f"/api/contests/{cid}/participants/{users['player1']['id']}")
    assert r.status_code == 200 and r.json()['message'] == '已从本场名单移除'
    assert ref.get(f'/api/contests/{cid}/participants').json()['data'] == []
    assert player.get(f'/api/contests/{cid}/participation').json()['registered'] is False
    assert player.get(f'/api/contests/{cid}/play').status_code == 403
    assert ref.delete(f"/api/contests/{cid}/participants/{users['player1']['id']}").status_code == 404


def test_contest_manage_permission_manages_any_participants(admin_client, app, make_contest):
    fresh = make_contest(title='新生赛X')['id']
    school = make_contest(title='校赛X')['id']
    admin_client.post('/api/users', json={'username': 'contestmgr', 'password': 'password123'})
    admin_client.post('/api/users', json={'username': 'candidate', 'password': 'password123'})
    users = {u['username']: u for u in admin_client.get('/api/users').json()['data']}
    perms = {p['code']: p['id'] for p in admin_client.get('/api/permissions').json()['data']}
    role = admin_client.post('/api/roles', json={
        'name': '赛事管理员', 'permission_ids': [perms['contest:manage']],
    }).json()['data']
    assert admin_client.put(f"/api/users/{users['contestmgr']['id']}/roles",
                            json={'role_ids': [role['id']]}).status_code == 200

    mgr = TestClient(app)
    assert mgr.post('/api/auth/login', json={'username': 'contestmgr', 'password': 'password123'}).status_code == 200

    # 拥有「管理赛事」权限的用户可以管理校赛与新生赛名单
    for cid in (fresh, school):
        r = mgr.post(f'/api/contests/{cid}/participants', json={'username': 'candidate'})
        assert r.status_code == 201, (cid, r.text)
    assert mgr.get(f'/api/contests/{school}/participants').json()['data'][0]['username'] == 'candidate'
    assert mgr.delete(f"/api/contests/{school}/participants/{users['candidate']['id']}").status_code == 200

    # 普通用户没有管理名单的权限
    c = TestClient(app)
    assert c.post('/api/auth/login', json={'username': 'candidate', 'password': 'password123'}).status_code == 200
    assert c.post(f'/api/contests/{school}/participants', json={'username': 'candidate'}).status_code == 403
    assert c.delete(f"/api/contests/{fresh}/participants/{users['candidate']['id']}").status_code == 403


def test_participant_number_is_per_contest(admin_client, app, make_contest):
    fresh = make_contest(title='编号新生赛')['id']
    school = make_contest(title='编号校赛')['id']
    for name in ('alpha', 'beta', 'gamma'):
        admin_client.post('/api/users', json={'username': name, 'password': 'password123'})

    # 新生赛名单按加入顺序编号 1、2
    assert admin_client.post(f'/api/contests/{fresh}/participants', json={'username': 'beta'}).status_code == 201
    assert admin_client.post(f'/api/contests/{fresh}/participants', json={'username': 'gamma'}).status_code == 201
    fresh_list = admin_client.get(f'/api/contests/{fresh}/participants').json()['data']
    assert [(p['number'], p['username']) for p in fresh_list] == [(1, 'beta'), (2, 'gamma')]

    # 校赛名单独立从 1 开始编号，不受全局用户编号和新生赛编号影响
    assert admin_client.post(f'/api/contests/{school}/participants', json={'username': 'alpha'}).status_code == 201
    school_list = admin_client.get(f'/api/contests/{school}/participants').json()['data']
    assert [(p['number'], p['username']) for p in school_list] == [(1, 'alpha')]

    # 校赛再加入 beta：校赛内的编号是 2（不是新生赛里的 1）
    assert admin_client.post(f'/api/contests/{school}/participants', json={'username': 'beta'}).status_code == 201
    school_list = admin_client.get(f'/api/contests/{school}/participants').json()['data']
    assert [(p['number'], p['username']) for p in school_list] == [(1, 'alpha'), (2, 'beta')]
    # 新生赛名单仍保持 1、2
    fresh_list = admin_client.get(f'/api/contests/{fresh}/participants').json()['data']
    assert [(p['number'], p['username']) for p in fresh_list] == [(1, 'beta'), (2, 'gamma')]


def test_manager_can_disable_and_enable_participant(admin_client, app, make_contest):
    cid = make_contest(title='停用测试赛')['id']
    perms = {p['code']: p['id'] for p in admin_client.get('/api/permissions').json()['data']}
    admin_client.post('/api/users', json={'username': 'banplayer', 'password': 'password123'})
    admin_client.post('/api/users', json={'username': 'banref', 'password': 'password123'})
    users = {u['username']: u for u in admin_client.get('/api/users').json()['data']}
    role = admin_client.post('/api/roles', json={
        'name': '停用测试裁判', 'permission_ids': [perms[f'competition:manage:{cid}']],
    }).json()['data']
    assert admin_client.put(f"/api/users/{users['banref']['id']}/roles",
                            json={'role_ids': [role['id']]}).status_code == 200

    ref = TestClient(app)
    assert ref.post('/api/auth/login', json={'username': 'banref', 'password': 'password123'}).status_code == 200
    pid = users['banplayer']['id']
    assert ref.post(f'/api/contests/{cid}/participants', json={'username': 'banplayer'}).status_code == 201
    assert ref.get(f'/api/contests/{cid}/participants').json()['data'][0]['status'] == 'active'

    player = TestClient(app)
    assert player.post('/api/auth/login', json={'username': 'banplayer', 'password': 'password123'}).status_code == 200
    assert player.get(f'/api/contests/{cid}/play').status_code == 200

    # 停用选手后仍留在名单中，但无法进入参赛区
    r = ref.patch(f'/api/contests/{cid}/participants/{pid}/status', json={'status': 'banned'})
    assert r.status_code == 200 and r.json()['code'] == 0 and r.json()['message'] == '已停用'
    assert ref.get(f'/api/contests/{cid}/participants').json()['data'][0]['status'] == 'banned'
    assert player.get(f'/api/contests/{cid}').json()['participant_status'] == 'banned'
    assert player.get(f'/api/contests/{cid}/participation').json()['status'] == 'banned'
    r = player.get(f'/api/contests/{cid}/play')
    assert r.status_code == 403
    assert r.json()['message'] == '该选手已被本场停用，无法进入参赛区'
    assert player.get(f'/api/contests/{cid}/participation').json()['registered'] is True

    # 启用后恢复参赛区资格
    r = ref.patch(f'/api/contests/{cid}/participants/{pid}/status', json={'status': 'active'})
    assert r.status_code == 200 and r.json()['message'] == '已启用'
    assert ref.get(f'/api/contests/{cid}/participants').json()['data'][0]['status'] == 'active'
    assert player.get(f'/api/contests/{cid}/play').status_code == 200

    # 不在名单中 → 404；无管理权限 → 403；非法状态 → 422
    assert ref.patch(f"/api/contests/{cid}/participants/{users['banref']['id']}/status",
                     json={'status': 'banned'}).status_code == 404
    assert player.patch(f'/api/contests/{cid}/participants/{pid}/status',
                        json={'status': 'banned'}).status_code == 403
    assert ref.patch(f'/api/contests/{cid}/participants/{pid}/status',
                     json={'status': 'unknown'}).status_code == 422
