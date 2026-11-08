"""Mẫu 1–5."""

from common import CRITERIA, REQS, STATUS, ic, logo, page, ring


def chip(status: str, text: str = "") -> str:
    label, bg, fg, icon = STATUS[status]
    return (f'<span style="display:inline-flex;align-items:center;gap:6px;padding:5px 11px;border-radius:999px;background:{bg};color:{fg};'
            f'font-size:13px;font-weight:600">{ic(icon, 14)}{text or label}</span>')


# ---------------- 1. Không gian làm việc (sản phẩm là trung tâm) ----------------
def d1():
    css = """body{background:#f5faff;color:#0f172a}
.top{display:flex;align-items:center;gap:24px;max-width:1240px;margin:0 auto;padding:20px 32px}
.top nav{display:flex;gap:26px;margin-left:32px;font-weight:600;color:#475569;font-size:15px}.top nav a.on{color:#0369a1}
.top .r{margin-left:auto;display:flex;gap:12px;align-items:center;font-weight:600;font-size:15px}
.btn{display:inline-flex;align-items:center;justify-content:center;gap:8px;min-height:46px;padding:0 20px;border-radius:12px;font-weight:700}
.pri{background:#0369a1;color:#fff}.sec{background:#fff;border:1px solid #cbd5e1;color:#0f172a}
.grid{max-width:1240px;margin:28px auto 0;padding:0 32px;display:grid;grid-template-columns:1fr 1.15fr;gap:56px;align-items:center}
h1{font-size:56px;line-height:1.08;letter-spacing:-1.6px;font-weight:800}h1 em{font-style:normal;color:#0369a1}
.lead{font-size:19px;color:#475569;margin:20px 0 28px;max-width:500px}
.trust{list-style:none;display:grid;gap:12px;margin-top:8px}.trust li{display:flex;gap:10px;align-items:center;color:#334155;font-weight:500}
.trust .ic{color:#0284c7}
.ws{background:#fff;border-radius:24px;box-shadow:0 30px 70px rgba(3,105,161,.14),0 0 0 1px #e2e8f0;padding:28px}
.ws h3{display:flex;align-items:center;gap:10px;font-size:16px;margin-bottom:12px}.num{display:grid;place-items:center;width:28px;height:28px;border-radius:50%;background:#0369a1;color:#fff;font-size:14px}
.drop{border:2px dashed #7dd3fc;background:#f0f9ff;border-radius:16px;padding:18px;display:flex;align-items:center;gap:14px}
.file{display:flex;align-items:center;gap:12px;flex:1}.file b{display:block;font-size:15px}.file span{font-size:13px;color:#475569}
.fi{display:grid;place-items:center;width:44px;height:44px;border-radius:12px;background:#0369a1;color:#fff}
.tabs{display:flex;gap:6px;background:#f1f5f9;padding:4px;border-radius:12px;width:max-content;margin-bottom:10px}.tabs span{padding:7px 14px;border-radius:9px;font-size:14px;font-weight:600;color:#475569}.tabs .on{background:#fff;color:#0369a1;box-shadow:0 1px 3px rgba(0,0,0,.08)}
.ta{border:1px solid #cbd5e1;border-radius:14px;padding:14px 16px;color:#334155;font-size:14px;line-height:1.6;height:130px;overflow:hidden}
.go{margin-top:20px;width:100%;min-height:54px;font-size:16px}
.ok{color:#15803d;display:flex;align-items:center;gap:6px;font-size:13px;font-weight:600}
.strip{max-width:1240px;margin:56px auto 40px;padding:0 32px;display:grid;grid-template-columns:repeat(4,1fr);gap:16px}
.strip div{background:#fff;border-radius:16px;padding:18px 20px;border:1px solid #e2e8f0;display:flex;gap:12px;align-items:center;font-weight:600;font-size:15px}
.strip .ic{color:#0369a1}"""
    body = f"""<header class="top">{logo('#0369a1', '#fff', '#0c4a6e')}<nav><a class="on">Phân tích CV</a><a>Công cụ</a><a>Nhà tuyển dụng</a><a>Giới thiệu</a></nav>
<div class="r"><a>Đăng nhập</a><a class="btn pri">Đăng ký miễn phí</a></div></header>
<main class="grid"><section><h1>Biết CV của bạn <em>khớp bao nhiêu</em> trước khi nộp</h1>
<p class="lead">Tải CV, dán JD. CVMatch chấm điểm, chỉ ra điểm còn thiếu và gợi ý sửa — không bịa thêm kinh nghiệm.</p>
<ul class="trust"><li>{ic('check')}Miễn phí, không cần đăng ký</li><li>{ic('check')}Kết quả trong khoảng 30 giây</li><li>{ic('check')}CV của khách không được lưu lại</li></ul></section>
<section class="ws"><h3><span class="num">1</span>CV của bạn</h3>
<div class="drop"><div class="file"><span class="fi">{ic('file')}</span><div><b>NguyenVanA_DataAnalyst.pdf</b><span>2 trang · 184 KB</span></div></div><span class="ok">{ic('check', 16)}Đã đọc xong</span></div>
<h3 style="margin-top:22px"><span class="num">2</span>Mô tả công việc (JD)</h3>
<div class="tabs"><span class="on">Dán nội dung</span><span>Dán link</span></div>
<div class="ta">Tuyển Thực tập sinh Data Analyst — Yêu cầu: sử dụng thành thạo SQL, Python (pandas); Excel nâng cao; ưu tiên biết Power BI hoặc Tableau. Có kiến thức thống kê cơ bản, đọc hiểu tài liệu tiếng Anh…</div>
<a class="btn pri go">{ic('sparkles')}Phân tích độ phù hợp</a></section></main>
<section class="strip"><div>{ic('target')}Điểm theo 6 tiêu chí</div><div>{ic('search')}Kỹ năng còn thiếu</div><div>{ic('pen')}Gợi ý sửa trung thực</div><div>{ic('bot')}Trợ lý hỏi đáp</div></section>"""
    page("01-workspace", "Mẫu 1 · Không gian làm việc", css, body)


# ---------------- 2. Tạp chí (editorial) ----------------
def d2():
    css = """body{background:#f7fbfe;color:#0b2540}
.bar{display:flex;align-items:center;justify-content:space-between;max-width:1200px;margin:0 auto;padding:22px 40px;border-bottom:1px solid #cfe3f1}
.bar nav{display:flex;gap:30px;font-size:15px;font-weight:500;color:#36506b}
.bar .r a{font-weight:700;color:#0369a1;border-bottom:2px solid #0369a1;padding-bottom:2px}
.hero{max-width:1200px;margin:0 auto;padding:64px 40px 40px;display:grid;grid-template-columns:1.5fr 1fr;gap:64px;border-bottom:1px solid #cfe3f1}
.kick{font-size:13px;font-weight:700;letter-spacing:.14em;text-transform:uppercase;color:#0369a1}
h1{font-family:Lora,serif;font-size:72px;line-height:1.04;letter-spacing:-1px;margin:18px 0 24px;font-weight:700}h1 i{color:#0369a1}
.lead{font-size:20px;color:#36506b;max-width:620px}
.cta{display:flex;gap:22px;align-items:center;margin-top:34px}.cta .b{background:#0b2540;color:#fff;padding:16px 28px;border-radius:999px;font-weight:700}
.cta .t{font-weight:700;color:#0369a1;display:flex;gap:8px;align-items:center}
.quote{border-left:3px solid #0369a1;padding-left:28px;align-self:end}
.quote .big{font-family:Lora,serif;font-size:120px;line-height:1;font-weight:700;color:#0369a1}.quote .big small{font-size:36px;color:#7aa3c4}
.quote p{font-family:Lora,serif;font-style:italic;font-size:22px;margin:10px 0 14px}.quote span{font-size:14px;color:#36506b}
.cols{max-width:1200px;margin:0 auto;padding:44px 40px 70px;display:grid;grid-template-columns:repeat(3,1fr);gap:48px}
.cols article{border-top:2px solid #0b2540;padding-top:20px}.cols .n{font-family:Lora,serif;font-size:44px;color:#0369a1;font-weight:700}
.cols h3{font-size:22px;margin:6px 0 10px}.cols p{color:#36506b;font-size:16px}"""
    body = f"""<header class="bar">{logo('#0b2540', '#7dd3fc', '#0b2540')}<nav><a>Phân tích CV</a><a>Công cụ</a><a>Nhà tuyển dụng</a><a>Cách chấm điểm</a></nav><div class="r"><a>Đăng nhập</a></div></header>
<section class="hero"><div><span class="kick">Dự án cá nhân · Miễn phí cho sinh viên</span>
<h1>Một CV tốt là CV <i>khớp</i> với đúng công việc.</h1>
<p class="lead">CVMatch đọc CV và mô tả công việc của bạn, đối chiếu từng yêu cầu bằng chứng cứ trích từ chính CV, rồi chỉ cho bạn sửa ở đâu — trung thực, không thổi phồng.</p>
<div class="cta"><a class="b">Bắt đầu phân tích</a><a class="t">Xem cách chấm điểm {ic('arrow', 18)}</a></div></div>
<aside class="quote"><div class="big">78<small>/100</small></div><p>&ldquo;Khá phù hợp — còn thiếu Power BI.&rdquo;</p><span>Kết quả mẫu cho vị trí Data Analyst Intern</span></aside></section>
<section class="cols"><article><div class="n">01</div><h3>Chấm điểm minh bạch</h3><p>Sáu tiêu chí với trọng số cố định. AI chỉ xếp loại, code tính điểm — không ai &ldquo;cho điểm cảm tính&rdquo;.</p></article>
<article><div class="n">02</div><h3>Chỉ đúng chỗ thiếu</h3><p>Mỗi yêu cầu trong JD được đánh dấu Đáp ứng, Một phần hay Còn thiếu, kèm câu trích làm bằng chứng.</p></article>
<article><div class="n">03</div><h3>Sửa mà không bịa</h3><p>Gợi ý viết lại gạch đầu dòng; chỗ cần số liệu để trống cho bạn điền bằng con số thật.</p></article></section>"""
    page("02-editorial", "Mẫu 2 · Tạp chí (Editorial)", css, body)


# ---------------- 3. Bảng điều khiển ứng dụng ----------------
def d3():
    css = """body{background:#eef6fc;color:#0f172a;display:grid;grid-template-columns:260px 1fr;min-height:100vh}
.side{background:#0c4a6e;color:#e0f2fe;padding:22px 18px;display:flex;flex-direction:column;gap:6px}
.side .nv{display:flex;align-items:center;gap:12px;padding:11px 14px;border-radius:12px;font-weight:600;font-size:15px;color:#bae6fd}
.side .nv.on{background:#0369a1;color:#fff}.side h4{font-size:12px;letter-spacing:.1em;text-transform:uppercase;color:#7dd3fc;margin:22px 14px 8px}
.side .rec{padding:9px 14px;border-radius:10px;font-size:14px;color:#e0f2fe}.side .rec b{float:right;color:#7dd3fc}
.main{padding:22px 32px}.tb{display:flex;align-items:center;gap:16px;margin-bottom:22px}
.srch{flex:1;display:flex;align-items:center;gap:10px;background:#fff;border-radius:12px;padding:11px 16px;color:#64748b;border:1px solid #dbeafe}
.av{width:40px;height:40px;border-radius:50%;background:#7dd3fc;display:grid;place-items:center;font-weight:700;color:#0c4a6e}
.bell{width:44px;height:44px;border-radius:12px;background:#fff;display:grid;place-items:center;color:#0369a1;border:1px solid #dbeafe}
.ttl{display:flex;justify-content:space-between;align-items:end;margin-bottom:18px}.ttl h1{font-size:28px}.ttl p{color:#475569}
.btn{display:inline-flex;align-items:center;gap:8px;min-height:44px;padding:0 18px;border-radius:12px;font-weight:700;background:#0369a1;color:#fff}
.kpis{display:grid;grid-template-columns:1.3fr 1fr 1fr 1fr;gap:16px;margin-bottom:16px}
.k{background:#fff;border-radius:18px;padding:18px 20px;border:1px solid #dbeafe}.k span{font-size:13px;color:#475569;font-weight:600}.k b{display:block;font-size:30px;margin-top:4px}.k small{color:#15803d;font-weight:600}
.k1{display:flex;gap:16px;align-items:center}
.two{display:grid;grid-template-columns:1.6fr 1fr;gap:16px}
.card{background:#fff;border-radius:18px;padding:20px 22px;border:1px solid #dbeafe}.card h3{font-size:17px;margin-bottom:12px}
table{width:100%;border-collapse:collapse;font-size:14px}th{text-align:left;color:#64748b;font-weight:600;padding:8px 6px;border-bottom:1px solid #e2e8f0}
td{padding:10px 6px;border-bottom:1px solid #f1f5f9;vertical-align:top}td.ev{color:#475569}
.sg{border:1px solid #e0f2fe;background:#f0f9ff;border-radius:14px;padding:14px;margin-bottom:10px;font-size:14px}.sg b{display:block;margin-bottom:6px;color:#075985}
.ph{display:inline-block;background:#fef3c7;color:#92400e;border-radius:6px;padding:0 6px;font-weight:700}"""
    rows = "".join(f'<tr><td><b>{n}</b></td><td>{chip(s)}</td><td class="ev">{e or "—"}</td></tr>' for n, s, e in REQS)
    body = f"""<aside class="side"><div style="margin:4px 8px 22px">{logo('#38bdf8', '#082f49', '#fff')}</div>
<a class="nv">{ic('home')}Tổng quan</a><a class="nv on">{ic('target')}Phân tích CV</a><a class="nv">{ic('wrench')}Công cụ</a><a class="nv">{ic('users')}Nhà tuyển dụng</a><a class="nv">{ic('history')}Lịch sử</a>
<h4>Gần đây</h4><div class="rec">Data Analyst Intern<b>78</b></div><div class="rec">BA Fresher<b>64</b></div><div class="rec">Marketing Exec<b>52</b></div></aside>
<main class="main"><div class="tb"><div class="srch">{ic('search', 18)}Tìm trong lịch sử phân tích…</div><span class="bell">{ic('bell')}</span><span class="av">A</span></div>
<div class="ttl"><div><h1>Data Analyst Intern</h1><p>Công ty ABC · phân tích lúc 09:42 hôm nay</p></div><a class="btn">{ic('pen', 18)}Gợi ý chỉnh sửa</a></div>
<div class="kpis"><div class="k k1">{ring(78, 84, 10, '#e0f2fe', '#0284c7', '#0c4a6e', '#64748b')}<div><span>Điểm phù hợp</span><b style="font-size:20px">Khá phù hợp</b><small>Trên mức trung bình</small></div></div>
<div class="k"><span>Kỹ năng bắt buộc</span><b>6/7</b><small style="color:#92400e">Thiếu Power BI</small></div><div class="k"><span>Kinh nghiệm</span><b>0,5 năm</b><small style="color:#92400e">JD cần 1 năm</small></div><div class="k"><span>Từ khoá ATS</span><b>9/14</b><small style="color:#92400e">5 từ khoá thiếu</small></div></div>
<div class="two"><section class="card"><h3>Đối chiếu yêu cầu</h3><table><tr><th>Yêu cầu</th><th>Trạng thái</th><th>Bằng chứng trong CV</th></tr>{rows}</table></section>
<section class="card"><h3>Gợi ý ưu tiên</h3><div class="sg"><b>Thêm số liệu vào dự án Python</b>Phân tích dữ liệu bán hàng bằng Python, giúp giảm <span class="ph">[?]%</span> thời gian báo cáo.</div>
<div class="sg"><b>Nêu rõ SQL đã dùng</b>Viết truy vấn SQL (JOIN, GROUP BY) tổng hợp doanh thu cho <span class="ph">[?]</span> cửa hàng.</div><div class="sg"><b>Power BI</b>Nếu bạn đã học, thêm một dự án nhỏ; nếu chưa, đừng ghi vào CV.</div></section></div></main>"""
    page("03-dashboard", "Mẫu 3 · Bảng điều khiển ứng dụng", css, body)


# ---------------- 4. Trò chuyện là trung tâm ----------------
def d4():
    css = """body{background:linear-gradient(180deg,#e0f2fe 0,#f8fcff 420px);color:#0f172a}
.top{display:flex;justify-content:space-between;align-items:center;max-width:1100px;margin:0 auto;padding:20px 32px}
.top nav{display:flex;gap:8px}.top nav a{padding:10px 16px;border-radius:999px;font-weight:600;font-size:15px;color:#334155}.top nav a.on{background:#fff;color:#0369a1;box-shadow:0 2px 8px rgba(3,105,161,.1)}
.wrap{max-width:820px;margin:18px auto 40px;padding:0 24px}
h1{text-align:center;font-size:40px;letter-spacing:-1px;line-height:1.15}h1 span{color:#0369a1}.sub{text-align:center;color:#475569;margin:10px 0 30px;font-size:17px}
.thread{display:grid;gap:18px}.row{display:flex;gap:12px;align-items:flex-end}.row.me{flex-direction:row-reverse}
.av{width:40px;height:40px;border-radius:12px;display:grid;place-items:center;flex-shrink:0}.bot .av{background:#0369a1;color:#fff}.me .av{background:#bae6fd;color:#075985;font-weight:700}
.bub{max-width:600px;padding:16px 18px;border-radius:20px;font-size:16px}.bot .bub{background:#fff;border:1px solid #dbeafe;border-bottom-left-radius:6px}
.me .bub{background:#0369a1;color:#fff;border-bottom-right-radius:6px}
.att{display:flex;gap:8px;flex-wrap:wrap;margin-top:10px}.att span{display:inline-flex;gap:6px;align-items:center;background:rgba(255,255,255,.18);padding:6px 12px;border-radius:999px;font-size:14px;font-weight:600}
.mini{display:flex;gap:18px;align-items:center;background:#f0f9ff;border-radius:16px;padding:14px;margin:12px 0}
.mini b{font-size:18px}.mini p{font-size:14px;color:#475569}
.chips{display:flex;gap:8px;flex-wrap:wrap}
ul.l{margin:10px 0 0 20px;color:#334155;font-size:15px}
.sug{display:flex;gap:8px;flex-wrap:wrap;margin:22px 0 14px;justify-content:center}.sug a{border:1px solid #bae6fd;background:#fff;color:#075985;padding:9px 14px;border-radius:999px;font-size:14px;font-weight:600}
.inp{display:flex;align-items:center;gap:10px;background:#fff;border:1.5px solid #7dd3fc;border-radius:22px;padding:10px 10px 10px 16px;box-shadow:0 12px 30px rgba(3,105,161,.12)}
.inp .ph{flex:1;color:#64748b}.ib{width:44px;height:44px;border-radius:14px;display:grid;place-items:center;color:#0369a1;background:#f0f9ff}.sb{background:#0369a1;color:#fff}"""
    body = f"""<header class="top">{logo('#0369a1', '#fff', '#0c4a6e')}<nav><a class="on">Trò chuyện</a><a>Công cụ</a><a>Nhà tuyển dụng</a><a>Đăng nhập</a></nav></header>
<main class="wrap"><h1>Hỏi CVMatch về <span>CV của bạn</span></h1><p class="sub">Gửi CV và JD ngay trong khung chat — trợ lý chấm điểm, giải thích và gợi ý sửa.</p>
<div class="thread"><div class="row bot"><span class="av">{ic('bot')}</span><div class="bub">Chào bạn! Gửi mình CV (PDF/DOCX) và link hoặc nội dung JD nhé, mình sẽ cho biết CV đang khớp tới đâu.</div></div>
<div class="row me"><span class="av">A</span><div class="bub">Mình ứng tuyển thực tập Data Analyst, xem giúp CV với ạ.<div class="att"><span>{ic('file', 16)}CV_DataAnalyst.pdf</span><span>{ic('link', 16)}topcv.vn/viec-lam/…</span></div></div></div>
<div class="row bot"><span class="av">{ic('bot')}</span><div class="bub">Đây là kết quả:<div class="mini">{ring(78, 76, 9, '#e0f2fe', '#0284c7', '#0c4a6e', '#64748b')}<div><b>Khá phù hợp</b><p>Đáp ứng 6/7 kỹ năng bắt buộc, kinh nghiệm ngắn hơn yêu cầu.</p></div></div>
<div class="chips">{chip('met', 'Python')}{chip('met', 'SQL')}{chip('met', 'Excel')}{chip('partial', 'Thống kê')}{chip('missing', 'Power BI')}</div>
<ul class="l"><li>Thêm số liệu cụ thể cho dự án phân tích bán hàng.</li><li>Đừng ghi Power BI nếu bạn chưa thật sự dùng.</li></ul></div></div></div>
<div class="sug"><a>Viết lại gạch đầu dòng giúp mình</a><a>Câu hỏi phỏng vấn có thể gặp?</a><a>Viết thư xin việc</a></div>
<div class="inp"><span class="ib">{ic('paperclip')}</span><span class="ph">Nhập câu hỏi hoặc dán JD…</span><span class="ib sb">{ic('send')}</span></div></main>"""
    page("04-chat-first", "Mẫu 4 · Trò chuyện là trung tâm", css, body)


# ---------------- 5. Lưới màu (mesh) + quy trình 3 bước ----------------
def d5():
    css = """body{background:#f8fcff;color:#0f172a}
.hero{position:relative;overflow:hidden;color:#fff;padding-bottom:110px;background:#0369a1}
.hero:before{content:"";position:absolute;inset:0;background:radial-gradient(700px 500px at 10% 0,#38bdf8,transparent 60%),radial-gradient(600px 500px at 90% 20%,#6366f1,transparent 60%),radial-gradient(700px 400px at 50% 110%,#22d3ee,transparent 60%)}
.top,.in{position:relative;max-width:1200px;margin:0 auto;padding:22px 40px}
.top{display:flex;align-items:center}.top nav{margin-left:auto;display:flex;gap:28px;font-weight:600}.top .b{margin-left:28px;background:#fff;color:#075985;padding:10px 18px;border-radius:999px;font-weight:700}
.in{text-align:center;padding-top:60px}.pill{display:inline-block;background:rgba(255,255,255,.18);border:1px solid rgba(255,255,255,.35);padding:8px 16px;border-radius:999px;font-weight:600;font-size:14px}
h1{font-size:68px;line-height:1.05;letter-spacing:-2px;font-weight:900;margin:22px auto 18px;max-width:950px}
.lead{font-size:20px;max-width:660px;margin:0 auto;color:#e0f2fe}
.ctas{margin-top:32px;display:flex;gap:14px;justify-content:center}.ctas a{min-height:54px;display:inline-flex;align-items:center;gap:8px;padding:0 26px;border-radius:999px;font-weight:700}
.w{background:#fff;color:#075985}.o{border:1.5px solid rgba(255,255,255,.6)}
.float{position:absolute;background:#fff;color:#0f172a;border-radius:18px;padding:14px 16px;box-shadow:0 20px 50px rgba(8,47,73,.3);display:flex;gap:12px;align-items:center;font-weight:700;font-size:15px}
.float small{display:block;font-weight:500;color:#475569;font-size:13px}.f1{left:70px;top:330px;transform:rotate(-4deg)}.f2{right:70px;top:300px;transform:rotate(3deg)}
.steps{max-width:1100px;margin:-60px auto 0;position:relative;background:#fff;border-radius:28px;box-shadow:0 30px 70px rgba(3,105,161,.15);padding:40px 44px;display:grid;grid-template-columns:repeat(3,1fr);gap:28px}
.steps:before{content:"";position:absolute;left:120px;right:120px;top:68px;height:2px;background:repeating-linear-gradient(90deg,#7dd3fc 0 10px,transparent 10px 18px)}
.st{position:relative;text-align:center}.st .n{width:56px;height:56px;border-radius:50%;background:#0369a1;color:#fff;display:grid;place-items:center;margin:0 auto 16px;font-weight:800;font-size:20px;box-shadow:0 0 0 8px #e0f2fe}
.st h3{font-size:19px;margin-bottom:6px}.st p{color:#475569;font-size:15px}"""
    body = f"""<section class="hero"><div class="top">{logo('rgba(255,255,255,.2)', '#fff', '#fff')}<nav><a>Phân tích CV</a><a>Công cụ</a><a>Nhà tuyển dụng</a><a>Giới thiệu</a></nav><a class="b">Đăng ký</a></div>
<div class="in"><span class="pill">Miễn phí · Dành cho sinh viên &amp; fresher</span><h1>Nộp CV tự tin hơn, vì bạn biết mình khớp tới đâu</h1>
<p class="lead">CVMatch so CV với tin tuyển dụng, chấm điểm theo 6 tiêu chí và gợi ý sửa trung thực trong khoảng 30 giây.</p>
<div class="ctas"><a class="w">{ic('upload', 18)}Tải CV lên</a><a class="o">Xem kết quả mẫu</a></div></div>
<div class="float f1">{ic('check', 22)}<div>Đáp ứng 6/7 kỹ năng<small>Python · SQL · Excel…</small></div></div>
<div class="float f2">{ring(78, 56, 7, '#e0f2fe', '#0284c7', '#0c4a6e', '#64748b')}<div>Khá phù hợp<small>Data Analyst Intern</small></div></div></section>
<section class="steps"><div class="st"><div class="n">1</div><h3>Tải CV &amp; dán JD</h3><p>PDF, DOCX, ảnh chụp hoặc dán chữ; JD dán nội dung hay link đều được.</p></div>
<div class="st"><div class="n">2</div><h3>Xem điểm &amp; chỗ thiếu</h3><p>Từng yêu cầu được đánh dấu kèm câu trích từ CV làm bằng chứng.</p></div>
<div class="st"><div class="n">3</div><h3>Sửa CV &amp; nộp</h3><p>Gợi ý viết lại, thư xin việc, câu hỏi phỏng vấn — chỉ dùng thông tin thật.</p></div></section><div style="height:60px"></div>"""
    page("05-mesh-steps", "Mẫu 5 · Lưới màu + 3 bước", css, body)


for f in (d1, d2, d3, d4, d5):
    f()
