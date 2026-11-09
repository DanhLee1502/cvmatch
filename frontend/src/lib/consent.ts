import { useSyncExternalStore } from "react";

/** Phiên bản Điều khoản + Chính sách quyền riêng tư. Đổi khi sửa nội dung hai trang (cùng CONSENT_VERSION
 *  trong backend/app/core/config.py) → mọi người được hỏi đồng ý lại. */
export const CONSENT_VERSION = "2026-11-09";
export const CONSENT_HEADER = "X-CVMatch-Consent";

const KEY = "cvmatch-consent";
const listeners = new Set<() => void>();

function read(): string | null {
  try {
    return localStorage.getItem(KEY);
  } catch {
    return null;
  }
}

function emit() {
  listeners.forEach((l) => l());
}

/** Lưu (hoặc rút lại) sự đồng ý trên trình duyệt này. Máy chủ ghi nhận thời điểm ở lần gửi CV đầu tiên. */
export function setConsent(agreed: boolean) {
  try {
    if (agreed) localStorage.setItem(KEY, CONSENT_VERSION);
    else localStorage.removeItem(KEY);
  } catch {
    /* trình duyệt chặn lưu trữ: vẫn dùng được trong phiên này qua biến tạm */
  }
  memory = agreed ? CONSENT_VERSION : null;
  emit();
}

let memory: string | null = null;

export function hasConsent(): boolean {
  return (read() ?? memory) === CONSENT_VERSION;
}

/** Header gửi kèm request gọi AI. Thiếu header → máy chủ trả 428. */
export function consentHeaders(): Record<string, string> {
  return hasConsent() ? { [CONSENT_HEADER]: CONSENT_VERSION } : {};
}

function subscribe(listener: () => void) {
  listeners.add(listener);
  const onStorage = (e: StorageEvent) => e.key === KEY && listener();
  window.addEventListener("storage", onStorage); // đồng bộ giữa các tab
  return () => {
    listeners.delete(listener);
    window.removeEventListener("storage", onStorage);
  };
}

/** true khi đã đồng ý phiên bản hiện hành. Trên server và lần hydrate đầu luôn là false. */
export function useConsent(): boolean {
  return useSyncExternalStore(subscribe, hasConsent, () => false);
}
