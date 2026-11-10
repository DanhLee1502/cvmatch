import type { MetadataRoute } from "next";

import { ARTICLES } from "@/content/articles";
import { SITE_URL } from "@/lib/share";

/** /sitemap.xml cho Google: các trang công khai + bài cẩm nang. Không có trang tài khoản, kết quả, link chia sẻ. */
export default function sitemap(): MetadataRoute.Sitemap {
  const pages = ["", "/analyze", "/cv-builder", "/tools", "/recruiter", "/cam-nang", "/about", "/privacy", "/terms"];
  return [
    ...pages.map((p) => ({ url: `${SITE_URL}${p}`, changeFrequency: "weekly" as const, priority: p === "" ? 1 : 0.7 })),
    ...ARTICLES.map((a) => ({ url: `${SITE_URL}/cam-nang/${a.slug}`, lastModified: a.updated, changeFrequency: "monthly" as const, priority: 0.8 })),
  ];
}
