import { ArrowRight, BookOpen, Clock } from "lucide-react";
import type { Metadata } from "next";
import Link from "next/link";

import { PageHero } from "@/components/PageHero";
import { ARTICLES } from "@/content/articles";

export const metadata: Metadata = {
  title: "Cẩm nang viết CV, tối ưu ATS và phỏng vấn — CVMatch",
  description: "Hướng dẫn viết CV cho sinh viên và fresher: CV chuẩn ATS, từ khoá theo ngành, cách đọc JD, trả lời phỏng vấn theo STAR.",
  alternates: { canonical: "/cam-nang" },
};

/** Danh sách bài cẩm nang (trang tĩnh, dựng lúc build). */
export default function ArticlesPage() {
  return (
    <PageHero width="md" eyebrow="Cẩm nang" icon={BookOpen}
      title={<>Cẩm nang <span className="text-gradient">xin việc</span></>}
      desc="Hướng dẫn ngắn gọn, thực tế cho sinh viên và fresher: viết CV, vượt vòng lọc tự động (ATS), đọc JD và phỏng vấn.">
      <ul className="space-y-4">
        {ARTICLES.map((a) => (
          <li key={a.slug}>
            <Link href={`/cam-nang/${a.slug}`}
              className="group block rounded-3xl border border-brand-100 bg-white p-5 shadow-lg shadow-brand-900/5 transition hover:-translate-y-0.5 hover:border-brand-200 hover:shadow-xl focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-600 focus-visible:ring-offset-2 sm:p-6">
              <h2 className="text-lg font-bold text-slate-900 group-hover:text-brand-800 sm:text-xl">{a.title}</h2>
              <p className="mt-2 text-slate-600">{a.description}</p>
              <p className="mt-3 flex items-center gap-4 text-sm text-slate-500">
                <span className="inline-flex items-center gap-1.5"><Clock className="h-4 w-4" aria-hidden /> {a.readMinutes} phút đọc</span>
                <span className="inline-flex items-center gap-1 font-semibold text-brand-700">
                  Đọc bài <ArrowRight className="h-4 w-4 transition-transform group-hover:translate-x-1" aria-hidden />
                </span>
              </p>
            </Link>
          </li>
        ))}
      </ul>
    </PageHero>
  );
}
