# 接口交接：`GET /api/users` 用户列表

> 给前端联调用的接口约定。真实响应由本地后端（FastAPI + SQLite）实测得到（2026-12-16）。

## 基本信息

| 项 | 内容 |
|---|---|
| 方法与路径 | `GET /api/users` |
| 用途 | 用户列表 / 按用户名搜索（后台「用户管理」页） |
| 鉴权 | 已登录，且当前账号拥有权限 `user:manage` |
| 请求头 | 浏览器同源自动带 httpOnly Cookie `cyber_token`（需 `credentials: 'include'`）；跨域/非浏览器可带 `Authorization: Bearer <登录返回的 token>` |
| 分页 | 无，一次返回全部匹配用户（按 `id` 升序） |

## 请求

**Query 参数**

| 名称 | 类型 | 必填 | 默认 | 说明 |
|---|---|---|---|---|
| `q` | string | 否 | `""` | 按用户名包含匹配搜索（去首尾空格后生效；不传或空串返回全部）。SQLite 对 ASCII 不区分大小写。只匹配 `username`，不搜角色/状态。 |

**前端调用示例**

```ts
// GET /api/users?q=lin
const res = await fetch('/api/users?q=' + encodeURIComponent(q), {
  method: 'GET',
  credentials: 'include',
})
const body = await res.json()
// 成功：body.code === 0，body.data 为 UserItem[]
// 失败（401/403/422）：HTTP 状态码非 2xx，响应体同为 { code, message, data: null }
```

**curl 自测（本地先启动后端）**

```bash
# 1. 登录，Cookie 存到 cookie.txt（同时响应体里也有 token 字段）
curl -i -c cookie.txt -H 'Content-Type: application/json' \
  -d '{"username":"admin","password":"admin12345"}' \
  http://127.0.0.1:8000/api/auth/login

# 2. 用户列表（全部）
curl -b cookie.txt http://127.0.0.1:8000/api/users

# 3. 按用户名搜索
curl -b cookie.txt 'http://127.0.0.1:8000/api/users?q=lin'
```

## 响应

**200 成功**（`message` 固定为 `获取成功`）

```json
{
  "code": 0,
  "message": "获取成功",
  "data": [
    {
      "id": 1,
      "username": "admin",
      "status": "active",
      "roles": [{ "id": 1, "code": "admin", "name": "管理员" }],
      "role_ids": [1]
    },
    {
      "id": 2,
      "username": "lin",
      "status": "active",
      "roles": [],
      "role_ids": []
    }
  ]
}
```

**`data[]` 字段说明**

| 字段 | 类型 | 说明 |
|---|---|---|
| `id` | number | 用户 ID |
| `username` | string | 用户名（唯一） |
| `status` | `"active"` \| `"ban"` | 启用 / 停用 |
| `roles` | `{ id, code, name }[]` | 该用户的**全平台角色**（`competition_id = 0`），按角色 `id` 升序；无角色时为 `[]` |
| `role_ids` | number[] | 与 `roles` 中 `id` 一一对应，方便分配角色表单直接回显 |

不返回密码哈希等敏感字段。

**搜索示例**：`GET /api/users?q=lin` 只返回 `username` 包含 `lin` 的用户。

## 错误响应

所有错误统一为业务码结构（**不是** `{"detail": "..."}`），`code` 等于 HTTP 状态码：

| HTTP | 响应体 | 触发场景 |
|---|---|---|
| 401 | `{"code":401,"message":"登录已失效","data":null}` | 未登录 / Cookie 或 token 过期（8 小时） |
| 401 | `{"code":401,"message":"账号不可用","data":null}` | 当前账号已停用（`status=ban`） |
| 403 | `{"code":403,"message":"当前账号没有执行此操作的权限","data":null}` | 已登录但无 `user:manage`（例如普通选手 `player`） |
| 422 | `{"code":422,"message":"请求参数不符合要求","data":null}` | 参数校验失败 |

前端可先调 `GET /api/auth/me`（返回 `{ id, username, role, permissions: string[] }`），用 `permissions.includes('user:manage')` 判断是否展示后台用户管理入口。

## 本地联调环境

```bash
cd backend
export SESSION_KEY="$(openssl rand -hex 32)"
export DATABASE_URL="sqlite:///cyber.db"
python -m app.seed
python -m uvicorn app.server:factory --factory --host 127.0.0.1 --port 8000
```

- 演示账号：`admin / admin12345`（有 `user:manage`）；普通选手账号可由管理员在后台新建（普通选手调用本接口返回 403）
- Swagger 在线调试：`http://127.0.0.1:8000/docs`（注意：自动生成的响应 schema 为空，字段以本文档为准）
- 前端已有的调用参考：`src/pages/Admin.tsx`（`/users?q=...`，把列表渲染成表格，配合 `/api/roles` 做角色分配）

## 相关接口（同一页面会用到的）

| 接口 | 用途 |
|---|---|
| `POST /api/users` | 创建用户（重名时 HTTP 200 + `code: 1001`，`message: "用户名已存在"`） |
| `PATCH /api/users/{id}/status` | 停用 / 启用（body：`{ "status": "active" \| "ban" }`） |
| `POST /api/users/{id}/reset-password` | 重置密码（body：`{ "password": "..." }`，8–128 位） |
| `PUT /api/users/{id}/roles` | 分配角色（body：`{ "role_ids": [1, 2] }`，需 `role:manage`） |
| `GET /api/roles` | 角色列表（分配角色下拉用） |
| `GET /api/auth/me` | 当前用户与权限列表 |
