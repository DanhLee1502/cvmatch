/** Backend chạy trên gói miễn phí của Render: không có truy cập khoảng 15 phút thì ngủ, lần gọi sau phải chờ máy khởi động.
 *  Lúc đó proxy (Vercel/Render) có thể giữ request rất lâu rồi trả 502/503/504. Vì vậy mọi lời gọi API đi qua
 *  ensureAwake(): chờ /health trả lời rồi mới gửi. Request ghi dữ liệu nhờ đó không bị gửi vào máy đang ngủ
 *  nên không cần gửi lại (tránh đăng ký / đổi mật khẩu hai lần). */

import { useSyncExternalStore } from "react";

// Bản build production mặc định gọi API cùng tên miền (/api/... qua Caddy hoặc rewrite của Vercel); dev gọi thẳng backend :8000
export const API_URL = process.env.NEXT_PUBLIC_API_URL ?? (process.env.NODE_ENV === "production" ? "" : "http://localhost:8000");

const FRESH_MS = 10 * 60_000; // vừa có phản hồi trong 10 phút → chắc chắn chưa ngủ (Render ngủ sau 15 phút)
const WAKE_DEADLINE_MS = 150_000;
const PROBE_TIMEOUT_MS = 20_000; // không chờ theo proxy tới khi nó báo lỗi; request đã tới nơi vẫn đánh thức được máy
const POLL_MS = 2_500;
const NOTICE_DELAY_MS = 2_000; // máy đang thức thì trả lời nhanh hơn mốc này → không hiện thông báo

let lastAlive = 0;
let pending: Promise<void> | null = null;
let waking = false;
const listeners = new Set<() => void>();

function setWaking(value: boolean) {
  waking = value;
  listeners.forEach((l) => l());
}

/** Vừa nhận được phản hồi thật từ backend. */
export function markAlive() {
  lastAlive = Date.now();
}

/** Vừa gặp lỗi kết nối / lỗi cổng: lần gọi sau phải kiểm tra lại. */
export function markSuspect() {
  lastAlive = 0;
}

async function probe(): Promise<boolean> {
  try {
    const res = await fetch(`${API_URL}/health`, { cache: "no-store", signal: AbortSignal.timeout(PROBE_TIMEOUT_MS) });
    if (!res.ok) return false;
    const body = await res.json();
    return body?.status === "ok";
  } catch {
    return false;
  }
}

async function wake(): Promise<void> {
  const notice = setTimeout(() => setWaking(true), NOTICE_DELAY_MS);
  const deadline = Date.now() + WAKE_DEADLINE_MS;
  try {
    while (Date.now() < deadline) {
      if (await probe()) {
        markAlive();
        return;
      }
      await new Promise((r) => setTimeout(r, POLL_MS));
    }
    // Hết giờ: để request thật chạy và báo lỗi như bình thường
  } finally {
    clearTimeout(notice);
    setWaking(false);
  }
}

/** Trả về khi backend đã sẵn sàng (hoặc đã chờ hết giờ). Nhiều lời gọi cùng lúc dùng chung một lần đánh thức. */
export function ensureAwake(signal?: AbortSignal | null): Promise<void> {
  if (Date.now() - lastAlive < FRESH_MS) return Promise.resolve();
  pending ??= wake().finally(() => { pending = null; });
  if (!signal) return pending;
  const shared = pending;
  return new Promise((resolve, reject) => {
    const onAbort = () => reject(new DOMException("Aborted", "AbortError"));
    if (signal.aborted) return onAbort();
    signal.addEventListener("abort", onAbort, { once: true });
    shared.then(resolve, reject).finally(() => signal.removeEventListener("abort", onAbort));
  });
}

/** Lỗi do proxy (máy đang ngủ / đang khởi động), khác với 502/503/504 do chính backend trả kèm JSON {detail}, vd AI quá tải. */
export async function isGatewayError(res: Response): Promise<boolean> {
  if (![502, 503, 504].includes(res.status)) return false;
  try {
    const body = await res.clone().json();
    return body?.detail === undefined;
  } catch {
    return true;
  }
}

function subscribe(listener: () => void) {
  listeners.add(listener);
  return () => { listeners.delete(listener); };
}

/** true khi đang chờ backend khởi động lâu hơn bình thường. */
export function useBackendWaking(): boolean {
  return useSyncExternalStore(subscribe, () => waking, () => false);
}
