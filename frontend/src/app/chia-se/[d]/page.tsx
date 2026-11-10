import { ArrowRight, CircleCheck, FilePlus2, Info, ScanSearch } from "lucide-react";
import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";

import { decodeShare, scoreHex, type SharePayload } from "@/lib/share";

/** Trang người khác mở khi bấm link chia sẻ kết quả. Không gọi backend: dữ liệu nằm trong đường dẫn. */

type Props = { params: Promise<{ d: string }> };

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const p = decodeShare((await params).d);
  if (!p) return { title: "CVMatch — Đánh giá CV theo JD", robots: { index: false } };
  const title = `CV khớp ${p.s}/100 với vị trí ${p.t || "đang ứng tuyển"} — CVMatch`;
  const description = `${p.v ? `${p.v}. ` : ""}${p.r ? `Đáp ứng ${p.m}/${p.r} yêu cầu bắt buộc. ` : ""}`
    + "Thử chấm CV của bạn theo JD miễn phí với CVMatch.";
  // Mỗi đường dẫn chia sẻ là một trang riêng → không cho máy tìm kiếm lập chỉ mục (tránh hàng nghìn trang na ná nhau)
  return { title, description, robots: { index: false, follow: true }, openGraph: { title, description, type: "website" } };
}

export default function SharePage({ params }: Props) {
  return (
    <main className="bg-sky-mesh flex flex-1 items-center justify-center px-4 py-12 sm:py-16">
      <Suspense fallback={<div className="h-96 w-full max-w-xl animate-pulse rounded-3xl bg-white/70" aria-busy="true" aria-label="Đang tải" />}>
        {params.then(({ d }) => <ShareCard p={decodeShare(d)} />)}
      </Suspense>
    </main>
  );
}

function ShareCard({ p }: { p: SharePayload | null }) {
  const cta = (
    <div className="flex flex-col gap-3">
      <Link href="/analyze"
        className="press group inline-flex min-h-12 flex-1 items-center justify-center gap-2 rounded-full bg-cta px-6 font-bold text-brand-950 shadow-lg shadow-brand-400/30 hover:-translate-y-0.5 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-600 focus-visible:ring-offset-2">
        <ScanSearch className="h-5 w-5" aria-hidden /> Chấm CV của bạn theo JD — miễn phí
        <ArrowRight className="h-4 w-4 transition-transform group-hover:translate-x-1" aria-hidden />
      </Link>
      <Link href="/cv-builder"
        className="inline-flex min-h-12 items-center justify-center gap-2 rounded-full border-2 border-brand-200 bg-white px-6 font-semibold text-brand-800 hover:bg-brand-50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-600 focus-visible:ring-offset-2">
        <FilePlus2 className="h-5 w-5" aria-hidden /> Chưa có CV? Tạo CV
      </Link>
    </div>
  );

  if (!p) {
    return (
      <section className="w-full max-w-xl space-y-5 rounded-3xl border border-brand-100 bg-white p-7 text-center shadow-xl shadow-brand-900/10">
        <h1 className="text-2xl font-extrabold text-brand-950">Đường dẫn chia sẻ không hợp lệ</h1>
        <p className="text-slate-600">Có thể đường dẫn bị cắt khi sao chép. Bạn vẫn có thể tự chấm CV của mình theo JD.</p>
        {cta}
      </section>
    );
  }

  const color = scoreHex(p.s);
  const r = 52;
  const c = 2 * Math.PI * r;
  return (
    <section aria-labelledby="share-title" className="animate-fade-up w-full max-w-xl space-y-6 rounded-3xl border border-brand-100 bg-white p-6 shadow-xl shadow-brand-900/10 sm:p-8">
      <div className="flex flex-col items-center gap-4 text-center sm:flex-row sm:items-center sm:gap-6 sm:text-left">
        <span className="relative grid h-32 w-32 shrink-0 place-items-center">
          <svg viewBox="0 0 120 120" className="absolute inset-0 h-full w-full" aria-hidden>
            <circle cx="60" cy="60" r={r} fill="none" stroke="#e0f2fe" strokeWidth="12" />
            <circle cx="60" cy="60" r={r} fill="none" stroke={color} strokeWidth="12" strokeLinecap="round"
              strokeDasharray={`${(c * p.s) / 100} ${c}`} transform="rotate(-90 60 60)" />
          </svg>
          <span className="flex flex-col items-center leading-none">
            <b className="text-4xl font-extrabold" style={{ color }}>{p.s}</b>
            <span className="mt-1 text-sm font-semibold text-slate-500">/100</span>
          </span>
        </span>
        <div className="min-w-0">
          <p className="text-sm font-semibold text-slate-600">CV khớp với vị trí</p>
          <h1 id="share-title" className="mt-1 text-2xl font-extrabold leading-tight text-brand-950">{p.t || "(chưa rõ vị trí)"}</h1>
          {p.v && <p className="mt-1 font-bold" style={{ color }}>{p.v}</p>}
        </div>
      </div>

      {(p.r > 0 || p.k.length > 0) && (
        <div className="space-y-3 rounded-2xl bg-brand-50/60 p-4">
          {p.r > 0 && (
            <p className="flex items-start gap-2 font-medium text-slate-800">
              <CircleCheck className="mt-0.5 h-5 w-5 shrink-0 text-success-700" aria-hidden />
              <span>Đáp ứng <b>{p.m}/{p.r}</b> yêu cầu bắt buộc của JD</span>
            </p>
          )}
          {p.k.length > 0 && (
            <ul className="flex flex-wrap gap-2" aria-label="Kỹ năng đã đáp ứng">
              {p.k.map((k) => <li key={k} className="rounded-full bg-success-50 px-3 py-1 text-sm font-semibold text-success-700 ring-1 ring-success-200">{k}</li>)}
            </ul>
          )}
        </div>
      )}

      <p className="flex items-start gap-2 text-sm text-slate-600">
        <Info className="mt-0.5 h-4 w-4 shrink-0 text-brand-700" aria-hidden />
        Kết quả do người dùng chia sẻ, chấm bằng AI của CVMatch theo một mô tả công việc cụ thể. Không kèm nội dung CV hay thông tin cá nhân.
      </p>
      {cta}
    </section>
  );
}
