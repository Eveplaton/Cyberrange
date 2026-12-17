# Cyber Range 接口文档（API 文档）

- 后端框架：FastAPI（自动生成 OpenAPI：`docs/openapi.json`）
- 本地地址：`http://127.0.0.1:8000`
- 在线交互文档（Swagger UI）：`http://127.0.0.1:8000/docs`
- 接口范围：对齐第 14 周课件（登录 / 用户管理 / 角色与权限 / 创建比赛 / 赛事报名与本场名单）
- 数据模型：按 `docs/cyber_range_simple_oracle_v5.sql` 建立 v5 23 张表（SQLite + SQLAlchemy ORM）

## 认证与通用约定

- 登录成功后后端设置 **httpOnly Cookie** `cyber_token`（JWT，8 小时有效）；也可用 `Authorization: Bearer <token>`。
- 浏览器同源请求自动带 Cookie；`/docs` 里可先调 `POST /api/auth/login` 再调其他接口。
- 错误统一为业务码风格：`{"code": <HTTP 状态码>, "message": "中文提示", "data": null}`（401 未登录 / 账号停用，403 无权限，404 不存在，409 业务冲突，422 参数校验失败）。
- 成功响应：`{"code": 0, "message": "...", "data": ...}`（用户管理、角色、名单、参赛区等接口；部分列表接口直接返回数组）。
- 重名创建用户：`HTTP 200` + `{"code": 1001, "message": "用户名已存在", "data": null}`。

## 权限代码

| 权限代码 | 范围 | 说明 |
|---|---|---|
| `user:manage` | 全平台 | 管理用户：列表/搜索/创建/停用启用/重置密码 |
| `role:manage` | 全平台 | 管理角色：新建角色/分配角色 |
| `contest:manage` | 全平台 | 管理全部赛事（管理员角色默认拥有） |
| `competition:manage:<比赛id>` | 某场比赛 | 仅管理该场比赛（查看本场名单等） |

> `permissions` 表按 v5 SQL 只有 `id/code/name` 三列；权限接口响应里的 `competition_id`、`scope` 字段由 `code` 的 `competition:manage:` 前缀推导得出。

## 接口总览

| 分组 | 方法 | 路径 | 说明 | 权限 |
|---|---|---|---|---|
| 认证 | `POST` | `/api/auth/register` | 注册新账号（成功 201，不自动登录） | 公开 |
| 认证 | `POST` | `/api/auth/login`（别名 `POST /api/login`） | 登录（设置 cyber_token Cookie，并返回 token） | 公开 |
| 认证 | `GET` | `/api/auth/me` | 当前用户信息（含 permissions 权限清单） | 登录 |
| 认证 | `POST` | `/api/auth/logout`（别名 `POST /api/logout`） | 退出登录（清除 Cookie，204） | 登录 |
| 用户管理 | `GET` | `/api/users?q=` | 用户列表 / 按用户名搜索 | `user:manage` |
| 用户管理 | `POST` | `/api/users` | 创建用户（重名 HTTP 200 + code 1001） | `user:manage` |
| 用户管理 | `PATCH` | `/api/users/{user_id}/status` | 停用 / 启用用户（`active` / `ban`；不能停用自己） | `user:manage` |
| 用户管理 | `POST` | `/api/users/{user_id}/reset-password` | 重置用户密码 | `user:manage` |
| 用户管理 | `PUT` | `/api/users/{user_id}/roles` | 分配角色（覆盖保存；初始 admin 固定 409；与报名冲突 409） | `role:manage` |
| 角色与权限 | `GET` | `/api/permissions` | 权限列表（全平台权限 + 各比赛的管理权限） | 登录 |
| 角色与权限 | `GET` | `/api/roles` | 角色列表（含各自权限） | 登录 |
| 角色与权限 | `POST` | `/api/roles` | 新建角色（勾选权限） | `role:manage` |
| 角色与权限 | `DELETE` | `/api/roles/{role_id}` | 删除角色（同时解除已分配用户；内置 admin/player 不可删 409） | `role:manage` |
| 赛事与参赛区 | `GET` | `/api/contests` | 赛事列表（含 `can_manage`、`registered`、`participant_status` 标记） | 登录 |
| 赛事与参赛区 | `POST` | `/api/contests` | 创建比赛（标题 + 起止时间 Unix 秒；自动生成本场管理权限行） | `contest:manage` |
| 赛事与参赛区 | `DELETE` | `/api/contests/{contest_id}` | 删除比赛（级联清理本场报名/队伍、题目、提交、本场权限等关联数据） | `contest:manage` |
| 赛事与参赛区 | `GET` | `/api/contests/{contest_id}` | 赛事详情（含 `can_manage`、`registered`、`participant_status`） | 登录 |
| 赛事与参赛区 | `POST` | `/api/contests/{contest_id}/register` | 报名参赛（成功 201，个人赛自动建 1 人队，存 `teams` + `team_members`；本场管理员 409；重复报名 409；开赛后 409） | 登录 |
| 赛事与参赛区 | `GET` | `/api/contests/{contest_id}/participation` | 我的报名状态与参赛状态 `{registered, status}`（`status`: `active`/`banned`/`null`） | 登录 |
| 赛事与参赛区 | `GET` | `/api/contests/{contest_id}/play` | 进入参赛区（需已报名且未被本场停用，否则 403）；返回选手本场参赛信息（用户名、本场编号等） | 已报名 |
| 赛事与参赛区 | `GET` | `/api/contests/{contest_id}/participants` | 本场名单 | `competition:manage:<id>` 或 `contest:manage` |
| 赛事与参赛区 | `POST` | `/api/contests/{contest_id}/participants` | 按用户名添加用户到本场名单（body `{username}`） | `competition:manage:<id>` 或 `contest:manage` |
| 赛事与参赛区 | `DELETE` | `/api/contests/{contest_id}/participants/{user_id}` | 把用户移出本场名单（同时清理其本场报名/队伍） | `competition:manage:<id>` 或 `contest:manage` |
| 赛事与参赛区 | `PATCH` | `/api/contests/{contest_id}/participants/{user_id}/status` | 停用/启用本场选手（body `{"status": "banned" \| "active"}`） | `competition:manage:<id>` 或 `contest:manage` |
| 其他 | `GET` | `/api/health` | 健康检查 | 公开 |

## 关键接口示例

### 登录 `POST /api/auth/login`

请求：

```json
{ "username": "admin", "password": "admin12345" }
```

成功（HTTP 200）：

```json
{ "username": "admin", "role": "admin", "token": "<JWT>" }
```

失败（HTTP 401）：

```json
{ "code": 401, "message": "账号或密码有误，或账号已停用", "data": null }
```

### 用户列表 `GET /api/users?q=lin`

成功（HTTP 200）：

```json
{
  "code": 0,
  "message": "获取成功",
  "data": [
    { "id": 7, "username": "lin", "status": "active",
      "roles": [{ "id": 4, "code": "role_d5248b", "name": "新生赛裁判" }],
      "role_ids": [4] }
  ]
}
```

### 创建用户 `POST /api/users`

请求：

```json
{ "username": "lin", "password": "password123" }
```

成功（HTTP 200）：

```json
{ "code": 0, "message": "创建成功", "data": { "id": 7, "username": "lin" } }
```

用户名重复（HTTP 200）：

```json
{ "code": 1001, "message": "用户名已存在", "data": null }
```

无 `user:manage` 权限（HTTP 403）：

```json
{ "code": 403, "message": "当前账号没有执行此操作的权限", "data": null }
```

### 新建角色 `POST /api/roles`

请求：

```json
{ "name": "新生赛裁判", "permission_ids": [5] }
```

成功（HTTP 200）：

```json
{
  "code": 0,
  "message": "创建成功",
  "data": {
    "id": 4, "code": "role_d5248b", "name": "新生赛裁判",
    "permissions": [{ "id": 5, "code": "competition:manage:1", "name": "管理赛事 · 新生赛", "competition_id": 1 }],
    "permission_ids": [5]
  }
}
```

### 删除角色 `DELETE /api/roles/{role_id}`

成功（HTTP 200）：

```json
{ "code": 0, "message": "角色已删除", "data": null }
```

角色已分配给用户时也会删除对应的用户—角色关系；角色不存在 → 404；内置角色（`admin`、`player`）→ 409：

```json
{ "code": 409, "message": "内置角色不能删除", "data": null }
```

### 分配角色 `PUT /api/users/{user_id}/roles`

请求：

```json
{ "role_ids": [4] }
```

成功（HTTP 200）：

```json
{ "code": 0, "message": "保存成功", "data": null }
```

### 创建比赛 `POST /api/contests`

请求（`start_at` / `end_at` 为 Unix 秒，必须 `end_at > start_at`）：

```json
{ "title": "秋季赛", "start_at": 1797592460, "end_at": 1797765260 }
```

成功（HTTP 201，同时生成 `competition:manage:<id>` 权限行）：

```json
{
  "code": 0,
  "message": "创建成功",
  "data": {
    "id": 3, "title": "秋季赛",
    "start_at": 1797592460, "end_at": 1797765260,
    "status": "draft", "can_manage": true
  }
}
```

无 `contest:manage` 权限（HTTP 403）：

```json
{ "code": 403, "message": "当前账号没有执行此操作的权限", "data": null }
```

### 删除比赛 `DELETE /api/contests/{contest_id}`

成功（HTTP 200；同时清理该场比赛的报名/队伍、题目/提交、本场管理权限等关联数据）：

```json
{ "code": 0, "message": "比赛已删除", "data": null }
```

比赛不存在 → 404「比赛不存在」；无 `contest:manage` 权限（包括只有本场管理权限的账号）→ 403。

### 报名 `POST /api/contests/{contest_id}/register`

成功（HTTP 201）：

```json
{ "code": 0, "message": "报名成功", "data": { "contest_id": 2 } }
```

本场管理人员报名（HTTP 409）：

```json
{ "code": 409, "message": "本场赛事的管理人员不能报名参赛", "data": null }
```

### 进入参赛区 `GET /api/contests/{contest_id}/play`

成功（HTTP 200；返回选手本场参赛信息，`number` 为本场独立编号）：

```json
{
  "code": 0,
  "message": "可以进入参赛区",
  "data": {
    "contest_id": 2, "contest_title": "校赛",
    "user_id": 7, "username": "lin",
    "number": 1, "team_id": 3, "team_name": "lin", "status": "active"
  }
}
```

未报名 → 403「只有已报名的本场选手可以进入参赛区」；被本场停用 → 403「该选手已被本场停用，无法进入参赛区」；比赛不存在 → 404。

### 本场名单 `GET /api/contests/{contest_id}/participants`

成功（HTTP 200；`number` 为本场独立编号，按报名/加入先后从 1 开始，每场比赛各自编号；`id` 为用户编号，用于移除/停用接口；`status` 为选手本场状态 `active` / `banned`）：

```json
{ "code": 0, "message": "获取成功", "data": [{ "id": 7, "number": 1, "username": "lin", "status": "active" }] }
```

无本场管理权限（HTTP 403）：

```json
{ "code": 403, "message": "当前账号没有本场赛事的管理权限", "data": null }
```

### 添加本场名单 `POST /api/contests/{contest_id}/participants`

请求（按用户名添加；自动为本场创建 1 人队）：

```json
{ "username": "office-demo" }
```

成功（HTTP 201）：

```json
{ "code": 0, "message": "已添加到本场名单", "data": { "id": 8, "username": "office-demo" } }
```

用户不存在 → 404「用户不存在」；该用户已在本场名单中 → 409「该用户已在本场名单中」；目标用户是本场管理员 → 409「本场赛事的管理人员不能加入本场名单」。

### 移出本场名单 `DELETE /api/contests/{contest_id}/participants/{user_id}`

成功（HTTP 200；同时清理该用户在本场的报名/队伍）：

```json
{ "code": 0, "message": "已从本场名单移除", "data": null }
```

用户不在本场名单中 → 404「该用户不在本场名单中」。

### 停用 / 启用本场选手 `PATCH /api/contests/{contest_id}/participants/{user_id}/status`

请求：

```json
{ "status": "banned" }
```

停用成功（HTTP 200；选手仍留在名单中但无法进入参赛区）：

```json
{ "code": 0, "message": "已停用", "data": { "id": 7, "status": "banned" } }
```

重新启用传 `{"status": "active"}`，返回 `{"code": 0, "message": "已启用", "data": {"id": 7, "status": "active"}}`。用户不在本场名单中 → 404；无本场管理权限 → 403；`status` 不是 `active`/`banned` → 422。被停用的选手访问 `GET /api/contests/{id}/play` 返回 403「该选手已被本场停用，无法进入参赛区」。
