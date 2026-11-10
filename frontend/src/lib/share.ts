/** "Chia sẻ kết quả": tóm tắt điểm (KHÔNG có tên, liên hệ hay nội dung CV) được đóng gói ngay trong đường dẫn
 *  /chia-se/<mã>. Không lưu gì trên máy chủ: trang chia sẻ và ảnh xem trước (Facebook, Zalo…) dựng thẳng từ đường dẫn.
 *  Người xem chỉ thấy đúng những gì người chia sẻ đã thấy trước khi bấm chia sẻ. Ai cũng có thể tự tạo đường dẫn với
 *  điểm tuỳ ý → trang ghi rõ "kết quả do người dùng chia sẻ". Dùng được cả ở server (trang, ảnh) lẫn trình duyệt. */

export interface SharePayload {
  t: string;      // vị trí (job title)
  s: number;      // điểm 0–100
  v: string;      // mức độ ("Khá phù hợp"…)
  m: number;      // số yêu cầu bắt buộc đáp ứng
  r: number;      // tổng số yêu cầu bắt buộc
  k: string[];    // tối đa 4 kỹ năng đã đáp ứng
}

const MAX = { t: 80, v: 40, k: 4, kLen: 30 };

const clean = (s: unknown, max: number) =>
  typeof s === "string" ? s.replace(/[\u0000-\u001f\u007f<>]/g, " ").replace(/\s+/g, " ").trim().slice(0, max) : "";
const int = (n: unknown, lo: number, hi: number) =>
  typeof n === "number" && Number.isFinite(n) ? Math.min(hi, Math.max(lo, Math.round(n))) : lo;

export function normalizePayload(p: Partial<SharePayload>): SharePayload {
  const r = int(p.r, 0, 99);
  return {
    t: clean(p.t, MAX.t),
    s: int(p.s, 0, 100),
    v: clean(p.v, MAX.v),
    m: Math.min(int(p.m, 0, 99), r),
    r,
    k: (Array.isArray(p.k) ? p.k : []).map((x) => clean(x, MAX.kLen)).filter(Boolean).slice(0, MAX.k),
  };
}

function toBase64Url(bytes: Uint8Array): string {
  let bin = "";
  bytes.forEach((b) => { bin += String.fromCharCode(b); });
  return btoa(bin).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

function fromBase64Url(s: string): Uint8Array {
  const b64 = s.replace(/-/g, "+").replace(/_/g, "/") + "===".slice((s.length + 3) % 4);
  const bin = atob(b64);
  return Uint8Array.from(bin, (c) => c.charCodeAt(0));
}

export function encodeShare(p: Partial<SharePayload>): string {
  return toBase64Url(new TextEncoder().encode(JSON.stringify(normalizePayload(p))));
}

/** Mã hỏng / quá dài / sai kiểu → null (trang hiện "đường dẫn không hợp lệ"). */
export function decodeShare(code: string): SharePayload | null {
  if (!code || code.length > 1200 || !/^[A-Za-z0-9_-]+$/.test(code)) return null;
  try {
    const raw = JSON.parse(new TextDecoder().decode(fromBase64Url(code)));
    if (!raw || typeof raw !== "object") return null;
    const p = normalizePayload(raw as Partial<SharePayload>);
    return p.t || p.v ? p : null;
  } catch {
    return null;
  }
}

export const SITE_URL = (process.env.NEXT_PUBLIC_SITE_URL ?? "https://cvmatchvn.vercel.app").replace(/\/+$/, "");

export function shareUrl(p: Partial<SharePayload>): string {
  return `${SITE_URL}/chia-se/${encodeShare(p)}`;
}

/** Màu theo mức điểm (giá trị hex cho ảnh xem trước — ảnh không dùng được class Tailwind). */
export function scoreHex(score: number): string {
  if (score >= 80) return "#047857";
  if (score >= 65) return "#0369a1";
  if (score >= 50) return "#b45309";
  return "#be123c";
}
