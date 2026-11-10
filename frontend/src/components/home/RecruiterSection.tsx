"use client";

import { ArrowRight, EyeOff, FileStack, FileText, Scale } from "lucide-react";
import Image from "next/image";
import Link from "next/link";

import interviewPhoto from "../../../public/images/recruiter-interview.jpg";
import reviewPhoto from "../../../public/images/recruiter-review.jpg";
import { usePlace } from "./usePlace";

const POINTS = [
  { icon: FileStack, text: "Xếp hạng tới 30 CV cho một vị trí — PDF, DOCX hoặc ảnh chụp" },
  { icon: EyeOff, text: "Họ tên, số điện thoại, giới tính… được ẩn trước khi chấm để giảm thiên kiến" },
  { icon: FileText, text: "Mỗi CV có điểm, điểm mạnh, chỗ còn thiếu; xuất báo cáo để chia sẻ với hội đồng" },
  { icon: Scale, text: "Chỉ để tham khảo — CVMatch không tự loại ứng viên, quyết định luôn thuộc về con người" },
];

const ring = "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-white focus-visible:ring-offset-2 focus-visible:ring-offset-brand-800";
const ease = "transition duration-700 ease-[var(--ease-out-soft)]";

/** "Dành cho nhà tuyển dụng": cùng kiểu với phần chức năng. Khi cuộn tới (cả xuống lẫn lên): chữ trượt lên, từng ý
 *  hiện lần lượt, ảnh lớn hiện dần, ảnh nhỏ trượt vào từ trái, thẻ xếp hạng bật ra sau cùng. */
export function RecruiterSection() {
  const { ref, place } = usePlace<HTMLDivElement>("-10% 0px -15% 0px");
  const on = place === "in";
  const off = place === "above" ? "-translate-y-10 opacity-0" : "translate-y-10 opacity-0";

  return (
    <section aria-labelledby="recruiter-title" className="bg-brand-800 text-white">
      <div aria-hidden className="mx-auto max-w-7xl px-4 lg:px-8"><div className="border-t border-white/15" /></div>
      <div ref={ref} className="mx-auto grid max-w-7xl items-center gap-14 px-4 py-20 sm:py-24 lg:grid-cols-[1fr_1.1fr] lg:gap-16 lg:px-8">
        <div className={`${ease} ${on ? "" : off}`}>
          <p className="text-sm font-bold uppercase tracking-widest text-brand-200">Dành cho nhà tuyển dụng</p>
          <h2 id="recruiter-title" className="mt-2 text-3xl font-extrabold tracking-tight sm:text-4xl">
            Sàng lọc hồ sơ nhanh hơn, công bằng hơn
          </h2>
          <p className="mt-4 text-lg leading-relaxed text-brand-100">
            Tải lên nhiều CV cho cùng một JD. CVMatch chấm tất cả theo cùng tiêu chí và giải thích vì sao, để đội tuyển dụng
            dành thời gian cho những hồ sơ đáng xem nhất.
          </p>
          <ul className="mt-7 space-y-4">
            {POINTS.map(({ icon: Icon, text }, i) => (
              <li key={text} style={{ transitionDelay: on ? `${150 + i * 90}ms` : "0ms" }}
                className={`flex items-start gap-3 text-brand-50 ${ease} ${on ? "" : "translate-x-4 opacity-0"}`}>
                <span className="grid h-9 w-9 shrink-0 place-items-center rounded-xl bg-white/10 text-brand-200 ring-1 ring-white/15">
                  <Icon className="h-5 w-5" aria-hidden />
                </span>
                <span className="pt-1.5 leading-relaxed">{text}</span>
              </li>
            ))}
          </ul>
          <Link href="/recruiter"
            className={`press group mt-9 inline-flex min-h-14 items-center gap-2 rounded-full bg-white px-8 text-base font-bold text-brand-900 shadow-xl shadow-black/20 hover:-translate-y-1 hover:bg-brand-50 ${ring}`}>
            Xếp hạng CV <ArrowRight className="h-5 w-5 transition-transform duration-300 group-hover:translate-x-1" aria-hidden />
          </Link>
        </div>

        {/* Hai ảnh chồng nhau, giữ màu sáng tự nhiên */}
        <div className="relative pb-10 sm:pb-14 lg:pb-0">
          <figure className={`relative aspect-[4/3] overflow-hidden rounded-3xl shadow-2xl shadow-black/30 ring-1 ring-white/10 ${ease} delay-100 ${
            on ? "" : "scale-95 opacity-0"}`}>
            <Image src={interviewPhoto} alt="Nhà tuyển dụng phỏng vấn ứng viên và xem CV trong văn phòng" fill placeholder="blur"
              sizes="(min-width: 1024px) 40rem, 100vw" className="object-cover brightness-[1.06]" />
          </figure>
          <figure className={`absolute -bottom-2 left-4 hidden aspect-[16/10] w-[52%] overflow-hidden rounded-2xl shadow-2xl shadow-black/40 ring-4 ring-brand-800 sm:block lg:-bottom-12 lg:-left-10 ${ease} delay-300 ${
            on ? "" : "-translate-x-8 translate-y-6 opacity-0"}`}>
            <Image src={reviewPhoto} alt="Hai đồng nghiệp cùng xem hồ sơ ứng viên" fill placeholder="blur"
              sizes="(min-width: 1024px) 20rem, 50vw" className="object-cover brightness-[1.06]" />
          </figure>
          <div aria-hidden className={`absolute -top-5 right-4 flex items-center gap-3 rounded-2xl bg-white px-4 py-3 text-slate-900 shadow-2xl shadow-black/30 lg:-right-6 ${ease} delay-500 ${
            on ? "" : "-translate-y-3 scale-90 opacity-0"}`}>
            <span className="grid h-9 w-9 place-items-center rounded-full bg-brand-700 text-sm font-extrabold text-white">1</span>
            <span className="text-left text-sm">
              <b className="block">Ứng viên #07 · 88 điểm</b>
              <span className="text-slate-600">Họ tên, SĐT đã ẩn</span>
            </span>
          </div>
        </div>
      </div>
    </section>
  );
}
