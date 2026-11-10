"use client";

import { usePathname } from "next/navigation";
import { useEffect } from "react";

import { API_URL } from "@/lib/backend";

const ENTRY_KEY = "cvmatch-entry"; // đã ghi lượt vào web trong tab này chưa (nguồn truy cập chỉ tính 1 lần)
let lastSent = { path: "", at: 0 }; // chặn ghi trùng khi hiệu ứng chạy lại (React dev chạy 2 lần)

/** Ghi lượt xem trang ẩn danh cho thống kê quản trị: không cookie, không lưu IP (backend chỉ giữ mã băm theo ngày).
 *  Tôn trọng "Do Not Track" / Global Privacy Control. Gửi kiểu "bắn rồi quên": lỗi mạng không ảnh hưởng trang. */
export function PageViewTracker() {
  const pathname = usePathname();
  useEffect(() => {
    if (!pathname || pathname.startsWith("/admin")) return;
    const nav = navigator as Navigator & { globalPrivacyControl?: boolean };
    if (nav.doNotTrack === "1" || nav.globalPrivacyControl) return;

    const now = Date.now();
    if (lastSent.path === pathname && now - lastSent.at < 1500) return;
    lastSent = { path: pathname, at: now };

    // Nguồn truy cập chỉ tính ở lượt xem đầu tiên của tab (tải lại trang / chuyển trang không tính lại)
    let entry = false;
    try { entry = !sessionStorage.getItem(ENTRY_KEY); sessionStorage.setItem(ENTRY_KEY, "1"); } catch { entry = true; }
    let referrer = "";
    let utm = "";
    if (entry) {
      try {
        const ref = document.referrer ? new URL(document.referrer) : null;
        if (ref && ref.host !== location.host) referrer = ref.origin; // chỉ gửi tên miền, không gửi đường dẫn
      } catch { /* referrer lạ */ }
      utm = new URLSearchParams(location.search).get("utm_source") ?? "";
    }
    let tz = "";
    try { tz = Intl.DateTimeFormat().resolvedOptions().timeZone ?? ""; } catch { /* trình duyệt cũ */ }

    fetch(`${API_URL}/api/track`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ path: pathname, entry, referrer, utm_source: utm.slice(0, 100), tz, lang: (navigator.language || "").slice(0, 20) }),
      keepalive: true,
      credentials: "omit",
    }).catch(() => { /* bỏ qua */ });
  }, [pathname]);

  return null;
}
