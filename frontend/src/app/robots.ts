import type { MetadataRoute } from "next";

import { SITE_URL } from "@/lib/share";

/** /robots.txt: cho máy tìm kiếm đọc trang công khai; chặn trang cá nhân, quản trị và API. Không chặn /chia-se/
 *  (bot xem trước link của Facebook/Zalo có thể tôn trọng robots.txt) — các trang đó tự đặt noindex. */
export default function robots(): MetadataRoute.Robots {
  return {
    rules: [{ userAgent: "*", allow: "/", disallow: ["/api/", "/account", "/admin", "/history", "/applications"] }],
    sitemap: `${SITE_URL}/sitemap.xml`,
  };
}
