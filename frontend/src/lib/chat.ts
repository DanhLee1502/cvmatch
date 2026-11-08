/** Mục 4 — gọi chatbot dạng stream (Server-Sent Events qua POST, tự đọc luồng vì EventSource chỉ hỗ trợ GET). */

import { ApiError } from "@/lib/api";
import { consentHeaders, setConsent } from "@/lib/consent";
import type { AnalysisResult } from "@/types/analysis";

// Bản build production mặc định gọi API cùng tên miền (/api/... qua Caddy); dev gọi thẳng backend :8000
const API_URL = process.env.NEXT_PUBLIC_API_URL ?? (process.env.NODE_ENV === "production" ? "" : "http://localhost:8000");

export interface ChatTurn {
  role: "user" | "assistant";
  content: string;
}

export interface ChatBody {
  message: string;
  history: ChatTurn[];
  analysis_id?: number | null;
  context?: { cv_text: string; jd_text: string; analysis: AnalysisResult | null } | null;
}

export type ChatEvent =
  | { type: "sources"; sources: string[]; has_context: boolean }
  | { type: "delta"; text: string }
  | { type: "done" }
  | { type: "error"; message: string };

/** Gửi câu hỏi, gọi onEvent cho từng sự kiện. Lỗi HTTP (429, 401…) ném ApiError với thông báo tiếng Việt. */
export async function streamChat(body: ChatBody, onEvent: (e: ChatEvent) => void, signal?: AbortSignal): Promise<void> {
  let res: Response;
  try {
    res = await fetch(`${API_URL}/api/chat`, {
      method: "POST",
      credentials: "include",
      headers: { "Content-Type": "application/json", ...consentHeaders() },
      body: JSON.stringify(body),
      signal,
    });
  } catch (e) {
    if ((e as Error).name === "AbortError") return;
    throw new ApiError("Không kết nối được máy chủ. Hãy kiểm tra backend đã chạy chưa.", 0);
  }
  if (!res.ok || !res.body) {
    let message = `Lỗi ${res.status}`;
    try {
      const data = await res.json();
      if (typeof data.detail === "string") message = data.detail;
    } catch {
      /* body không phải JSON */
    }
    if (res.status === 428) setConsent(false);
    throw new ApiError(message, res.status);
  }

  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  try {
    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      let sep: number;
      while ((sep = buffer.indexOf("\n\n")) >= 0) {
        const block = buffer.slice(0, sep);
        buffer = buffer.slice(sep + 2);
        for (const line of block.split("\n")) {
          if (line.startsWith("data: ")) onEvent(JSON.parse(line.slice(6)) as ChatEvent);
        }
      }
    }
  } catch (e) {
    if ((e as Error).name !== "AbortError") throw e;
  }
}
