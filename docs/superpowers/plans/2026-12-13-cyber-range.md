# Cyber Range 基础版 · 实现计划

> **面向 AI 代理的工作者：** 必需子技能：使用 subagent-driven-development（推荐）或 executing-plans 逐任务实现此计划。步骤使用复选框（`- [ ]`）语法来跟踪进度。

**目标：** 在 `D:\ProjectLearning\cyber-range` 建一个自包含的基础 CTF 平台——FastAPI 后端按 v5 23 表落地数据模型，React 前端黑绿主题，实现注册登录 → 比赛列表 → 报名/组队 → 题目 → 提交 → 排行榜的完整闭环。

**架构：** 后端用 SQLAlchemy 2.0 ORM 把 `cyber_range_simple_oracle_v5.sql`（23 表，Oracle 类型映射到 SQLite）建模，FastAPI 用 `install(app, sessions, current_user)` 模式按模块挂路由；JWT 存 httpOnly Cookie 认证。前端 React 18 + Vite + TS，不引 UI 组件库，手写黑绿主题 CSS，`fetch` 带 `credentials: 'include'`。

**技术栈：** FastAPI、SQLAlchemy 2.0、SQLite（开发）、PyJWT、pydantic、pydantic-settings、pytest、httpx；React 18、react-router-dom、Vite、TypeScript、Vitest。

**规格：** `docs/superpowers/specs/2026-12-13-cyber-range-design.md`（本计划的论证依据，执行者两份都读）。

## 全局约束

- 数据模型以 `D:\DailyChat\cyber_range_simple_oracle_v5.sql` 的 23 表为蓝本；Oracle 类型映射：`NUMBER(19)`→`Integer` 自增、`NUMBER(1)`→`Integer`、`NUMBER(10,2)`→`Integer`、`VARCHAR2(n)`→`String(n)`、`CLOB`→`Text`、`TIMESTAMP`→`Integer`(Unix 秒)。
- 落地偏差（必须照做）：`competitions` 补 `mode`(individual|team) 与 `team_size`(默认 4)；会话用 JWT 不加表；`challenges.static_flag` 存 SHA-256 摘要（pepper=`SESSION_KEY`）；个人赛报名=自动建 1 人队（`teams.name`=用户名，`team_members.member_role='captain'`）。
- 静态题分值为 `challenges.initial_score`；只做静态题（`is_dynamic=0`），动态题相关表只建不实现 API。
- 业务规则：报名/组队仅 `now < start_at`；看题/提交仅 `status=running` 且 `start_at <= now < end_at`；重复答对不重复计分，靠 `score_ledger` 的 `(competition_id, idem_key)` 唯一约束，`idem_key='solve:{team_id}:{challenge_id}'`。
- 所有 API 错误用 `HTTPException`，`detail` 为中文；Flag 明文不得出现在任何响应。
- 环境无 git：跳过所有 commit 步骤，进度记录到 `docs/progress.md`。
- Python 3.14、Node.js；后端依赖只加 fastapi/uvicorn/sqlalchemy/pydantic/pydantic-settings/PyJWT/pytest/httpx/python-multipart；密码用标准库 `hashlib.scrypt`。

## 审查重点（Review Focus）

1. 同一队对同一题重复提交正确 Flag，只记一次分、只有一个 solve 记录。
2. 未报名（或报名未生效）的选手访问题目列表、提交 Flag，应被 403/409 拒绝。
3. 比赛未开始（`draft`）或已结束（`ended`）时，看题与提交均应被拒绝。
4. 团队赛队伍隔离：提交必须计入提交者所属队伍，非本队成员不得代替别队提交。
5. Flag 明文不得出现在任何接口响应（题目列表、提交响应、排行榜、详情）。

## 文件结构

```
cyber-range/
├── backend/
│   ├── requirements.txt          # 依赖清单
│   ├── pytest.ini                # pytest 配置
│   ├── seed.py                   # 建库 + 预置角色/admin/示例比赛与题目
│   ├── app/
│   │   ├── __init__.py
│   │   ├── config.py             # Settings(pydantic-settings)：DATABASE_URL/SESSION_KEY/UPLOAD_DIR
│   │   ├── db.py                 # engine + SessionLocal + Base
│   │   ├── models.py             # v5 23 表 SQLAlchemy 模型
│   │   ├── security.py           # hash_password/verify_password + create_token/decode_token
│   │   ├── deps.py               # current_user / require_role
│   │   ├── schemas.py            # Pydantic 请求/响应
│   │   ├── main.py               # create_app 工厂 + /api/health + create_all + 挂路由 + 静态文件
│   │   ├── auth.py               # register/login/me/logout
│   │   ├── contests.py           # 比赛 CRUD + 报名/组队/participation
│   │   ├── challenges.py         # 题目建/发布/列表 + 附件
│   │   └── scoring.py            # submit + scoreboard
│   └── tests/
│       ├── conftest.py           # app/TestClient fixture
│       ├── test_models.py
│       ├── test_auth.py
│       ├── test_contests.py
│       ├── test_challenges.py
│       └── test_scoring.py
└── frontend/
    ├── package.json  vite.config.ts  tsconfig.json  index.html
    └── src/
        ├── main.tsx  App.tsx  api.ts  theme.css
        ├── auth.tsx               # 登录/注册
        ├── format.ts              # 时间/状态文案（纯函数，可测）
        └── pages/
            ├── ContestList.tsx    # 比赛列表
            ├── Contest.tsx        # 比赛页：题目/报名组队/排行榜三个 Tab
            └── ChallengeDetail.tsx# 题目详情 + Flag 提交
```

---

### 任务 1：后端骨架与 v5 数据模型

**文件：**
- 创建：`backend/requirements.txt`、`backend/pytest.ini`、`backend/app/__init__.py`、`backend/app/config.py`、`backend/app/db.py`、`backend/app/models.py`、`backend/tests/conftest.py`、`backend/tests/test_models.py`

**Interfaces：**
- `config.py`：`class Settings(BaseSettings)`，字段 `database_url: str = "sqlite:///cyber.db"`、`session_key: str`、`upload_dir: str = "uploads"`；`settings = Settings()`。
- `db.py`：`Base`（DeclarativeBase）、`engine`、`SessionLocal`（sessionmaker）、`init_db()`（`Base.metadata.create_all(engine)`）。
- `models.py`：23 张表全部建模。本期核心 14 表字段如下（其余 9 表只建表，字段按 v5 原文，不在此列全）：

  - `users`：`id, username(unique), password_hash, status(default='active'), created_at`
  - `roles`：`id, code(unique), name`
  - `permissions`：`id, code(unique), name`
  - `user_roles`：`user_id(FK), role_id(FK), competition_id(default=0), granted_by(FK nullable), granted_at(nullable)`，主键 `(user_id, role_id, competition_id)`
  - `role_permissions`：`role_id(FK), permission_id(FK)`，联合主键
  - `competitions`：`id, title, start_at, end_at, status(default='draft'), paused_start, paused_end, is_dark_mode(default=0), dark_mode_time, created_at, mode(default='individual'), team_size(default=4)`
  - `teams`：`id, competition_id(FK), name, status(default='active'), created_at`，`UniqueConstraint(competition_id, name)`
  - `team_members`：`team_id(FK), user_id(FK), member_role(default='captain'), joined_at`，联合主键
  - `team_invites`：`id, team_id(FK), code(unique), expires_at, used_by(FK nullable), used_at, created_at`
  - `challenges`：`id, competition_id(FK), title, description, category, difficulty, is_dynamic(default=0), static_flag(nullable), initial_score, decay_step(nullable), low_rate(default=0.1), is_published(default=0), created_at`
  - `challenge_attachments`：`id, challenge_id(FK), file_name, file_url, file_size(nullable), file_hash(nullable)`
  - `submissions`：`id, competition_id(FK), team_id(FK), user_id(FK), challenge_id(FK), submitted_flag(nullable), is_correct(default=0), created_at`
  - `score_ledger`：`id, competition_id(FK), team_id(FK), challenge_id(FK nullable), submission_id(FK nullable), score_type, points, blood_rank(nullable), idem_key(nullable), reason(nullable), created_at`，`UniqueConstraint(competition_id, idem_key)`
  - `audit_logs`：`id, actor_id(FK), action, result_code(nullable), target(nullable), before_snapshot(Text nullable), after_snapshot(Text nullable), created_at`

  仅建表：`blood_rules`、`announcements`、`challenge_images`、`challenge_image_ports`、`writeups`、`instances`、`instance_containers`、`container_port_mappings`、`cheat_logs`。

- `conftest.py`：`app` fixture —— 用临时 SQLite（`:memory:` 或 tmp 文件）+ 固定 `session_key='test-secret'` 建 `create_app`，`yield` 前 `init_db()`；`client` fixture（`TestClient(app)`）。

- [ ] **步骤 1：编写失败的测试 `tests/test_models.py`**

断言（`test_models.py`）：
- `test_tables_created`：`init_db()` 后 `inspect(engine).get_table_names()` 包含 23 张表名（逐一列举）。
- `test_user_unique_username`：插入两个同名 `users` 行，第二次 `flush` 抛 `IntegrityError`。
- `test_score_ledger_idem_unique`：同一 `(competition_id, idem_key)` 两行，第二次 `flush` 抛 `IntegrityError`。
- `test_team_members_composite_pk`：同一 `(team_id, user_id)` 两行抛 `IntegrityError`。

- [ ] **步骤 2：运行测试验证失败**

运行：`python -m pytest backend/tests/test_models.py -v`
预期：FAIL（`models` 未定义 / 表不存在）。

- [ ] **步骤 3：实现 `config.py`、`db.py`、`models.py`**

按 Interfaces 建文件。`models.py` 用 `Mapped`/`mapped_column` 风格，外键、唯一约束、联合主键照 Interfaces 写；时间戳字段类型 `Integer`。

- [ ] **步骤 4：运行测试验证通过**

运行：`python -m pytest backend/tests/test_models.py -v`
预期：PASS。

- [ ] **步骤 5：记录进度**

更新 `docs/progress.md`（无 git，不 commit）。

---

### 任务 2：安全、认证与 App 工厂

**文件：**
- 创建：`backend/app/security.py`、`backend/app/deps.py`、`backend/app/schemas.py`、`backend/app/auth.py`、`backend/app/main.py`、`backend/tests/test_auth.py`

**Interfaces：**
- `security.py`：`hash_password(password: str, salt: str | None = None) -> str`（scrypt，格式 `salt:digest`）、`verify_password(password, stored) -> bool`（`hmac.compare_digest`）、`create_token(user_id: int, session_key: str) -> str`（PyJWT HS256，`sub=str(user_id)`）、`decode_token(token, session_key) -> int | None`。
- `deps.py`：`current_user(request: Request) -> User`（从 Cookie `cyber_token` 解 JWT，查库，无效/过期抛 401）；`require_role(*roles: str)` 返回依赖，检查 `user_roles`（`competition_id==0` 全局角色或任意），不满足抛 403。
- `schemas.py`：`Credentials(username: str = Field(min_length=3, max_length=64, pattern=r'^[a-zA-Z0-9_-]+$'), password: str = Field(min_length=8, max_length=128))`。
- `auth.py`：`install(app, sessions, current_user)` 挂：`POST /api/auth/register`(201, 重复用户名 409)、`POST /api/auth/login`(200 种 Cookie, 密码错 401, `status='ban'` 403)、`GET /api/auth/me`、`POST /api/auth/logout`(204)。注册时给新用户默认 `player` 角色（写 `user_roles` 行 `competition_id=0`）。
- `main.py`：`create_app(database_url: str, session_key: str) -> FastAPI`——建 engine/session、`init_db()`、挂 `auth.install`、`GET /api/health`→`{'status':'ok'}`。留 `app.state` 供后续模块挂载。

- [ ] **步骤 1：编写失败的测试 `tests/test_auth.py`**

断言：
- `test_register_and_me`：POST register 201；GET `/api/auth/me`（带 Cookie）返回 `username`、`role=='player'`。
- `test_register_duplicate_409`：同名二次 register 409。
- `test_login_success_sets_cookie`：register 后 login 200，响应有 `cyber_token` Cookie。
- `test_login_wrong_password_401`：错误密码 login 401。
- `test_logout_clears_session`：login 后 logout 204，再 me 401。

- [ ] **步骤 2：运行测试验证失败**

运行：`python -m pytest backend/tests/test_auth.py -v`
预期：FAIL（`create_app` 未定义）。

- [ ] **步骤 3：实现 `security.py`、`deps.py`、`schemas.py`、`auth.py`、`main.py`**

`main.py` 用 `from app import auth` + `auth.install(...)` 模式；`conftest.py` 的 `app` fixture 改为调 `create_app("sqlite://", "test-secret")`（`sqlite://` 内存库需 `StaticPool` 或改用 tmp 文件，实现时用 tmp 文件 SQLite 保证同一连接）。

- [ ] **步骤 4：运行测试验证通过**

运行：`python -m pytest backend/tests/test_auth.py -v`
预期：PASS。

- [ ] **步骤 5：记录进度**

更新 `docs/progress.md`。

---

### 任务 3：比赛、报名与组队

**文件：**
- 创建：`backend/app/contests.py`、`backend/tests/test_contests.py`
- 修改：`backend/app/main.py`（挂 `contests.install`）

**Interfaces：**
- `contests.py`：`install(app, sessions, current_user)` 挂：
  - `GET /api/contests` → 列表 `[{id, title, mode, starts_at?…}]`（本表字段名用 `start_at/end_at/status`）。
  - `POST /api/contests`（`require_role('admin')`）→ 201。
  - `GET /api/contests/{id}` → 详情。
  - `POST /api/contests/{id}/register`：个人赛（`mode='individual'`）自动建 1 人队（`name=username`）并加 `team_members`；团队赛 409“请先创建或加入队伍”；重复报名 409；`now >= start_at` 409“报名已截止”。
  - `POST /api/contests/{id}/teams`：团队赛建队（`{name}`），返回 `{id, name, invite_code}`，队长自动入队。
  - `POST /api/contests/{id}/teams/join`：`{code}` 加入；无效 code 404；满员（`team_size`）409；重复加入 409。
  - `GET /api/contests/{id}/participation`：返回 `{team: {id, name, invite_code(仅队长可见)} | null}`。
- 校验：报名/组队仅 `now < start_at` 且 `status != 'ended'`。

- [ ] **步骤 1：编写失败的测试 `tests/test_contests.py`**

断言（均先由 admin 建赛，非 admin 建赛 403）：
- `test_create_and_list_contests`：admin 建赛 201；GET `/api/contests` 含该赛。
- `test_individual_register_creates_solo_team`：个人赛 register 201；participation 返回 1 人队、`name==username`。
- `test_duplicate_register_409`：二次 register 409。
- `test_team_contest_create_join`：团队赛建队返回 `invite_code`；另一用户 join 成功；participation 两队均指向同一 team。
- `test_join_invalid_code_404`：错误 code 404。

- [ ] **步骤 2：运行测试验证失败**

运行：`python -m pytest backend/tests/test_contests.py -v`
预期：FAIL（`/api/contests` 404）。

- [ ] **步骤 3：实现 `contests.py` 并在 `main.py` 挂载**

`start_at/end_at` 存 Unix 秒；建赛输入用 Pydantic 校验 `end_at > start_at`。

- [ ] **步骤 4：运行测试验证通过**

运行：`python -m pytest backend/tests/test_contests.py -v`
预期：PASS。

- [ ] **步骤 5：记录进度**

更新 `docs/progress.md`。

---

### 任务 4：题目与附件

**文件：**
- 创建：`backend/app/challenges.py`、`backend/tests/test_challenges.py`
- 修改：`backend/app/main.py`（挂 `challenges.install`）

**Interfaces：**
- `challenges.py`：`install(app, sessions, current_user, session_key)` 挂：
  - `POST /api/contests/{id}/challenges`（admin）→ 201；`static_flag` 入库前转 SHA-256 摘要（pepper=`session_key`）。
  - `POST /api/contests/{id}/challenges/{cid}/publish`（admin）。
  - `GET /api/contests/{id}/challenges`：选手仅返回 `is_published==1`，且要求「已报名（本队存在）且比赛 running」；响应字段 `{id, title, category, difficulty, description, points(=initial_score), kind(由 is_dynamic 映射 'attachment'/'docker'), solved(bool)}`，**不含 `static_flag`**。`solved` 依据 `score_ledger` 里本队该题是否已有 solve。
  - `GET /api/contests/{id}/challenges/{cid}/attachments` → 附件列表；`POST .../attachments`（admin，multipart，存 `upload_dir`，写 `challenge_attachments`）；`GET .../attachments/{fid}`（`FileResponse`）。
- `python-multipart` 入依赖；附件上传大小上限 10 MiB。

- [ ] **步骤 1：编写失败的测试 `tests/test_challenges.py`**

断言（admin 建赛建题；选手报名 + 比赛设为 running 后）：
- `test_create_and_publish_challenge`：admin 建题 201；publish 200；响应不含 `static_flag`。
- `test_player_sees_only_published`：未发布题对选手不可见，发布后可见。
- `test_unregistered_cannot_list_403`：未报名选手 GET challenges 403。
- `test_challenge_list_has_no_flag_field`：列表每项键集合不含 `static_flag`（审查重点 5）。
- `test_attachment_upload_download`：admin 上传附件 201，列表可见，下载 200 且内容一致。

- [ ] **步骤 2：运行测试验证失败**

运行：`python -m pytest backend/tests/test_challenges.py -v`
预期：FAIL。

- [ ] **步骤 3：实现 `challenges.py` 并挂载**

比赛 running 的判定：`status=='running' and start_at <= now < end_at`。

- [ ] **步骤 4：运行测试验证通过**

运行：`python -m pytest backend/tests/test_challenges.py -v`
预期：PASS。

- [ ] **步骤 5：记录进度**

更新 `docs/progress.md`。

---

### 任务 5：提交与排行榜

**文件：**
- 创建：`backend/app/scoring.py`、`backend/tests/test_scoring.py`
- 修改：`backend/app/main.py`（挂 `scoring.install`）

**Interfaces：**
- `scoring.py`：`install(app, sessions, current_user, session_key)` 挂：
  - `POST /api/contests/{id}/challenges/{cid}/submit`：`{flag}`。校验比赛 running、已报名（本队存在）、题目 published。比较摘要后：正确且未解 → `status='correct'`、写 `submissions` + `score_ledger`(`score_type='solve'`, `points=challenge.initial_score`, `idem_key=f'solve:{team_id}:{challenge_id}'`)；已解 → `already_solved`（不重复计分）；错误 → `incorrect`。响应 `{status, points}`，不含 flag。
  - `GET /api/contests/{id}/scoreboard`：聚合每队 `sum(points)`，按 `(-score, last_score_at asc, team_id asc)` 排序，输出 `[{rank, team_id, name, score, last_score_at}]`。
- 重复计分兜底：`idem_key` 唯一约束冲突时回滚为 `already_solved`。

- [ ] **步骤 1：编写失败的测试 `tests/test_scoring.py`**

断言：
- `test_correct_submit_scores`：正确 flag 提交返回 `correct`，scoreboard 该队 `score==initial_score`。
- `test_incorrect_submit_no_score`：错误 flag 返回 `incorrect`，scoreboard 0 分。
- `test_duplicate_solve_not_double_scored`：同一队重复提交正确 flag，第二次 `already_solved`，scoreboard 仍 `initial_score`（审查重点 1）。
- `test_submit_before_start_409`：比赛 `status='draft'` 时提交 409（审查重点 3）。
- `test_team_isolation`：A 队解出，B 队 scoreboard 仍 0（审查重点 4）。
- `test_submit_response_no_flag`：submit 响应键不含 flag 相关字段（审查重点 5）。

- [ ] **步骤 2：运行测试验证失败**

运行：`python -m pytest backend/tests/test_scoring.py -v`
预期：FAIL。

- [ ] **步骤 3：实现 `scoring.py` 并挂载**

提交前用事务 + `idem_key` 唯一约束保证并发下不重复计分。

- [ ] **步骤 4：运行测试验证通过**

运行：`python -m pytest backend/tests/test_scoring.py -v`
预期：PASS。

- [ ] **步骤 5：记录进度**

更新 `docs/progress.md`。

---

### 任务 6：seed 脚本与后端全量验证

**文件：**
- 创建：`backend/seed.py`、`backend/tests/test_seed.py`

**Interfaces：**
- `seed.py`：`main()`——`init_db()`；写入 `roles`（admin/operator/player）与基础 `permissions`；创建 admin 用户（用户名/密码从 `SEED_ADMIN_USER`/`SEED_ADMIN_PASS` 环境变量，默认 `admin`/`admin12345`）；`user_roles` 给 admin 全局角色；创建一个示例比赛（`status='running'`，`start_at=now-3600`、`end_at=now+86400`）+ 3 道已发布静态题（分类 Web/Crypto/Misc，含 `static_flag` 摘要）。重复运行幂等（已存在 admin 则跳过）。

- [ ] **步骤 1：编写失败的测试 `tests/test_seed.py`**

断言：`test_seed_is_idempotent`：调用两次 seed 逻辑后 admin 数量仍为 1、比赛仍为 1、题目仍为 3。

- [ ] **步骤 2：运行测试验证失败**

运行：`python -m pytest backend/tests/test_seed.py -v`
预期：FAIL（`seed` 未定义）。

- [ ] **步骤 3：实现 `seed.py`**

按 Interfaces；复用 `models.py` 与 `security.hash_password`。

- [ ] **步骤 4：运行测试验证通过**

运行：`python -m pytest backend/tests/test_seed.py -v`
预期：PASS。

- [ ] **步骤 5：后端全量回归**

运行：`python -m pytest backend/tests -q`
预期：PASS（全部测试通过，无 FAIL）。

- [ ] **步骤 6：记录进度**

更新 `docs/progress.md`。

---

### 任务 7：前端骨架、主题与 API 封装

**文件：**
- 创建：`frontend/package.json`、`frontend/vite.config.ts`、`frontend/tsconfig.json`、`frontend/index.html`、`frontend/src/main.tsx`、`frontend/src/App.tsx`、`frontend/src/api.ts`、`frontend/src/theme.css`、`frontend/src/format.ts`、`frontend/src/format.test.ts`

**Interfaces：**
- `package.json`：deps `react`、`react-dom`、`react-router-dom`；devDeps `vite`、`typescript`、`@vitejs/plugin-react`、`vitest`、`@testing-library/react`（可选）；scripts `dev`/`build`(`tsc --noEmit && vite build`)/`test`(`vitest run`)。
- `vite.config.ts`：`server.proxy['/api'] = 'http://127.0.0.1:8000'`。
- `api.ts`：`api<T>(path, method='GET', body?)`——`fetch('/api'+path, {credentials:'include', ...})`，401 抛登录失效，非 2xx 抛 `detail` 文案。
- `format.ts`：`formatTime(seconds: number|null): string`（null→'—'）、`submissionLabel(status): string`（correct→'答案正确'、incorrect→'答案错误'、already_solved→'已解出，不重复计分'）。
- `theme.css`：黑绿主题变量与基础样式（背景 `#050805`/`#0a120c`、卡片 `#0d1a12`、边框 `#123b2a`、主绿 `#00e88f`、次绿 `#16a34a`、错误 `#f43f5e`、文字 `#d1f7e5`、次要 `#5c7a68`、等宽字体）。

- [ ] **步骤 1：编写失败的测试 `frontend/src/format.test.ts`**

断言：`formatTime(null)==='—'`；`submissionLabel('correct')==='答案正确'`；`submissionLabel('already_solved')==='已解出，不重复计分'`。

- [ ] **步骤 2：运行测试验证失败**

运行：`npm test --prefix frontend -- --run tests/format` 或 `npm test --prefix frontend`
预期：FAIL（模块未定义）。

- [ ] **步骤 3：实现 `format.ts` 与骨架文件**

按 Interfaces 建文件；`App.tsx` 先渲染空壳 + 路由占位。

- [ ] **步骤 4：运行测试验证通过**

运行：`npm test --prefix frontend`
预期：PASS（format 测试通过）。

- [ ] **步骤 5：类型检查与构建通过**

运行：`npm run build --prefix frontend`
预期：PASS（`tsc --noEmit` 与 `vite build` 无错误）。

- [ ] **步骤 6：记录进度**

更新 `docs/progress.md`。

---

### 任务 8：登录注册与比赛列表

**文件：**
- 创建：`frontend/src/auth.tsx`、`frontend/src/pages/ContestList.tsx`
- 修改：`frontend/src/App.tsx`（路由：`/`→ContestList，未登录→auth）、`frontend/src/api.ts`（如需要）

**Interfaces：**
- `auth.tsx`：登录/注册表单，黑绿主题；成功后存当前用户（`useContext` 的 `AuthContext`，`me` 状态），失败展示 `detail` 文案。
- `ContestList.tsx`：`GET /api/contests` 渲染卡片（标题、个人赛/团队赛标签、起止时间、状态），点击进入 `/contest/:id`。

- [ ] **步骤 1：编写失败测试**

无新增纯函数（UI 交互，靠构建验证）；若抽取 `contestStatusLabel(status)` 加入 `format.ts` 并测 `draft/running/ended` 文案。

- [ ] **步骤 2：构建验证**

运行：`npm run build --prefix frontend`
预期：PASS。

- [ ] **步骤 3：实现 `auth.tsx`、`ContestList.tsx` 与路由**

按 Interfaces；`App.tsx` 用 `AuthContext.Provider` 包裹，未登录跳登录页。

- [ ] **步骤 4：构建验证**

运行：`npm run build --prefix frontend`
预期：PASS。

- [ ] **步骤 5：记录进度**

更新 `docs/progress.md`。

---

### 任务 9：比赛页（题目/报名组队/排行榜）与提交

**文件：**
- 创建：`frontend/src/pages/Contest.tsx`、`frontend/src/pages/ChallengeDetail.tsx`
- 修改：`frontend/src/App.tsx`（挂 `/contest/:id` 路由）

**Interfaces：**
- `Contest.tsx`：三个 Tab。
  - 题目：`GET /api/contests/{id}/challenges`，按 `category`/`difficulty` 过滤；卡片显示分值、`solved` 标记；点击打开 `ChallengeDetail`。
  - 报名与队伍：`GET /api/contests/{id}/participation`；个人赛“报名”按钮（`POST /register`）；团队赛建队（`POST /teams`）、展示邀请码、加入（`POST /teams/join`）。
  - 排行榜：`GET /api/contests/{id}/scoreboard`，表格名次/队名/得分，当前队伍高亮。
- `ChallengeDetail.tsx`：描述、附件列表（下载链接）、Flag 输入框与提交按钮（`POST .../submit`），按 `submissionLabel` 显示结果并刷新题目列表的 `solved`。

- [ ] **步骤 1：构建验证（先于实现，确认路由占位不报错）**

运行：`npm run build --prefix frontend`
预期：PASS（占位页面）。

- [ ] **步骤 2：实现 `Contest.tsx`、`ChallengeDetail.tsx`**

按 Interfaces。

- [ ] **步骤 3：构建验证**

运行：`npm run build --prefix frontend`
预期：PASS。

- [ ] **步骤 4：端到端浏览器验证**

启动后端（`uvicorn`）与前端（`npm run dev`），浏览器走通：注册 → 登录 → 报名 → 看题 → 提交 → 排行榜，黑绿主题正确渲染。

- [ ] **步骤 5：记录进度**

更新 `docs/progress.md`。

---

## 自检记录

- 规格覆盖：设计的 23 表落地（任务 1）、认证（任务 2）、比赛/报名/组队（任务 3）、题目/附件（任务 4）、提交/排名（任务 5）、seed（任务 6）、前端主题/API（任务 7）、登录/列表（任务 8）、比赛页/提交（任务 9）——对应设计的 §5–§9。
- 审查重点 5 条均有对应测试：任务 4（5）、任务 5（1/3/4/5）、任务 2（登录会话）。
- 类型一致性：时间戳全库 `Integer` Unix 秒；`competitions` 字段名 `start_at/end_at/status/mode/team_size` 前后一致；`score_ledger.idem_key` 格式在任务 1/5 一致。
