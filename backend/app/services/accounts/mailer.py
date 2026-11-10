"""Gửi email tài khoản qua API HTTPS của Brevo (gói miễn phí). Không dùng SMTP vì Render miễn phí chặn cổng 25/465/587."""

import logging
from html import escape as html_escape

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
    _send_code(
        to, code, kind="đặt lại mật khẩu",
        subject="Mã đặt lại mật khẩu CVMatch",
        heading="Mã đặt lại mật khẩu",
        intro="Bạn (hoặc ai đó) vừa yêu cầu đặt lại mật khẩu cho tài khoản CVMatch dùng email này. Nhập mã sau trên trang web:",
        footer="Nếu không phải bạn yêu cầu, hãy bỏ qua email này. Mật khẩu của bạn sẽ không thay đổi.",
    )


def send_register_code(to: str, code: str) -> None:
    """Mã xác minh email khi đăng ký — tài khoản chỉ được tạo sau khi nhập đúng mã."""
    _send_code(
        to, code, kind="đăng ký",
        subject="Mã xác nhận đăng ký CVMatch",
        heading="Xác nhận email đăng ký",
        intro="Bạn (hoặc ai đó) vừa dùng email này để tạo tài khoản CVMatch. Nhập mã sau trên trang đăng ký:",
        footer="Nếu không phải bạn đăng ký, hãy bỏ qua email này — sẽ không có tài khoản nào được tạo.",
        minutes=settings.register_code_ttl_min,
    )


def send_register_existing(to: str) -> None:
    """Có người đăng ký bằng email đã có tài khoản: báo cho chủ email thay vì gửi mã (trang web trả lời giống hệt trường
    hợp email mới, nên người ngoài không dò được email nào đã đăng ký)."""
    login = f"{settings.public_app_url.rstrip('/')}/login"
    forgot = f"{settings.public_app_url.rstrip('/')}/forgot-password"
    text = ("Bạn (hoặc ai đó) vừa thử tạo tài khoản CVMatch bằng email này, nhưng email này đã có tài khoản.\n\n"
            f"Đăng nhập: {login}\nQuên mật khẩu: {forgot}\n\n"
            "Nếu không phải bạn, hãy bỏ qua email này — tài khoản của bạn không bị thay đổi.")
    html = (f"<p>Bạn (hoặc ai đó) vừa thử tạo tài khoản CVMatch bằng email này, nhưng <b>email này đã có tài khoản</b>.</p>"
            f'<p><a href="{login}">Đăng nhập</a> · <a href="{forgot}">Quên mật khẩu</a></p>'
            '<p style="color:#475569;font-size:14px">Nếu không phải bạn, hãy bỏ qua email này — tài khoản của bạn '
            "không bị thay đổi.</p>")
    if not configured():
        log.warning("Chưa cấu hình BREVO_API_KEY — thư 'email đã có tài khoản' tới %s không được gửi (dev)", to)
        return
    _post(to, "Bạn đã có tài khoản CVMatch", _wrap("Bạn đã có tài khoản", html), text)


def send_email_change_code(to: str, code: str) -> None:
    """Gửi mã xác nhận tới EMAIL MỚI: nhập đúng mã chứng minh người dùng sở hữu địa chỉ này."""
    _send_code(
        to, code, kind="đổi email",
        subject="Mã xác nhận email mới cho CVMatch",
        heading="Xác nhận email mới",
        intro="Một tài khoản CVMatch vừa yêu cầu dùng email này làm email đăng nhập. "
              "Nếu đúng là bạn, hãy nhập mã sau trên trang Tài khoản:",
        footer="Nếu không phải bạn yêu cầu, hãy bỏ qua email này — email này sẽ không được gắn vào tài khoản nào.",
    )


def send_email_change_notice(to: str, new_email: str) -> None:
    """Báo cho email HIỆN TẠI biết tài khoản đang yêu cầu đổi email (phát hiện sớm nếu bị chiếm phiên đăng nhập)."""
    safe_new = html_escape(new_email)
    text = (f"Tài khoản CVMatch của bạn vừa yêu cầu đổi email đăng nhập sang {new_email}. Việc đổi chỉ hoàn tất khi "
            "mã gửi tới email mới được nhập đúng.\n\nNếu không phải bạn, hãy đăng nhập và đổi mật khẩu ngay, hoặc "
            "dùng \"Quên mật khẩu\".")
    html = (f"<p>Tài khoản CVMatch của bạn vừa yêu cầu đổi email đăng nhập sang <b>{safe_new}</b>. Việc đổi chỉ hoàn "
            "tất khi mã gửi tới email mới được nhập đúng.</p>"
            '<p style="color:#475569;font-size:14px">Nếu không phải bạn, hãy đăng nhập và đổi mật khẩu ngay, hoặc dùng '
            "&quot;Quên mật khẩu&quot;.</p>")
    if not configured():
        log.warning("Chưa cấu hình BREVO_API_KEY — thư báo đổi email tới %s không được gửi (dev)", to)
        return
    _post(to, "Tài khoản CVMatch đang được đổi email", _wrap("Yêu cầu đổi email", html), text)


def _send_code(to: str, code: str, *, kind: str, subject: str, heading: str, intro: str, footer: str,
               intro_text: str | None = None, minutes: int | None = None) -> None:
    if not configured():
        log.warning("Chưa cấu hình BREVO_API_KEY — mã %s (chỉ hiện ở môi trường dev): %s", kind, code)
        return
    minutes = minutes or settings.password_reset_ttl_min
    text = (
        f"{intro_text or intro}\n\n"
        f"Mã xác nhận của bạn: {code}\n\n"
        f"Mã có hiệu lực trong {minutes} phút. Không chia sẻ mã này cho bất kỳ ai.\n\n"
        f"{footer}"
    )
    body = (
        f"<p>{intro}</p>"
        f'<p style="margin:24px 0;font-size:34px;font-weight:bold;letter-spacing:8px;color:#0369a1">{code}</p>'
        f"<p>Mã có hiệu lực trong <b>{minutes} phút</b>. Không chia sẻ mã này cho bất kỳ ai.</p>"
        f'<p style="color:#475569;font-size:14px">{footer}</p>'
    )
    _post(to, subject, _wrap(heading, body), text)


def _wrap(heading: str, body: str) -> str:
    # Logo là ảnh PNG công khai trên web: Gmail không hiển thị SVG và tự tải ảnh qua máy chủ của Google
    logo = f"{settings.public_app_url.rstrip('/')}/apple-icon.png"
    return (
        '<div style="font-family:Arial,sans-serif;max-width:480px;margin:0 auto;padding:24px;color:#0f172a;line-height:1.6">'
        '<table role="presentation" cellpadding="0" cellspacing="0" border="0" style="margin:0 0 20px"><tr>'
        f'<td style="padding-right:12px"><img src="{logo}" width="48" height="48" alt="CVMatch" '
        'style="display:block;border:0;border-radius:12px"></td>'
        '<td style="font-size:22px;font-weight:bold;color:#0369a1">CVMatch</td>'
        "</tr></table>"
        f'<h2 style="margin:0 0 12px;color:#082f49">{heading}</h2>'
        f"{body}"
        "</div>"
    )


def _post(to: str, subject: str, html: str, text: str) -> None:
    res = httpx.post(
        BREVO_URL,
        headers={"api-key": settings.brevo_api_key, "accept": "application/json"},
        json={
            "sender": {"name": settings.email_from_name, "email": settings.email_from},
            "to": [{"email": to}],
            "subject": subject,
            "htmlContent": html,
            "textContent": text,
        },
        timeout=httpx.Timeout(15, connect=5),
    )
    res.raise_for_status()
