# Cyber Range 接口文档（API 文档）

- 生成时间：2026-12-15
- 后端框架：FastAPI（自动生成 OpenAPI：`docs/openapi.json`）
- 本地地址：`http://127.0.0.1:8000`
- 在线交互文档（Swagger UI）：`http://localhost:8000/docs`
- 接口数量：31 个路径，37 个操作

## 认证与通用约定

- 登录成功后后端设置 **httpOnly Cookie** `cyber_token`（JWT，8 小时有效）；也可用 `Authorization: Bearer <token>`。
- 浏览器同源请求自动带 Cookie；`/docs` 里可先调 `POST /api/auth/login` 再调其他接口。
- 错误：HTTP 状态码 4xx/5xx + `{"detail": "中文提示"}`（401 未登录，403 无权限，404 不存在，409 业务冲突，422 参数校验失败）。
- 课件风格的业务响应：`{"code": 0, "message": "...", "data": ...}`（用户管理 / 角色 / 报名名单 / 参赛区等接口使用；重名 `code: 1001`）。

## 权限代码

| 权限代码 | 说明 |
|---|---|
| `user:manage` | 管理用户（列表/搜索/创建/停用启用/重置密码） |
| `role:manage` | 管理角色（新建角色/保存权限/分配角色） |
| `contest:manage` | 管理全部赛事（管理员） |
| `competition:manage:<比赛id>` | 仅管理该场比赛（本场名单等） |

## 接口总览

| 分组 | 方法 | 路径 | 说明 | 权限 |
|---|---|---|---|---|
| 认证 | `POST` | `/api/auth/forgot-password` | 忘记密码：输入账号与新密码自助重置（课堂演示用，可被 ALLOW_SELF_RESET=false 关闭） | 公开 |
| 认证 | `POST` | `/api/auth/login` | 登录（设置 cyber_token Cookie，并返回 token） | 公开 |
| 认证 | `POST` | `/api/auth/logout` | 退出登录（清除 Cookie） | 登录 |
| 认证 | `GET` | `/api/auth/me` | 当前用户信息（含 permissions 权限清单） | 登录 |
| 认证 | `POST` | `/api/auth/register` | 注册新账号（成功后自动登录并种 Cookie） | 公开 |
| 认证 | `POST` | `/api/login` | 登录别名（与 /api/auth/login 相同） | 公开 |
| 认证 | `POST` | `/api/logout` | 退出登录别名 | 登录 |
| 用户管理 | `GET` | `/api/users` | 用户列表 / 按用户名搜索（?q=） | user:manage |
| 用户管理 | `POST` | `/api/users` | 创建用户（重名时 HTTP 200 + code 1001） | user:manage |
| 用户管理 | `POST` | `/api/users/{user_id}/reset-password` | 重置用户密码 | user:manage |
| 用户管理 | `PUT` | `/api/users/{user_id}/roles` | 分配角色（覆盖保存；初始 admin 角色固定，409） | role:manage |
| 用户管理 | `PATCH` | `/api/users/{user_id}/status` | 停用 / 启用用户（active | ban） | user:manage |
| 角色与权限 | `GET` | `/api/permissions` | 权限列表（全平台权限 + 各比赛的管理权限） | 登录 |
| 角色与权限 | `GET` | `/api/roles` | 角色列表（含各自权限） | 登录 |
| 角色与权限 | `POST` | `/api/roles` | 新建角色（勾选权限） | role:manage |
| 角色与权限 | `PUT` | `/api/roles/{role_id}/permissions` | 保存角色权限（admin 角色权限固定，409） | role:manage |
| 赛事与参赛区 | `GET` | `/api/contests` | 比赛列表（含 can_manage 标记） | 登录 |
| 赛事与参赛区 | `POST` | `/api/contests` | 创建比赛 | admin |
| 赛事与参赛区 | `DELETE` | `/api/contests/{contest_id}` | 删除比赛（级联删除报名/题目/成绩等） | admin |
| 赛事与参赛区 | `GET` | `/api/contests/{contest_id}` | 比赛详情（含 can_manage） | 登录 |
| 赛事与参赛区 | `GET` | `/api/contests/{contest_id}/participants` | 本场名单 | 本场管理权限（competition:manage:<id>） |
| 赛事与参赛区 | `GET` | `/api/contests/{contest_id}/participation` | 我的报名 / 队伍状态 | 登录 |
| 赛事与参赛区 | `GET` | `/api/contests/{contest_id}/play` | 进入参赛区（需已报名） | 已报名 |
| 赛事与参赛区 | `POST` | `/api/contests/{contest_id}/publish` | 开赛（status → running） | admin |
| 赛事与参赛区 | `POST` | `/api/contests/{contest_id}/register` | 报名（个人赛自动建 1 人队；本场管理人员不能报名，409） | 登录 |
| 赛事与参赛区 | `GET` | `/api/contests/{contest_id}/scoreboard` | 排行榜 | 登录 |
| 赛事与参赛区 | `POST` | `/api/contests/{contest_id}/teams` | 创建队伍（团队赛） | 登录 |
| 赛事与参赛区 | `POST` | `/api/contests/{contest_id}/teams/join` | 用邀请码加入队伍（团队赛） | 登录 |
| 题目与附件 | `GET` | `/api/contests/{contest_id}/challenges` | 题目列表（选手需已报名且比赛 running；管理员看全部） | 登录 |
| 题目与附件 | `POST` | `/api/contests/{contest_id}/challenges` | 创建题目（admin） | admin |
| 题目与附件 | `DELETE` | `/api/contests/{contest_id}/challenges/{challenge_id}` | 删除题目（级联） | admin |
| 题目与附件 | `GET` | `/api/contests/{contest_id}/challenges/{challenge_id}/attachments` | 附件列表 | admin 或 已报名+running 的选手 |
| 题目与附件 | `POST` | `/api/contests/{contest_id}/challenges/{challenge_id}/attachments` | 上传附件（≤10 MiB） | admin |
| 题目与附件 | `GET` | `/api/contests/{contest_id}/challenges/{challenge_id}/attachments/{attachment_id}` | 下载附件 | admin 或 已报名+running 的选手 |
| 题目与附件 | `POST` | `/api/contests/{contest_id}/challenges/{challenge_id}/publish` | 发布题目 | admin |
| 提交与排行榜 | `POST` | `/api/contests/{contest_id}/challenges/{challenge_id}/submit` | 提交 Flag，返回 correct / incorrect / already_solved | 已报名 + 比赛 running |
| 其他 | `GET` | `/api/health` | 健康检查 | 公开 |

## 认证

### `POST /api/auth/forgot-password`

- **说明**：忘记密码：输入账号与新密码自助重置（课堂演示用，可被 ALLOW_SELF_RESET=false 关闭）
- **权限**：公开

**请求体**（application/json · ForgotPasswordInput，必填=True）

| 字段 | 类型 | 必填 | 约束 |
|---|---|---|---|
| `username` | string | 是 | 最短=3，最长=64 |
| `new_password` | string | 是 | 最短=8，最长=128 |

**响应状态码**：`200`（另有 `422` 参数校验失败）

### `POST /api/auth/login`

- **说明**：登录（设置 cyber_token Cookie，并返回 token）
- **权限**：公开

**请求体**（application/json · Credentials，必填=True）

| 字段 | 类型 | 必填 | 约束 |
|---|---|---|---|
| `username` | string | 是 | 最短=3，最长=64，正则=^[a-zA-Z0-9_-]+$ |
| `password` | string | 是 | 最短=8，最长=128 |

**响应状态码**：`200`（另有 `422` 参数校验失败）

### `POST /api/auth/logout`

- **说明**：退出登录（清除 Cookie）
- **权限**：登录

**响应状态码**：`204`

### `GET /api/auth/me`

- **说明**：当前用户信息（含 permissions 权限清单）
- **权限**：登录

**响应状态码**：`200`

### `POST /api/auth/register`

- **说明**：注册新账号（成功后自动登录并种 Cookie）
- **权限**：公开

**请求体**（application/json · Credentials，必填=True）

| 字段 | 类型 | 必填 | 约束 |
|---|---|---|---|
| `username` | string | 是 | 最短=3，最长=64，正则=^[a-zA-Z0-9_-]+$ |
| `password` | string | 是 | 最短=8，最长=128 |

**响应状态码**：`201`（另有 `422` 参数校验失败）

### `POST /api/login`

- **说明**：登录别名（与 /api/auth/login 相同）
- **权限**：公开

**请求体**（application/json · Credentials，必填=True）

| 字段 | 类型 | 必填 | 约束 |
|---|---|---|---|
| `username` | string | 是 | 最短=3，最长=64，正则=^[a-zA-Z0-9_-]+$ |
| `password` | string | 是 | 最短=8，最长=128 |

**响应状态码**：`200`（另有 `422` 参数校验失败）

### `POST /api/logout`

- **说明**：退出登录别名
- **权限**：登录

**响应状态码**：`204`

## 用户管理

### `GET /api/users`

- **说明**：用户列表 / 按用户名搜索（?q=）
- **权限**：user:manage

**参数**

| 名称 | 位置 | 类型 | 必填 | 说明 |
|---|---|---|---|---|
| `q` | query | string | 否 |  |

**响应状态码**：`200`（另有 `422` 参数校验失败）

### `POST /api/users`

- **说明**：创建用户（重名时 HTTP 200 + code 1001）
- **权限**：user:manage

**请求体**（application/json · UserCreate，必填=True）

| 字段 | 类型 | 必填 | 约束 |
|---|---|---|---|
| `username` | string | 是 | 最短=3，最长=64，正则=^[a-zA-Z0-9_-]+$ |
| `password` | string | 是 | 最短=8，最长=128 |

**响应状态码**：`200`（另有 `422` 参数校验失败）

### `POST /api/users/{user_id}/reset-password`

- **说明**：重置用户密码
- **权限**：user:manage

**参数**

| 名称 | 位置 | 类型 | 必填 | 说明 |
|---|---|---|---|---|
| `user_id` | path | integer | 是 |  |

**请求体**（application/json · PasswordResetInput，必填=True）

| 字段 | 类型 | 必填 | 约束 |
|---|---|---|---|
| `password` | string | 是 | 最短=8，最长=128 |

**响应状态码**：`200`（另有 `422` 参数校验失败）

### `PUT /api/users/{user_id}/roles`

- **说明**：分配角色（覆盖保存；初始 admin 角色固定，409）
- **权限**：role:manage

**参数**

| 名称 | 位置 | 类型 | 必填 | 说明 |
|---|---|---|---|---|
| `user_id` | path | integer | 是 |  |

**请求体**（application/json · RolesInput，必填=True）

| 字段 | 类型 | 必填 | 约束 |
|---|---|---|---|
| `role_ids` | integer[] | 否 |  |

**响应状态码**：`200`（另有 `422` 参数校验失败）

### `PATCH /api/users/{user_id}/status`

- **说明**：停用 / 启用用户（active | ban）
- **权限**：user:manage

**参数**

| 名称 | 位置 | 类型 | 必填 | 说明 |
|---|---|---|---|---|
| `user_id` | path | integer | 是 |  |

**请求体**（application/json · StatusInput，必填=True）

| 字段 | 类型 | 必填 | 约束 |
|---|---|---|---|
| `status` | string | 是 |  |

**响应状态码**：`200`（另有 `422` 参数校验失败）

## 角色与权限

### `GET /api/permissions`

- **说明**：权限列表（全平台权限 + 各比赛的管理权限）
- **权限**：登录

**响应状态码**：`200`

### `GET /api/roles`

- **说明**：角色列表（含各自权限）
- **权限**：登录

**响应状态码**：`200`

### `POST /api/roles`

- **说明**：新建角色（勾选权限）
- **权限**：role:manage

**请求体**（application/json · RoleInput，必填=True）

| 字段 | 类型 | 必填 | 约束 |
|---|---|---|---|
| `name` | string | 是 | 最短=1，最长=64 |
| `permission_ids` | integer[] | 否 |  |

**响应状态码**：`200`（另有 `422` 参数校验失败）

### `PUT /api/roles/{role_id}/permissions`

- **说明**：保存角色权限（admin 角色权限固定，409）
- **权限**：role:manage

**参数**

| 名称 | 位置 | 类型 | 必填 | 说明 |
|---|---|---|---|---|
| `role_id` | path | integer | 是 |  |

**请求体**（application/json · RolePermissionsInput，必填=True）

| 字段 | 类型 | 必填 | 约束 |
|---|---|---|---|
| `permission_ids` | integer[] | 否 |  |

**响应状态码**：`200`（另有 `422` 参数校验失败）

## 赛事与参赛区

### `GET /api/contests`

- **说明**：比赛列表（含 can_manage 标记）
- **权限**：登录

**响应状态码**：`200`

### `POST /api/contests`

- **说明**：创建比赛
- **权限**：admin

**请求体**（application/json · ContestInput，必填=True）

| 字段 | 类型 | 必填 | 约束 |
|---|---|---|---|
| `title` | string | 是 | 最短=1，最长=200 |
| `mode` | string | 是 |  |
| `start_at` | integer | 是 |  |
| `end_at` | integer | 是 |  |
| `team_size` | integer | 否 | 最小=1.0，最大=20.0，默认=4 |

**响应状态码**：`201`（另有 `422` 参数校验失败）

### `DELETE /api/contests/{contest_id}`

- **说明**：删除比赛（级联删除报名/题目/成绩等）
- **权限**：admin

**参数**

| 名称 | 位置 | 类型 | 必填 | 说明 |
|---|---|---|---|---|
| `contest_id` | path | integer | 是 |  |

**响应状态码**：`204`（另有 `422` 参数校验失败）

### `GET /api/contests/{contest_id}`

- **说明**：比赛详情（含 can_manage）
- **权限**：登录

**参数**

| 名称 | 位置 | 类型 | 必填 | 说明 |
|---|---|---|---|---|
| `contest_id` | path | integer | 是 |  |

**响应状态码**：`200`（另有 `422` 参数校验失败）

### `GET /api/contests/{contest_id}/participants`

- **说明**：本场名单
- **权限**：本场管理权限（competition:manage:<id>）

**参数**

| 名称 | 位置 | 类型 | 必填 | 说明 |
|---|---|---|---|---|
| `contest_id` | path | integer | 是 |  |

**响应状态码**：`200`（另有 `422` 参数校验失败）

### `GET /api/contests/{contest_id}/participation`

- **说明**：我的报名 / 队伍状态
- **权限**：登录

**参数**

| 名称 | 位置 | 类型 | 必填 | 说明 |
|---|---|---|---|---|
| `contest_id` | path | integer | 是 |  |

**响应状态码**：`200`（另有 `422` 参数校验失败）

### `GET /api/contests/{contest_id}/play`

- **说明**：进入参赛区（需已报名）
- **权限**：已报名

**参数**

| 名称 | 位置 | 类型 | 必填 | 说明 |
|---|---|---|---|---|
| `contest_id` | path | integer | 是 |  |

**响应状态码**：`200`（另有 `422` 参数校验失败）

### `POST /api/contests/{contest_id}/publish`

- **说明**：开赛（status → running）
- **权限**：admin

**参数**

| 名称 | 位置 | 类型 | 必填 | 说明 |
|---|---|---|---|---|
| `contest_id` | path | integer | 是 |  |

**响应状态码**：`200`（另有 `422` 参数校验失败）

### `POST /api/contests/{contest_id}/register`

- **说明**：报名（个人赛自动建 1 人队；本场管理人员不能报名，409）
- **权限**：登录

**参数**

| 名称 | 位置 | 类型 | 必填 | 说明 |
|---|---|---|---|---|
| `contest_id` | path | integer | 是 |  |

**响应状态码**：`201`（另有 `422` 参数校验失败）

### `GET /api/contests/{contest_id}/scoreboard`

- **说明**：排行榜
- **权限**：登录

**参数**

| 名称 | 位置 | 类型 | 必填 | 说明 |
|---|---|---|---|---|
| `contest_id` | path | integer | 是 |  |

**响应状态码**：`200`（另有 `422` 参数校验失败）

### `POST /api/contests/{contest_id}/teams`

- **说明**：创建队伍（团队赛）
- **权限**：登录

**参数**

| 名称 | 位置 | 类型 | 必填 | 说明 |
|---|---|---|---|---|
| `contest_id` | path | integer | 是 |  |

**请求体**（application/json · TeamInput，必填=True）

| 字段 | 类型 | 必填 | 约束 |
|---|---|---|---|
| `name` | string | 是 | 最短=1，最长=64 |

**响应状态码**：`201`（另有 `422` 参数校验失败）

### `POST /api/contests/{contest_id}/teams/join`

- **说明**：用邀请码加入队伍（团队赛）
- **权限**：登录

**参数**

| 名称 | 位置 | 类型 | 必填 | 说明 |
|---|---|---|---|---|
| `contest_id` | path | integer | 是 |  |

**请求体**（application/json · JoinInput，必填=True）

| 字段 | 类型 | 必填 | 约束 |
|---|---|---|---|
| `code` | string | 是 | 最短=10，最长=64 |

**响应状态码**：`200`（另有 `422` 参数校验失败）

## 题目与附件

### `GET /api/contests/{contest_id}/challenges`

- **说明**：题目列表（选手需已报名且比赛 running；管理员看全部）
- **权限**：登录

**参数**

| 名称 | 位置 | 类型 | 必填 | 说明 |
|---|---|---|---|---|
| `contest_id` | path | integer | 是 |  |

**响应状态码**：`200`（另有 `422` 参数校验失败）

### `POST /api/contests/{contest_id}/challenges`

- **说明**：创建题目（admin）
- **权限**：admin

**参数**

| 名称 | 位置 | 类型 | 必填 | 说明 |
|---|---|---|---|---|
| `contest_id` | path | integer | 是 |  |

**请求体**（application/json · ChallengeInput，必填=True）

| 字段 | 类型 | 必填 | 约束 |
|---|---|---|---|
| `title` | string | 是 | 最短=1，最长=128 |
| `category` | string | 是 | 最短=1，最长=16 |
| `difficulty` | string | 否 | 最长=16，默认=easy |
| `description` | string | 否 | 最长=20000，默认= |
| `points` | integer | 是 | 最小=1.0，最大=100000.0 |
| `flag` | string | 是 | 最短=1，最长=1024 |
| `kind` | string | 否 | 默认=attachment |

**响应状态码**：`201`（另有 `422` 参数校验失败）

### `DELETE /api/contests/{contest_id}/challenges/{challenge_id}`

- **说明**：删除题目（级联）
- **权限**：admin

**参数**

| 名称 | 位置 | 类型 | 必填 | 说明 |
|---|---|---|---|---|
| `contest_id` | path | integer | 是 |  |
| `challenge_id` | path | integer | 是 |  |

**响应状态码**：`204`（另有 `422` 参数校验失败）

### `GET /api/contests/{contest_id}/challenges/{challenge_id}/attachments`

- **说明**：附件列表
- **权限**：admin 或 已报名+running 的选手

**参数**

| 名称 | 位置 | 类型 | 必填 | 说明 |
|---|---|---|---|---|
| `contest_id` | path | integer | 是 |  |
| `challenge_id` | path | integer | 是 |  |

**响应状态码**：`200`（另有 `422` 参数校验失败）

### `POST /api/contests/{contest_id}/challenges/{challenge_id}/attachments`

- **说明**：上传附件（≤10 MiB）
- **权限**：admin

**参数**

| 名称 | 位置 | 类型 | 必填 | 说明 |
|---|---|---|---|---|
| `contest_id` | path | integer | 是 |  |
| `challenge_id` | path | integer | 是 |  |

**请求体（multipart/form-data）**

- `file`：string

**响应状态码**：`201`（另有 `422` 参数校验失败）

### `GET /api/contests/{contest_id}/challenges/{challenge_id}/attachments/{attachment_id}`

- **说明**：下载附件
- **权限**：admin 或 已报名+running 的选手

**参数**

| 名称 | 位置 | 类型 | 必填 | 说明 |
|---|---|---|---|---|
| `contest_id` | path | integer | 是 |  |
| `challenge_id` | path | integer | 是 |  |
| `attachment_id` | path | integer | 是 |  |

**响应状态码**：`200`（另有 `422` 参数校验失败）

### `POST /api/contests/{contest_id}/challenges/{challenge_id}/publish`

- **说明**：发布题目
- **权限**：admin

**参数**

| 名称 | 位置 | 类型 | 必填 | 说明 |
|---|---|---|---|---|
| `contest_id` | path | integer | 是 |  |
| `challenge_id` | path | integer | 是 |  |

**响应状态码**：`200`（另有 `422` 参数校验失败）

## 提交与排行榜

### `POST /api/contests/{contest_id}/challenges/{challenge_id}/submit`

- **说明**：提交 Flag，返回 correct / incorrect / already_solved
- **权限**：已报名 + 比赛 running

**参数**

| 名称 | 位置 | 类型 | 必填 | 说明 |
|---|---|---|---|---|
| `contest_id` | path | integer | 是 |  |
| `challenge_id` | path | integer | 是 |  |

**请求体**（application/json · FlagInput，必填=True）

| 字段 | 类型 | 必填 | 约束 |
|---|---|---|---|
| `flag` | string | 是 | 最短=1，最长=1024 |

**响应状态码**：`200`（另有 `422` 参数校验失败）

## 其他

### `GET /api/health`

- **说明**：健康检查
- **权限**：公开

**响应状态码**：`200`
