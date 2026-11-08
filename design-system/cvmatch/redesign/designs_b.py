"""Mẫu 6–10."""

import math

from common import CRITERIA, ic, logo, page, ring
from designs_a import chip


# ---------------- 6. Neo-brutalism vui nhộn ----------------
def d6():
    css = """body{background:#f4fbff;color:#0f172a}
.bd{border:3px solid #0f172a;box-shadow:6px 6px 0 #0f172a}
.top{display:flex;align-items:center;max-width:1200px;margin:22px auto 0;padding:14px 22px;background:#fff;border-radius:18px}
.top nav{display:flex;gap:10px;margin-left:30px}.top nav a{padding:8px 14px;border-radius:12px;font-weight:700;border:2px solid transparent}.top nav a.on{background:#bae6fd;border-color:#0f172a}
.top .b{margin-left:auto;background:#fde047;padding:10px 18px;border-radius:12px;font-weight:800;border:3px solid #0f172a}
.hero{max-width:1200px;margin:44px auto 0;display:grid;grid-template-columns:1.1fr 1fr;gap:40px;align-items:center;padding:0 4px}
.st{display:inline-block;background:#fde047;border:3px solid #0f172a;padding:6px 14px;border-radius:999px;font-weight:800;transform:rotate(-3deg)}
h1{font-size:58px;line-height:1.12;font-weight:900;letter-spacing:-1.5px;margin:22px 0}h1 mark{background:#7dd3fc;padding:0 8px;border-radius:10px;color:#0f172a;-webkit-box-decoration-break:clone;box-decoration-break:clone}
.lead{font-size:19px;color:#334155;max-width:520px}
.ctas{display:flex;gap:16px;margin-top:30px}.ctas a{padding:16px 24px;border-radius:16px;font-weight:800;font-size:17px;display:inline-flex;gap:8px;align-items:center}
.c1{background:#0284c7;color:#fff}.c2{background:#fff}
.card{background:#fff;border-radius:24px;padding:26px;transform:rotate(1.5deg)}
.card h3{display:flex;justify-content:space-between;align-items:center;font-size:18px;font-weight:800}.card h3 span{background:#fde047;border:2px solid #0f172a;border-radius:10px;padding:2px 10px;font-size:14px}
.sc{display:flex;align-items:center;gap:20px;margin:16px 0}.sc b{font-size:72px;font-weight:900;line-height:1}.sc p{font-weight:700;font-size:18px}
.bars{display:grid;gap:10px}.bars div{display:grid;grid-template-columns:150px 1fr 40px;gap:10px;align-items:center;font-weight:700;font-size:14px}
.bars i{height:18px;border:2px solid #0f172a;border-radius:8px;background:#fff;overflow:hidden;display:block}.bars i span{display:block;height:100%;background:#38bdf8;border-right:2px solid #0f172a}
.feat{max-width:1200px;margin:56px auto 50px;display:grid;grid-template-columns:repeat(4,1fr);gap:22px;padding:0 4px}
.feat div{background:#fff;border-radius:20px;padding:20px}.feat div:nth-child(2){background:#bae6fd}.feat div:nth-child(3){background:#fef08a}.feat div:nth-child(4){background:#e0f2fe}
.feat .ic{width:44px;height:44px;padding:9px;border:3px solid #0f172a;border-radius:12px;background:#fff}.feat h4{font-size:18px;font-weight:800;margin:14px 0 4px}.feat p{font-size:15px;color:#1e293b}"""
    bars = "".join(f'<div><span>{n}</span><i><span style="width:{v}%"></span></i><span>{v}</span></div>' for n, v in CRITERIA[:4])
    body = f"""<header class="top bd">{logo('#0284c7', '#fff', '#0f172a')}<nav><a class="on">Phân tích CV</a><a>Công cụ</a><a>Nhà tuyển dụng</a></nav><a class="b">Đăng ký — 0đ</a></header>
<section class="hero"><div><span class="st">MIỄN PHÍ 100% ✦ KHÔNG BỊA SỐ LIỆU</span><h1>CV của bạn có <mark>"lọt mắt xanh"</mark> nhà tuyển dụng?</h1>
<p class="lead">Ném CV và JD vào đây. CVMatch chấm điểm, soi chỗ thiếu và chỉ cách sửa — thẳng thắn như một người bạn khó tính.</p>
<div class="ctas"><a class="c1 bd">{ic('upload', 20)}Chấm CV ngay</a><a class="c2 bd">Xem ví dụ</a></div></div>
<div class="card bd"><h3>Kết quả của Tuấn <span>Data Analyst</span></h3><div class="sc"><b>78</b><p>/100 · Khá phù hợp<br><span style="color:#b91c1c">Thiếu: Power BI</span></p></div><div class="bars">{bars}</div></div></section>
<section class="feat"><div class="bd">{ic('target')}<h4>Chấm 6 tiêu chí</h4><p>Có bằng chứng trích từ CV.</p></div><div class="bd">{ic('search')}<h4>Soi chỗ thiếu</h4><p>Từng yêu cầu của JD.</p></div>
<div class="bd">{ic('pen')}<h4>Sửa trung thực</h4><p>Số liệu thật do bạn điền.</p></div><div class="bd">{ic('bot')}<h4>Hỏi trợ lý</h4><p>Phỏng vấn, thư xin việc…</p></div></section>"""
    page("06-neo-brutal", "Mẫu 6 · Neo-brutalism vui nhộn", css, body)


# ---------------- 7. Tối + biểu đồ radar ----------------
def d7():
    cx, cy, R = 230, 220, 160
    n = len(CRITERIA)
    pts = lambda f: " ".join(f"{cx + R * f(i) * math.sin(2 * math.pi * i / n):.1f},{cy - R * f(i) * math.cos(2 * math.pi * i / n):.1f}" for i in range(n))
    grid = "".join(f'<polygon points="{pts(lambda i, k=k: k / 4)}" fill="none" stroke="rgba(148,163,184,.25)"/>' for k in range(1, 5))
    axes = "".join(f'<line x1="{cx}" y1="{cy}" x2="{cx + R * math.sin(2 * math.pi * i / n):.1f}" y2="{cy - R * math.cos(2 * math.pi * i / n):.1f}" stroke="rgba(148,163,184,.25)"/>' for i in range(n))
    labels = "".join(f'<text x="{cx + (R + 34) * math.sin(2 * math.pi * i / n):.1f}" y="{cy - (R + 26) * math.cos(2 * math.pi * i / n) + 5:.1f}" text-anchor="middle" fill="#cbd5e1" font-size="14" font-weight="600">{CRITERIA[i][0]}</text>' for i in range(n))
    data = pts(lambda i: CRITERIA[i][1] / 100)
    dots = "".join(f'<circle cx="{cx + R * CRITERIA[i][1] / 100 * math.sin(2 * math.pi * i / n):.1f}" cy="{cy - R * CRITERIA[i][1] / 100 * math.cos(2 * math.pi * i / n):.1f}" r="5" fill="#7dd3fc"/>' for i in range(n))
    radar = f'<svg width="460" height="440" viewBox="0 0 460 440" aria-label="Biểu đồ 6 tiêu chí">{grid}{axes}<polygon points="{data}" fill="rgba(56,189,248,.28)" stroke="#38bdf8" stroke-width="2.5"/>{dots}{labels}</svg>'
    legend = "".join(f'<div class="lg"><span>{name}</span><b>{v}</b></div>' for name, v in CRITERIA)
    css = """body{background:#06142a;color:#e2e8f0}
body:before{content:"";position:fixed;inset:0;z-index:-1;background:radial-gradient(900px 600px at 80% 20%,rgba(14,165,233,.25),transparent 60%),radial-gradient(600px 500px at 0 100%,rgba(99,102,241,.18),transparent 60%),#06142a}
.top{display:flex;align-items:center;max-width:1240px;margin:0 auto;padding:22px 40px}.top nav{display:flex;gap:28px;margin-left:44px;color:#94a3b8;font-weight:600}.top nav a.on{color:#7dd3fc}
.top .b{margin-left:auto;border:1px solid #38bdf8;color:#7dd3fc;padding:10px 18px;border-radius:12px;font-weight:700}
.hero{max-width:1240px;margin:20px auto 0;padding:0 40px;display:grid;grid-template-columns:1fr 1.05fr;gap:40px;align-items:center}
.tag{color:#7dd3fc;font-weight:700;letter-spacing:.12em;font-size:13px;text-transform:uppercase}
h1{font-size:58px;line-height:1.06;letter-spacing:-1.5px;color:#fff;margin:16px 0 18px}h1 span{background:linear-gradient(90deg,#7dd3fc,#a5b4fc);-webkit-background-clip:text;color:transparent}
.lead{font-size:18px;color:#cbd5e1}.ctas{display:flex;gap:14px;margin-top:30px}.ctas a{min-height:52px;padding:0 24px;border-radius:14px;font-weight:700;display:inline-flex;gap:8px;align-items:center}
.p{background:#38bdf8;color:#082f49;box-shadow:0 0 40px rgba(56,189,248,.45)}.s{border:1px solid rgba(148,163,184,.4);color:#e2e8f0}
.panel{background:rgba(15,40,74,.6);border:1px solid rgba(125,211,252,.18);border-radius:28px;padding:22px;backdrop-filter:blur(10px)}
.ph{display:flex;justify-content:space-between;align-items:center;padding:4px 8px}.ph b{font-size:15px;color:#fff}.ph span{color:#7dd3fc;font-weight:700;font-size:28px}
.leg{max-width:1240px;margin:26px auto 50px;padding:0 40px;display:grid;grid-template-columns:repeat(6,1fr);gap:12px}
.lg{background:rgba(15,40,74,.7);border:1px solid rgba(148,163,184,.15);border-radius:16px;padding:14px 16px}.lg span{display:block;font-size:13px;color:#94a3b8}.lg b{font-size:26px;color:#fff}"""
    body = f"""<header class="top">{logo('#38bdf8', '#06142a', '#fff')}<nav><a class="on">Phân tích</a><a>Công cụ</a><a>Nhà tuyển dụng</a><a>Giới thiệu</a></nav><a class="b">Đăng nhập</a></header>
<section class="hero"><div><span class="tag">Phân tích CV bằng dữ liệu</span><h1>Nhìn rõ CV của bạn <span>trên 6 trục năng lực</span></h1>
<p class="lead">Mỗi trục là một tiêu chí nhà tuyển dụng quan tâm. Biết trục nào ngắn nhất để sửa trước — kèm bằng chứng từ chính CV.</p>
<div class="ctas"><a class="p">{ic('zap', 18)}Phân tích ngay</a><a class="s">Cách tính điểm</a></div></div>
<div class="panel"><div class="ph"><b>Data Analyst Intern</b><span>78<small style="font-size:14px;color:#94a3b8">/100</small></span></div>{radar}</div></section>
<section class="leg">{legend}</section>"""
    page("07-dark-radar", "Mẫu 7 · Tối + biểu đồ radar", css, body)


# ---------------- 8. Trưng bày trên điện thoại ----------------
def d8():
    def phone(inner: str, cap: str, n: int) -> str:
        return f'<figure><div class="ph"><div class="nt"></div>{inner}</div><figcaption><b>{n}</b>{cap}</figcaption></figure>'
    p1 = f"""<div class="pt">Phân tích CV</div><div class="up">{ic('upload', 30)}<b>Chạm để tải CV</b><span>PDF, DOCX, ảnh</span></div>
<div class="lbl2">Mô tả công việc</div><div class="tx">Dán nội dung hoặc link JD…</div><div class="pb">Phân tích</div>"""
    p2 = f"""<div class="pt">Kết quả</div><div style="display:grid;place-items:center;margin:8px 0 6px">{ring(78, 130, 13, '#e0f2fe', '#0284c7', '#0c4a6e', '#64748b')}</div>
<div class="vd">Khá phù hợp</div><div class="rq">{chip('met', 'Python')}{chip('met', 'SQL')}{chip('missing', 'Power BI')}</div>
<div class="mb"><span>Kỹ năng bắt buộc</span><i><s style="width:86%"></s></i></div><div class="mb"><span>Kinh nghiệm</span><i><s style="width:70%"></s></i></div><div class="mb"><span>Từ khoá ATS</span><i><s style="width:64%"></s></i></div>"""
    p3 = """<div class="pt">Gợi ý sửa</div><div class="sg"><span class="b4">Trước</span><p>Làm báo cáo doanh thu bằng Python.</p></div>
<div class="sg af"><span class="b4">Sau</span><p>Tự động hoá báo cáo doanh thu bằng Python (pandas), rút ngắn <mark>[?] giờ</mark> mỗi tuần.</p></div>
<div class="note">Điền số thật của bạn vào ô vàng — CVMatch không tự bịa số liệu.</div><div class="pb">Sao chép</div>"""
    css = """body{background:linear-gradient(180deg,#f0f9ff,#e0f2fe);color:#0f172a}
.top{display:flex;align-items:center;max-width:1200px;margin:0 auto;padding:22px 40px}.top .b{margin-left:auto;background:#0369a1;color:#fff;padding:11px 20px;border-radius:999px;font-weight:700}
.hd{text-align:center;margin:10px auto 34px;max-width:760px}.hd h1{font-size:46px;line-height:1.1;letter-spacing:-1.2px}.hd h1 span{color:#0369a1}.hd p{color:#475569;font-size:18px;margin-top:12px}
.row{display:flex;justify-content:center;gap:54px;padding-bottom:50px}
figure{display:flex;flex-direction:column;align-items:center;gap:16px}.row figure:nth-child(2){margin-top:-24px}
.ph{width:300px;height:610px;border-radius:44px;background:#fff;border:10px solid #0c1e33;box-shadow:0 30px 60px rgba(3,105,161,.25);padding:40px 18px 18px;position:relative;overflow:hidden}
.nt{position:absolute;top:10px;left:50%;transform:translateX(-50%);width:100px;height:24px;background:#0c1e33;border-radius:14px}
figcaption{font-weight:700;display:flex;gap:10px;align-items:center}figcaption b{width:30px;height:30px;border-radius:50%;background:#0369a1;color:#fff;display:grid;place-items:center;font-size:14px}
.pt{font-size:20px;font-weight:800;margin-bottom:14px}
.up{border:2px dashed #7dd3fc;background:#f0f9ff;border-radius:20px;height:170px;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:6px;color:#0369a1}.up span{font-size:13px;color:#475569}
.lbl2{font-weight:700;font-size:14px;margin:18px 0 8px}.tx{border:1px solid #cbd5e1;border-radius:14px;height:130px;padding:12px;color:#94a3b8;font-size:14px}
.pb{margin-top:16px;background:#0369a1;color:#fff;text-align:center;border-radius:14px;padding:14px;font-weight:700}
.vd{text-align:center;font-weight:800;color:#075985;margin-bottom:10px}.rq{display:flex;flex-wrap:wrap;gap:6px;justify-content:center;margin-bottom:16px}.rq span{font-size:12px!important}
.mb{font-size:13px;font-weight:600;margin-bottom:10px}.mb i{display:block;height:8px;background:#e0f2fe;border-radius:9px;margin-top:5px;overflow:hidden}.mb s{display:block;height:100%;background:#0284c7}
.sg{border-radius:16px;padding:12px 14px;background:#f8fafc;border:1px solid #e2e8f0;margin-bottom:10px;font-size:14px}.sg.af{background:#f0f9ff;border-color:#7dd3fc}
.b4{font-size:11px;font-weight:800;text-transform:uppercase;letter-spacing:.08em;color:#64748b}.af .b4{color:#0369a1}
mark{background:#fef3c7;color:#92400e;border-radius:5px;padding:0 4px;font-weight:700}.note{font-size:13px;color:#475569;margin-top:6px}"""
    body = f"""<header class="top">{logo('#0369a1', '#fff', '#0c4a6e')}<a class="b">Mở CVMatch</a></header>
<div class="hd"><h1>Chấm CV ngay trên <span>điện thoại</span>, trong 3 chạm</h1><p>Giao diện thiết kế cho màn hình nhỏ trước — nút to, chữ rõ, dùng tốt khi đang trên xe buýt.</p></div>
<div class="row">{phone(p1, 'Tải CV &amp; dán JD', 1)}{phone(p2, 'Xem điểm &amp; chỗ thiếu', 2)}{phone(p3, 'Sửa CV trung thực', 3)}</div>"""
    page("08-mobile-showcase", "Mẫu 8 · Ưu tiên điện thoại", css, body)


# ---------------- 9. Tối giản kiểu công cụ tìm kiếm ----------------
def d9():
    css = """body{background:#fff;color:#0f172a}
.top{display:flex;justify-content:flex-end;gap:22px;align-items:center;padding:20px 40px;font-weight:600;font-size:15px;color:#475569}.top .b{background:#0369a1;color:#fff;padding:10px 18px;border-radius:999px}
.c{max-width:860px;margin:80px auto 0;text-align:center;padding:0 24px}
.big{display:inline-flex;align-items:center;gap:16px;font-size:64px;font-weight:900;letter-spacing:-2px;color:#0c4a6e}
.big .m{width:72px;height:72px;border-radius:22px;background:linear-gradient(135deg,#38bdf8,#0369a1);color:#fff;display:grid;place-items:center}
.tag{color:#475569;font-size:18px;margin:12px 0 36px}
.box{display:flex;align-items:center;gap:12px;border:1.5px solid #bae6fd;border-radius:999px;padding:10px 10px 10px 24px;box-shadow:0 14px 40px rgba(3,105,161,.12);text-align:left}
.box .ph{flex:1;color:#64748b;font-size:17px}.go{background:#0369a1;color:#fff;min-height:52px;padding:0 26px;border-radius:999px;display:inline-flex;align-items:center;gap:8px;font-weight:700}
.cv{margin-top:18px;display:flex;justify-content:center;gap:12px;flex-wrap:wrap}
.cv a{display:inline-flex;align-items:center;gap:8px;border:1px solid #e2e8f0;border-radius:999px;padding:10px 16px;font-weight:600;font-size:15px;color:#0f172a}
.cv a.up{background:#f0f9ff;border-color:#7dd3fc;color:#075985}
.try{margin-top:36px;color:#64748b;font-size:15px}.try a{color:#0369a1;font-weight:600;margin:0 8px;border-bottom:1px dashed #7dd3fc}
.vp{max-width:960px;margin:90px auto 60px;display:grid;grid-template-columns:repeat(3,1fr);gap:36px;padding:0 24px;border-top:1px solid #e2e8f0;padding-top:36px}
.vp>div{display:flex;gap:14px}.vp .ic{color:#0369a1;margin-top:3px}.vp b{display:block;margin-bottom:4px}.vp p{color:#475569;font-size:15px}"""
    body = f"""<header class="top"><a>Công cụ</a><a>Nhà tuyển dụng</a><a>Giới thiệu</a><a class="b">Đăng nhập</a></header>
<main class="c"><div class="big"><span class="m">{ic('sparkles', 36)}</span>CVMatch</div><p class="tag">CV của bạn khớp với công việc tới đâu? Hỏi một lần là biết.</p>
<div class="box">{ic('search', 22)}<span class="ph">Dán link hoặc nội dung tin tuyển dụng (JD)…</span><a class="go">{ic('sparkles', 18)}Chấm điểm</a></div>
<div class="cv"><a class="up">{ic('upload', 18)}Tải CV lên (PDF, DOCX, ảnh)</a><a>{ic('pen', 18)}Hoặc dán nội dung CV</a></div>
<p class="try">Thử với JD mẫu:<a>Data Analyst</a><a>Frontend React</a><a>Marketing</a></p></main>
<section class="vp"><div>{ic('lock')}<div><b>Riêng tư</b><p>Không đăng nhập thì CV không được lưu.</p></div></div>
<div>{ic('target')}<div><b>Có bằng chứng</b><p>Mỗi đánh giá kèm câu trích từ CV.</p></div></div><div>{ic('shield')}<div><b>Trung thực</b><p>Không tự bịa kinh nghiệm hay số liệu.</p></div></div></section>"""
    page("09-search-simple", "Mẫu 9 · Tối giản kiểu tìm kiếm", css, body)


# ---------------- 10. Trước / Sau ----------------
def d10():
    css = """body{background:#f5fbff;color:#0f172a}
.top{display:flex;align-items:center;max-width:1200px;margin:0 auto;padding:22px 40px}.top nav{display:flex;gap:28px;margin-left:40px;font-weight:600;color:#475569}
.top .b{margin-left:auto;background:#0369a1;color:#fff;padding:11px 20px;border-radius:12px;font-weight:700}
.hd{max-width:1200px;margin:24px auto 0;padding:0 40px;display:flex;justify-content:space-between;align-items:end;gap:40px}
h1{font-size:54px;line-height:1.08;letter-spacing:-1.5px;max-width:720px}h1 span{color:#0369a1}.hd p{color:#475569;font-size:18px;max-width:380px}
.cmp{max-width:1200px;margin:36px auto 0;padding:0 40px;display:grid;grid-template-columns:1fr 120px 1fr;align-items:center}
.cd{background:#fff;border-radius:24px;padding:26px;border:1px solid #e2e8f0;box-shadow:0 20px 50px rgba(3,105,161,.08)}
.cd.af{border:2px solid #38bdf8;box-shadow:0 24px 60px rgba(3,105,161,.18)}
.cd h3{display:flex;justify-content:space-between;align-items:center;font-size:15px;text-transform:uppercase;letter-spacing:.1em;color:#64748b;margin-bottom:14px}
.cd.af h3{color:#0369a1}.sc{font-size:34px;font-weight:800;letter-spacing:0;color:#0f172a}.af .sc{color:#0369a1}
.ln{padding:12px 14px;border-radius:14px;background:#f8fafc;margin-bottom:10px;font-size:15px;line-height:1.6}
.bad{text-decoration:underline wavy #ef4444;text-underline-offset:4px}.why{display:block;font-size:13px;color:#b91c1c;margin-top:4px}
.good{background:#e0f2fe;border-radius:5px;padding:0 4px;color:#075985;font-weight:600}.q{background:#fef3c7;color:#92400e;border-radius:5px;padding:0 5px;font-weight:700}
.mid{display:flex;flex-direction:column;align-items:center;gap:8px;color:#0369a1;font-weight:800}.mid .a{width:64px;height:64px;border-radius:50%;background:#0369a1;color:#fff;display:grid;place-items:center;box-shadow:0 0 0 10px #e0f2fe}
.tips{max-width:1200px;margin:40px auto 50px;padding:0 40px;display:grid;grid-template-columns:repeat(3,1fr);gap:20px}
.tips>div{background:#fff;border-radius:18px;padding:20px;border:1px solid #e2e8f0;display:flex;gap:14px}.tips .ic{color:#0369a1;margin-top:2px}.tips b{display:block}.tips p{color:#475569;font-size:15px}"""
    body = f"""<header class="top">{logo('#0369a1', '#fff', '#0c4a6e')}<nav><a>Phân tích CV</a><a>Công cụ</a><a>Nhà tuyển dụng</a></nav><a class="b">Thử miễn phí</a></header>
<div class="hd"><h1>Từ CV &ldquo;tạm ổn&rdquo; đến CV <span>đáng được gọi phỏng vấn</span></h1><p>CVMatch chỉ ra câu nào yếu và gợi ý viết lại — giữ nguyên sự thật, bạn chỉ điền số liệu thật của mình.</p></div>
<section class="cmp"><div class="cd"><h3>Trước <span class="sc">62</span></h3>
<div class="ln"><span class="bad">Làm báo cáo doanh thu bằng Python.</span><span class="why">Thiếu công cụ cụ thể và kết quả đo được</span></div>
<div class="ln"><span class="bad">Biết SQL.</span><span class="why">JD yêu cầu SQL — nên nêu đã dùng vào việc gì</span></div><div class="ln">Tham gia CLB Dữ liệu của trường.</div></div>
<div class="mid"><span class="a">{ic('arrow', 28)}</span>+19 điểm</div>
<div class="cd af"><h3>Sau <span class="sc">81</span></h3>
<div class="ln">Tự động hoá báo cáo doanh thu bằng <span class="good">Python (pandas)</span>, rút ngắn <span class="q">[?] giờ</span> mỗi tuần.</div>
<div class="ln">Viết truy vấn <span class="good">SQL (JOIN, GROUP BY)</span> tổng hợp doanh thu cho <span class="q">[?]</span> cửa hàng.</div>
<div class="ln">Phụ trách dashboard Excel theo dõi KPI cho CLB Dữ liệu (<span class="q">[?]</span> thành viên).</div></div></section>
<section class="tips"><div>{ic('target')}<div><b>Khớp từ khoá JD</b><p>Dùng đúng thuật ngữ mà tin tuyển dụng nhắc tới.</p></div></div>
<div>{ic('trend')}<div><b>Có kết quả đo được</b><p>Ô vàng <span class="q">[?]</span> là chỗ bạn điền số thật.</p></div></div><div>{ic('shield')}<div><b>Không thổi phồng</b><p>Chưa làm thì không ghi — CVMatch nhắc bạn điều đó.</p></div></div></section>"""
    page("10-before-after", "Mẫu 10 · So sánh trước / sau", css, body)


for f in (d6, d7, d8, d9, d10):
    f()
