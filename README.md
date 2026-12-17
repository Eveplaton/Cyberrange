# Cyber Range · 网络靶场基础运维开发（第 15 周小组项目）

按第 14 周课件《网络靶场基础运维开发》实现的前后端 Web 平台，数据模型对齐 `docs/cyber_range_simple_oracle_v5.sql`（v5 23 张表）：

- 首页与导航：未登录时首页展示靶场介绍与「登录」按钮，点击进入登录页；登录后导航可进入「赛事」，有管理权限的账号可进入「后台」
- 登录与退出：用户名 + 密码登录，右上角显示当前账号并可退出；密码错误或账号停用时统一提示「账号或密码有误，或账号已停用」
- 注册与忘记密码：可自行注册账号；忘记密码提示联系管理员，由管理员在后台「用户管理」中重置
- 用户管理：按用户名搜索、创建用户（重名返回 HTTP 200 + `code: 1001`）、停用/启用、重置密码、分配角色
- 角色与权限：新建角色时可勾选全平台权限或某场比赛的管理权限，再把角色分配给用户；支持删除自定义角色
- 创建与删除比赛：拥有「管理赛事 (`contest:manage`)」权限的账号可在赛事列表填写标题与起止时间创建比赛（自动生成该场比赛的管理权限），也可点「删除比赛」删除比赛（二次确认，级联清理本场报名、队伍与权限等数据）
- 赛事报名与裁判：学生在赛事列表卡片或赛事详情页点「报名参赛」报名，报名后按钮变为「进入参赛区」并进入独立的参赛区页面（`/contest/:id/play`，显示选手用户名、本场独立编号与「已进入参赛区」状态；个人赛自动建 1 人队，存 `teams` + `team_members`）；被本场停用的选手显示「参赛资格已停用」；有本场管理权限的用户可查看本场名单；本场管理员不能报名本场
- 赛事管理界面：导航「赛事管理」列出当前账号有管理权限的赛事（`contest:manage` 管理赛事权限可管理全部赛事，本场管理权限只显示该场比赛），可按用户名把用户加入本场名单、停用/启用选手（停用后仍留在名单中但无法进入参赛区）、或将选手移出本场名单；赛事详情的「本场名单」Tab 也支持同样的添加/停用/移除操作

## 技术栈

| 层 | 技术 |
|---|---|
| 前端 | React 18 + TypeScript + Ant Design 6 + react-router-dom + Vite |
| 后端 | Python + FastAPI + SQLAlchemy 2.0 + SQLite |
| 认证 | JWT（httpOnly Cookie `cyber_token`，8 小时有效；也支持 `Authorization: Bearer <token>`） |
| 数据模型 | v5 23 张表（`docs/cyber_range_simple_oracle_v5.sql`，Oracle 类型映射到 SQLite） |
| 测试 | pytest（后端 51 项）、Vitest（前端 2 项） |

## 目录结构

```
Cyberrange/
├─ backend/
│  ├─ app/
│  │  ├─ main.py        # create_app 工厂：建表/迁移、统一错误响应、装配路由
│  │  ├─ models.py      # v5 23 张表模型（对齐 docs/cyber_range_simple_oracle_v5.sql）
│  │  ├─ auth.py        # 注册 / 登录 / 当前用户 / 退出
│  │  ├─ users.py       # 用户管理：列表搜索 / 创建 / 停用启用 / 重置密码 / 分配角色
│  │  ├─ roles.py       # 权限列表 / 角色列表 / 新建角色 / 删除角色
│  │  ├─ contests.py    # 赛事列表与详情 / 创建比赛 / 报名 / 参赛区 / 本场名单
│  │  ├─ rbac.py        # 全平台权限与本场管理权限判定
│  │  ├─ db.py          # 引擎、建表与旧库轻量迁移
│  │  ├─ seed.py        # 幂等初始化：角色、权限、admin、新生赛、校赛
│  │  ├─ security.py    # scrypt 加盐哈希、JWT 签发与校验
│  │  └─ deps.py / config.py / schemas.py / server.py
│  ├─ tests/            # pytest
│  ├─ requirements.txt
│  └─ pytest.ini
├─ src/                 # 前端源码
│  ├─ App.tsx           # 路由 + 顶部导航（赛事 / 赛事管理 / 后台）+ 账号菜单
│  ├─ auth.tsx          # 登录 / 注册 / 忘记密码提示
│  ├─ api.ts            # fetch 封装（带 Cookie、统一错误提示）
│  ├─ pages/Home.tsx        # 未登录首页：靶场介绍 + 登录入口（点击进入 /login）
│  ├─ pages/ContestManage.tsx # 赛事管理界面：管理有权限赛事的名单（添加/移除选手）
│  ├─ components/ParticipantManager.tsx # 本场名单管理组件（详情页「本场名单」与赛事管理页共用）
│  ├─ pages/Admin.tsx       # 后台：用户管理 + 角色管理（新建/删除）
│  ├─ pages/ContestList.tsx # 赛事列表 + 创建/删除比赛（有管理赛事权限时显示）
│  ├─ pages/Contest.tsx     # 赛事详情：报名与参赛区 / 本场名单管理
│  └─ pages/Play.tsx        # 参赛区页面：展示选手本场参赛信息（用户名、本场编号、状态）
├─ dist/                # 前端构建产物
├─ index.html  vite.config.ts  tsconfig.json  package.json
├─ docs/                # 接口文档、接口交接、答辩讲稿、v5 SQL
└─ deploy/              # systemd unit 与启动脚本
```

## 快速开始

### 1. 启动后端

```bash
cd backend
python -m venv .venv
source .venv/bin/activate          # Windows PowerShell: .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

export SESSION_KEY="$(openssl rand -hex 32)"   # 自己固定一个长随机串，seed 后不要改
export DATABASE_URL="sqlite:///cyber.db"
python -m app.seed
python -m uvicorn app.server:factory --factory --host 127.0.0.1 --port 8000
```

> 从旧版（7 表简化结构）升级时，启动/seed 会自动迁移 `backend/cyber.db` 到 v5 23 表结构并保留已有账号、角色、比赛与报名数据；也可以直接删除 `backend/cyber.db` 重新执行 `python -m app.seed`。

### 2. 启动前端（在仓库根目录执行）

```bash
npm install
npm run dev                        # 打开 http://127.0.0.1:5173
```

### 演示账号

| 账号 | 密码 | 说明 |
|---|---|---|
| `admin` | `admin12345` | 管理员（拥有全部全平台权限） |

`seed` 还会创建两场演示赛事：**新生赛**、**校赛**（未开始，可报名）。
首次 seed 前可用 `SEED_ADMIN_PASS=你的强密码` 覆盖默认管理员密码。

## 第 15 周现场演示步骤（对照课件）

1. 打开首页 → 点击「登录」进入登录页 → 先试一次错密码 → 提示「账号或密码有误，或账号已停用」；再用 `admin / admin12345` 登录 → 右上角显示当前账号，点开账号菜单可「退出登录」。
2. 登录后顶部导航有「赛事 / 后台」；有管理权限的账号才能看到「后台」。
3. 后台 → **用户管理** → 新建用户：创建 `lin`、`office-demo`（初始密码如 `password123`）。
4. 后台 → **角色管理** → 新建角色「账号管理员」，勾选「管理用户 (user:manage)」；新建角色「新生赛裁判」，勾选「管理赛事 · 新生赛 (competition:manage:<新生赛id>)」。
5. 后台 → 用户管理 → 对 `office-demo` 点「分配角色」→ 勾选「账号管理员」→ 保存；对 `lin` 点「分配角色」→ 勾选「新生赛裁判」→ 保存。
6. 退出 → 用 `office-demo` 登录 → 能打开后台并新建用户；角色管理页只读（提示没有「管理角色」权限）。
7. 退出 → 用 `lin` 登录 → 赛事列表中「新生赛」显示「本场管理员」→ 进入后可见「本场名单」Tab；报名本场会被拒绝（409「本场赛事的管理人员不能报名参赛」）。
8. `lin` 在赛事列表的「校赛」卡片上点「报名参赛」→ 按钮变为「进入参赛区」（也可进入校赛详情页点「报名参赛」）→ 点击「进入参赛区」进入参赛区页面（显示「参赛区 · 校赛」、选手 `lin`、本场编号 1、已进入参赛区状态）。
9. 退出 → `admin` 登录 → 后台 → 用户管理 → 停用 `lin` → 退出 → 用 `lin` 原密码登录 → 提示「账号或密码有误，或账号已停用」。
10. `admin` 登录 → 后台 → 启用 `lin` → 重置密码（如 `newpass123`）→ 退出 → 用 `lin / newpass123` 登录成功。
11. 忘记密码：由管理员在后台「用户管理」里点「重置密码」处理；登录页只提示联系管理员，不提供自助重置。
12. 注册：登录页点「创建账号」自行注册新账号，注册后用新账号登录。
13. 创建比赛（管理赛事权限）：在赛事列表顶部填写标题、开始时间和结束时间 → 点「创建比赛」→ 赛事列表出现新比赛并显示「本场管理员」，角色管理页的权限列表里出现新的「管理赛事 · <比赛标题> (`competition:manage:<id>`)」。卡片上的「删除比赛」可删除该比赛（需 `contest:manage` 权限，二次确认后级联清理本场数据）。
14. 赛事管理界面：用 `lin`（新生赛裁判）登录 → 顶部导航点「赛事管理」只看到「新生赛」Tab → 在「添加选手」输入普通用户的用户名（如 `office-demo`）→ 点「添加到名单」→ 名单表格出现该用户；点「移除」并确认可把选手移出名单。用 `admin`（管理赛事权限）登录可在「赛事管理」的「新生赛」「校赛」Tab 之间切换，分别管理两场比赛的名单（包括校赛）。

> 课件里的「小A」演示账号即 `lin`，普通用户即 `office-demo`。

## 权限模型

角色—权限通过 `role_permissions` 关联，用户—角色通过 `user_roles` 关联（`user_roles.competition_id = 0` 表示全局角色分配）。

**全平台权限**（`permissions.code` 不以 `competition:manage:` 开头）：

| 权限代码 | 说明 |
|---|---|
| `user:manage` | 管理用户：列表/搜索/创建/停用启用/重置密码 |
| `role:manage` | 管理角色：新建角色/删除角色/分配角色 |
| `contest:manage` | 管理全部赛事，并可创建比赛（管理员默认拥有） |

**赛事级权限**：`permissions.code = competition:manage:<比赛编号>`，只管理该场比赛（查看本场名单等）；创建比赛时自动生成对应权限行。

规则：
- 初始管理员 `admin` 的角色固定（修改返回 409）。
- 本场赛事的管理人员不能报名本场（409）。
- 给已报名某场的用户分配该场管理角色时返回 409。
- 管理员角色（admin）拥有全部权限；`office-demo` 只拥有 `user:manage`，因此角色管理只读。
- 没有 `role:manage` 的账号可以查看角色列表（`GET /api/roles`），但不能新建/删除角色。
- 内置角色 `admin`、`player` 不能删除（409）；删除自定义角色会解除已分配用户的该角色。
- 本场名单管理：拥有 `competition:manage:<比赛id>` 或 `contest:manage` 的账号可查看本场名单、按用户名添加选手、停用/启用选手、移除选手；本场管理员不能加入本场名单（409）；被停用的选手仍在名单中（状态 `banned`）但无法进入参赛区；被移出名单的用户同时失去本场报名与参赛区资格。名单中的「编号」是**本场独立编号**（按报名/加入先后从 1 开始，每场比赛各自编号，不是全局用户 id）。

## 主要接口

| 接口 | 说明 |
|---|---|
| `POST /api/auth/register` | 注册（不自动登录，需再登录） |
| `POST /api/auth/login`（别名 `POST /api/login`） | 登录（设置 Cookie 并返回 token） |
| `GET /api/auth/me` | 当前用户（含 `permissions` 列表） |
| `POST /api/auth/logout` | 退出 |
| `GET /api/users?q=` | 用户列表/搜索（`user:manage`） |
| `POST /api/users` | 创建用户（`user:manage`；重名 HTTP 200 + `code: 1001`） |
| `PATCH /api/users/{id}/status` | 停用/启用（`user:manage`） |
| `POST /api/users/{id}/reset-password` | 重置密码（`user:manage`） |
| `PUT /api/users/{id}/roles` | 分配角色（`role:manage`） |
| `GET /api/permissions` | 权限列表（全平台 + 各比赛管理权限） |
| `GET /api/roles`、`POST /api/roles`、`DELETE /api/roles/{id}` | 角色查看 / 新建角色 / 删除角色（`role:manage`；内置 admin/player 不可删，删除时解除用户分配） |
| `GET /api/contests`、`GET /api/contests/{id}` | 赛事列表 / 详情（含 `can_manage`、`registered` 是否已报名、`participant_status` 本场参赛状态 `active`/`banned`） |
| `POST /api/contests` | 创建比赛（`contest:manage`；`title` + `start_at` + `end_at` Unix 秒；自动生成本场管理权限行） |
| `DELETE /api/contests/{id}` | 删除比赛（`contest:manage`；级联清理本场报名/队伍、题目、提交、本场权限等） |
| `POST /api/contests/{id}/register` | 报名参赛（个人赛自动建 1 人队） |
| `GET /api/contests/{id}/participation` | 我的报名状态与参赛状态 `{registered, status}` |
| `GET /api/contests/{id}/play` | 进入参赛区（需已报名且未被本场停用；返回选手本场参赛信息 `contest_id/contest_title/username/number/team_name/status` 等） |
| `GET /api/contests/{id}/participants` | 本场名单（`competition:manage:<id>` 或 `contest:manage`）；每场名单的 `number` 独立从 1 开始编号 |
| `POST /api/contests/{id}/participants` | 按用户名添加选手到本场名单（本场管理权限或 `contest:manage`；body `{username}`） |
| `DELETE /api/contests/{id}/participants/{user_id}` | 从本场名单移除选手（本场管理权限或 `contest:manage`；同时清理其本场报名/队伍） |
| `PATCH /api/contests/{id}/participants/{user_id}/status` | 停用/启用本场选手（`{"status": "banned" \| "active"}`；停用后无法进入参赛区） |

响应约定：成功为 `{code: 0, message, data}`；重名 `HTTP 200 + code 1001`；业务错误使用 HTTP 状态码并返回 `{code: 状态码, message: 中文提示, data: null}`。
FastAPI 自动接口文档：本地 `http://127.0.0.1:8000/docs`；完整说明见 `docs/API文档.md`。

## 数据模型（v5 23 张表）

完整 Oracle DDL 见 `docs/cyber_range_simple_oracle_v5.sql`，SQLite 中的表由 `backend/app/models.py` 按相同表名/字段建立：

| 分组 | 表 | 说明 |
|---|---|---|
| 平台 RBAC（5） | `users`、`roles`、`permissions`、`user_roles`、`role_permissions` | 账号、角色、权限（全平台 + 赛事级 code）与两张关联表 |
| 赛事与队伍（5） | `competitions`、`blood_rules`、`teams`、`team_members`、`team_invites` | 赛事（起止时间、状态、暂停/暗色标记）；个人赛报名 = 1 人队（`teams` + `team_members`）；血奖与邀请码表预留 |
| 日志与公告（2） | `audit_logs`、`announcements` | 审计日志、赛事公告（预留） |
| 题目与报告（5） | `challenges`、`challenge_attachments`、`challenge_images`、`challenge_image_ports`、`writeups` | 题目、附件、容器镜像/端口模板、WriteUp（预留） |
| 动态实例（3） | `instances`、`instance_containers`、`container_port_mappings` | 动态题实例与端口映射（预留） |
| 提交与排名（3） | `submissions`、`cheat_logs`、`score_ledger` | 提交记录、反作弊日志、积分流水（预留） |

> 本期业务功能使用 RBAC 5 张表、`competitions` 与 `teams`/`team_members`；其余表按 v5 SQL 一并建出，供后续 CTF 模块扩展。

## 测试

```bash
# 后端（仓库根目录）
.venv/Scripts/python -m pytest backend/tests -q     # 51 passed（Linux/macOS 用 .venv/bin/python）

# 前端（仓库根目录）
npm test                           # 2 passed
npm run build                      # tsc --noEmit + vite build
```

## 部署（nginx 要点）

- 前端构建产物在 `dist/`（仓库根目录），nginx `root` 指向它；`location /` 使用 `try_files $uri $uri/ /index.html;`。
- `location /api/ { proxy_pass http://127.0.0.1:8000; }`。
- 如需展示 FastAPI 文档，再加：
  ```nginx
  location /docs { proxy_pass http://127.0.0.1:8000; }
  location /openapi.json { proxy_pass http://127.0.0.1:8000; }
  ```
- 后端用 `deploy/cyber-range.service`（systemd）或 `deploy/start.sh` 常驻，环境变量放 `backend/.env`。

## 分工与验证（组内填写）

- 后端：账号与权限（`rbac.py`、`users.py`、`roles.py`）、赛事与报名（`contests.py`）、认证（`auth.py`）
- 前端：导航与后台页（`Admin.tsx`）、登录/注册/忘记密码（`auth.tsx`）、赛事页（`ContestList.tsx`、`Contest.tsx`）
- 验证方式：后端 51 项 pytest + 前端构建 + 按上面 14 步演示清单逐条浏览器验证

## 已知限制

- 忘记密码需由管理员在后台「用户管理」中重置（不提供自助重置）。
- Cookie 未设置 `Secure`，HTTPS 部署时请注意。
- 界面支持创建、删除比赛，暂不提供编辑比赛入口；题目、Flag、排行榜等 CTF 功能未实现接口，仅建好对应数据表。
