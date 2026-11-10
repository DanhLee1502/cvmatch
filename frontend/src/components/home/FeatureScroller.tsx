"use client";

import {
  ArrowLeftRight, ArrowRight, AtSign, CalendarDays, CircleCheck, CircleDashed, CircleX, Compass, FileDown, Gauge,
  Languages, LayoutPanelLeft, ListChecks, Mail, Mic, PenLine, Quote, Scale, Tags, TriangleAlert, type LucideIcon,
} from "lucide-react";
import Link from "next/link";
import { createContext, useContext } from "react";

import { usePlace } from "./usePlace";

/** Phần chức năng trang chủ: mỗi chức năng một dải ngang hai cột — chữ + danh sách có biểu tượng một bên, màn hình
 *  minh hoạ bên kia, đổi bên xen kẽ. Nền dải xen kẽ xanh nhạt / navy (dải cuối xanh nhạt để nối với mục "Dành cho nhà
 *  tuyển dụng" nền navy). Hàng trượt vào và minh hoạ chạy hiệu ứng mỗi lần cuộn tới (cả xuống lẫn lên) — chỉ đổi
 *  transform/opacity, nền dải đứng yên nên không ảnh hưởng độ mượt. Màn hình rộng: cả phần phóng to ~20% (zoom). */

type Point = { icon: LucideIcon; text: string };
type Feature = {
  label: string; title: string; desc: string; points: Point[]; href: string; cta: string; preview: () => React.ReactNode;
};

type Tone = "light" | "dark";
const ToneContext = createContext<Tone>("dark");

/** Màu theo nền dải: chữ, biểu tượng, nút, viền focus. */
const TONE = {
  light: {
    band: "bg-brand-100 text-slate-900",
    label: "text-brand-700", rule: "bg-brand-700/40",
    desc: "text-slate-700", point: "text-slate-800",
    icon: "bg-white text-brand-700 ring-1 ring-brand-200 shadow-sm",
    cta: "bg-brand-700 text-white shadow-xl shadow-brand-900/20 hover:bg-brand-800 focus-visible:ring-brand-700 focus-visible:ring-offset-brand-100",
    window: "shadow-2xl shadow-brand-900/20 ring-1 ring-brand-200",
  },
  dark: {
    band: "bg-brand-800 text-white",
    label: "text-brand-200", rule: "bg-brand-200/50",
    desc: "text-brand-100", point: "text-brand-50",
    icon: "bg-white/10 text-brand-200 ring-1 ring-white/15",
    cta: "bg-white text-brand-900 shadow-xl shadow-black/20 hover:bg-brand-50 focus-visible:ring-white focus-visible:ring-offset-brand-800",
    window: "shadow-2xl shadow-black/30 ring-1 ring-white/10",
  },
} as const;

/** Dải xanh nhạt ở vị trí chẵn (gồm phần mở đầu + chức năng 01), navy ở vị trí lẻ. */
const toneOf = (i: number): Tone => (i % 2 === 0 ? "light" : "dark");

/** Khung nội dung: màn hình rộng phóng to 10% (lg) / 20% (xl). zoom làm to cả chữ, khoảng cách lẫn minh hoạ. */
const frame = "mx-auto max-w-7xl px-4 lg:px-8 lg:[zoom:1.1] xl:[zoom:1.2]";

/* ---------- Màn hình minh hoạ (dữ liệu mẫu, chỉ để trang trí) ---------- */

function Window({ title, children }: { title: string; children: React.ReactNode }) {
  const tone = useContext(ToneContext);
  return (
    <div className={`overflow-hidden rounded-3xl bg-white text-slate-900 ${TONE[tone].window}`}>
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

const FEATURES: Feature[] = [
  {
    label: "Chấm điểm", title: "Biết rõ CV khớp JD tới đâu", href: "/analyze", cta: "Phân tích CV", preview: ScorePreview,
    desc: "Điểm tổng 0–100 và 6 tiêu chí có trọng số, kèm bằng chứng trích từ chính CV — biết rõ vì sao được điểm đó.",
    points: [
      { icon: Gauge, text: "Điểm tổng kèm nhận xét ngắn, đọc là hiểu" },
      { icon: Scale, text: "6 tiêu chí: kỹ năng bắt buộc, kinh nghiệm, học vấn, từ khoá, trình bày…" },
      { icon: Quote, text: "Mỗi kết luận đều có câu trích từ CV làm bằng chứng" },
    ],
  },
  {
    label: "Chỗ còn thiếu", title: "Thấy ngay kỹ năng còn thiếu", href: "/analyze", cta: "Xem chỗ thiếu", preview: GapPreview,
    desc: "Mỗi yêu cầu trong JD được đánh dấu Đáp ứng, Một phần hay Còn thiếu, kèm mức độ nghiêm trọng của từng chỗ thiếu.",
    points: [
      { icon: ListChecks, text: "Lọc nhanh từng yêu cầu theo trạng thái" },
      { icon: Tags, text: "Từ khoá ATS: JD nhắc mấy lần, CV đã có ở mục nào" },
      { icon: Compass, text: "Gợi ý có nên nộp hồ sơ và điểm mạnh nên làm nổi bật" },
    ],
  },
  {
    label: "Sửa CV", title: "Gợi ý sửa trung thực, tải về ngay", href: "/analyze", cta: "Nhận gợi ý", preview: RewritePreview,
    desc: "Viết lại gạch đầu dòng rõ ràng, có động từ mạnh. Chỗ cần số liệu để trống cho bạn tự điền — không bịa thành tích.",
    points: [
      { icon: ArrowLeftRight, text: "Trước / sau đặt cạnh nhau, áp dụng vào CV chỉ một lần bấm" },
      { icon: PenLine, text: "Sửa trực tiếp trên web, xem trước theo mẫu một cột" },
      { icon: FileDown, text: "Tải CV đã sửa dạng PDF, Word hoặc .txt" },
    ],
  },
  {
    label: "Công cụ ứng tuyển", title: "Thư xin việc & luyện phỏng vấn", href: "/tools", cta: "Mở công cụ", preview: ToolsPreview,
    desc: "Viết thư xin việc theo JD, phỏng vấn thử bằng giọng nói có chấm điểm, so sánh nhiều JD và dịch CV.",
    points: [
      { icon: Mail, text: "Thư xin việc theo giọng văn và ngôn ngữ bạn chọn" },
      { icon: Mic, text: "Phỏng vấn thử: nói câu trả lời, nhận điểm và cách cải thiện" },
      { icon: Languages, text: "So sánh tới 5 JD, dịch CV Việt ↔ Anh" },
    ],
  },
  {
    label: "Kiểm tra ATS", title: "CV có qua được máy lọc hồ sơ?", href: "/analyze", cta: "Kiểm tra CV", preview: AtsPreview,
    desc: "Phát hiện những lỗi khiến hệ thống lọc CV tự động (ATS) đọc sai thứ tự hoặc bỏ sót thông tin của bạn.",
    points: [
      { icon: LayoutPanelLeft, text: "Bố cục nhiều cột, bảng, ảnh, chữ trong header/footer" },
      { icon: AtSign, text: "Thiếu email, số điện thoại, tên mục khó nhận diện" },
      { icon: CalendarDays, text: "Ngày tháng viết nhiều kiểu, tên file chưa chuyên nghiệp" },
    ],
  },
];

const pad = (n: number) => String(n).padStart(2, "0");

/** Một chức năng: một dải nền riêng; chữ một bên, minh hoạ bên kia (đổi bên xen kẽ trên màn hình rộng). */
function FeatureRow({ f, i }: { f: Feature; i: number }) {
  const { ref, place } = usePlace<HTMLDivElement>("-8% 0px -15% 0px");
  const reverse = i % 2 === 1;
  const tone = toneOf(i);
  const t = TONE[tone];
  const off = { in: "", above: "-translate-y-10 opacity-0", below: "translate-y-10 opacity-0" }[place];
  return (
    <li className={t.band}>
      <div className={`${frame} ${i === 0 ? "pb-20 pt-14 sm:pb-24 sm:pt-16" : "py-20 sm:py-24"}`}>
        <div ref={ref} className={`grid items-center gap-10 lg:gap-16 ${reverse ? "lg:grid-cols-[1.2fr_1fr]" : "lg:grid-cols-[1fr_1.2fr]"}`}>
          <div className={`transition duration-700 ease-[var(--ease-out-soft)] ${off} ${reverse ? "lg:order-2" : ""}`}>
            <p className={`flex items-center gap-3 text-sm font-bold uppercase tracking-widest ${t.label}`}>
              <span className="tabular-nums">{pad(i + 1)}</span>
              <span aria-hidden className={`h-px w-8 ${t.rule}`} />
              {f.label}
            </p>
            <h3 className="mt-3 text-2xl font-extrabold tracking-tight sm:text-3xl lg:text-4xl">{f.title}</h3>
            <p className={`mt-4 text-lg leading-relaxed ${t.desc}`}>{f.desc}</p>
            <ul className="mt-7 space-y-4">
              {f.points.map(({ icon: Icon, text }) => (
                <li key={text} className={`flex items-start gap-3 ${t.point}`}>
                  <span className={`grid h-9 w-9 shrink-0 place-items-center rounded-xl ${t.icon}`}>
                    <Icon className="h-5 w-5" aria-hidden />
                  </span>
                  <span className="pt-1.5 leading-relaxed">{text}</span>
                </li>
              ))}
            </ul>
            <Link href={f.href}
              className={`press group mt-9 inline-flex min-h-14 items-center gap-2 rounded-full px-8 text-base font-bold hover:-translate-y-1 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-offset-2 ${t.cta}`}>
              {f.cta} <ArrowRight className="h-5 w-5 transition-transform duration-300 group-hover:translate-x-1" aria-hidden />
            </Link>
          </div>
          <div data-show={place === "in"} aria-hidden
            className={`preview-stagger transition delay-100 duration-700 ease-[var(--ease-out-soft)] ${off} ${reverse ? "lg:order-1" : ""}`}>
            {/* Minh hoạ to hơn trên màn hình rộng: cột rộng hơn + phóng nội dung ~12% */}
            <div className="mx-auto max-w-xl lg:max-w-none lg:[zoom:1.12]">
              <ToneContext.Provider value={tone}><f.preview /></ToneContext.Provider>
            </div>
          </div>
        </div>
      </div>
    </li>
  );
}

export function FeatureScroller() {
  return (
    <section aria-labelledby="features-title">
      {/* Phần mở đầu dùng chung nền với chức năng 01 */}
      <div className={TONE.light.band}>
        <div className={`${frame} pt-20 sm:pt-24`}>
          <div className="max-w-2xl">
            <p className="text-sm font-bold uppercase tracking-widest text-brand-700">Chức năng</p>
            <h2 id="features-title" className="mt-2 text-3xl font-extrabold tracking-tight sm:text-4xl">Mọi thứ bạn cần để nộp một CV tốt</h2>
            <p className="mt-4 text-lg leading-relaxed text-slate-700">
              Từ chấm điểm, chỉ ra chỗ thiếu, sửa CV đến luyện phỏng vấn — dựa trên chính CV của bạn và JD bạn muốn ứng tuyển.
            </p>
          </div>
        </div>
      </div>
      <ol>
        {FEATURES.map((f, i) => <FeatureRow key={f.title} f={f} i={i} />)}
      </ol>
    </section>
  );
}
