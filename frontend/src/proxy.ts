import { NextResponse, type NextRequest } from "next/server";

/** Vercel biết quốc gia của người dùng (header x-vercel-ip-country) nhưng KHÔNG chuyển header đó sang backend
 *  khi rewrite /api/* ra ngoài. Proxy chép mã quốc gia sang x-cvmatch-country cho thống kê truy cập ẩn danh.
 *  Luôn ghi đè (hoặc xoá) header này để trình duyệt không tự gửi giá trị giả. Chỉ chạy trên 2 route cần. */
export function proxy(request: NextRequest) {
  const headers = new Headers(request.headers);
  const country = (request.headers.get("x-vercel-ip-country") ?? "").trim().toUpperCase();
  if (/^[A-Z]{2}$/.test(country)) headers.set("x-cvmatch-country", country);
  else headers.delete("x-cvmatch-country");
  return NextResponse.next({ request: { headers } });
}

export const config = {
  matcher: ["/api/track", "/api/analyze", "/api/admin/client-ip"],
};
