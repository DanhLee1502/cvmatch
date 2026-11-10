"use client";

import { ExternalLink, Search } from "lucide-react";
import { useId, useState } from "react";

import { focusRing } from "@/components/ui";

/** "Tìm việc phù hợp": mở trang tìm kiếm của các trang tuyển dụng với từ khoá có sẵn. CVMatch KHÔNG tự lấy (scrape)
 *  tin từ các trang này — vi phạm điều khoản của họ và hay hỏng — chỉ tạo link để người dùng tự xem trên trang gốc,
 *  rồi dán link JD vào CVMatch để chấm. */

/** "Data Analyst Thực tập" → "data-analyst-thuc-tap" (đường dẫn kiểu TopCV / VietnamWorks). */
export function toSlug(text: string): string {
  return text.normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/đ/gi, "d")
    .toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "").slice(0, 80);
}

export function jobSearchSites(query: string) {
  const q = encodeURIComponent(query.trim());
  const slug = toSlug(query);
  return [
    { name: "TopCV", url: `https://www.topcv.vn/tim-viec-lam-${slug}`, note: "Mọi ngành" },
    { name: "VietnamWorks", url: `https://www.vietnamworks.com/viec-lam?q=${slug}`, note: "Mọi ngành" },
    { name: "ITviec", url: `https://itviec.com/it-jobs?query=${q}`, note: "Ngành IT" },
    { name: "LinkedIn", url: `https://www.linkedin.com/jobs/search/?keywords=${q}&location=Vietnam`, note: "Cần đăng nhập" },
  ];
}

export function JobSearchLinks({ defaultQuery, compact = false }: { defaultQuery: string; compact?: boolean }) {
  const id = useId();
  const [query, setQuery] = useState(defaultQuery);
  const ready = query.trim().length >= 2;

  return (
    <section aria-labelledby={`${id}-title`}
      className={compact ? "space-y-3" : "rounded-3xl border border-brand-100 bg-white p-5 shadow-lg shadow-brand-900/5 sm:p-7"}>
      <div>
        <h2 id={`${id}-title`} className="flex items-center gap-2 text-lg font-semibold text-slate-900">
          <Search className="h-5 w-5 text-brand-700" aria-hidden /> Tìm việc phù hợp
        </h2>
        <p className="mt-1 text-sm text-slate-600">
          Mở kết quả tìm kiếm trên các trang tuyển dụng (tab mới). Thấy tin ưng ý thì dán link JD vào CVMatch để chấm
          độ phù hợp trước khi nộp.
        </p>
      </div>
      <div className="space-y-1">
        <label htmlFor={`${id}-q`} className="text-sm font-medium text-slate-700">Từ khoá tìm việc</label>
        <input id={`${id}-q`} value={query} maxLength={80} onChange={(e) => setQuery(e.target.value)}
          placeholder="Vd: Data Analyst thực tập"
          className="min-h-11 w-full rounded-xl border border-slate-300 bg-white px-3 text-base text-slate-900 focus:border-brand-600 focus:outline-none focus:ring-4 focus:ring-brand-100 sm:text-sm" />
      </div>
      <ul className="grid gap-2 sm:grid-cols-2">
        {jobSearchSites(query).map((s) => (
          <li key={s.name}>
            <a href={ready ? s.url : undefined} target="_blank" rel="noopener noreferrer" aria-disabled={!ready}
              className={`group flex min-h-12 items-center gap-3 rounded-xl border border-slate-200 px-3 py-2 transition ${
                ready ? "hover:border-brand-200 hover:bg-brand-50/50" : "pointer-events-none opacity-50"} ${focusRing}`}>
              <span className="min-w-0 flex-1">
                <span className="block font-semibold text-slate-900">{s.name}</span>
                <span className="block text-xs text-slate-500">{s.note}</span>
              </span>
              <ExternalLink className="h-4 w-4 shrink-0 text-slate-400 group-hover:text-brand-700" aria-hidden />
              <span className="sr-only">(mở tab mới)</span>
            </a>
          </li>
        ))}
      </ul>
    </section>
  );
}
