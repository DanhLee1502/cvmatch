import { ArrowRight, BriefcaseBusiness, Gauge, ListChecks, MessagesSquare, ShieldCheck, Sparkles, Wand2, type LucideIcon } from "lucide-react";
import Link from "next/link";

const FEATURES: { icon: LucideIcon; title: string; desc: string }[] = [
  { icon: Gauge, title: "Chấm điểm phù hợp", desc: "Điểm tổng và từng tiêu chí, kèm bằng chứng trích từ chính CV của bạn." },
  { icon: ListChecks, title: "Chỉ ra kỹ năng còn thiếu", desc: "Đối chiếu từng yêu cầu trong JD với những gì CV đang thể hiện." },
  { icon: Wand2, title: "Gợi ý chỉnh sửa trung thực", desc: "Viết lại gạch đầu dòng rõ ràng; chỗ cần số liệu để trống cho bạn điền — không bịa." },
  { icon: MessagesSquare, title: "Thư xin việc & phỏng vấn", desc: "Viết thư, luyện câu hỏi phỏng vấn, so sánh nhiều JD, dịch CV." },
  { icon: ShieldCheck, title: "Kiểm tra bố cục ATS", desc: "Phát hiện CV nhiều cột, bảng, ảnh, lỗi font khiến hệ thống lọc CV đọc sai." },
  { icon: BriefcaseBusiness, title: "Cho nhà tuyển dụng", desc: "Xếp hạng nhiều CV cho một JD, ẩn thông tin cá nhân trước khi chấm." },
];

const focusRing = "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-500 focus-visible:ring-offset-2";

export default function Home() {
  return (
    <main className="relative mx-auto max-w-5xl overflow-hidden px-4 py-16 sm:py-24">
      <div className="pointer-events-none absolute left-1/2 top-0 -z-10 h-72 w-[36rem] -translate-x-1/2 rounded-full bg-gradient-to-r from-brand-200/60 to-accent-500/20 blur-3xl" aria-hidden />
      <section className="text-center">
        <p className="inline-flex items-center gap-1.5 rounded-full bg-white px-3 py-1 text-sm font-semibold text-brand-700 shadow-sm ring-1 ring-brand-100">
          <Sparkles className="h-4 w-4" aria-hidden /> CVMatch
        </p>
        <h1 className="mx-auto mt-4 max-w-3xl text-3xl font-bold leading-tight text-slate-900 sm:text-5xl">
          CV của bạn đã đủ khớp với <span className="text-gradient">công việc mơ ước?</span>
        </h1>
        <p className="mx-auto mt-4 max-w-2xl text-lg leading-relaxed text-slate-600">
          Tải CV, dán JD — CVMatch chấm điểm mức độ phù hợp và gợi ý chỉnh sửa cụ thể, trung thực.
        </p>
        <div className="mt-8 flex flex-col items-center justify-center gap-3 sm:flex-row">
          <Link href="/analyze"
            className={`inline-flex min-h-12 items-center gap-2 rounded-xl bg-gradient-to-r from-brand-600 to-accent-600 px-8 text-base font-semibold text-white shadow-md transition hover:shadow-lg hover:brightness-110 ${focusRing}`}>
            Phân tích CV ngay <ArrowRight className="h-5 w-5" aria-hidden />
          </Link>
          <Link href="/tools"
            className={`inline-flex min-h-12 items-center gap-2 rounded-xl border border-slate-300 bg-white px-6 text-base font-semibold text-slate-700 transition hover:border-brand-300 hover:bg-brand-50 hover:text-brand-700 ${focusRing}`}>
            Công cụ ứng tuyển
          </Link>
        </div>
        <p className="mt-4 text-sm text-slate-500">
          Bạn là nhà tuyển dụng?{" "}
          <Link href="/recruiter" className={`rounded font-medium text-brand-700 underline-offset-4 hover:underline ${focusRing}`}>
            Xếp hạng nhiều CV
          </Link>
        </p>
      </section>

      <section className="mt-16 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {FEATURES.map(({ icon: Icon, title, desc }) => (
          <div key={title} className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm transition hover:border-brand-200 hover:shadow-md">
            <span className="flex h-11 w-11 items-center justify-center rounded-xl bg-brand-50 text-brand-700">
              <Icon className="h-5 w-5" aria-hidden />
            </span>
            <h2 className="mt-3 font-semibold text-slate-900">{title}</h2>
            <p className="mt-1 text-sm leading-relaxed text-slate-600">{desc}</p>
          </div>
        ))}
      </section>
    </main>
  );
}
