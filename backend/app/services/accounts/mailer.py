"""Gửi email tài khoản qua API HTTPS của Brevo (gói miễn phí). Không dùng SMTP vì Render miễn phí chặn cổng 25/465/587."""

import logging

import httpx

from app.core.config import is_production, settings

log = logging.getLogger("cvmatch.mailer")

BREVO_URL = "https://api.brevo.com/v3/smtp/email"


def configured() -> bool:
    return bool(settings.brevo_api_key and settings.email_from)


def available() -> bool:
    """Máy dev không có key vẫn thử được: mã được in ra log thay vì gửi đi."""
    return configured() or not is_production()


def send_password_reset_code(to: str, code: str) -> None:
    """Gửi mã đặt lại mật khẩu. Lỗi → ném ngoại lệ (nơi gọi ghi log, không báo cho người dùng)."""
    if not configured():
        log.warning("Chưa cấu hình BREVO_API_KEY — mã đặt lại mật khẩu (chỉ hiện ở môi trường dev): %s", code)
        return
    minutes = settings.password_reset_ttl_min
    text = (
        "Bạn (hoặc ai đó) vừa yêu cầu đặt lại mật khẩu tài khoản CVMatch.\n\n"
        f"Mã xác nhận của bạn: {code}\n\n"
        f"Mã có hiệu lực trong {minutes} phút. Không chia sẻ mã này cho bất kỳ ai.\n\n"
        "Nếu không phải bạn yêu cầu, hãy bỏ qua email này. Mật khẩu của bạn sẽ không thay đổi."
    )
    # Logo là ảnh PNG công khai trên web: Gmail không hiển thị SVG và tự tải ảnh qua máy chủ của Google
    logo = f"{settings.public_app_url.rstrip('/')}/apple-icon.png"
    html = (
        '<div style="font-family:Arial,sans-serif;max-width:480px;margin:0 auto;padding:24px;color:#0f172a;line-height:1.6">'
        '<table role="presentation" cellpadding="0" cellspacing="0" border="0" style="margin:0 0 20px"><tr>'
        f'<td style="padding-right:12px"><img src="{logo}" width="48" height="48" alt="CVMatch" '
        'style="display:block;border:0;border-radius:12px"></td>'
        '<td style="font-size:22px;font-weight:bold;color:#0369a1">CVMatch</td>'
        "</tr></table>"
        '<h2 style="margin:0 0 12px;color:#082f49">Mã đặt lại mật khẩu</h2>'
        "<p>Bạn (hoặc ai đó) vừa yêu cầu đặt lại mật khẩu cho tài khoản CVMatch dùng email này. Nhập mã sau trên trang web:</p>"
        f'<p style="margin:24px 0;font-size:34px;font-weight:bold;letter-spacing:8px;color:#0369a1">{code}</p>'
        f"<p>Mã có hiệu lực trong <b>{minutes} phút</b>. Không chia sẻ mã này cho bất kỳ ai.</p>"
        '<p style="color:#475569;font-size:14px">Nếu không phải bạn yêu cầu, hãy bỏ qua email này. Mật khẩu của bạn sẽ không thay đổi.</p>'
        "</div>"
    )
    res = httpx.post(
        BREVO_URL,
        headers={"api-key": settings.brevo_api_key, "accept": "application/json"},
        json={
            "sender": {"name": settings.email_from_name, "email": settings.email_from},
            "to": [{"email": to}],
            "subject": "Mã đặt lại mật khẩu CVMatch",
            "htmlContent": html,
            "textContent": text,
        },
        timeout=httpx.Timeout(15, connect=5),
    )
    res.raise_for_status()
