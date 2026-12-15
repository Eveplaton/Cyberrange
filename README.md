# Cyber Range · 网络靶场基础运维开发（第 15 周小组项目）

以第 14 周课件《网络靶场基础运维开发》为蓝本实现的前后端 Web 平台：**登录/退出、用户管理、角色与权限（全平台 + 某场比赛管理权限）、赛事报名与参赛区、本场名单**；同时保留了 CTF 做题闭环（题目、附件、Flag 提交、排行榜）。

## 技术栈

| 层 | 技术 |
|---|---|
| 前端 | React 18 + TypeScript + Vite + react-router-dom（自写黑绿主题 CSS） |
| 后端 | Python + FastAPI + SQLAlchemy 2.0 + SQLite |
| 认证 | JWT（httpOnly Cookie；同时支持 `Authorization: Bearer <token>`） |
| 测试 | pytest（后端 47 项）、Vitest（前端 4 项） |

## 目录结构

```
Cyberrange/
├─ backend/
│  ├─ app/
│  │  ├─ main.py        # create_app 工厂，装配各模块
│  │  ├─ auth.py        # 注册/登录/me/登出/忘记密码
│  │  ├─ users.py       # 用户管理（列表/搜索/创建/停用启用/重置密码/分配角色）
│  │  ├─ roles.py       # 角色与权限（权限列表/角色列表/新建角色/保存权限）
│  │  ├─ contests.py    # 赛事、报名/组队、本场名单、参赛区
│  │  ├─ challenges.py  # 题目、附件
│  │  ├─ scoring.py     # Flag 提交、排行榜
│  │  ├─ rbac.py        # 权限判定（has/require_permission、has/require_competition_permission）
│  │  ├─ models.py      # v5 23 表模型（permissions 增加 competition_id）
│  │  ├─ seed.py        # 幂等初始化：权限、管理员、演示赛事、演示选手
│  │  └─ ...
│  ├─ tests/            # pytest
│  ├─ requirements.txt
│  └─ pytest.ini
├─ src/                 # 前端源码（React + TS，位于仓库根目录）
│  ├─ App.tsx        # 路由 + 顶部导航（赛事 / 后台）
│  ├─ auth.tsx       # 登录 / 注册 / 忘记密码
│  ├─ pages/Admin.tsx     # 后台：用户管理 + 角色管理
│  ├─ pages/Contest.tsx   # 赛事页：题目 / 报名与队伍 / 排行榜 / 本场名单
│  ├─ pages/ContestList.tsx
│  └─ pages/ChallengeDetail.tsx
├─ dist/                # 前端构建产物（已随仓库提交）
├─ index.html  vite.config.ts  tsconfig.json  package.json
├─ docs/                # 设计/计划/进度/架构说明 PDF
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

### 2. 启动前端（在仓库根目录执行）

```bash
npm install
npm run dev                        # 打开 http://127.0.0.1:5173
```

### 演示账号

| 账号 | 密码 | 说明 |
|---|---|---|
| `admin` | `admin12345` | 管理员（拥有全部权限） |
| `demo` | `demo12345` | 演示选手（已报名示例赛） |

`seed` 还会创建两场演示赛事：**新生赛**、**校赛**（未开始，可报名）。
首次 seed 前可用 `SEED_ADMIN_PASS=你的强密码` 覆盖默认管理员密码。

## 第 15 周现场演示步骤（对照课件）

1. 打开首页 → 登录页；先用错误密码登录 → 提示「账号或密码有误，或账号已停用」；再用 `admin / admin12345` 登录 → 右上角显示 `admin · admin`，可「退出」。
2. 登录后顶部导航有「赛事 / 后台」；有管理权限的账号才能看到「后台」。
3. 后台 → **用户管理** → 新建用户：创建 `lin`、`office-demo`（初始密码如 `password123`）。
4. 后台 → **角色管理** → 新建角色「账号管理员」，勾选「管理用户 (user:manage)」；新建角色「新生赛裁判」，勾选「管理赛事 · 新生赛 (competition:manage:<新生赛id>)」。
5. 后台 → 用户管理 → 对 `office-demo` 点「分配角色」→ 勾选「账号管理员」→ 保存；对 `lin` 点「分配角色」→ 勾选「新生赛裁判」→ 保存。
6. 退出 → 用 `office-demo` 登录 → 能打开后台并新建用户；角色管理页只读（提示没有「管理角色」权限）。
7. 退出 → 用 `lin` 登录 → 赛事列表中「新生赛」显示「本场管理员」→ 进入后可见「本场名单」Tab；尝试报名本场 → 409「本场赛事的管理人员不能报名参赛」。
8. `lin` 进入「校赛」→ 报名与队伍 → 报名 → 出现「进入参赛区」→ 点击进入参赛区。
9. 退出 → `admin` 登录 → 后台 → 用户管理 → 停用 `lin` → 退出 → 用 `lin` 原密码登录 → 提示「账号或密码有误，或账号已停用」。
10. `admin` 登录 → 后台 → 启用 `lin` → 重置密码（如 `newpass123`）→ 退出 → 用 `lin / newpass123` 登录成功。
11. 登录页「忘记密码？」→ 输入账号与新密码也可自助重置（演示用；生产建议设 `ALLOW_SELF_RESET=false` 关闭）。

> 课件里的「小A」演示账号即 `lin`，普通用户即 `office-demo`。

## 权限模型

**全平台权限**（`permissions.competition_id` 为空）：

| 权限代码 | 说明 |
|---|---|
| `user:manage` | 管理用户：列表/搜索/创建/停用启用/重置密码 |
| `role:manage` | 管理角色：新建角色/保存角色权限/分配角色 |
| `contest:manage` | 管理全部赛事（管理员默认拥有） |

**赛事级权限**（`permissions.competition_id = 比赛编号`）：`competition:manage:<比赛编号>`，只管理该场比赛（查看本场名单等）。

规则：
- 初始管理员 `admin` 的角色固定（修改返回 409）。
- 本场赛事的管理人员不能报名本场（409）。
- 给已报名某场的用户分配该场管理角色时返回 409。
- 管理员角色（admin）拥有全部权限；`office-demo` 只拥有 `user:manage`，因此角色管理只读。

## 主要接口

| 接口 | 说明 |
|---|---|
| `POST /api/auth/register`、`POST /api/auth/login`（别名 `POST /api/login`，返回 token） | 注册 / 登录 |
| `GET /api/auth/me` | 当前用户（含 `permissions` 列表） |
| `POST /api/auth/logout` | 退出 |
| `POST /api/auth/forgot-password` | 忘记密码自助重置 |
| `GET /api/users?q=` | 用户列表/搜索（`user:manage`） |
| `POST /api/users` | 创建用户（`user:manage`；重名 HTTP 200 + `code: 1001`） |
| `PATCH /api/users/{id}/status` | 停用/启用（`user:manage`） |
| `POST /api/users/{id}/reset-password` | 重置密码（`user:manage`） |
| `PUT /api/users/{id}/roles` | 分配角色（`role:manage`） |
| `GET /api/permissions` | 权限列表（全平台 + 各比赛管理权限） |
| `GET /api/roles`、`POST /api/roles`、`PUT /api/roles/{id}/permissions` | 角色查看/新建/保存权限 |
| `GET /api/contests` | 赛事列表（含 `can_manage`） |
| `GET /api/contests/{id}/participants` | 本场名单（`competition:manage:<id>`） |
| `GET /api/contests/{id}/play` | 进入参赛区（需已报名） |
| 题目/附件/提交/排行榜等 | 原有 CTF 接口不变 |

FastAPI 自动接口文档：本地 `http://127.0.0.1:8000/docs`。

## 测试

```bash
# 后端
python -m pytest backend/tests -q          # 47 passed

# 前端（仓库根目录）
npm test                           # 4 passed
npm run build                      # tsc --noEmit + vite build
```

## 部署（nginx 要点）

- 前端构建产物在 `dist/`（仓库根目录），nginx `root` 指向它；`location /` 使用 `try_files $uri $uri/ /index.html;`。
- `location /api/ { proxy_pass http://127.0.0.1:8000; }`；`client_max_body_size 10m;`。
- 如需展示 FastAPI 文档，再加：
  ```nginx
  location /docs { proxy_pass http://127.0.0.1:8000; }
  location /openapi.json { proxy_pass http://127.0.0.1:8000; }
  ```
- 后端用 `deploy/cyber-range.service`（systemd）或 `deploy/start.sh` 常驻，环境变量放 `backend/.env`。

## 分工与验证（组内填写）

- 后端：账号与权限（`rbac.py`、`users.py`、`roles.py`）、赛事权限与参赛区（`contests.py`）、认证（`auth.py`）
- 前端：导航与后台页（`Admin.tsx`）、登录/注册/忘记密码（`auth.tsx`）、赛事页（`Contest.tsx`）
- 验证方式：后端 47 项 pytest + 前端构建 + 按上面 11 步演示清单逐条浏览器验证

## 已知限制

- 忘记密码自助重置仅用于课堂演示，公网部署请设 `ALLOW_SELF_RESET=false`（改用管理员后台重置）。
- Cookie 未设置 `Secure`，HTTPS 部署时请注意。
- Docker 动态题只建表未实现接口；本期以静态题为主。
