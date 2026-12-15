#!/usr/bin/env bash
# 临时后台启动后端（不用 systemd 时的备选方案）。
# 用法：在项目根目录执行 ./deploy/start.sh
set -e
cd "$(dirname "$0")/../backend"

source .venv/bin/activate

# 从 backend/.env 读取 SESSION_KEY / DATABASE_URL（没有 .env 时依赖当前环境变量）
if [ -f .env ]; then
  set -a
  . ./.env
  set +a
fi

pkill -f "uvicorn app.server:factory" 2>/dev/null || true
sleep 1
nohup python -m uvicorn app.server:factory --factory --host 127.0.0.1 --port 8000 > backend.log 2>&1 &
sleep 2

if curl -fsS http://127.0.0.1:8000/api/health > /dev/null; then
  echo "后端已启动：http://127.0.0.1:8000（日志：backend/backend.log）"
else
  echo "启动失败，请查看 backend/backend.log" >&2
  tail -20 backend.log >&2 || true
  exit 1
fi
