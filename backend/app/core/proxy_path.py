"""Frontend ở nền tảng khác (Vercel) chuyển tiếp /api/* sang backend qua đường dẫn bí mật:
    https://<backend>/<PROXY_PATH_SECRET>/api/...  →  backend xử lý như /api/...

Đường dẫn bí mật chỉ nằm trong cấu hình máy chủ của frontend (không gửi tới trình duyệt), nên:
- chỉ request đi qua frontend mới được đánh dấu "đáng tin" → đọc IP người dùng từ X-Forwarded-For;
- gọi thẳng https://<backend>/api/... (bỏ qua frontend, vd để lách giới hạn lượt) bị từ chối 403.
/health luôn mở cho healthcheck của nền tảng.
"""

import hmac
import json

from app.core.config import settings

TRUSTED_KEY = "cvmatch_trusted_proxy"


class ProxyPathMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        secret = settings.proxy_path_secret.strip().strip("/")
        if scope["type"] != "http" or not secret:
            return await self.app(scope, receive, send)
        path: str = scope["path"]
        prefix = f"/{secret}"
        if path.startswith(prefix + "/") and hmac.compare_digest(path[:len(prefix)], prefix):
            new_path = path[len(prefix):]
            scope = {**scope, "path": new_path, "raw_path": new_path.encode(),
                     "state": {**scope.get("state", {}), TRUSTED_KEY: True}}
            return await self.app(scope, receive, send)
        if path.startswith("/api/"):
            body = json.dumps({"detail": "Không được truy cập trực tiếp."}, ensure_ascii=False).encode()
            await send({"type": "http.response.start", "status": 403,
                        "headers": [(b"content-type", b"application/json"), (b"content-length", str(len(body)).encode())]})
            await send({"type": "http.response.body", "body": body})
            return
        return await self.app(scope, receive, send)
