"""Sinh 5 mẫu trang chủ CVMatch tông xanh da trời (HTML tĩnh) để chụp ảnh tham khảo.
Chạy: python build.py  → tạo 1-*.html … 5-*.html cùng thư mục. Ảnh chụp bằng render.ps1."""

import pathlib

OUT = pathlib.Path(__file__).parent

# Icon SVG (bộ lucide, nét 2px)
ICONS = {
    "sparkles": '<path d="M11.017 2.814a1 1 0 0 1 1.966 0l1.051 5.558a2 2 0 0 0 1.594 1.594l5.558 1.051a1 1 0 0 1 0 1.966l-5.558 1.051a2 2 0 0 0-1.594 1.594l-1.051 5.558a1 1 0 0 1-1.966 0l-1.051-5.558a2 2 0 0 0-1.594-1.594l-5.558-1.051a1 1 0 0 1 0-1.966l5.558-1.051a2 2 0 0 0 1.594-1.594z"/><path d="M20 2v4"/><path d="M22 4h-4"/><circle cx="4" cy="20" r="2"/>',
    "target": '<circle cx="12" cy="12" r="10"/><circle cx="12" cy="12" r="6"/><circle cx="12" cy="12" r="2"/>',
    "search": '<circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/>',
    "pen": '<path d="M12 20h9"/><path d="M16.376 3.622a1 1 0 0 1 3.002 3.002L7.368 18.635a2 2 0 0 1-.855.506l-2.872.838a.5.5 0 0 1-.62-.62l.838-2.872a2 2 0 0 1 .506-.854z"/>',
    "file": '<path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z"/><path d="M14 2v4a2 2 0 0 0 2 2h4"/><path d="M16 13H8"/><path d="M16 17H8"/><path d="M10 9H8"/>',
    "layout": '<rect width="18" height="18" x="3" y="3" rx="2"/><path d="M3 9h18"/><path d="M9 21V9"/>',
    "users": '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/>',
    "check": '<path d="M20 6 9 17l-5-5"/>',
    "x": '<path d="M18 6 6 18"/><path d="m6 6 12 12"/>',
    "shield": '<path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"/><path d="m9 12 2 2 4-4"/>',
    "arrow": '<path d="M5 12h14"/><path d="m12 5 7 7-7 7"/>',
}


def icon(name: str, size: int = 20, cls: str = "") -> str:
    return (f'<svg class="ic {cls}" width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
            f'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{ICONS[name]}</svg>')


FEATURES = [
    ("target", "Chấm điểm phù hợp", "Điểm tổng và 6 tiêu chí, kèm câu trích từ chính CV làm bằng chứng."),
    ("search", "Chỉ ra kỹ năng còn thiếu", "Đối chiếu từng yêu cầu của JD với những gì CV đang thể hiện."),
    ("pen", "Gợi ý sửa trung thực", "Viết lại gạch đầu dòng; chỗ cần số liệu để trống cho bạn điền."),
    ("file", "Thư xin việc & phỏng vấn", "Viết thư, luyện câu hỏi phỏng vấn, so sánh nhiều JD, dịch CV."),
    ("layout", "Kiểm tra bố cục ATS", "Phát hiện CV nhiều cột, bảng, ảnh khiến hệ thống lọc đọc sai."),
    ("users", "Cho nhà tuyển dụng", "Xếp hạng tới 30 CV cho một JD, ẩn thông tin cá nhân khi chấm."),
]

CRITERIA = [("Kỹ năng bắt buộc", 86), ("Kinh nghiệm", 70), ("Từ khoá (ATS)", 64), ("Trình bày", 80)]


def header() -> str:
    nav = "".join(f'<a class="nav{" on" if i == 0 else ""}">{t}</a>'
                  for i, t in enumerate(["Phân tích CV", "Công cụ", "Nhà tuyển dụng", "Giới thiệu"]))
    return f"""
<header class="hdr"><div class="wrap hrow">
  <a class="logo"><span class="mark">{icon("sparkles", 18)}</span><span class="word">CVMatch</span></a>
  <nav class="navs">{nav}</nav>
  <div class="auth"><a class="btn ghost sm">Đăng nhập</a><a class="btn primary sm">Đăng ký</a></div>
</div></header>"""


def hero() -> str:
    return f"""
<section class="tile t-hero">
  <span class="badge">{icon("shield", 16)} Miễn phí · Không bịa số liệu · Dành cho sinh viên &amp; fresher</span>
  <h1>CV của bạn đã đủ khớp với <span class="hl">công việc mơ ước?</span></h1>
  <p class="lead">Tải CV, dán JD — CVMatch chấm điểm mức độ phù hợp, chỉ ra điểm còn thiếu và gợi ý cách sửa cụ thể, trung thực.</p>
  <div class="ctas"><a class="btn primary lg">{icon("sparkles", 18)} Phân tích CV ngay</a><a class="btn ghost lg">Công cụ ứng tuyển {icon("arrow", 18)}</a></div>
  <p class="note">Không cần đăng ký · Kết quả trong khoảng 30 giây</p>
</section>"""


def preview() -> str:
    bars = "".join(f'<li><div class="crow"><span>{n}</span><b>{v}</b></div><div class="bar"><i style="width:{v}%"></i></div></li>'
                   for n, v in CRITERIA)
    r, c = 52, 2 * 3.14159 * 52
    return f"""
<section class="tile t-preview">
  <div class="ph"><span class="eyebrow">Kết quả mẫu</span><span class="job">Data Analyst Intern</span></div>
  <div class="score">
    <svg width="132" height="132" viewBox="0 0 132 132" class="ring" aria-hidden="true">
      <circle cx="66" cy="66" r="{r}" class="track" stroke-width="12" fill="none"/>
      <circle cx="66" cy="66" r="{r}" class="val" stroke-width="12" fill="none" stroke-linecap="round"
        stroke-dasharray="{c * .78:.1f} {c:.1f}" transform="rotate(-90 66 66)"/>
    </svg>
    <div class="snum"><b>78</b><span>/100</span></div>
    <div class="sv"><span class="verdict">Khá phù hợp</span><p>Đáp ứng 6/7 kỹ năng bắt buộc. Thiếu kinh nghiệm Power BI.</p></div>
  </div>
  <ul class="crit">{bars}</ul>
  <div class="chips"><span class="chip ok">{icon("check", 14)} Python</span><span class="chip ok">{icon("check", 14)} SQL</span>
    <span class="chip ok">{icon("check", 14)} Excel</span><span class="chip miss">{icon("x", 14)} Power BI</span></div>
</section>"""


def features() -> str:
    return "".join(f'<section class="tile t-feat f{i + 1}"><span class="fic">{icon(ic, 22)}</span><h3>{t}</h3><p>{d}</p></section>'
                   for i, (ic, t, d) in enumerate(FEATURES))


BASE = """
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:'Be Vietnam Pro',system-ui,sans-serif;font-size:16px;line-height:1.55;-webkit-font-smoothing:antialiased}
a{cursor:pointer;text-decoration:none;color:inherit}
.wrap{max-width:1200px;margin:0 auto;padding:0 32px}
.ic{flex-shrink:0;display:inline-block;vertical-align:middle}
.hdr{position:sticky;top:0;z-index:5}
.hrow{display:flex;align-items:center;gap:28px;height:72px}
.logo{display:flex;align-items:center;gap:10px;font-weight:800;font-size:20px}
.mark{display:grid;place-items:center;width:36px;height:36px;border-radius:10px}
.navs{display:flex;gap:4px;margin-left:12px}
.nav{display:flex;align-items:center;min-height:44px;padding:0 14px;border-radius:12px;font-weight:600;font-size:15px}
.auth{margin-left:auto;display:flex;gap:10px}
.btn{display:inline-flex;align-items:center;gap:8px;font-weight:700;border-radius:14px;min-height:44px;padding:0 18px;font-size:15px}
.btn.lg{min-height:54px;padding:0 26px;font-size:16px}
.layout{display:grid;grid-template-columns:repeat(6,1fr);gap:24px;padding-top:56px;padding-bottom:72px}
.t-hero{grid-column:span 3;align-self:center}
.t-preview{grid-column:span 3}
.t-feat{grid-column:span 2}
.badge{display:inline-flex;align-items:center;gap:8px;font-size:14px;font-weight:600;padding:8px 14px;border-radius:999px}
h1{font-size:54px;line-height:1.1;letter-spacing:-1.5px;font-weight:800;margin:22px 0 18px}
.lead{font-size:19px;max-width:560px}
.ctas{display:flex;gap:12px;margin-top:30px;flex-wrap:wrap}
.note{margin-top:16px;font-size:14px}
.ph{display:flex;justify-content:space-between;align-items:center;margin-bottom:14px}
.eyebrow{font-size:13px;font-weight:700;letter-spacing:.06em;text-transform:uppercase}
.job{font-size:14px;font-weight:600;padding:6px 12px;border-radius:999px}
.score{display:flex;align-items:center;gap:20px;position:relative}
.snum{position:absolute;left:0;width:132px;text-align:center;line-height:1}
.snum b{font-size:40px;font-weight:800;display:block}.snum span{font-size:14px}
.verdict{display:inline-block;font-weight:700;font-size:15px;padding:6px 14px;border-radius:999px;margin-bottom:6px}
.sv p{font-size:15px}
.crit{list-style:none;margin-top:22px;display:grid;gap:12px}
.crow{display:flex;justify-content:space-between;font-size:14px;font-weight:600;margin-bottom:6px}
.bar{height:10px;border-radius:99px;overflow:hidden}.bar i{display:block;height:100%;border-radius:99px}
.chips{display:flex;gap:8px;flex-wrap:wrap;margin-top:20px}
.chip{display:inline-flex;align-items:center;gap:6px;font-size:13px;font-weight:600;padding:6px 12px;border-radius:999px}
.fic{display:grid;place-items:center;width:48px;height:48px;border-radius:14px;margin-bottom:16px}
h3{font-size:18px;font-weight:700;margin-bottom:6px}
.t-feat p{font-size:15px}
.label{position:fixed;right:20px;bottom:20px;font:700 14px system-ui;padding:10px 16px;border-radius:12px;background:#0f172a;color:#fff;z-index:9}
"""

THEMES = [
    ("1-toi-gian", "Mẫu 1 · Tối giản bầu trời", """
body{background:#fff;color:#0f172a}
.hdr{background:rgba(255,255,255,.9);border-bottom:1px solid #e2e8f0}
.mark{background:#0369a1;color:#fff}.word{color:#0c4a6e}
.nav{color:#475569}.nav.on{background:#e0f2fe;color:#075985}
.btn.primary{background:#0369a1;color:#fff}.btn.ghost{border:1.5px solid #cbd5e1;color:#0f172a;background:#fff}
main{background:linear-gradient(#f0f9ff 0,#f0f9ff 640px,#fff 640px)}
.badge{background:#fff;color:#075985;border:1px solid #bae6fd}
.hl{color:#0369a1}.lead,.note{color:#475569}
.tile.t-preview,.tile.t-feat{background:#fff;border:1px solid #e2e8f0;border-radius:20px;padding:28px;box-shadow:0 1px 2px rgba(15,23,42,.04)}
.eyebrow{color:#0369a1}.job{background:#f1f5f9;color:#334155}
.track{stroke:#e0f2fe}.val{stroke:#0284c7}.snum b{color:#0c4a6e}.snum span,.sv p{color:#475569}
.verdict{background:#e0f2fe;color:#075985}.bar{background:#f1f5f9}.bar i{background:#0284c7}.crow b{color:#0c4a6e}
.chip.ok{background:#dcfce7;color:#166534}.chip.miss{background:#fee2e2;color:#991b1b}
.fic{background:#e0f2fe;color:#0369a1}.t-feat p{color:#475569}
"""),
    ("2-kinh-mo", "Mẫu 2 · Kính mờ (Glassmorphism)", """
body{color:#0c1e3a;background:#bfe3fb}
body:before{content:"";position:fixed;inset:0;z-index:-1;background:
 radial-gradient(600px 480px at 12% 18%,#7dd3fc 0,transparent 70%),radial-gradient(560px 460px at 88% 22%,#a5b4fc 0,transparent 70%),
 radial-gradient(700px 520px at 60% 92%,#67e8f9 0,transparent 70%),linear-gradient(160deg,#e0f2fe,#bae6fd 55%,#c7d2fe)}
.hdr{background:rgba(255,255,255,.45);backdrop-filter:blur(18px);border-bottom:1px solid rgba(255,255,255,.6)}
.mark{background:linear-gradient(135deg,#0ea5e9,#6366f1);color:#fff}.word{color:#0c1e3a}
.nav{color:#1e3a5f}.nav.on{background:rgba(255,255,255,.7)}
.btn.primary{background:#0c4a6e;color:#fff;box-shadow:0 8px 24px rgba(12,74,110,.3)}
.btn.ghost{background:rgba(255,255,255,.6);color:#0c1e3a;border:1px solid rgba(255,255,255,.8);backdrop-filter:blur(10px)}
.badge{background:rgba(255,255,255,.6);color:#0c4a6e;border:1px solid rgba(255,255,255,.8);backdrop-filter:blur(10px)}
.hl{background:linear-gradient(90deg,#0369a1,#4f46e5);-webkit-background-clip:text;color:transparent}.lead,.note{color:#1e3a5f}
.tile.t-preview,.tile.t-feat{background:rgba(255,255,255,.55);backdrop-filter:blur(22px) saturate(140%);border:1px solid rgba(255,255,255,.75);
 border-radius:26px;padding:28px;box-shadow:0 20px 50px rgba(12,74,110,.15)}
.eyebrow{color:#075985}.job{background:rgba(255,255,255,.7);color:#0c1e3a}
.track{stroke:rgba(255,255,255,.8)}.val{stroke:#0369a1}.snum b{color:#0c1e3a}.snum span,.sv p{color:#1e3a5f}
.verdict{background:#0c4a6e;color:#fff}.bar{background:rgba(255,255,255,.75)}.bar i{background:linear-gradient(90deg,#0284c7,#4f46e5)}
.chip.ok{background:rgba(220,252,231,.85);color:#166534}.chip.miss{background:rgba(254,226,226,.9);color:#991b1b}
.fic{background:rgba(255,255,255,.8);color:#0369a1}.t-feat p{color:#1e3a5f}
.t-hero{grid-column:1/-1;text-align:center;justify-self:center;max-width:920px}
.t-hero .lead{margin:0 auto}.t-hero .ctas{justify-content:center}
.t-preview{grid-column:1/-1;display:grid;grid-template-columns:1fr 1fr;column-gap:56px;align-items:start}
.t-preview .ph{grid-column:1/-1}.t-preview .score{grid-column:1}.t-preview .crit{grid-column:2;grid-row:2/span 2;margin-top:0}
.t-preview .chips{grid-column:1}
"""),
    ("3-bento", "Mẫu 3 · Bento grid", """
body{background:#f0f7fc;color:#0f172a}
.hdr{background:#f0f7fc}
.mark{background:#0ea5e9;color:#fff}.word{color:#0c4a6e}
.nav{color:#475569}.nav.on{background:#fff;color:#0369a1;box-shadow:0 1px 3px rgba(0,0,0,.06)}
.btn.primary{background:#0369a1;color:#fff}.btn.ghost{background:#fff;color:#0f172a;border:1px solid #dbeafe}
.layout{grid-template-columns:repeat(4,1fr);grid-auto-rows:minmax(150px,auto);gap:16px;padding-top:28px}
.tile{border-radius:28px;padding:30px}
.t-hero{grid-column:span 2;grid-row:span 2;background:#fff;align-self:stretch;display:flex;flex-direction:column;justify-content:center}
.t-preview{grid-column:span 2;grid-row:span 2;background:#0c4a6e;color:#e0f2fe}
.t-feat{grid-column:span 1}
.f1{background:#bae6fd}.f2{background:#fff}.f3{background:#fff}.f4{background:#e0f2fe}.f5{grid-column:span 2;background:#fff}.f6{grid-column:span 2;background:#7dd3fc}
h1{font-size:46px}
.badge{background:#e0f2fe;color:#075985}.hl{color:#0369a1}.lead,.note{color:#475569}
.eyebrow{color:#7dd3fc}.job{background:rgba(255,255,255,.12);color:#e0f2fe}
.track{stroke:rgba(255,255,255,.15)}.val{stroke:#7dd3fc}.snum b{color:#fff}.snum span,.sv p{color:#bae6fd}
.verdict{background:#7dd3fc;color:#0c4a6e}.crow{color:#e0f2fe}.bar{background:rgba(255,255,255,.14)}.bar i{background:#38bdf8}
.chip.ok{background:#bbf7d0;color:#14532d}.chip.miss{background:#fecaca;color:#7f1d1d}
.fic{background:#0c4a6e;color:#e0f2fe}.f1 .fic,.f6 .fic{background:#fff;color:#0369a1}.t-feat p{color:#334155}
"""),
    ("4-pastel-mem", "Mẫu 4 · Pastel mềm mại", """
body{background:#f3f9ff;color:#1e293b}
.hdr{background:rgba(243,249,255,.9)}
.mark{background:#7dd3fc;color:#0c4a6e;border-radius:14px}.word{color:#0c4a6e}
.nav{color:#475569;border-radius:999px}.nav.on{background:#fff;color:#0369a1;box-shadow:0 4px 14px rgba(56,189,248,.18)}
.btn{border-radius:999px}.btn.primary{background:#0369a1;color:#fff;box-shadow:0 10px 24px rgba(3,105,161,.28)}
.btn.ghost{background:#fff;color:#0f172a;box-shadow:0 6px 18px rgba(148,163,184,.25)}
.badge{background:#fff;color:#0369a1;box-shadow:0 6px 18px rgba(56,189,248,.18)}
.hl{color:#0369a1;background:linear-gradient(transparent 62%,#bae6fd 62%)}.lead,.note{color:#475569}
.tile.t-preview,.tile.t-feat{background:#fff;border-radius:32px;padding:30px;box-shadow:0 18px 40px rgba(56,189,248,.14),0 2px 6px rgba(15,23,42,.04)}
.tile.t-preview{background:linear-gradient(160deg,#fff,#eef8ff)}
.eyebrow{color:#0284c7}.job{background:#fef3c7;color:#92400e}
.track{stroke:#e0f2fe}.val{stroke:#38bdf8}.snum b{color:#0c4a6e}.snum span,.sv p{color:#475569}
.verdict{background:#dcfce7;color:#166534}.bar{background:#eef6fc}.bar i{background:linear-gradient(90deg,#7dd3fc,#0ea5e9)}
.chip{border-radius:999px}.chip.ok{background:#dcfce7;color:#166534}.chip.miss{background:#ffe4e6;color:#9f1239}
.fic{border-radius:18px}.f1 .fic,.f4 .fic{background:#e0f2fe;color:#0369a1}.f2 .fic,.f5 .fic{background:#dcfce7;color:#15803d}
.f3 .fic,.f6 .fic{background:#fef3c7;color:#b45309}.t-feat p{color:#475569}
.t-preview{order:-1}
"""),
    ("5-navy-dem", "Mẫu 5 · Navy đêm + xanh trời", """
body{background:#0b1b33;color:#e2e8f0}
body:before{content:"";position:fixed;inset:0;z-index:-1;background:radial-gradient(800px 500px at 75% 10%,rgba(56,189,248,.22),transparent 70%),#0b1b33}
.hdr{background:rgba(11,27,51,.85);border-bottom:1px solid rgba(148,163,184,.15)}
.mark{background:#38bdf8;color:#0b1b33}.word{color:#fff}
.nav{color:#cbd5e1}.nav.on{background:rgba(56,189,248,.14);color:#7dd3fc}
.btn.primary{background:#38bdf8;color:#082f49}.btn.ghost{border:1.5px solid rgba(148,163,184,.4);color:#e2e8f0}
.badge{background:rgba(56,189,248,.12);color:#7dd3fc;border:1px solid rgba(56,189,248,.3)}
h1{color:#fff}.hl{color:#7dd3fc}.lead,.note{color:#cbd5e1}
.tile.t-preview,.tile.t-feat{background:#112a4a;border:1px solid rgba(148,163,184,.16);border-radius:22px;padding:28px}
.tile.t-preview{box-shadow:0 30px 80px rgba(56,189,248,.18)}
.eyebrow{color:#7dd3fc}.job{background:rgba(255,255,255,.08);color:#e2e8f0}
.track{stroke:rgba(255,255,255,.1)}.val{stroke:#38bdf8}.snum b{color:#fff}.snum span,.sv p{color:#cbd5e1}
.verdict{background:rgba(56,189,248,.18);color:#7dd3fc}.bar{background:rgba(255,255,255,.08)}.bar i{background:linear-gradient(90deg,#0ea5e9,#7dd3fc)}
.chip.ok{background:rgba(34,197,94,.16);color:#86efac}.chip.miss{background:rgba(248,113,113,.16);color:#fca5a5}
.fic{background:rgba(56,189,248,.14);color:#7dd3fc}h3{color:#fff}.t-feat p{color:#cbd5e1}
.t-feat{grid-column:span 3;display:grid;grid-template-columns:48px 1fr;column-gap:18px;align-items:start;padding:24px 28px}
.t-feat .fic{grid-row:1/3;margin:0}.t-feat h3,.t-feat p{grid-column:2}
"""),
]

for slug, title, css in THEMES:
    html = f"""<!doctype html><html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>CVMatch — {title}</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Be+Vietnam+Pro:wght@400;600;700;800&display=swap" rel="stylesheet">
<style>{BASE}{css}</style></head><body>
{header()}
<main><div class="wrap layout">{hero()}{preview()}{features()}</div></main>
<div class="label">{title}</div>
</body></html>"""
    (OUT / f"{slug}.html").write_text(html, encoding="utf-8")
    print("wrote", slug)
