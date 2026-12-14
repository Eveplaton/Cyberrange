# Cyber Range 进度账本 — plan: docs/superpowers/plans/2026-12-13-cyber-range.md

规格：docs/superpowers/specs/2026-12-13-cyber-range-design.md
环境：无 git（不 commit，进度记本文件）；Python 3.14.7；SQLite；Node 26。

## Pre-flight（任务间接口扫描）

- 任务 2 消费任务 1：`config.Settings`、`db.init_db/Base/SessionLocal`、`models.*` 各表 → 一致。
- 任务 3/4/5/6 消费任务 1/2：`deps.current_user/require_role`、`schemas.*`、`security.*` → 一致。
- 任务 4 消费任务 3：`competitions` 字段 `mode/team_size/status/start_at/end_at`、`teams` 关联 → 一致。
- 任务 5 消费任务 4：`Challenge.initial_score`（分值字段）→ 一致。
- 前端任务 8/9 消费任务 7：`api.ts`、`format.ts`、`AuthContext` → 一致。
- 其余任务不共享接口。无冲突。

## Task 1: complete — 后端骨架与 v5 数据模型

- 文件：`backend/requirements.txt`、`pytest.ini`、`app/{__init__,config,db,models}.py`、`tests/{conftest,test_models}.py`
- tests: `python -m pytest cyber-range/backend/tests/test_models.py -v` → 4 passed（tables_created / user_unique / score_ledger_idem / team_members_composite_pk）
- 说明：23 表全部建模；`competitions` 补 `mode`/`team_size`（设计 §5 偏差）；`config.session_key` 默认空串，由 `create_app` 校验非空（避免 import 即失败）。

## Task 2: complete — 安全、认证与 App 工厂

- 文件：`app/{security,deps,schemas,auth,main}.py`、`tests/test_auth.py`、`conftest.py`（加 `app`/`client` fixture）
- tests: `python -m pytest cyber-range/backend/tests/test_auth.py -v` → 5 passed
- 依赖：`pip install PyJWT python-multipart`（PyJWT 2.15.1）
- Task 2: Ruling: register 成功后也种 `cyber_token` Cookie（注册即登录）— 计划测试 `test_register_and_me` 断言 register 后 me 可用，且“基础可打”注册完直接进比赛更顺 — 若用户期望注册后必须手动登录则行为有差异。
- 修复：`hashlib.scrypt` 在 Python 3.14 中 `salt` 为仅关键字参数，调用改为 `salt=bytes.fromhex(salt)`。

## Task 3: complete — 比赛、报名与组队

- 文件：`app/contests.py`、`app/main.py`（挂载）、`tests/test_contests.py`、`conftest.py`（加 `admin_client`/`make_contest` fixture）
- tests: `python -m pytest cyber-range/backend/tests/test_contests.py -v` → 5 passed
- 修复：`deps.require_role` 原写 `select(UserRole.id)`，但 `UserRole` 是联合主键无 `id` 列，改为 `select(UserRole.user_id)`（任务 2 遗留，任务 3 测试暴露）。
- 说明：报名/组队校验 `now < start_at` 且 `status != 'ended'`；个人赛报名自动建 1 人队（`name=username`）。

## Task 4: complete — 题目与附件

- 文件：`app/challenges.py`、`app/main.py`（挂载 + `app.state.upload_dir`）、`tests/test_challenges.py`、`conftest.py`（app fixture 设 tmp `upload_dir`）
- tests: `python -m pytest cyber-range/backend/tests/test_challenges.py -v` → 5 passed
- 修复：`admin_client` fixture 原先复用 `client` 同一 `TestClient`，测试里注册选手会覆盖 admin 的 Cookie 导致建题 403；改为 `admin_client` 创建独立 `TestClient`。
- 说明：`static_flag` 存 HMAC-SHA256 摘要（pepper=session_key），建题/列表/发布响应均不含 `static_flag`；选手看题要求「已报名 + 比赛 running + 已发布」；附件存 `app.state.upload_dir`，下载用 `FileResponse`。

## Task 5: complete — 提交与排行榜

- 文件：`app/scoring.py`、`app/main.py`（挂载）、`tests/test_scoring.py`
- tests: `python -m pytest cyber-range/backend/tests/test_scoring.py -v` → 6 passed
- 说明：submit 校验「比赛 running + 已报名 + 已发布」；正确→写 `submissions`+`score_ledger`（`idem_key='solve:{team_id}:{challenge_id}'` 唯一约束防重复计分）；重复→`already_solved`；排行榜按 `(-score, last_score_at asc, team_id asc)` 排序、同分并列。

## Task 6: complete — seed 脚本与后端全量验证

- 文件：`app/seed.py`、`tests/test_seed.py`
- tests: `python -m pytest cyber-range/backend/tests/test_seed.py -v` → 1 passed；后端全量 `python -m pytest cyber-range/backend/tests -q` → 26 passed
- 说明：`seed(session_key, sessions=None)` 幂等写入 roles(admin/operator/player)、permissions、admin（`SEED_ADMIN_USER`/`SEED_ADMIN_PASS` 环境变量，默认 admin/admin12345）、1 个 running 示例赛 + 3 道已发布静态题（Web/Crypto/Misc）。`main()` 走 `init_db()` + 全局 `SessionLocal`。

## Task 7: complete — 前端骨架、主题与 API 封装

- 文件：`frontend/{package.json,vite.config.ts,tsconfig.json,index.html}`、`src/{main.tsx,App.tsx,api.ts,theme.css,format.ts,format.test.ts}`
- tests: `npm test --prefix cyber-range/frontend` → 3 passed；`npm run build --prefix cyber-range/frontend` → 通过（tsc --noEmit + vite build，150KB JS）
- 依赖：`npm install`（React 18 + Vite 6 + TS + react-router-dom + Vitest，108 packages）
- 说明：黑绿主题 CSS（`--bg #050805`、`--green #00e88f` 等）；`api()` 封装 `credentials:'include'`，401/非 2xx 抛中文 `detail`；`format.ts` 纯函数可测。

## Task 8: complete — 登录注册与比赛列表

- 文件：`src/{auth-context.ts,auth.tsx,App.tsx,format.ts,format.test.ts}`、`src/pages/ContestList.tsx`
- tests: `npm test --prefix cyber-range/frontend` → 4 passed；`npm run build --prefix cyber-range/frontend` → 通过（36 modules，168KB JS）
- 说明：`AuthContext`（me/setMe/logout）抽到独立 `auth-context.ts` 避免 App↔auth 循环依赖；`App.tsx` 用 `useEffect` 拉 `/auth/me` 决定展示登录页或比赛列表；`contestStatusLabel` 抽到 `format.ts` 并补测试。

## Task 9: complete — 比赛页（题目/报名组队/排行榜）与提交

- 文件：`src/pages/Contest.tsx`、`src/pages/ChallengeDetail.tsx`、`src/App.tsx`（挂 `/contest/:id`）、`app/server.py`（运行入口）、`app/seed.py`（补 demo 选手）
- tests: `npm run build --prefix cyber-range/frontend` → 通过（38 modules，174KB JS）
- 端到端（浏览器，127.0.0.1:5173）：demo 登录 → 比赛中心 → 示例赛 → 3 题（Web/Crypto/Misc）→ 提交 `flag{web_sign_in}` → “答案正确” → 排行榜 demo 队 100 分、名次 1。黑绿主题正常渲染。
- Task 9: Ruling: seed 示例赛为 `running`（已开始），按业务规则“比赛开始后报名锁定”普通选手无法报名看题，故 seed 额外补一个演示选手 `demo/demo12345`（已报名第一个比赛、1 人队）供端到端体验 — 代价：seed 多一个预置账号（仅本地演示数据，无安全影响）。
- 说明：新增 `app/server.py`（`uvicorn app.server:factory --factory`）作为运行入口。

## Final review

- 审查方式：`task:subagent` 独立只读审查（无 git，按文件清单审查）。
- Critical：无。
- Important 3 条，均 TDD 修复（RED→GREEN）：
  1. 附件列表/下载无权限校验（IDOR）→ `challenges.py` 加 `_attachment_access`（admin 或「已报名 + running」）。`test_unregistered_cannot_download_attachment` RED→GREEN；`test_attachment_upload_download` 更新为新契约。
  2. REST 建赛永远 draft、无法开赛 → `contests.py` 加 `POST /api/contests/{id}/publish`（admin，status→running 并修正 start_at/end_at）。`test_admin_publish_contest_sets_running` RED→GREEN。
  3. JWT 无 exp、永久有效 → `security.py` create_token 加 `exp = now + 28800`。`test_create_token_has_exp` RED→GREEN。
- 修复后后端全量：`python -m pytest cyber-range/backend/tests -q` → 30 passed。
- Final: minor (deferred)：submissions.submitted_flag 未用于日志；附件文件名未清洗+整读内存；Cookie 无 secure 属性；docker 题提交恒错（静态题范围外）；多队归属/邀请码无使用记录；登录无限速；比赛 status 无时间自动流转。

## 修复：管理员前端管理界面（2026-12-13）

- 问题：管理员无法在网页创建比赛。诊断：后端 API 正常（admin 登录 + `POST /api/contests` 返回 201），前端没有任何创建入口（原设计把前端管理界面列为非目标）。
- 修复：
  - `ContestList.tsx` 加管理员可见的「创建比赛」表单（标题/赛制/起止时间/队伍上限）。
  - `Contest.tsx` 加管理员可见的「开赛」按钮（status=draft）、「创建题目」表单、「发布题目」按钮。
- 验证：`npm run build` 通过；浏览器 admin 走通：创建比赛 → 开赛（状态变进行中）→ 建题（草稿）→ 发布（已发布）。

## 改进：登录居中 + 附件上传（2026-12-13）

- 登录页（`auth.tsx`）：容器改为 `min-height:70vh` + flex 居中（水平+垂直），标题居中、表单内容左对齐。
- 附件题：`api.ts` 新增 `uploadFile(path, file)`（FormData，自动带 Cookie）；`ChallengeDetail.tsx` 管理员可见「上传附件（≤ 10 MiB）」控件，上传后重新拉取附件列表。
- 验证：`npm run build` 通过；浏览器 admin 在「签到题」上传 `note.txt`（30 bytes）成功，附件列表即时出现。

## 修复：题目详情串到其他 Tab（2026-12-13）

- 问题：切到「报名与队伍」或「排行榜」时，先前点开过的题目详情（ChallengeDetail）仍显示在页面下方；原因：它渲染在 Tab 条件之外。
- 修复：ChallengeDetail 移入「题目」Tab 内；切换「报名与队伍」/「排行榜」时 `setCurrent(null)` 关闭详情。
- 验证：浏览器 admin 打开题目详情后切到两个 Tab，题目内容（表单/卡片/详情）均消失，仅显示对应 Tab 内容；`npm run build` 通过。

## 功能：删除比赛与删除题目（2026-12-13）

- 后端：新增 `app/deletion.py`（按依赖顺序级联删除，避免孤儿行）；新增 `DELETE /api/contests/{id}` 与 `DELETE /api/contests/{id}/challenges/{cid}`（均 admin）。
- 前端：比赛卡片加「删除比赛」按钮、题目卡片加「删除」按钮（均仅管理员可见），删除前 `window.confirm` 二次确认。
- 测试：新增 `test_admin_delete_contest`、`test_admin_delete_challenge`；后端全量 32 passed。
- 浏览器验证：删除 `probe contest` 后列表只剩 3 场；删除「签到题」后题目列表为空。
- 注意：删除为物理级联删除，不可恢复（比赛会连带删除报名、题目、提交、成绩、附件等）。

## v2
- 2026-12-14 更新
