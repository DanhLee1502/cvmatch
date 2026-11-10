/** Chuyển CV/JD từ trang kết quả sang trang công cụ (sessionStorage, chỉ trong tab hiện tại, đọc xong xoá). */

export type ToolId = "cover-letter" | "interview" | "mock-interview" | "compare" | "translate";

export interface Handoff {
  cvText: string;
  jdText: string;
  tool: ToolId;
}

const KEY = "cvmatch:handoff";

export function saveHandoff(h: Handoff) {
  try {
    sessionStorage.setItem(KEY, JSON.stringify(h));
  } catch {
    /* trình duyệt chặn lưu trữ — trang công cụ sẽ bắt đầu trống */
  }
}

export function takeHandoff(): Handoff | null {
  try {
    const raw = sessionStorage.getItem(KEY);
    sessionStorage.removeItem(KEY);
    return raw ? (JSON.parse(raw) as Handoff) : null;
  } catch {
    return null;
  }
}
