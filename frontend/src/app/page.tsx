import {
  ArrowRight, BriefcaseBusiness, Check, Gauge, ListChecks, MessagesSquare, ShieldCheck, Upload, Wand2, type LucideIcon,
} from "lucide-react";
import Link from "next/link";

import { SiteHeader } from "@/components/SiteHeader";

const FEATURES: { icon: LucideIcon; title: string; desc: string; href: string; cta: string }[] = [
  { icon: Gauge, title: "Chấm điểm phù hợp", desc: "Điểm tổng và 6 tiêu chí, kèm bằng chứng trích từ chính CV của bạn — biết rõ vì sao được điểm đó.", href: "/analyze", cta: "Phân tích CV" },
  { icon: ListChecks, title: "Chỉ ra kỹ năng còn thiếu", desc: "Đối chiếu từng yêu cầu trong JD với những gì CV đang thể hiện: Đáp ứng, Một phần hay Còn thiếu.", href: "/analyze", cta: "Xem chỗ thiếu" },
  { icon: Wand2, title: "Gợi ý sửa trung thực", desc: "Viết lại gạch đầu dòng cho rõ ràng; chỗ cần số liệu để trống cho bạn tự điền — không bịa thành tích.", href: "/analyze", cta: "Nhận gợi ý" },
  { icon: MessagesSquare, title: "Thư xin việc & phỏng vấn", desc: "Viết thư xin việc, luyện câu hỏi phỏng vấn theo JD, so sánh nhiều JD và dịch CV sang tiếng Anh.", href: "/tools", cta: "Mở công cụ" },
  { icon: ShieldCheck, title: "Kiểm tra bố cục ATS", desc: "Phát hiện CV nhiều cột, bảng, ảnh hay lỗi font khiến hệ thống lọc CV tự động đọc sai.", href: "/analyze", cta: "Kiểm tra CV" },
  { icon: BriefcaseBusiness, title: "Cho nhà tuyển dụng", desc: "Xếp hạng tới 30 CV cho một JD, ẩn thông tin cá nhân trước khi chấm để giảm thiên kiến.", href: "/recruiter", cta: "Xếp hạng CV" },
];

const STEPS = [
  { title: "Tải CV & dán JD", desc: "PDF, DOCX, ảnh chụp hoặc dán chữ; JD dán nội dung hay link đều được." },
  { title: "Xem điểm & chỗ thiếu", desc: "Từng yêu cầu được đánh dấu kèm câu trích từ CV làm bằng chứng." },
  { title: "Sửa CV & nộp", desc: "Gợi ý viết lại, thư xin việc, câu hỏi phỏng vấn — chỉ dùng thông tin thật." },
];

const focusRing = "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-600 focus-visible:ring-offset-2";
/* Trên nền màu đậm: vòng focus trắng */
const heroRing = "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-white focus-visible:ring-offset-2 focus-visible:ring-offset-brand-700";

/** Vòng điểm minh hoạ (78/100) cho thẻ kết quả mẫu. */
function MiniRing() {
  const r = 24, c = 2 * Math.PI * r;
  return (
    <span className="relative grid h-14 w-14 shrink-0 place-items-center">
      <svg width="56" height="56" viewBox="0 0 56 56" className="absolute inset-0" aria-hidden>
        <circle cx="28" cy="28" r={r} fill="none" className="stroke-brand-100" strokeWidth="6" />
        <circle cx="28" cy="28" r={r} fill="none" className="stroke-brand-600" strokeWidth="6" strokeLinecap="round"
          strokeDasharray={`${c * 0.78} ${c}`} transform="rotate(-90 28 28)" />
      </svg>
      <span className="text-center leading-none">
        <b className="block text-base font-extrabold text-brand-900">78</b>
        <span className="text-[11px] text-slate-500">/100</span>
      </span>
    </span>
  );
}

export default function Home() {
  return (
    <main data-home className="flex-1">
      {/* ---------- Phần đầu: nền xanh trời + menu trong suốt + thẻ kết quả nổi ---------- */}
      <section className="bg-sky-hero relative pb-32 text-white sm:pb-40">
        <SiteHeader pathname="/" variant="hero" />

        <div className="relative mx-auto max-w-6xl px-4 pt-12 text-center sm:pt-16">
          <p className="inline-flex items-center gap-2 rounded-full border border-white/40 bg-white/15 px-4 py-1.5 text-sm font-semibold backdrop-blur">
            <ShieldCheck className="h-4 w-4" aria-hidden /> Miễn phí · Dành cho sinh viên &amp; fresher
          </p>
          <h1 className="mx-auto mt-6 max-w-4xl text-4xl font-black leading-[1.08] tracking-tight sm:text-6xl lg:text-7xl">
            Nộp CV tự tin hơn, vì bạn biết mình khớp tới đâu
          </h1>
          <p className="mx-auto mt-6 max-w-2xl text-lg leading-relaxed text-brand-50 sm:text-xl">
            CVMatch so CV với tin tuyển dụng, chấm điểm theo 6 tiêu chí và gợi ý sửa trung thực trong khoảng 30 giây.
          </p>
          <div className="mt-9 flex flex-col items-center justify-center gap-3 sm:flex-row">
            <Link href="/analyze"
              className={`inline-flex min-h-14 items-center gap-2 rounded-full bg-white px-8 text-base font-bold text-brand-800 shadow-xl shadow-brand-950/20 transition hover:bg-brand-50 ${heroRing}`}>
              <Upload className="h-5 w-5" aria-hidden /> Tải CV lên &amp; phân tích
            </Link>
            <Link href="/tools"
              className={`inline-flex min-h-14 items-center gap-2 rounded-full border-2 border-white/70 px-8 text-base font-bold text-white transition hover:bg-white/15 ${heroRing}`}>
              Công cụ ứng tuyển <ArrowRight className="h-5 w-5" aria-hidden />
            </Link>
          </div>
          <p className="mt-6 text-sm text-brand-50">
            Bạn là nhà tuyển dụng?{" "}
            <Link href="/recruiter" className={`rounded font-semibold text-white underline underline-offset-4 hover:text-brand-100 ${heroRing}`}>
              Xếp hạng nhiều CV
            </Link>
          </p>
        </div>

        {/* Thẻ kết quả mẫu (minh hoạ, ẩn trên màn hình nhỏ) */}
        <div aria-hidden className="absolute left-[3%] top-[54%] hidden -rotate-[4deg] items-center gap-3 rounded-2xl bg-white px-4 py-3.5 text-slate-900 shadow-2xl shadow-brand-950/30 lg:flex xl:left-[5%]">
          <span className="grid h-10 w-10 place-items-center rounded-xl bg-success-100 text-success-700"><Check className="h-5 w-5" /></span>
          <span className="text-left"><b className="block">Đáp ứng 6/7 kỹ năng</b><span className="text-sm text-slate-600">Python · SQL · Excel…</span></span>
        </div>
        <div aria-hidden className="absolute right-[3%] top-[44%] hidden rotate-3 items-center gap-3 rounded-2xl bg-white px-4 py-3.5 text-slate-900 shadow-2xl shadow-brand-950/30 lg:flex xl:right-[5%]">
          <MiniRing />
          <span className="text-left"><b className="block">Khá phù hợp</b><span className="text-sm text-slate-600">Data Analyst Intern</span></span>
        </div>
      </section>

      {/* ---------- 3 bước (thẻ chồng lên phần đầu) ---------- */}
      <section aria-labelledby="steps-title" className="relative mx-auto -mt-20 max-w-6xl px-4 sm:-mt-24">
        <h2 id="steps-title" className="sr-only">Cách dùng CVMatch</h2>
        <ol className="relative grid gap-8 rounded-[28px] bg-white p-7 shadow-2xl shadow-brand-700/15 sm:p-10 md:grid-cols-3 md:gap-6">
          <span aria-hidden className="absolute left-[17%] right-[17%] top-[4.25rem] hidden border-t-2 border-dashed border-brand-300 md:block" />
          {STEPS.map((s, i) => (
            <li key={s.title} className="relative flex gap-4 md:flex-col md:items-center md:text-center">
              <span className="grid h-14 w-14 shrink-0 place-items-center rounded-full bg-brand-700 text-xl font-extrabold text-white ring-8 ring-brand-100">
                {i + 1}
              </span>
              <span>
                <span className="block text-lg font-bold text-slate-900 sm:text-xl">{s.title}</span>
                <span className="mt-1.5 block text-slate-600">{s.desc}</span>
              </span>
            </li>
          ))}
        </ol>
      </section>

      {/* ---------- Chức năng ---------- */}
      <section aria-labelledby="features-title" className="mx-auto max-w-6xl px-4 py-20 sm:py-24">
        <div className="mx-auto mb-12 max-w-2xl text-center">
          <p className="text-sm font-bold uppercase tracking-widest text-brand-700">Chức năng</p>
          <h2 id="features-title" className="mt-2 text-3xl font-extrabold tracking-tight text-brand-950 sm:text-4xl">Mọi thứ bạn cần để nộp một CV tốt</h2>
          <p className="mt-4 text-lg text-slate-600">Chấm điểm minh bạch, gợi ý trung thực, kèm công cụ cho từng bước ứng tuyển.</p>
        </div>
        <ul className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
          {FEATURES.map(({ icon: Icon, title, desc, href, cta }) => (
            <li key={title}>
              <Link href={href}
                className={`group flex h-full min-h-72 flex-col rounded-[28px] border border-brand-100 bg-white p-7 shadow-lg shadow-brand-900/5 transition hover:-translate-y-1 hover:border-brand-300 hover:shadow-xl hover:shadow-brand-700/10 motion-reduce:hover:translate-y-0 sm:p-8 ${focusRing}`}>
                <span className="grid h-16 w-16 place-items-center rounded-2xl bg-brand-50 text-brand-700 ring-1 ring-brand-100 transition group-hover:bg-brand-700 group-hover:text-white">
                  <Icon className="h-8 w-8" aria-hidden />
                </span>
                <h3 className="mt-6 text-xl font-bold text-slate-900">{title}</h3>
                <p className="mt-2.5 flex-1 text-base leading-relaxed text-slate-600">{desc}</p>
                <span className="mt-6 inline-flex items-center gap-1.5 font-semibold text-brand-700">
                  {cta} <ArrowRight className="h-4 w-4 transition group-hover:translate-x-1 motion-reduce:group-hover:translate-x-0" aria-hidden />
                </span>
              </Link>
            </li>
          ))}
        </ul>
      </section>

      {/* ---------- Kêu gọi cuối trang ---------- */}
      <section className="mx-auto max-w-6xl px-4 pb-20 sm:pb-24">
        <div className="bg-sky-hero flex flex-col items-center gap-5 overflow-hidden rounded-[28px] px-6 py-14 text-center text-white shadow-2xl shadow-brand-700/20 sm:px-12">
          <h2 className="max-w-2xl text-3xl font-extrabold tracking-tight sm:text-4xl">Sẵn sàng xem CV của bạn khớp bao nhiêu?</h2>
          <p className="max-w-xl text-lg text-brand-50">Không cần đăng ký. CV của khách không được lưu lại.</p>
          <Link href="/analyze"
            className={`inline-flex min-h-14 items-center gap-2 rounded-full bg-white px-8 text-base font-bold text-brand-800 shadow-xl shadow-brand-950/20 transition hover:bg-brand-50 ${heroRing}`}>
            Phân tích CV ngay <ArrowRight className="h-5 w-5" aria-hidden />
          </Link>
        </div>
      </section>
    </main>
  );
}
