import { ArrowLeft, ArrowRight, Clock, FilePlus2, ScanSearch } from "lucide-react";
import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";

import { ArticleMarkdown } from "@/components/articles/ArticleMarkdown";
import { ARTICLES, getArticle } from "@/content/articles";
import { SITE_URL } from "@/lib/share";

/** Một bài cẩm nang — dựng tĩnh lúc build (generateStaticParams), có metadata + dữ liệu cấu trúc Article cho Google. */

type Props = { params: Promise<{ slug: string }> };

export function generateStaticParams() {
  return ARTICLES.map((a) => ({ slug: a.slug }));
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const a = getArticle((await params).slug);
  // Cache Components không có dynamicParams=false nên đường dẫn lạ vẫn trả 200 (nội dung "không tìm thấy") → chặn lập chỉ mục
  if (!a) return { title: "Không tìm thấy bài viết — CVMatch", robots: { index: false, follow: true } };
  return {
    title: `${a.title} — CVMatch`,
    description: a.description,
    keywords: a.keywords,
    alternates: { canonical: `/cam-nang/${a.slug}` },
    openGraph: { title: a.title, description: a.description, type: "article", publishedTime: a.published, modifiedTime: a.updated },
  };
}

const fmt = (iso: string) => iso.split("-").reverse().join("/");

export default async function ArticlePage({ params }: Props) {
  const a = getArticle((await params).slug);
  if (!a) notFound();
  const others = ARTICLES.filter((x) => x.slug !== a.slug).slice(0, 3);
  const jsonLd = {
    "@context": "https://schema.org",
    "@type": "Article",
    headline: a.title,
    description: a.description,
    datePublished: a.published,
    dateModified: a.updated,
    inLanguage: "vi",
    mainEntityOfPage: `${SITE_URL}/cam-nang/${a.slug}`,
    author: { "@type": "Organization", name: "CVMatch" },
    publisher: { "@type": "Organization", name: "CVMatch" },
  };

  return (
    <main className="flex-1 px-4 py-10 sm:py-14">
      {/* Dữ liệu cấu trúc (không phải mã chạy); thoát "<" để nội dung không đóng được thẻ script */}
      <script type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: JSON.stringify(jsonLd).replace(/</g, "\\u003c") }} />
      <article className="mx-auto max-w-3xl">
        <Link href="/cam-nang" className="inline-flex min-h-11 items-center gap-1.5 rounded text-sm font-semibold text-brand-700 hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-600">
          <ArrowLeft className="h-4 w-4" aria-hidden /> Cẩm nang
        </Link>
        <h1 className="mt-3 text-3xl font-extrabold leading-tight tracking-tight text-brand-950 sm:text-4xl">{a.title}</h1>
        <p className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-1 text-sm text-slate-500">
          <span className="inline-flex items-center gap-1.5"><Clock className="h-4 w-4" aria-hidden /> {a.readMinutes} phút đọc</span>
          <span>Cập nhật {fmt(a.updated)}</span>
        </p>
        <div className="mt-6 rounded-3xl border border-brand-100 bg-white p-6 shadow-lg shadow-brand-900/5 sm:p-9">
          <ArticleMarkdown body={a.body} />
        </div>

        <aside aria-label="Thử ngay" className="mt-8 flex flex-col gap-4 rounded-3xl bg-sky-hero p-6 text-white shadow-xl sm:flex-row sm:items-center sm:p-7">
          <div className="min-w-0 flex-1">
            <p className="text-lg font-bold">Áp dụng ngay cho CV của bạn</p>
            <p className="mt-1 text-brand-50">Chấm độ phù hợp với JD trong khoảng 30 giây — miễn phí, không cần đăng ký.</p>
          </div>
          <div className="flex flex-wrap gap-2">
            <Link href="/analyze" className="inline-flex min-h-12 items-center gap-2 rounded-full bg-white px-5 font-bold text-brand-800 hover:bg-brand-50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-white focus-visible:ring-offset-2 focus-visible:ring-offset-brand-700">
              <ScanSearch className="h-5 w-5" aria-hidden /> Chấm CV
            </Link>
            <Link href="/cv-builder" className="inline-flex min-h-12 items-center gap-2 rounded-full border-2 border-white/70 px-5 font-bold text-white hover:bg-white/15 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-white focus-visible:ring-offset-2 focus-visible:ring-offset-brand-700">
              <FilePlus2 className="h-5 w-5" aria-hidden /> Tạo CV
            </Link>
          </div>
        </aside>

        <nav aria-label="Bài viết khác" className="mt-10">
          <h2 className="mb-3 text-lg font-bold text-slate-900">Đọc thêm</h2>
          <ul className="space-y-2">
            {others.map((o) => (
              <li key={o.slug}>
                <Link href={`/cam-nang/${o.slug}`} className="group inline-flex min-h-11 items-center gap-2 rounded font-medium text-brand-800 hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-600">
                  <ArrowRight className="h-4 w-4 shrink-0 transition-transform group-hover:translate-x-1" aria-hidden /> {o.title}
                </Link>
              </li>
            ))}
          </ul>
        </nav>
      </article>
    </main>
  );
}
