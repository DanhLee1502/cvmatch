# CVMatch trên Hugging Face Spaces (Docker, gói CPU miễn phí): một container chạy cả ba dịch vụ
#   Caddy :7860 ─┬─ /api/*, /health ─▶ backend FastAPI 127.0.0.1:8000
#                └─ còn lại ────────▶ frontend Next.js 127.0.0.1:3000
# Thư mục này được deploy/huggingface/prepare.ps1 chép ra cùng backend/ và frontend/ — xem docs/DEPLOY.md.

# ---- Build frontend (Next.js standalone) ----
FROM node:22-slim AS frontend
WORKDIR /src
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
# Để trống = gọi API cùng tên miền (/api/...), Caddy chuyển sang backend
ENV NEXT_PUBLIC_API_URL="" NEXT_TELEMETRY_DISABLED=1
RUN npm run build \
    && cp -r public .next/standalone/ \
    && mkdir -p .next/standalone/.next && cp -r .next/static .next/standalone/.next/

# ---- Image chạy ----
FROM python:3.13-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1

RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates libstdc++6 \
    && rm -rf /var/lib/apt/lists/*
COPY --from=node:22-slim /usr/local/bin/node /usr/local/bin/node
COPY --from=caddy:2 /usr/bin/caddy /usr/local/bin/caddy

# Hugging Face chạy container bằng user có UID 1000
RUN useradd -m -u 1000 user
WORKDIR /home/user/app

COPY backend/requirements.txt backend/constraints.txt backend/
RUN pip install -r backend/requirements.txt -c backend/constraints.txt

COPY --chown=user backend/app backend/app
COPY --chown=user backend/knowledge_base backend/knowledge_base
COPY --chown=user --from=frontend /src/.next/standalone frontend
COPY --chown=user Caddyfile start.sh ./
RUN chmod +x start.sh && mkdir -p data && chown user:user data

USER user
# Cấu hình chạy thật. API key và USAGE_IP_SALT đặt trong Settings → Variables and secrets của Space.
ENV HOME=/home/user \
    XDG_DATA_HOME=/home/user/.local/share XDG_CONFIG_HOME=/home/user/.config \
    APP_ENV=production \
    TRUST_PROXY_HEADERS=true \
    PROXY_HOPS=0 \
    SESSION_COOKIE_SECURE=true \
    CORS_ORIGINS=[]     LLM_PROVIDER=groq     LLM_FALLBACK_PROVIDERS=["gemini"]     RATE_LIMIT_PER_MINUTE=6     RATE_LIMIT_PER_DAY=20     RATE_LIMIT_PER_DAY_USER=40 \
    USAGE_DB_PATH=/home/user/app/data/usage.db \
    APP_DB_PATH=/home/user/app/data/app.db

EXPOSE 7860
CMD ["./start.sh"]
