"""5 phương án logo CVMatch theo bảng màu Mẫu 5 (xanh da trời → xanh đậm, điểm nhấn chàm).
Chạy: python build.py → logo-1..5.svg (biểu tượng), board-1..5.html (bảng trình bày), overview.html. Ảnh: render.ps1."""

import pathlib

OUT = pathlib.Path(__file__).parent

SKY_LIGHT, SKY, SKY_DEEP, NAVY, INDIGO, ICE = "#38bdf8", "#0284c7", "#0369a1", "#0b2540", "#6366f1", "#bae6fd"


def defs(uid: str) -> str:
    return (f'<defs><linearGradient id="g{uid}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{SKY_LIGHT}"/>'
            f'<stop offset=".55" stop-color="{SKY_DEEP}"/><stop offset="1" stop-color="{INDIGO}"/></linearGradient></defs>')


def tile(uid: str) -> str:
    return f'<rect width="64" height="64" rx="16" fill="url(#g{uid})"/>'


# Mỗi hàm trả về phần thân SVG (viewBox 0 0 64 64), uid để gradient không trùng id khi nhiều logo cùng trang
def mark1(uid):  # Hồ sơ đạt: trang CV + dấu tích
    return defs(uid) + tile(uid) + f"""
<path d="M19 13h15l10 10v26a3 3 0 0 1-3 3H19a3 3 0 0 1-3-3V16a3 3 0 0 1 3-3z" fill="#fff"/>
<path d="M34 13v7a3 3 0 0 0 3 3h7z" fill="{ICE}"/>
<rect x="21" y="27" width="16" height="3" rx="1.5" fill="{ICE}"/><rect x="21" y="34" width="11" height="3" rx="1.5" fill="{ICE}"/>
<circle cx="44" cy="44" r="11" fill="{SKY_DEEP}" stroke="#fff" stroke-width="3"/>
<path d="M39 44.5l3.6 3.6L49.5 41" fill="none" stroke="#fff" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"/>"""


def mark2(uid):  # Giao nhau: CV ∩ JD
    return defs(uid) + tile(uid) + f"""
<clipPath id="c{uid}"><circle cx="25" cy="32" r="14"/></clipPath>
<circle cx="25" cy="32" r="14" fill="none" stroke="#fff" stroke-width="3.5"/>
<circle cx="39" cy="32" r="14" fill="none" stroke="#fff" stroke-width="3.5"/>
<circle cx="39" cy="32" r="14" fill="#fff" clip-path="url(#c{uid})"/>
<path d="M28.6 32.3l2.6 2.6 4.6-5" fill="none" stroke="{SKY_DEEP}" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"/>"""


def mark3(uid):  # Vòng điểm + tia sáng
    r, c = 19, 2 * 3.14159 * 19
    return defs(uid) + tile(uid) + f"""
<circle cx="32" cy="32" r="{r}" fill="none" stroke="#fff" stroke-opacity=".28" stroke-width="6"/>
<circle cx="32" cy="32" r="{r}" fill="none" stroke="#fff" stroke-width="6" stroke-linecap="round" stroke-dasharray="{c*.78:.1f} {c:.1f}" transform="rotate(-90 32 32)"/>
<path d="M32 22.5c.9 4.6 2.4 6.1 7 7-4.6.9-6.1 2.4-7 7-.9-4.6-2.4-6.1-7-7 4.6-.9 6.1-2.4 7-7z" fill="#fff"/>"""


def mark4(uid):  # Chữ lồng C + V (V là dấu tích)
    return defs(uid) + tile(uid) + f"""
<path d="M33 17.5A15 15 0 1 0 33 46.5" fill="none" stroke="#fff" stroke-width="6.5" stroke-linecap="round"/>
<path d="M28 31.5l7.5 8.5L50 21" fill="none" stroke="{ICE}" stroke-width="6.5" stroke-linecap="round" stroke-linejoin="round"/>"""


def mark5(uid):  # Kính lúp soi CV + tia sáng
    return defs(uid) + tile(uid) + f"""
<circle cx="28" cy="28" r="13" fill="#fff" fill-opacity=".18" stroke="#fff" stroke-width="5"/>
<path d="M37.5 37.5L48 48" stroke="#fff" stroke-width="6.5" stroke-linecap="round"/>
<path d="M28 20.5c.7 3.7 1.9 4.9 5.6 5.6-3.7.7-4.9 1.9-5.6 5.6-.7-3.7-1.9-4.9-5.6-5.6 3.7-.7 4.9-1.9 5.6-5.6z" fill="#fff"/>
<circle cx="47" cy="17" r="3.2" fill="{ICE}"/>"""


LOGOS = [
    (mark1, "Hồ sơ đạt", "Trang CV kèm dấu tích: CV của bạn đã được kiểm tra và đạt yêu cầu. Dễ hiểu nhất, nhìn là biết web về CV."),
    (mark2, "Giao nhau", "Hai vòng tròn CV và JD chồng lên nhau; phần giao — chỗ khớp — được tô sáng kèm dấu tích. Đúng tinh thần “Match”."),
    (mark3, "Vòng điểm", "Vòng tiến độ 78% như điểm phù hợp, tia sáng ở giữa nối tiếp logo cũ. Gọn, hiện đại, đẹp ở cỡ nhỏ."),
    (mark4, "Chữ lồng CV", "Chữ C ôm lấy chữ V được vẽ thành dấu tích. Có tính thương hiệu cao, dễ nhớ."),
    (mark5, "Kính lúp", "Kính lúp có tia sáng: AI soi kỹ CV để tìm điểm mạnh, điểm thiếu. Gợi chức năng phân tích."),
]


def svg(fn, uid, size):
    return f'<svg width="{size}" height="{size}" viewBox="0 0 64 64" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Logo CVMatch">{fn(uid)}</svg>'


def word(color_cv, color_match, size):
    return (f'<span style="font-weight:800;font-size:{size}px;letter-spacing:-.02em;line-height:1">'
            f'<span style="color:{color_cv}">CV</span><span style="color:{color_match}">Match</span></span>')


FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
         '<link href="https://fonts.googleapis.com/css2?family=Be+Vietnam+Pro:wght@500;600;700;800&display=swap" rel="stylesheet">')
CSS = """*{box-sizing:border-box;margin:0;padding:0}body{font-family:'Be Vietnam Pro',system-ui,sans-serif;color:#0f172a;background:#f1f7fc}
.lock{display:flex;align-items:center;gap:14px}.cap{font-size:13px;font-weight:600;color:#64748b;text-transform:uppercase;letter-spacing:.08em}"""

for i, (fn, name, why) in enumerate(LOGOS, 1):
    (OUT / f"logo-{i}.svg").write_text(svg(fn, f"s{i}", 512).replace('width="512" height="512" ', 'width="512" height="512" '), encoding="utf-8")
    hero_bg = ("background:#0369a1;background-image:radial-gradient(500px 300px at 10% 0,#38bdf8,transparent 60%),"
               "radial-gradient(400px 300px at 90% 30%,#6366f1,transparent 60%),radial-gradient(500px 260px at 50% 110%,#22d3ee,transparent 60%)")
    html = f"""<!doctype html><html lang="vi"><head><meta charset="utf-8">{FONTS}<style>{CSS}
.b{{width:1320px;height:780px;padding:44px 52px;display:grid;grid-template-columns:380px 1fr;grid-template-rows:auto 1fr;gap:26px 40px}}
.h{{grid-column:1/-1;display:flex;align-items:baseline;gap:16px}}.h b{{font-size:30px}}.h span{{font-size:16px;color:#475569;max-width:760px}}
.big{{background:#fff;border-radius:28px;display:grid;place-items:center;box-shadow:0 10px 30px rgba(3,105,161,.08)}}
.r{{display:grid;grid-template-rows:1fr 1fr auto;gap:22px}}
.white{{background:#fff;border-radius:24px;display:flex;align-items:center;justify-content:center;flex-direction:column;gap:14px;box-shadow:0 10px 30px rgba(3,105,161,.08)}}
.hero{{border-radius:24px;{hero_bg};display:flex;align-items:center;justify-content:space-between;padding:0 34px;color:#fff}}
.nav{{display:flex;gap:22px;font-weight:600;font-size:15px}}.btn{{background:#fff;color:#075985;border-radius:999px;padding:9px 18px;font-weight:700;font-size:15px}}
.sm{{display:grid;grid-template-columns:1.3fr 1fr 1fr;gap:22px}}.c{{background:#fff;border-radius:20px;padding:16px 18px;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:10px;box-shadow:0 10px 30px rgba(3,105,161,.08)}}.row{{display:flex;align-items:center;gap:14px}}
.tab{{white-space:nowrap;display:flex;align-items:center;gap:8px;background:#e2e8f0;border-radius:10px 10px 0 0;padding:8px 12px;font-size:13px;font-weight:500;color:#334155}}
.av{{width:84px;height:84px;border-radius:50%;overflow:hidden;flex-shrink:0}}</style></head><body><div class="b">
<div class="h"><b>Logo {i} · {name}</b><span>{why}</span></div>
<div class="big">{svg(fn, f"a{i}", 260)}</div>
<div class="r"><div class="white"><div class="lock">{svg(fn, f"b{i}", 72)}{word('#0369a1', '#0b2540', 54)}</div><span class="cap">Trên nền trắng</span></div>
<div class="hero"><div class="lock">{svg(fn, f"c{i}", 44)}{word('#fff', '#fff', 30)}</div><div class="nav"><span>Phân tích CV</span><span>Công cụ</span><span>Giới thiệu</span></div><span class="btn">Đăng ký</span></div>
<div class="sm"><div class="c"><div class="tab">{svg(fn, f"d{i}", 16)}CVMatch — Đánh giá CV</div><span class="cap">Tab trình duyệt 16px</span></div>
<div class="c"><div class="row">{svg(fn, f"e{i}", 32)}{svg(fn, f"f{i}", 48)}</div><span class="cap">Cỡ 32 · 48px</span></div>
<div class="c"><div class="av">{svg(fn, f"h{i}", 84).replace('rx="16"', 'rx="0"')}</div><span class="cap">Ảnh đại diện tròn</span></div></div></div>
</div></body></html>"""
    (OUT / f"board-{i}.html").write_text(html, encoding="utf-8")

cells = "".join(f'<div class="o"><div class="n">{i}</div>{svg(fn, f"o{i}", 120)}<div class="lock" style="margin-top:22px">{svg(fn, f"p{i}", 40)}{word("#0369a1", "#0b2540", 30)}</div><b>{name}</b></div>'
                for i, (fn, name, _) in enumerate(LOGOS, 1))
(OUT / "overview.html").write_text(f"""<!doctype html><html lang="vi"><head><meta charset="utf-8">{FONTS}<style>{CSS}
.w{{width:1500px;padding:44px}}h1{{font-size:30px;margin-bottom:24px}}.g{{display:grid;grid-template-columns:repeat(5,1fr);gap:20px}}
.o{{position:relative;background:#fff;border-radius:24px;padding:34px 16px 24px;display:flex;flex-direction:column;align-items:center;box-shadow:0 10px 30px rgba(3,105,161,.08)}}
.o b{{margin-top:16px;font-size:17px}}.n{{position:absolute;top:14px;left:16px;width:30px;height:30px;border-radius:50%;background:#0369a1;color:#fff;display:grid;place-items:center;font-weight:800;font-size:14px}}</style></head>
<body><div class="w"><h1>5 phương án logo CVMatch (bảng màu Mẫu 5)</h1><div class="g">{cells}</div></div></body></html>""", encoding="utf-8")
print("ok")
