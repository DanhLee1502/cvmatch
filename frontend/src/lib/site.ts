/** Thông tin người vận hành trang — đặt bằng biến môi trường lúc build (Vercel → Settings → Environment Variables,
 *  rồi Redeploy). Để trống thì các trang hiển thị cách viết chung, không lộ thông tin cá nhân. */

/** Tên hiển thị của người làm dự án, vd "Lê Văn A" hoặc biệt danh. */
export const OWNER_NAME = process.env.NEXT_PUBLIC_OWNER_NAME?.trim() ?? "";
/** Vai trò, vd "Sinh viên năm 3 ngành CNTT". */
export const OWNER_ROLE = process.env.NEXT_PUBLIC_OWNER_ROLE?.trim() || "Sinh viên";
/** Email riêng cho dự án (không dùng email cá nhân chính) — nhận thắc mắc, yêu cầu về dữ liệu. */
export const CONTACT_EMAIL = process.env.NEXT_PUBLIC_CONTACT_EMAIL?.trim() || "cvmatch.contact@gmail.com";
/** Link mã nguồn công khai (để trống nếu repo private). */
export const GITHUB_URL = process.env.NEXT_PUBLIC_GITHUB_URL?.trim() ?? "";

/** "Lê Văn A (Sinh viên…)" / "Lê Văn A" / "" */
export function ownerLabel(): string {
  if (!OWNER_NAME) return "";
  return OWNER_ROLE ? `${OWNER_NAME} (${OWNER_ROLE})` : OWNER_NAME;
}
