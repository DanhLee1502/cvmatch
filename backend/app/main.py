import logging

from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routes import admin, analyze, applications, auth, career, chat, cvs, export, extract, feedback, health, history, interview, rank, suggest, track
from app.core.config import check_production, is_production, settings
from app.core.proxy_path import ProxyPathMiddleware
from app.core.rate_limit import rate_limit
from app.services.llm.client import LLMError
from app.services.parsing.errors import ExtractionError

for _w in check_production():
    logging.getLogger("cvmatch").warning("Cấu hình: %s", _w)

# Chạy thật: tắt trang tài liệu API (/docs, /redoc, /openapi.json)
_docs = {} if not is_production() else {"docs_url": None, "redoc_url": None, "openapi_url": None}
# redirect_slashes=False: /api/history/ (thừa dấu /) không bị chuyển hướng 307 sang http://<máy chủ backend>/...
# (uvicorn tắt proxy headers nên địa chỉ chuyển hướng là http và lộ tên máy chủ Render)
app = FastAPI(title="CVMatch API", version="0.1.0", redirect_slashes=False, **_docs)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("X-Frame-Options", "DENY")
    if request.url.path.startswith("/api/"):
        response.headers.setdefault("Cache-Control", "no-store")  # kết quả chứa CV — không lưu vào cache
    return response

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Thêm sau cùng → chạy ngoài cùng: bỏ tiền tố bí mật (frontend Vercel) trước khi định tuyến
app.add_middleware(ProxyPathMiddleware)


@app.exception_handler(ExtractionError)
async def extraction_error_handler(_: Request, exc: ExtractionError) -> JSONResponse:
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.message})


@app.exception_handler(LLMError)
async def llm_error_handler(_: Request, exc: LLMError) -> JSONResponse:
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.message})


@app.exception_handler(NotImplementedError)
async def not_implemented_handler(_: Request, __: NotImplementedError) -> JSONResponse:
    return JSONResponse(status_code=501, content={"detail": "Chức năng này đang được phát triển."})


app.include_router(health.router)
app.include_router(extract.router, prefix="/api/extract", tags=["extract"])
# Các chức năng gọi AI: giới hạn lượt dùng theo người dùng + gắn ngữ cảnh để ghi log chi phí (mục 8)
app.include_router(analyze.router, prefix="/api/analyze", tags=["analyze"],
                   dependencies=[Depends(rate_limit("analyze"))])
app.include_router(suggest.router, prefix="/api/suggest", tags=["suggest"],
                   dependencies=[Depends(rate_limit("suggest"))])
app.include_router(career.router, prefix="/api/career", tags=["career"],
                   dependencies=[Depends(rate_limit("career"))])
# Phỏng vấn thử bằng giọng nói — hạn mức riêng đặt trên từng route
app.include_router(interview.router, prefix="/api/interview", tags=["interview"])
app.include_router(rank.router, prefix="/api/rank", tags=["rank"])  # giới hạn đặt trên từng route
app.include_router(chat.router, prefix="/api/chat", tags=["chat"], dependencies=[Depends(rate_limit("chat"))])
app.include_router(admin.router, prefix="/api/admin", tags=["admin"])
# Mục 6 — tài khoản & lịch sử
app.include_router(auth.router, prefix="/api/auth", tags=["auth"])
app.include_router(history.router, prefix="/api/history", tags=["history"])
app.include_router(cvs.router, prefix="/api/cvs", tags=["cvs"])
app.include_router(applications.router, prefix="/api/applications", tags=["applications"])
# Mục 3 — xuất CV đã sửa ra Word (không gọi AI, không lưu)
app.include_router(export.router, prefix="/api/export", tags=["export"])
app.include_router(track.router, prefix="/api/track", tags=["track"])
# Mục 8 — phản hồi người dùng
app.include_router(feedback.router, prefix="/api/feedback", tags=["feedback"])
