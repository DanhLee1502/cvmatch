#!/usr/bin/env bash
# Khởi động backend + frontend + Caddy trong một container. Một dịch vụ dừng → container dừng (Space tự khởi động lại).
set -uo pipefail
cd /home/user/app

if [ -z "${USAGE_IP_SALT:-}" ]; then
  echo "THIẾU USAGE_IP_SALT: thêm secret USAGE_IP_SALT (chuỗi ngẫu nhiên ≥ 16 ký tự) trong Settings của Space." >&2
fi
if [ -z "${GROQ_API_KEY:-}${GEMINI_API_KEY:-}${ANTHROPIC_API_KEY:-}" ]; then
  echo "CHƯA CÓ API KEY AI: thêm secret GROQ_API_KEY và/hoặc GEMINI_API_KEY trong Settings của Space." >&2
fi

(cd backend && exec python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --workers 1 \
    --no-proxy-headers --no-server-header) &
(cd frontend && PORT=3000 HOSTNAME=127.0.0.1 NODE_ENV=production exec node server.js) &
caddy run --config Caddyfile --adapter caddyfile &

wait -n
echo "Một dịch vụ đã dừng — dừng container." >&2
exit 1
