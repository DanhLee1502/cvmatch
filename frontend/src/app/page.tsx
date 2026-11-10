import {
  ArrowRight, Check, EyeOff, FileStack, FileText, Scale, ShieldCheck, Upload,
} from "lucide-react";
import Image from "next/image";
import Link from "next/link";

import interviewPhoto from "../../public/images/recruiter-interview.jpg";
import reviewPhoto from "../../public/images/recruiter-review.jpg";

import { FeatureScroller } from "@/components/home/FeatureScroller";
import { SiteHeader } from "@/components/SiteHeader";

const RECRUITER_POINTS = [
  { icon: FileStack, text: "Xếp hạng tới 30 CV cho một vị trí — PDF, DOCX hoặc ảnh chụp" },
  { icon: EyeOff, text: "Họ tên, số điện thoại, giới tính… được ẩn trước khi chấm để giảm thiên kiến" },
  { icon: FileText, text: "Mỗi CV có điểm, điểm mạnh, chỗ còn thiếu; xuất báo cáo để chia sẻ với hội đồng" },
  { icon: Scale, text: "Chỉ để tham khảo — CVMatch không tự loại ứng viên, quyết định luôn thuộc về con người" },
];

const STEPS = [
  { title: "Tải CV & dán JD", desc: "PDF, DOCX, ảnh chụp hoặc dán chữ; JD dán nội dung hay link đều được." },
  { title: "Xem điểm & chỗ thiếu", desc: "Từng yêu cầu được đánh dấu kèm câu trích từ CV làm bằng chứng." },
  { title: "Sửa CV & nộp", desc: "Gợi ý viết lại, thư xin việc, câu hỏi phỏng vấn — chỉ dùng thông tin thật." },
];

/* Trên nền màu đậm: vòng focus trắng */
const heroRing = "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-white focus-visible:ring-offset-2 focus-visible:ring-offset-brand-700";

/** Vòng điểm minh hoạ (78/100) cho thẻ kết quả mẫu. */
function MiniRing() {
  const r = 32, c = 2 * Math.PI * r;
  return (
    // SVG lấp đầy khung (h-full w-full) để vòng luôn to theo khung khi giao diện phóng to (kích thước theo rem)
    <span className="relative grid h-[4.5rem] w-[4.5rem] shrink-0 place-items-center">
      <svg viewBox="0 0 72 72" className="absolute inset-0 h-full w-full" aria-hidden>
        <circle cx="36" cy="36" r={r} fill="none" className="stroke-brand-100" strokeWidth="6" />
        <circle cx="36" cy="36" r={r} fill="none" className="stroke-brand-600" strokeWidth="6" strokeLinecap="round"
          strokeDasharray={`${c * 0.78} ${c}`} transform="rotate(-90 36 36)" />
      </svg>
      <span className="flex flex-col items-center leading-none">
        <b className="text-xl font-extrabold tracking-tight text-brand-900">78</b>
        <span className="mt-0.5 text-[0.625rem] font-semibold text-slate-500">/100</span>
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
          <p className="animate-fade-up inline-flex items-center gap-2 rounded-full border border-white/40 bg-white/15 px-4 py-1.5 text-sm font-semibold backdrop-blur">
            <ShieldCheck className="h-4 w-4" aria-hidden /> Miễn phí · Dành cho sinh viên &amp; fresher
          </p>
          <h1 className="animate-fade-up mx-auto mt-6 max-w-4xl text-4xl [animation-delay:70ms] font-black leading-[1.08] tracking-tight sm:text-6xl lg:text-7xl">
            Nộp CV tự tin hơn, vì bạn biết mình khớp tới đâu
          </h1>
          <p className="animate-fade-up mx-auto mt-6 max-w-2xl text-lg leading-relaxed text-brand-50 [animation-delay:140ms] sm:text-xl">
            CVMatch so CV với tin tuyển dụng, chấm điểm theo 6 tiêu chí và gợi ý sửa trung thực trong khoảng 30 giây.
          </p>
          <div className="animate-fade-up mt-9 [animation-delay:210ms]">
            {/* Hai thẻ minh hoạ nằm hai bên hàng nút (chỗ trống ngang rộng nhất), không đè lên tiêu đề */}
            <div className="relative mx-auto flex w-fit flex-col items-center justify-center gap-3 sm:flex-row">
              <Link href="/analyze"
                className={`press group inline-flex min-h-14 items-center gap-2 rounded-full bg-white px-8 text-base font-bold text-brand-800 shadow-xl shadow-brand-950/20 hover:-translate-y-1 hover:bg-brand-50 hover:shadow-2xl ${heroRing}`}>
                <Upload className="h-5 w-5 transition-transform duration-300 ease-[var(--ease-spring)] group-hover:-translate-y-0.5" aria-hidden /> Tải CV lên &amp; phân tích
              </Link>
              <Link href="/tools"
                className={`press group inline-flex min-h-14 items-center gap-2 rounded-full border-2 border-white/70 px-8 text-base font-bold text-white hover:-translate-y-1 hover:border-white hover:bg-white/15 ${heroRing}`}>
                Công cụ ứng tuyển <ArrowRight className="h-5 w-5 transition-transform duration-300 group-hover:translate-x-1" aria-hidden />
              </Link>

              <div aria-hidden className="animate-pop-in absolute right-[calc(100%+3rem)] top-1/2 hidden -translate-y-[75%] -rotate-[4deg] items-center gap-3 whitespace-nowrap rounded-2xl bg-white px-4 py-3.5 text-slate-900 shadow-2xl shadow-brand-950/30 [animation-delay:320ms] min-[1360px]:flex">
                <span className="grid h-10 w-10 place-items-center rounded-xl bg-success-100 text-success-700"><Check className="h-5 w-5" /></span>
                <span className="text-left"><b className="block">Đáp ứng 6/7 kỹ năng</b><span className="text-sm text-slate-600">Python · SQL · Excel…</span></span>
              </div>
              <div aria-hidden className="animate-pop-in absolute left-[calc(100%+3rem)] top-1/2 hidden -translate-y-[25%] rotate-3 items-center gap-3 whitespace-nowrap rounded-2xl bg-white px-4 py-3.5 text-slate-900 shadow-2xl shadow-brand-950/30 [animation-delay:400ms] min-[1360px]:flex">
                <MiniRing />
                <span className="text-left"><b className="block">Khá phù hợp</b><span className="text-sm text-slate-600">Data Analyst Intern</span></span>
              </div>
            </div>
          </div>
          <p className="animate-fade-up mt-6 text-sm text-brand-50 [animation-delay:270ms]">
            Bạn là nhà tuyển dụng?{" "}
            <Link href="/recruiter" className={`rounded font-semibold text-white underline underline-offset-4 hover:text-brand-100 ${heroRing}`}>
              Xếp hạng nhiều CV
            </Link>
          </p>
        </div>

      </section>

      {/* ---------- 3 bước (thẻ chồng lên phần đầu) ---------- */}
      <section aria-labelledby="steps-title" className="relative mx-auto -mt-20 max-w-6xl px-4 sm:-mt-24">
        <h2 id="steps-title" className="sr-only">Cách dùng CVMatch</h2>
        <ol className="animate-fade-up relative grid gap-8 rounded-[28px] bg-white [animation-delay:300ms] p-7 shadow-2xl shadow-brand-700/15 sm:p-10 md:grid-cols-3 md:gap-6">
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

      {/* ---------- Chức năng: cuộn từng mục ---------- */}
      <div className="mt-20 sm:mt-24"><FeatureScroller /></div>

      {/* ---------- Dành cho nhà tuyển dụng (nền navy, ảnh thật đã chỉnh cùng tông) ---------- */}
      <section aria-labelledby="recruiter-title" className="bg-brand-950 text-white">
        <div className="mx-auto grid max-w-6xl items-center gap-14 px-4 py-20 sm:py-24 lg:grid-cols-[1fr_1.05fr] lg:gap-16">
          <div>
            <p className="text-sm font-bold uppercase tracking-widest text-brand-300">Dành cho nhà tuyển dụng</p>
            <h2 id="recruiter-title" className="mt-2 text-3xl font-extrabold tracking-tight sm:text-4xl">
              Sàng lọc hồ sơ nhanh hơn, công bằng hơn
            </h2>
            <p className="mt-4 text-lg leading-relaxed text-brand-100">
              Tải lên nhiều CV cho cùng một JD. CVMatch chấm tất cả theo cùng tiêu chí và giải thích vì sao, để đội tuyển dụng
              dành thời gian cho những hồ sơ đáng xem nhất.
            </p>
            <ul className="mt-7 space-y-4">
              {RECRUITER_POINTS.map(({ icon: Icon, text }) => (
                <li key={text} className="flex items-start gap-3 text-brand-50">
                  <span className="grid h-9 w-9 shrink-0 place-items-center rounded-xl bg-white/10 text-brand-300 ring-1 ring-white/15">
                    <Icon className="h-5 w-5" aria-hidden />
                  </span>
                  <span className="pt-1.5 leading-relaxed">{text}</span>
                </li>
              ))}
            </ul>
            <Link href="/recruiter"
              className={`press group mt-9 inline-flex min-h-14 items-center gap-2 rounded-full bg-white px-8 text-base font-bold text-brand-900 shadow-xl shadow-black/20 hover:-translate-y-1 hover:bg-brand-50 ${heroRing}`}>
              Xếp hạng CV <ArrowRight className="h-5 w-5 transition-transform duration-300 group-hover:translate-x-1" aria-hidden />
            </Link>
          </div>

          {/* Hai ảnh chồng nhau; lớp phủ navy giúp ảnh cùng tông với trang */}
          <div className="relative pb-10 sm:pb-14 lg:pb-0">
            <figure className="relative aspect-[4/3] overflow-hidden rounded-3xl shadow-2xl shadow-black/40 ring-1 ring-white/10">
              <Image src={interviewPhoto} alt="Nhà tuyển dụng phỏng vấn ứng viên và xem CV trong văn phòng" fill placeholder="blur"
                sizes="(min-width: 1024px) 34rem, 100vw" className="object-cover saturate-[0.8]" />
              <span aria-hidden className="absolute inset-0 bg-brand-900/30 mix-blend-multiply" />
              <span aria-hidden className="absolute inset-0 bg-gradient-to-t from-brand-950/50 via-transparent to-transparent" />
            </figure>
            <figure className="absolute -bottom-2 left-4 hidden aspect-[16/10] w-[52%] overflow-hidden rounded-2xl shadow-2xl shadow-black/50 ring-4 ring-brand-950 sm:block lg:-bottom-12 lg:-left-10">
              <Image src={reviewPhoto} alt="Hai đồng nghiệp cùng xem hồ sơ ứng viên" fill placeholder="blur"
                sizes="(min-width: 1024px) 18rem, 50vw" className="object-cover saturate-[0.8]" />
              <span aria-hidden className="absolute inset-0 bg-brand-900/30 mix-blend-multiply" />
            </figure>
            <div aria-hidden className="absolute -top-5 right-4 flex items-center gap-3 rounded-2xl bg-white px-4 py-3 text-slate-900 shadow-2xl shadow-black/30 lg:-right-6">
              <span className="grid h-9 w-9 place-items-center rounded-full bg-brand-700 text-sm font-extrabold text-white">1</span>
              <span className="text-left text-sm">
                <b className="block">Ứng viên #07 · 88 điểm</b>
                <span className="text-slate-600">Họ tên, SĐT đã ẩn</span>
              </span>
            </div>
          </div>
        </div>
      </section>

      {/* ---------- Kêu gọi cuối trang ---------- */}
      <section className="mx-auto max-w-6xl px-4 py-20 sm:py-24">
        <div className="bg-sky-hero flex flex-col items-center gap-5 overflow-hidden rounded-[28px] px-6 py-14 text-center text-white shadow-2xl shadow-brand-700/20 sm:px-12">
          <h2 className="max-w-2xl text-3xl font-extrabold tracking-tight sm:text-4xl">Sẵn sàng xem CV của bạn khớp bao nhiêu?</h2>
          <p className="max-w-xl text-lg text-brand-50">Không cần đăng ký. CV của khách không được lưu lại.</p>
          <Link href="/analyze"
            className={`press group inline-flex min-h-14 items-center gap-2 rounded-full bg-white px-8 text-base font-bold text-brand-800 shadow-xl shadow-brand-950/20 hover:-translate-y-1 hover:bg-brand-50 hover:shadow-2xl ${heroRing}`}>
            Phân tích CV ngay <ArrowRight className="h-5 w-5 transition-transform duration-300 group-hover:translate-x-1" aria-hidden />
          </Link>
        </div>
      </section>
    </main>
  );
}
