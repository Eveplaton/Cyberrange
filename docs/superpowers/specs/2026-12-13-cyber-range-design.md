# Cyber Range 基础版 · 设计

状态：待用户批准。
日期：2026-12-13。

## 1. 意图与背景

做一个**基础的、能打 CTF 的前后端软件**：选手注册登录、查看比赛、报名（个人或组队）、浏览题目（按分类/难度）、提交静态 Flag、看排行榜。页面黑绿配色、简洁干净。

数据模型以已有的 `D:\DailyChat\cyber_range_simple_oracle_v5.sql`（23 表，Oracle 11g DDL）为蓝本落地，本地开发用 SQLite，生产可切 PostgreSQL。

## 2. 目标 / 非目标 / 反目标

**目标**
- 选手侧完整闭环：注册登录 → 比赛列表 → 报名/组队 → 题目列表（分类/难度）→ Flag 提交 → 排行榜。
- 后端按 v5 的 23 表落地数据模型，静态题（`is_dynamic=0`）计分与排名。
- 管理员能力：建比赛、建题、发布（通过 seed 脚本和 REST API 提供；前端管理界面不在本期）。

**非目标（本期不做）**
- Docker 动态环境题（`challenge_images / instances / instance_containers / container_port_mappings` 等表只建不实现 API）。
- 动态分值衰减、一血/血榜（`blood_rules`、`score_ledger.blood_rank` 只建不实现）。
- WriteUp（`writeups` 表只建不实现）、公告、作弊检测（`cheat_logs`）、审计导出。
- 前端管理界面（建赛/建题/审核）；用 seed 脚本 + 管理 API 代替。
- 报名审核：v5 没有报名审核表（`teams.status` 只有 `active|banned`），故报名即生效，不做 pending/approved 审核。

**反目标**
- 不让静态 Flag 以明文形式出现在 API 响应或前端可见处（后端只存摘要）。
- 不做无密码的“游客”模式；所有题目/提交/排名都需要登录。

## 3. 约束

- 本机 Windows，无 Docker、无 Oracle、无 PostgreSQL；本地用 SQLite 开发与测试。
- v5 是 Oracle 11g DDL：`NUMBER` / `VARCHAR2` / `CLOB` / `TIMESTAMP` / `SEQUENCE`。落地到 SQLite 需做类型映射（见 §5）。
- 单项目自包含于 `D:\ProjectLearning\cyber-range`，不依赖 `D:\CTF\ctf-platform`。
- 范围锁定为“基础闭环”，不做重负载：并发、压测、冻结榜单等留待后续。

## 4. 实现方案

讨论过的路径与取舍：

1. **改造 ctf-platform（Vue→React、换库）**：后端已有 49 项测试、功能多，但它的数据模型是自己一套表，与 v5 23 表是两套东西；改造数据层成本接近重写。放弃。
2. **复用 ctf-platform 后端、只重写前端**：最快，但后端表与 v5 冲突，且后端强制报名审核流程，与“基础可打”的诉求不完全一致。放弃。
3. **按 v5 从零写新后端 + 新 React 前端**（用户最终选择）：数据模型严格以 v5 23 表为蓝本，技术栈 React + TS + FastAPI 干净落地，无历史包袱；代价是后端功能从零写，但范围已锁定为基础闭环。采用。

技术栈：FastAPI + SQLAlchemy 2.0 + SQLite（开发）/PostgreSQL（生产）+ PyJWT；React 18 + Vite + TypeScript，不引 UI 组件库，手写黑绿主题 CSS。

## 5. 数据模型（v5 23 表落地）

23 表全部用 SQLAlchemy 建模（保持 schema 完整性），其中本期实现 API 的核心表：

`users`、`roles`、`permissions`、`user_roles`、`role_permissions`、`competitions`、`teams`、`team_members`、`team_invites`、`challenges`、`challenge_attachments`、`submissions`、`score_ledger`、`audit_logs`。

只建表、本期不做 API 的表：`blood_rules`、`announcements`、`challenge_images`、`challenge_image_ports`、`writeups`、`instances`、`instance_containers`、`container_port_mappings`、`cheat_logs`。

类型映射（Oracle → SQLite/SQLAlchemy）：

| Oracle | 落地 |
|---|---|
| `NUMBER(19)` | `Integer` 主键自增（SQLite 自增，不模拟 sequence） |
| `NUMBER(1)` | `Integer`（0/1） |
| `NUMBER(10,2)` | `Integer`（分值，基础版为整数） |
| `VARCHAR2(n)` | `String(n)` |
| `CLOB` | `Text` |
| `TIMESTAMP` | `Integer`（Unix 秒，跨库一致、前端易格式化） |

**对 v5 的落地偏差（明确标注）：**

1. `competitions` 补 `mode`（`individual|team`）与 `team_size`（默认 4）两个字段。v5 只有“solo contest = 1-person team”的注释，没有字段承载“个人/团队赛制”，落地必须补上。
2. 会话：v5 无 session 表，故用 **JWT（HS256，存 httpOnly Cookie）**，不新增表。
3. `challenges.static_flag` 存 **SHA-256 摘要**（加 pepper），不存明文；校验时比较摘要。
4. 个人赛报名落地为“自动建 1 人队”（`teams.name = 用户名`），与 v5“个人赛 = 1 人队”的设计意图一致；`team_members.member_role = captain`。
5. 时间戳统一为 Unix 秒整数（见映射表）。

## 6. API 设计（本期实现）

统一前缀 `/api`，返回 JSON；业务错误用 `HTTPException`（`detail` 为中文提示）。认证通过 httpOnly Cookie `cyber_token`。

**业务规则**
- 报名/组队：仅比赛未结束（`now < end_at`）且未开始（`now < start_at`）时允许，比赛开始后名单锁定。
- 看题/提交：仅 `status=running` 且 `start_at <= now < end_at`；`draft`（未开始）与 `ended` 均拒绝。
- 重复答对不重复计分：`score_ledger.idem_key = 'solve:{team_id}:{challenge_id}'` 唯一约束兜底。

**认证**
- `POST /api/auth/register` — `{username, password}` → 201
- `POST /api/auth/login` — `{username, password}` → 200，种 Cookie
- `GET /api/auth/me` — 当前用户与角色
- `POST /api/auth/logout` — 204，清 Cookie

**比赛**
- `GET /api/contests` — 列表（含 mode/status/时间）
- `POST /api/contests` — admin 建赛
- `GET /api/contests/{id}` — 详情

**报名 / 组队**
- `POST /api/contests/{id}/register` — 个人赛报名（建 1 人队）；团队赛返回 409 提示先组队
- `POST /api/contests/{id}/teams` — 团队赛建队，返回 `invite_code`
- `POST /api/contests/{id}/teams/join` — `{code}` 加入队伍
- `GET /api/contests/{id}/participation` — 我的报名/队伍状态

**题目**
- `GET /api/contests/{id}/challenges` — 已发布题目（含 `category`、`difficulty`、分值、`solved` 标记）
- `POST /api/contests/{id}/challenges` — admin 建题
- `POST /api/contests/{id}/challenges/{cid}/publish` — admin 发布
- `GET /api/contests/{id}/challenges/{cid}/attachments` — 附件列表
- `GET /api/contests/{id}/challenges/{cid}/attachments/{fid}` — 下载附件

**提交 / 排名**
- `POST /api/contests/{id}/challenges/{cid}/submit` — `{flag}` → `{status: correct|incorrect|already_solved, points}`
- `GET /api/contests/{id}/scoreboard` — `[{rank, team_id, name, score, last_score_at}]`

**管理（本期仅后端提供，供 seed/curl 使用，前端不渲染）**
- `POST /api/contests`、`POST /api/contests/{id}/challenges`、`POST .../publish`

## 7. 前端设计（React + TS，黑绿主题）

技术：React 18 + Vite + TypeScript + react-router-dom；状态用 `useState`/`useContext`，不引 Redux；`fetch` 封装（`credentials: 'include'`），Vite dev proxy 将 `/api` 转发到 `127.0.0.1:8000`。

页面（选手侧闭环）：
1. **登录 / 注册**：黑绿大标题 “CAPTURE THE FLAG”，账号密码表单。
2. **比赛列表**：卡片列出比赛（个人赛/团队赛标签、起止时间、状态）。
3. **比赛页**（Tab）：
   - 题目：按分类（Web/Pwn/Crypto/Misc/Reverse）与难度（easy/medium/hard/insane）筛选，卡片显示分值、已解决状态。
   - 报名与队伍：个人赛一键报名；团队赛建队/邀请码加入。
   - 排行榜：名次/队名/得分，当前队伍高亮。
4. **题目详情**：描述、附件下载、Flag 提交框，提交后显示“正确/错误/已解出”。

主题（手写 CSS，不引组件库）：
- 背景 `#050805` / `#0a120c`，卡片 `#0d1a12`，边框 `#123b2a`。
- 主绿 `#00e88f`（按钮/强调/正确），次绿 `#16a34a`，警示 `#f43f5e`（错误）。
- 文字 `#d1f7e5`，次要 `#5c7a68`；标题与 Flag 用等宽字体（`Consolas / monospace`）。
- 简洁：无阴影堆叠、圆角小、留白克制。

## 8. 项目结构

```
cyber-range/
├── backend/
│   ├── app/
│   │   ├── main.py        # FastAPI app 工厂、路由挂载
│   │   ├── config.py      # pydantic-settings
│   │   ├── db.py          # engine/session
│   │   ├── models.py      # v5 23 表 SQLAlchemy 模型
│   │   ├── schemas.py     # Pydantic 请求/响应
│   │   ├── security.py    # scrypt 哈希、JWT
│   │   ├── deps.py        # current_user / require_role
│   │   ├── auth.py        # 认证路由
│   │   ├── contests.py    # 比赛/报名/组队
│   │   ├── challenges.py  # 题目/附件
│   │   └── scoring.py     # 提交/排名
│   ├── seed.py            # 建库 + 预置角色/admin/示例比赛与题目
│   ├── requirements.txt
│   ├── pytest.ini
│   └── tests/             # test_auth / test_contests / test_challenges / test_scoring
├── frontend/
│   ├── package.json  vite.config.ts  tsconfig.json  index.html
│   └── src/  main.tsx  App.tsx  api.ts  theme.css  pages/…
└── docs/superpowers/specs/2026-12-13-cyber-range-design.md
```

## 9. 验收标准

- 后端 `pytest` 通过：注册/登录/me、建赛、个人报名、团队建队与加入、建题与发布、提交（正确/错误/重复不重复计分）、排行榜排序。
- 前端 `tsc` 与 `vite build` 通过；浏览器走通：注册 → 登录 → 报名 → 看题 → 提交 → 排行榜，黑绿主题正确渲染。
- `seed.py` 一键生成可打状态：admin 账号 + 一个示例比赛 + 若干已发布静态题（含 Flag）。

## 10. 留给建造者决定

- 具体 CSS 细节、配色微调、错误文案措辞。
- 前端测试框架（Vitest）是否本期引入。
- 附件存储目录（默认 `backend/uploads`，静态挂载）。
- 是否引入 Alembic（本期用 `create_all` + seed，不引入）。
