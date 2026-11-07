import type { NextConfig } from "next";

// Triển khai frontend trên Vercel, backend ở nơi khác (Render): /api/* được chuyển tiếp phía máy chủ sang
// BACKEND_URL = https://<backend>/<PROXY_PATH_SECRET> (biến môi trường lúc build, không gửi tới trình duyệt).
// Trình duyệt chỉ thấy một tên miền → cookie đăng nhập hoạt động bình thường. Không đặt = không chuyển tiếp
// (dev gọi thẳng :8000; Docker/Caddy tự chuyển /api).
const backendUrl = process.env.BACKEND_URL?.replace(/\/+$/, "");

const nextConfig: NextConfig = {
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
