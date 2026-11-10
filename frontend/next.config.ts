import type { NextConfig } from "next";

// Triển khai frontend trên Vercel, backend ở nơi khác (Render): /api/* được chuyển tiếp phía máy chủ sang
// BACKEND_URL = https://<backend>/<PROXY_PATH_SECRET> (biến môi trường lúc build, không gửi tới trình duyệt).
// Trình duyệt chỉ thấy một tên miền → cookie đăng nhập hoạt động bình thường. Không đặt = không chuyển tiếp
// (dev gọi thẳng :8000; Docker/Caddy tự chuyển /api).
const backendUrl = process.env.BACKEND_URL?.replace(/\/+$/, "");

// Content-Security-Policy (không dùng nonce để giữ trang tĩnh / Partial Prerender — xem
// node_modules/next/dist/docs/01-app/02-guides/content-security-policy.md, mục "Without Nonces").
// Trang không tải script, font hay ảnh từ tên miền ngoài (font Be Vietnam Pro được next/font tự host).
const isDev = process.env.NODE_ENV === "development";
const apiOrigin = (() => {
  const url = process.env.NEXT_PUBLIC_API_URL ?? (isDev ? "http://localhost:8000" : "");
  try {
    return url ? new URL(url).origin : "";
  } catch {
    return "";
  }
})();
const csp = [
  "default-src 'self'",
  `script-src 'self' 'unsafe-inline'${isDev ? " 'unsafe-eval'" : ""}`,
  "style-src 'self' 'unsafe-inline'",
  `img-src 'self' blob: data:${apiOrigin ? ` ${apiOrigin}` : ""}`, // ảnh đại diện lấy từ /api/auth/avatar
  "font-src 'self'",
  "media-src 'self' blob:", // phát giọng đọc câu hỏi từ máy chủ + nghe/xem lại bản ghi phỏng vấn thử (URL blob:)
  `connect-src 'self'${apiOrigin ? ` ${apiOrigin}` : ""}${isDev ? " ws: wss:" : ""}`,
  "object-src 'none'",
  "base-uri 'self'",
  "form-action 'self'",
  "frame-ancestors 'none'",
].join("; ");

const securityHeaders = [
  { key: "Content-Security-Policy", value: csp },
  { key: "X-Content-Type-Options", value: "nosniff" },
  { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
  { key: "X-Frame-Options", value: "DENY" },
  // Micro/camera chỉ cho chính trang này (phỏng vấn thử bằng giọng nói); trang nhúng từ nơi khác vẫn bị chặn
  { key: "Permissions-Policy", value: "camera=(self), microphone=(self), geolocation=()" },
];

const nextConfig: NextConfig = {
  async headers() {
    return [{ source: "/(.*)", headers: securityHeaders }];
  },
  async rewrites() {
    if (!backendUrl) return [];
    return [
      { source: "/api/:path*", destination: `${backendUrl}/api/:path*` },
      { source: "/health", destination: `${backendUrl}/health` },
    ];
  },
  // Bản build tự chứa cho Docker (frontend/Dockerfile): .next/standalone/server.js
  output: "standalone",
  cacheComponents: true,
  partialPrefetching: true,
  // Bot đọc thẻ meta trong <head> (không chờ streaming): danh sách mặc định của Next + Zalo (rất phổ biến ở VN) để link
  // chia sẻ /chia-se/... hiện ảnh xem trước
  htmlLimitedBots: /[\w-]+-Google|Google-[\w-]+|Chrome-Lighthouse|Slurp|DuckDuckBot|baiduspider|yandex|sogou|bitlybot|tumblr|vkShare|quora link preview|redditbot|ia_archiver|Bingbot|BingPreview|applebot|facebookexternalhit|facebookcatalog|Twitterbot|LinkedInBot|Slackbot|Discordbot|WhatsApp|SkypeUriPreview|Yeti|googleweblight|Zalo|TelegramBot/i,
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
};

export default nextConfig;
