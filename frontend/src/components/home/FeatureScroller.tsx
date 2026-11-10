"use client";

import {
  ArrowRight, BriefcaseBusiness, CircleCheck, CircleDashed, CircleX, Gauge, ListChecks, MessagesSquare, ShieldCheck,
  TriangleAlert, Wand2, type LucideIcon,
} from "lucide-react";
import Link from "next/link";
import { useEffect, useRef, useState } from "react";

import { useHydrated } from "@/lib/hydration";

/** Phần chức năng trang chủ: cuộn tới chức năng nào thì màn hình minh hoạ (dính bên trái) đổi theo.
 *  Trên điện thoại không dính: mỗi chức năng trượt vào khi cuộn tới (cả xuống lẫn lên), kèm minh hoạ ngay bên dưới. */

type Feature = { icon: LucideIcon; title: string; desc: string; points: string[]; href: string; cta: string; preview: () => React.ReactNode };

const ring = "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-600 focus-visible:ring-offset-2 focus-visible:ring-offset-white";

type Place = "in" | "above" | "below";

/** Vị trí phần tử so với màn hình, cập nhật liên tục nên hiệu ứng chạy lại mỗi lần cuộn tới, theo cả hai chiều.
 *  Chỉ ẩn sau khi JS đã chạy, tránh nội dung biến mất nếu JS lỗi. */
function usePlace<T extends Element>(rootMargin = "-8% 0px -12% 0px") {
  const ref = useRef<T>(null);
  const hydrated = useHydrated();
  const [place, setPlace] = useState<Place>("below");

  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    const io = new IntersectionObserver(([entry]) => {
      setPlace(entry.isIntersecting ? "in" : entry.boundingClientRect.top < 0 ? "above" : "below");
    }, { rootMargin });
    io.observe(el);
    return () => io.disconnect();
  }, [rootMargin]);

  return { ref, place: hydrated ? place : "in" as Place };
}

/* ---------- Màn hình minh hoạ (dữ liệu mẫu, chỉ để trang trí) ---------- */

function Window({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div className="overflow-hidden rounded-3xl bg-white text-slate-900 shadow-xl shadow-slate-900/10 ring-1 ring-slate-200">
      <div className="flex items-center gap-1.5 border-b border-slate-100 bg-slate-50 px-4 py-3">
        <span className="h-2.5 w-2.5 rounded-full bg-danger-200" /><span className="h-2.5 w-2.5 rounded-full bg-warning-200" /><span className="h-2.5 w-2.5 rounded-full bg-success-200" />
        <span className="ml-3 text-xs font-semibold text-slate-500">{title}</span>
      </div>
      <div className="p-5 sm:p-6">{children}</div>
    </div>
  );
}

function ScorePreview() {
  const r = 34, c = 2 * Math.PI * r;
  const rows: [string, number][] = [["Kỹ năng bắt buộc", 86], ["Kinh nghiệm", 70], ["Học vấn", 100], ["Từ khoá ATS", 55], ["Kỹ năng ưu tiên", 60], ["Trình bày", 72]];
  return (
    <Window title="Kết quả phân tích">
      <div className="flex items-center gap-4">
        <span className="relative grid h-20 w-20 shrink-0 place-items-center">
          <svg viewBox="0 0 80 80" className="absolute inset-0 h-full w-full" aria-hidden>
            <circle cx="40" cy="40" r={r} fill="none" className="stroke-brand-100" strokeWidth="8" />
            <circle cx="40" cy="40" r={r} fill="none" className="ring-fill stroke-brand-600" strokeWidth="8" strokeLinecap="round" strokeDasharray={`${c * 0.78} ${c}`} transform="rotate(-90 40 40)" style={{ "--off": c * 0.78 } as React.CSSProperties} />
          </svg>
          <b className="text-2xl font-extrabold text-brand-900">78</b>
        </span>
        <span><b className="block text-lg text-brand-700">Khá phù hợp</b><span className="text-sm text-slate-600">Data Analyst Intern</span></span>
      </div>
      <ul className="mt-5 space-y-2.5">
        {rows.map(([k, v], i) => (
          <li key={k}>
            <div className="flex justify-between text-xs font-medium text-slate-600"><span>{k}</span><span>{v}</span></div>
            <div className="mt-1 h-2 rounded-full bg-slate-100"><div className={`bar-fill h-2 rounded-full ${v >= 80 ? "bg-success-600" : v >= 65 ? "bg-brand-600" : "bg-warning-300"}`} style={{ width: `${v}%`, transitionDelay: `${200 + i * 90}ms` }} /></div>
          </li>
        ))}
      </ul>
    </Window>
  );
}

function GapPreview() {
  const rows: [string, "met" | "partial" | "missing", string][] = [
    ["Thành thạo SQL", "met", "“Viết truy vấn PostgreSQL cho dashboard doanh thu”"],
    ["Python xử lý dữ liệu", "met", "“Làm sạch 50.000 dòng bằng pandas”"],
    ["Power BI hoặc Tableau", "partial", "“Power BI cơ bản”"],
    ["A/B testing", "missing", "Chưa thấy trong CV"],
  ];
  const style = {
    met: { icon: CircleCheck, label: "Đáp ứng", cls: "bg-success-50 text-success-700 ring-success-200" },
    partial: { icon: CircleDashed, label: "Một phần", cls: "bg-warning-50 text-warning-800 ring-warning-200" },
    missing: { icon: CircleX, label: "Còn thiếu", cls: "bg-danger-50 text-danger-700 ring-danger-200" },
  };
  return (
    <Window title="Đối chiếu yêu cầu của JD">
      <ul className="space-y-3">
        {rows.map(([req, st, ev]) => {
          const s = style[st]; const I = s.icon;
          return (
            <li key={req} className="rounded-2xl border border-slate-100 p-3">
              <div className="flex items-center justify-between gap-2">
                <b className="text-sm">{req}</b>
                <span className={`inline-flex shrink-0 items-center gap-1 rounded-full px-2 py-0.5 text-xs font-semibold ring-1 ${s.cls}`}><I className="h-3.5 w-3.5" />{s.label}</span>
              </div>
              <p className="mt-1 text-xs italic text-slate-500">{ev}</p>
            </li>
          );
        })}
      </ul>
    </Window>
  );
}

function RewritePreview() {
  return (
    <Window title="Gợi ý chỉnh sửa">
      <p className="text-xs font-bold uppercase tracking-wide text-slate-500">Trước</p>
      <p className="mt-1 rounded-2xl bg-slate-50 p-3 text-sm text-slate-600 line-through decoration-danger-600/60">Làm dashboard doanh thu cho cửa hàng.</p>
      <p className="mt-4 text-xs font-bold uppercase tracking-wide text-success-700">Gợi ý</p>
      <p className="mt-1 rounded-2xl bg-success-50 p-3 text-sm leading-relaxed text-slate-800 ring-1 ring-success-200">
        Xây dựng dashboard Power BI theo dõi doanh thu <b>[số]</b> cửa hàng theo khu vực, giúp quản lý rút ngắn thời gian báo cáo <b>[x]</b> giờ/tuần.
      </p>
      <p className="mt-3 flex items-start gap-2 text-xs text-slate-600"><TriangleAlert className="h-4 w-4 shrink-0 text-warning-700" />Chỗ trong ngoặc là số liệu thật bạn tự điền — CVMatch không bịa.</p>
    </Window>
  );
}

function ToolsPreview() {
  return (
    <Window title="Luyện phỏng vấn">
      <div className="space-y-3 text-sm">
        <p className="max-w-[85%] rounded-2xl rounded-tl-md bg-brand-50 p-3 text-slate-800">Kể về một lần bạn dùng dữ liệu để thay đổi quyết định của nhóm?</p>
        <p className="ml-auto max-w-[85%] rounded-2xl rounded-tr-md bg-brand-700 p-3 text-white">Ở dự án phân tích doanh số, mình phát hiện khu vực B giảm 18%…</p>
        <p className="max-w-[85%] rounded-2xl rounded-tl-md bg-brand-50 p-3 text-slate-800">Tốt! Nên nói thêm kết quả đo được sau khi đề xuất được áp dụng.</p>
      </div>
      <div className="mt-4 flex flex-wrap gap-2 text-xs font-semibold">
        {["Thư xin việc", "So sánh JD", "Dịch CV"].map((t) => <span key={t} className="rounded-full bg-slate-100 px-3 py-1 text-slate-700">{t}</span>)}
      </div>
    </Window>
  );
}

function AtsPreview() {
  return (
    <Window title="Kiểm tra bố cục ATS">
      <div className="grid grid-cols-[1fr_2fr] gap-3">
        <div className="space-y-2 rounded-xl bg-brand-50 p-3 ring-2 ring-warning-300">
          <div className="h-8 w-8 rounded-full bg-brand-200" /><div className="h-2 rounded bg-brand-200" /><div className="h-2 w-2/3 rounded bg-brand-200" />
        </div>
        <div className="space-y-2 rounded-xl bg-slate-50 p-3">
          <div className="h-2.5 w-1/2 rounded bg-slate-300" /><div className="h-2 rounded bg-slate-200" /><div className="h-2 rounded bg-slate-200" />
          <div className="grid grid-cols-3 gap-1 rounded-md p-1 ring-2 ring-danger-200">{Array.from({ length: 6 }, (_, i) => <div key={i} className="h-2 rounded bg-slate-200" />)}</div>
        </div>
      </div>
      <ul className="mt-4 space-y-2 text-sm">
        <li className="flex items-start gap-2"><TriangleAlert className="mt-0.5 h-4 w-4 shrink-0 text-warning-700" />CV 2 cột — ATS có thể đọc lẫn thứ tự.</li>
        <li className="flex items-start gap-2"><CircleX className="mt-0.5 h-4 w-4 shrink-0 text-danger-700" />Kỹ năng đặt trong bảng — dễ bị bỏ sót.</li>
        <li className="flex items-start gap-2"><CircleCheck className="mt-0.5 h-4 w-4 shrink-0 text-success-700" />Font chữ đọc được, có email liên hệ.</li>
      </ul>
    </Window>
  );
}

function RankPreview() {
  const rows: [string, number][] = [["Ứng viên #07", 88], ["Ứng viên #12", 81], ["Ứng viên #03", 74], ["Ứng viên #21", 62]];
  return (
    <Window title="Xếp hạng 24 CV">
      <ol className="space-y-2.5">
        {rows.map(([n, v], i) => (
          <li key={n} className="flex items-center gap-3 rounded-2xl border border-slate-100 p-2.5">
            <span className={`grid h-8 w-8 place-items-center rounded-full text-sm font-extrabold ${i === 0 ? "bg-brand-700 text-white" : "bg-slate-100 text-slate-700"}`}>{i + 1}</span>
            <span className="flex-1 text-sm font-semibold">{n}<span className="block text-xs font-normal text-slate-500">Họ tên, SĐT, giới tính đã ẩn</span></span>
            <b className="text-brand-700">{v}</b>
          </li>
        ))}
      </ol>
    </Window>
  );
}

const FEATURES: Feature[] = [
  { icon: Gauge, title: "Chấm điểm phù hợp", desc: "Điểm tổng và 6 tiêu chí có trọng số, kèm bằng chứng trích từ chính CV — biết rõ vì sao được điểm đó.", points: ["Điểm 0–100 và nhận xét ngắn", "Kinh nghiệm & cấp bậc so với JD"], href: "/analyze", cta: "Phân tích CV", preview: ScorePreview },
  { icon: ListChecks, title: "Chỉ ra kỹ năng còn thiếu", desc: "Mỗi yêu cầu trong JD được đánh dấu Đáp ứng, Một phần hay Còn thiếu, kèm câu trích từ CV làm bằng chứng.", points: ["Lọc nhanh theo trạng thái", "Từ khoá ATS đã có / chưa có"], href: "/analyze", cta: "Xem chỗ thiếu", preview: GapPreview },
  { icon: Wand2, title: "Gợi ý sửa trung thực", desc: "Viết lại gạch đầu dòng rõ ràng, có động từ mạnh. Chỗ cần số liệu để trống cho bạn tự điền — không bịa thành tích.", points: ["Trước / sau đặt cạnh nhau", "Sao chép từng gợi ý"], href: "/analyze", cta: "Nhận gợi ý", preview: RewritePreview },
  { icon: MessagesSquare, title: "Thư xin việc & phỏng vấn", desc: "Viết thư xin việc theo JD, luyện câu hỏi phỏng vấn có nhận xét, so sánh nhiều JD và dịch CV sang tiếng Anh.", points: ["Chọn giọng văn và ngôn ngữ", "Nhập CV một lần, dùng cho cả 4 công cụ"], href: "/tools", cta: "Mở công cụ", preview: ToolsPreview },
  { icon: ShieldCheck, title: "Kiểm tra bố cục ATS", desc: "Phát hiện CV nhiều cột, bảng, ảnh hay lỗi font khiến hệ thống lọc CV tự động đọc sai thứ tự hoặc bỏ sót.", points: ["Cảnh báo thiếu email, số điện thoại", "Gợi ý tên mục chuẩn"], href: "/analyze", cta: "Kiểm tra CV", preview: AtsPreview },
  { icon: BriefcaseBusiness, title: "Cho nhà tuyển dụng", desc: "Xếp hạng tới 30 CV cho một JD. Họ tên, SĐT, giới tính… được ẩn trước khi chấm để giảm thiên kiến.", points: ["Tải nhiều file cùng lúc", "Chỉ để tham khảo, không loại tự động"], href: "/recruiter", cta: "Xếp hạng CV", preview: RankPreview },
];

/** Thẻ một chức năng: trên điện thoại trượt lên khi cuộn tới, trên máy tính sáng lên khi đang xem. */
function FeatureCard({ on, children }: { on: boolean; children: React.ReactNode }) {
  const { ref, place } = usePlace<HTMLDivElement>();
  const offscreen = { in: "", above: "max-lg:-translate-y-14 max-lg:scale-95 max-lg:opacity-0", below: "max-lg:translate-y-14 max-lg:scale-95 max-lg:opacity-0" };
  return (
    <div ref={ref} className={`w-full rounded-3xl border p-6 transition duration-700 ease-[var(--ease-out-soft)] sm:p-8 lg:p-10 ${offscreen[place]} ${
      on ? "border-brand-200 bg-white shadow-xl shadow-slate-900/[0.06]" : "border-slate-200 bg-white/80 lg:opacity-60"}`}>
      {children}
    </div>
  );
}

/** Minh hoạ nằm trong thẻ (màn hình nhỏ): chạy hiệu ứng khi chính nó cuộn tới. */
function InlinePreview({ preview: Preview }: { preview: Feature["preview"] }) {
  const { ref, place } = usePlace<HTMLDivElement>();
  const offscreen = { in: "", above: "-translate-y-10 scale-95 opacity-0", below: "translate-y-10 scale-95 opacity-0" };
  return (
    <div ref={ref} data-show={place === "in"} aria-hidden
      className={`preview-stagger mt-6 transition duration-700 ease-[var(--ease-out-soft)] lg:hidden ${offscreen[place]}`}>
      <Preview />
    </div>
  );
}

export function FeatureScroller() {
  const [active, setActive] = useState(0);
  const refs = useRef<(HTMLLIElement | null)[]>([]);
  // Minh hoạ dính chỉ chạy hiệu ứng khi đã thấy được khá rõ trên màn hình
  const { ref: stage, place } = usePlace<HTMLDivElement>("-10% 0px -35% 0px");

  useEffect(() => {
    // Chức năng nằm ở giữa màn hình là chức năng đang xem
    const io = new IntersectionObserver(
      (entries) => entries.forEach((e) => { if (e.isIntersecting) setActive(Number((e.target as HTMLElement).dataset.i)); }),
      { rootMargin: "-45% 0px -45% 0px" },
    );
    refs.current.forEach((el) => el && io.observe(el));
    return () => io.disconnect();
  }, []);

  function jump(i: number) {
    const el = refs.current[i];
    if (!el) return;
    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const top = el.getBoundingClientRect().top + window.scrollY + el.offsetHeight / 2 - window.innerHeight / 2;
    window.scrollTo({ top, behavior: reduce ? "auto" : "smooth" });
  }

  return (
    <section aria-labelledby="features-title" className="bg-dot-grid relative overflow-x-clip border-y border-slate-200 text-slate-900">
      <div className="mx-auto max-w-6xl px-4 pt-20 sm:pt-24 lg:max-w-[92rem] lg:px-10 2xl:max-w-[110rem]">
        <div className="max-w-2xl">
          <p className="text-sm font-bold uppercase tracking-widest text-brand-700">Chức năng</p>
          <h2 id="features-title" className="mt-2 text-3xl font-extrabold tracking-tight text-brand-950 sm:text-5xl">Mọi thứ bạn cần để nộp một CV tốt</h2>
          <p className="mt-4 text-lg text-slate-600 lg:text-xl">Cuộn xuống để xem từng chức năng hoạt động thế nào.</p>
        </div>
      </div>

      <div className="mx-auto grid max-w-6xl gap-10 px-4 pb-20 pt-10 sm:pb-28 lg:max-w-[92rem] lg:grid-cols-[1.1fr_1fr] lg:gap-20 lg:px-10 2xl:max-w-[110rem] 2xl:grid-cols-2">
        {/* Màn hình minh hoạ dính (desktop) */}
        <div className="hidden lg:block">
          <div ref={stage} className="sticky top-[calc(50vh-21rem)] 2xl:top-[calc(50vh-24rem)]">
            <div className="relative h-[38rem] 2xl:h-[44rem]" aria-hidden>
              {FEATURES.map((f, i) => (
                <div key={f.title} data-show={place === "in" && i === active}
                  className={`preview-stagger absolute inset-x-0 top-1/2 [zoom:1.3] 2xl:[zoom:1.45] transition duration-500 ease-out ${
                    place === "in" && i === active ? "-translate-y-1/2 scale-100 opacity-100"
                      : i < active || (i === active && place === "above") ? "-translate-y-[60%] scale-95 opacity-0" : "-translate-y-[40%] scale-95 opacity-0"
                  }`}>
                  <f.preview />
                </div>
              ))}
            </div>
            {/* Chấm tiến độ */}
            <div className="mt-4 flex items-center gap-1">
              {FEATURES.map((f, i) => (
                <button key={f.title} type="button" onClick={() => jump(i)} aria-label={`Xem chức năng ${i + 1}: ${f.title}`}
                  aria-current={i === active ? "step" : undefined}
                  className={`group grid h-11 place-items-center rounded-full ${ring}`}>
                  <span className={`block h-2.5 rounded-full transition-all duration-500 ease-[var(--ease-out-soft)] ${
                    i === active ? "w-10 bg-brand-700" : "w-2.5 bg-slate-300 group-hover:w-5 group-hover:bg-slate-400"}`} />
                </button>
              ))}
              <span className="ml-3 text-base font-semibold tabular-nums text-slate-600">{String(active + 1).padStart(2, "0")} / {String(FEATURES.length).padStart(2, "0")}</span>
            </div>
          </div>
        </div>

        {/* Danh sách chức năng */}
        <ol className="space-y-6 lg:space-y-0">
          {FEATURES.map((f, i) => {
            const on = i === active;
            return (
              <li key={f.title} data-i={i} ref={(el) => { refs.current[i] = el; }}
                className="lg:flex lg:min-h-[85vh] lg:items-center">
                <FeatureCard on={on}>
                  <div className="flex items-center gap-4 lg:gap-6">
                    <span className={`grid h-14 w-14 shrink-0 place-items-center rounded-2xl transition-colors duration-500 lg:h-16 lg:w-16 ${on ? "bg-brand-700 text-white" : "bg-brand-50 text-brand-700"}`}>
                      <f.icon className="h-7 w-7 lg:h-8 lg:w-8" aria-hidden />
                    </span>
                    {/* Nhãn số nhỏ thay cho số "01" cỡ lớn */}
                    <span className="rounded-full bg-slate-100 px-3 py-1 text-sm font-semibold tabular-nums text-slate-600" aria-hidden>
                      {String(i + 1).padStart(2, "0")} / {String(FEATURES.length).padStart(2, "0")}
                    </span>
                  </div>
                  <h3 className="mt-5 text-2xl font-extrabold text-brand-950 sm:text-3xl lg:mt-6 lg:text-4xl lg:leading-tight">{f.title}</h3>
                  <p className="mt-3 text-base leading-relaxed text-slate-600 sm:text-lg lg:mt-4 lg:text-xl lg:leading-relaxed">{f.desc}</p>
                  <ul className="mt-4 space-y-1.5 lg:mt-6 lg:space-y-3">
                    {f.points.map((p) => (
                      <li key={p} className="flex items-start gap-2 text-slate-700 lg:gap-3 lg:text-lg"><CircleCheck className="mt-0.5 h-5 w-5 shrink-0 text-brand-600 lg:mt-1" aria-hidden />{p}</li>
                    ))}
                  </ul>
                  <Link href={f.href}
                    className={`press group mt-6 inline-flex min-h-12 items-center gap-2 rounded-full bg-brand-950 px-6 font-bold text-white shadow-md hover:-translate-y-0.5 hover:bg-brand-900 hover:shadow-lg lg:mt-8 lg:min-h-14 lg:px-8 lg:text-lg ${ring}`}>
                    {f.cta} <ArrowRight className="h-4 w-4 transition-transform duration-300 group-hover:translate-x-1 lg:h-5 lg:w-5" aria-hidden />
                  </Link>
                  {/* Minh hoạ ngay dưới mỗi chức năng trên màn hình nhỏ */}
                  <InlinePreview preview={f.preview} />
                </FeatureCard>
              </li>
            );
          })}
        </ol>
      </div>
    </section>
  );
}
