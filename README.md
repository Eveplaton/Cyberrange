# Cyber Range · 网络靶场基础运维开发（第 15 周小组项目）

按第 14 周课件《网络靶场基础运维开发》实现的前后端 Web 平台，只保留课件要求的范围：

- 首页与导航：未登录时首页就是登录入口；登录后导航可进入「赛事」，有管理权限的账号可进入「后台」
- 登录与退出：用户名 + 密码登录，右上角显示当前账号并可退出；密码错误或账号停用时统一提示「账号或密码有误，或账号已停用」
- 注册与忘记密码：可自行注册账号；忘记密码提示联系管理员，由管理员在后台「用户管理」中重置
- 用户管理：按用户名搜索、创建用户（重名返回 HTTP 200 + `code: 1001`）、停用/启用、重置密码、分配角色
- 角色与权限：新建角色时可勾选全平台权限或某场比赛的管理权限，再把角色分配给用户
- 赛事报名与裁判：学生在赛事详情报名后进入参赛区；有本场管理权限的用户可查看本场名单；本场管理员不能报名本场

## 技术栈

| 层 | 技术 |
|---|---|
| 前端 | React 18 + TypeScript + Ant Design 6 + react-router-dom + Vite |
| 后端 | Python + FastAPI + SQLAlchemy 2.0 + SQLite |
| 认证 | JWT（httpOnly Cookie `cyber_token`，8 小时有效；也支持 `Authorization: Bearer <token>`） |
| 测试 | pytest（后端 38 项）、Vitest（前端 2 项） |

## 目录结构

```
Cyberrange/
├─ backend/
│  ├─ app/
│  │  ├─ main.py        # create_app 工厂：建表、统一错误响应、装配路由
│  │  ├─ models.py      # 7 张表：users / roles / permissions / user_roles / role_permissions / competitions / competition_registrations
│  │  ├─ auth.py        # 注册 / 登录 / 当前用户 / 退出
│  │  ├─ users.py       # 用户管理：列表搜索 / 创建 / 停用启用 / 重置密码 / 分配角色
│  │  ├─ roles.py       # 权限列表 / 角色列表 / 新建角色
│  │  ├─ contests.py    # 赛事列表与详情 / 报名 / 参赛区 / 本场名单
│  │  ├─ rbac.py        # 全平台权限与场地级权限判定
│  │  ├─ seed.py        # 幂等初始化：角色、权限、admin、新生赛、校赛
│  │  ├─ security.py    # scrypt 加盐哈希、JWT 签发与校验
│  │  └─ deps.py / db.py / config.py / schemas.py / server.py
│  ├─ tests/            # pytest
│  ├─ requirements.txt
│  └─ pytest.ini
├─ src/                 # 前端源码
│  ├─ App.tsx           # 路由 + 顶部导航（赛事 / 后台）+ 账号菜单
│  ├─ auth.tsx          # 登录 / 注册 / 忘记密码提示
│  ├─ api.ts            # fetch 封装（带 Cookie、统一错误提示）
│  ├─ pages/Admin.tsx       # 后台：用户管理 + 角色管理
│  ├─ pages/ContestList.tsx # 赛事列表
│  └─ pages/Contest.tsx     # 赛事详情：报名与参赛区 / 本场名单
├─ dist/                # 前端构建产物
├─ index.html  vite.config.ts  tsconfig.json  package.json
├─ docs/                # 接口文档、接口交接、答辩讲稿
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

> 如果本地已有旧版本（含 CTF 功能）的 `backend/cyber.db`，先删除它再执行 `python -m app.seed`。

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

1. 打开首页 → 先试一次错密码 → 提示「账号或密码有误，或账号已停用」；再用 `admin / admin12345` 登录 → 右上角显示当前账号，点开账号菜单可「退出登录」。
2. 登录后顶部导航有「赛事 / 后台」；有管理权限的账号才能看到「后台」。
3. 后台 → **用户管理** → 新建用户：创建 `lin`、`office-demo`（初始密码如 `password123`）。
4. 后台 → **角色管理** → 新建角色「账号管理员」，勾选「管理用户 (user:manage)」；新建角色「新生赛裁判」，勾选「管理赛事 · 新生赛 (competition:manage:<新生赛id>)」。
5. 后台 → 用户管理 → 对 `office-demo` 点「分配角色」→ 勾选「账号管理员」→ 保存；对 `lin` 点「分配角色」→ 勾选「新生赛裁判」→ 保存。
6. 退出 → 用 `office-demo` 登录 → 能打开后台并新建用户；角色管理页只读（提示没有「管理角色」权限）。
7. 退出 → 用 `lin` 登录 → 赛事列表中「新生赛」显示「本场管理员」→ 进入后可见「本场名单」Tab；报名本场会被拒绝（409「本场赛事的管理人员不能报名参赛」）。
8. `lin` 进入「校赛」→ 点「报名参赛」→ 出现「进入参赛区」→ 点击进入参赛区。
9. 退出 → `admin` 登录 → 后台 → 用户管理 → 停用 `lin` → 退出 → 用 `lin` 原密码登录 → 提示「账号或密码有误，或账号已停用」。
10. `admin` 登录 → 后台 → 启用 `lin` → 重置密码（如 `newpass123`）→ 退出 → 用 `lin / newpass123` 登录成功。
11. 忘记密码：由管理员在后台「用户管理」里点「重置密码」处理；登录页只提示联系管理员，不提供自助重置。
12. 注册：登录页点「创建账号」自行注册新账号，注册后用新账号登录。

> 课件里的「小A」演示账号即 `lin`，普通用户即 `office-demo`。

## 权限模型

**全平台权限**（`permissions.competition_id` 为空）：

| 权限代码 | 说明 |
|---|---|
| `user:manage` | 管理用户：列表/搜索/创建/停用启用/重置密码 |
| `role:manage` | 管理角色：新建角色/分配角色 |
| `contest:manage` | 管理全部赛事（管理员默认拥有） |

**赛事级权限**（`permissions.competition_id = 比赛编号`）：`competition:manage:<比赛编号>`，只管理该场比赛（查看本场名单等）。

规则：
- 初始管理员 `admin` 的角色固定（修改返回 409）。
- 本场赛事的管理人员不能报名本场（409）。
- 给已报名某场的用户分配该场管理角色时返回 409。
- 管理员角色（admin）拥有全部权限；`office-demo` 只拥有 `user:manage`，因此角色管理只读。
- 没有 `role:manage` 的账号可以查看角色列表（`GET /api/roles`），但不能新建角色。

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
| `GET /api/roles`、`POST /api/roles` | 角色查看 / 新建角色（`role:manage`） |
| `GET /api/contests`、`GET /api/contests/{id}` | 赛事列表 / 详情（含 `can_manage`） |
| `POST /api/contests/{id}/register` | 报名参赛 |
| `GET /api/contests/{id}/participation` | 我的报名状态 |
| `GET /api/contests/{id}/play` | 进入参赛区（需已报名） |
| `GET /api/contests/{id}/participants` | 本场名单（`competition:manage:<id>` 或管理员） |

响应约定：成功为 `{code: 0, message, data}`；重名 `HTTP 200 + code 1001`；业务错误使用 HTTP 状态码并返回 `{code: 状态码, message: 中文提示, data: null}`。
FastAPI 自动接口文档：本地 `http://127.0.0.1:8000/docs`；完整说明见 `docs/API文档.md`。

## 数据模型（7 张表）

| 表 | 说明 |
|---|---|
| `users` | 账号：用户名、密码哈希、状态（`active` / `ban`） |
| `roles` | 角色：`admin`（管理员）、`player`（选手）及新建的角色 |
| `permissions` | 权限：`competition_id` 为空表示全平台权限，否则表示该场比赛的管理权限 |
| `user_roles` | 用户—角色（联合主键） |
| `role_permissions` | 角色—权限（联合主键） |
| `competitions` | 赛事：标题、起止时间、状态 |
| `competition_registrations` | 赛事报名：赛事—用户（联合主键） |

## 测试

```bash
# 后端（仓库根目录）
.venv/Scripts/python -m pytest backend/tests -q     # 38 passed（Linux/macOS 用 .venv/bin/python）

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
- 验证方式：后端 38 项 pytest + 前端构建 + 按上面 12 步演示清单逐条浏览器验证

## 已知限制

- 忘记密码需由管理员在后台「用户管理」中重置（不提供自助重置）。
- Cookie 未设置 `Secure`，HTTPS 部署时请注意。
- 赛事列表来自 `seed` 的「新生赛」「校赛」，界面不提供创建/删除赛事入口。
