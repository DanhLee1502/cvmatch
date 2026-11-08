import {
  ArrowRight, BriefcaseBusiness, Check, Gauge, ListChecks, MessagesSquare, ShieldCheck, Upload, Wand2, type LucideIcon,
} from "lucide-react";
import Link from "next/link";

const FEATURES: { icon: LucideIcon; title: string; desc: string }[] = [
  { icon: Gauge, title: "Chấm điểm phù hợp", desc: "Điểm tổng và 6 tiêu chí, kèm bằng chứng trích từ chính CV của bạn." },
  { icon: ListChecks, title: "Chỉ ra kỹ năng còn thiếu", desc: "Đối chiếu từng yêu cầu trong JD với những gì CV đang thể hiện." },
  { icon: Wand2, title: "Gợi ý sửa trung thực", desc: "Viết lại gạch đầu dòng; chỗ cần số liệu để trống cho bạn điền — không bịa." },
  { icon: MessagesSquare, title: "Thư xin việc & phỏng vấn", desc: "Viết thư, luyện câu hỏi phỏng vấn, so sánh nhiều JD, dịch CV." },
  { icon: ShieldCheck, title: "Kiểm tra bố cục ATS", desc: "Phát hiện CV nhiều cột, bảng, ảnh, lỗi font khiến hệ thống lọc CV đọc sai." },
  { icon: BriefcaseBusiness, title: "Cho nhà tuyển dụng", desc: "Xếp hạng nhiều CV cho một JD, ẩn thông tin cá nhân trước khi chấm." },
];

const STEPS = [
  { title: "Tải CV & dán JD", desc: "PDF, DOCX, ảnh chụp hoặc dán chữ; JD dán nội dung hay link đều được." },
  { title: "Xem điểm & chỗ thiếu", desc: "Từng yêu cầu được đánh dấu Đáp ứng / Một phần / Còn thiếu kèm câu trích làm bằng chứng." },
  { title: "Sửa CV & nộp", desc: "Gợi ý viết lại, thư xin việc, câu hỏi phỏng vấn — chỉ dùng thông tin thật của bạn." },
];

const focusRing = "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-600 focus-visible:ring-offset-2";

/** Vòng điểm minh hoạ (78/100) cho thẻ kết quả mẫu. */
function MiniRing() {
  const r = 22, c = 2 * Math.PI * r;
  return (
    <span className="relative grid h-14 w-14 shrink-0 place-items-center">
      <svg width="56" height="56" viewBox="0 0 56 56" className="absolute inset-0" aria-hidden>
        <circle cx="28" cy="28" r={r} fill="none" className="stroke-brand-100" strokeWidth="6" />
        <circle cx="28" cy="28" r={r} fill="none" className="stroke-brand-500" strokeWidth="6" strokeLinecap="round"
          strokeDasharray={`${c * 0.78} ${c}`} transform="rotate(-90 28 28)" />
      </svg>
      <span className="text-base font-extrabold text-brand-950">78</span>
    </span>
  );
}

export default function Home() {
  return (
    <main className="flex-1">
      {/* ---------- Phần đầu: lưới màu xanh trời sáng + thẻ kết quả nổi ---------- */}
      <section className="bg-sky-mesh relative overflow-hidden pb-28 sm:pb-36">
        <div className="relative mx-auto max-w-6xl px-4 pt-14 text-center sm:pt-20">
          <p className="inline-flex items-center gap-2 rounded-full border border-white/80 bg-white/70 px-4 py-1.5 text-sm font-semibold text-brand-800 shadow-sm backdrop-blur">
            <ShieldCheck className="h-4 w-4" aria-hidden /> Miễn phí · Dành cho sinh viên &amp; fresher
          </p>
          <h1 className="mx-auto mt-6 max-w-4xl text-4xl font-extrabold leading-[1.1] tracking-tight text-brand-950 sm:text-6xl">
            Nộp CV tự tin hơn, vì bạn biết mình <span className="text-gradient">khớp tới đâu</span>
          </h1>
          <p className="mx-auto mt-5 max-w-2xl text-lg leading-relaxed text-slate-700 sm:text-xl">
            CVMatch so CV với tin tuyển dụng, chấm điểm theo 6 tiêu chí và gợi ý sửa trung thực trong khoảng 30 giây.
          </p>
          <div className="mt-8 flex flex-col items-center justify-center gap-3 sm:flex-row">
            <Link href="/analyze"
              className={`bg-cta inline-flex min-h-13 items-center gap-2 rounded-full px-8 text-base font-bold text-brand-950 shadow-lg shadow-brand-400/30 transition hover:shadow-xl hover:brightness-105 ${focusRing}`}>
              <Upload className="h-5 w-5" aria-hidden /> Tải CV lên &amp; phân tích
            </Link>
            <Link href="/tools"
              className={`inline-flex min-h-13 items-center gap-2 rounded-full border border-white bg-white/80 px-7 text-base font-semibold text-brand-900 backdrop-blur transition hover:bg-white ${focusRing}`}>
              Công cụ ứng tuyển <ArrowRight className="h-5 w-5" aria-hidden />
            </Link>
          </div>
          <p className="mt-5 text-sm text-slate-700">
            Bạn là nhà tuyển dụng?{" "}
            <Link href="/recruiter" className={`rounded font-semibold text-brand-800 underline underline-offset-4 hover:text-brand-950 ${focusRing}`}>
              Xếp hạng nhiều CV
            </Link>
          </p>
        </div>

        {/* Thẻ kết quả mẫu (minh hoạ, ẩn trên màn hình nhỏ) */}
        <div aria-hidden className="absolute left-[4%] top-[58%] hidden -rotate-3 items-center gap-3 rounded-2xl bg-white/95 px-4 py-3 shadow-xl shadow-brand-900/10 lg:flex xl:left-[7%]">
          <span className="grid h-10 w-10 place-items-center rounded-xl bg-success-100 text-success-700"><Check className="h-5 w-5" /></span>
          <span className="text-left"><b className="block text-slate-900">Đáp ứng 6/7 kỹ năng</b><span className="text-sm text-slate-600">Python · SQL · Excel…</span></span>
        </div>
        <div aria-hidden className="absolute right-[4%] top-[44%] hidden rotate-3 items-center gap-3 rounded-2xl bg-white/95 px-4 py-3 shadow-xl shadow-brand-900/10 lg:flex xl:right-[7%]">
          <MiniRing />
          <span className="text-left"><b className="block text-slate-900">Khá phù hợp</b><span className="text-sm text-slate-600">Data Analyst Intern</span></span>
        </div>
      </section>

      {/* ---------- 3 bước (thẻ chồng lên phần đầu) ---------- */}
      <section aria-labelledby="steps-title" className="relative mx-auto -mt-20 max-w-5xl px-4 sm:-mt-24">
        <h2 id="steps-title" className="sr-only">Cách dùng CVMatch</h2>
        <ol className="relative grid gap-8 rounded-3xl bg-white p-7 shadow-xl shadow-brand-900/10 ring-1 ring-brand-100 sm:p-10 md:grid-cols-3 md:gap-6">
          <span aria-hidden className="absolute left-[16%] right-[16%] top-[4.1rem] hidden border-t-2 border-dashed border-brand-300 md:block" />
          {STEPS.map((s, i) => (
            <li key={s.title} className="relative flex gap-4 md:flex-col md:items-center md:text-center">
              <span className="bg-cta grid h-14 w-14 shrink-0 place-items-center rounded-full text-xl font-extrabold text-brand-950 ring-8 ring-brand-50">
                {i + 1}
              </span>
              <span>
                <span className="block text-lg font-bold text-slate-900">{s.title}</span>
                <span className="mt-1 block text-slate-600">{s.desc}</span>
              </span>
            </li>
          ))}
        </ol>
      </section>

      {/* ---------- Chức năng ---------- */}
      <section aria-labelledby="features-title" className="mx-auto max-w-6xl px-4 py-16 sm:py-20">
        <div className="mx-auto mb-10 max-w-2xl text-center">
          <h2 id="features-title" className="text-2xl font-extrabold tracking-tight text-brand-950 sm:text-3xl">Mọi thứ bạn cần để nộp một CV tốt</h2>
          <p className="mt-3 text-slate-600">Chấm điểm minh bạch, gợi ý trung thực, kèm công cụ cho từng bước ứng tuyển.</p>
        </div>
        <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {FEATURES.map(({ icon: Icon, title, desc }) => (
            <div key={title} className="group rounded-3xl border border-brand-100 bg-white p-6 shadow-sm transition hover:-translate-y-0.5 hover:border-brand-200 hover:shadow-lg hover:shadow-brand-900/5 motion-reduce:hover:translate-y-0">
              <span className="grid h-12 w-12 place-items-center rounded-2xl bg-brand-50 text-brand-700 transition group-hover:bg-cta group-hover:text-brand-950">
                <Icon className="h-6 w-6" aria-hidden />
              </span>
              <h3 className="mt-4 text-lg font-bold text-slate-900">{title}</h3>
              <p className="mt-1.5 leading-relaxed text-slate-600">{desc}</p>
            </div>
          ))}
        </div>
      </section>

      {/* ---------- Kêu gọi cuối trang ---------- */}
      <section className="mx-auto max-w-6xl px-4 pb-16 sm:pb-20">
        <div className="bg-sky-mesh flex flex-col items-center gap-5 rounded-3xl px-6 py-12 text-center ring-1 ring-brand-100 sm:px-12">
          <h2 className="max-w-2xl text-2xl font-extrabold tracking-tight text-brand-950 sm:text-3xl">Sẵn sàng xem CV của bạn khớp bao nhiêu?</h2>
          <p className="max-w-xl text-slate-700">Không cần đăng ký. CV của khách không được lưu lại.</p>
          <Link href="/analyze"
            className={`bg-cta inline-flex min-h-13 items-center gap-2 rounded-full px-8 text-base font-bold text-brand-950 shadow-lg shadow-brand-400/30 transition hover:brightness-105 ${focusRing}`}>
            Phân tích CV ngay <ArrowRight className="h-5 w-5" aria-hidden />
          </Link>
        </div>
      </section>
    </main>
  );
}
