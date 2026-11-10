# CVMatch backend (FastAPI) — chạy thật sau Caddy, xem docs/DEPLOY.md
FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

COPY requirements.txt constraints.txt ./
# constraints.txt khoá đúng phiên bản đã qua test (xem đầu file đó)
RUN pip install -r requirements.txt -c constraints.txt

COPY app ./app
COPY knowledge_base ./knowledge_base

# Chạy bằng user thường; /app/data (SQLite: tài khoản, lịch sử, log lượt dùng) gắn volume
RUN useradd --system --uid 10001 --home-dir /app cvmatch \
    && mkdir -p /app/data && chown cvmatch:cvmatch /app/data
USER cvmatch

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import os, urllib.request; urllib.request.urlopen(f'http://127.0.0.1:{os.environ.get(\"PORT\", \"8000\")}/health', timeout=4)"

# 1 worker: Groq miễn phí giới hạn token/phút được điều phối trong một tiến trình (compat_max_concurrency).
# IP thật lấy từ X-Forwarded-For trong app (TRUST_PROXY_HEADERS/PROXY_HOPS), nên tắt xử lý proxy của uvicorn.
# PORT: Render (và nhiều nền tảng) tự đặt cổng; mặc định 8000 cho docker-compose
# --no-access-log: access log ghi đường dẫn gốc /<PROXY_PATH_SECRET>/api/... → lộ khoá bí mật cho ai đọc được log
CMD ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --workers 1 --no-proxy-headers --no-server-header --no-access-log"]
