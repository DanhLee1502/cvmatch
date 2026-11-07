"use client";

/** Mục 4 — trạng thái chatbot dùng chung: mở/đóng và ngữ cảnh (kết quả phân tích đang xem). */

import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";

import type { AnalysisResult } from "@/types/analysis";

export interface ChatAttachment {
  key: string;                 // để nhận biết ngữ cảnh đã đổi
  label: string;               // vd "Junior Data Analyst · 78 điểm"
  analysisId?: number | null;  // đã lưu trong lịch sử → gửi id (backend tự tải, kiểm tra quyền)
  inline?: { cv_text: string; jd_text: string; analysis: AnalysisResult | null };
}

interface ChatState {
  open: boolean;
  setOpen: (v: boolean) => void;
  attachment: ChatAttachment | null;   // ngữ cảnh trang hiện tại đưa vào
  detached: boolean;                   // người dùng đã gỡ ngữ cảnh khỏi khung chat
  setAttachment: (a: ChatAttachment | null) => void;
  setDetached: (v: boolean) => void;
  ask: (question: string) => void;     // mở khung chat và gửi sẵn một câu hỏi
  pending: string | null;
  takePending: () => string | null;
}

const Ctx = createContext<ChatState | null>(null);

export function ChatProvider({ children }: { children: React.ReactNode }) {
  const [open, setOpen] = useState(false);
  const [attachment, setAttachmentState] = useState<ChatAttachment | null>(null);
  const [detached, setDetached] = useState(false);
  const [pending, setPending] = useState<string | null>(null);

  // ChatAttach chỉ gọi khi ngữ cảnh đổi (theo key) → ngữ cảnh mới luôn được gắn lại vào khung chat
  const setAttachment = useCallback((a: ChatAttachment | null) => {
    setAttachmentState(a);
    setDetached(false);
  }, []);
  const ask = useCallback((q: string) => { setPending(q); setOpen(true); }, []);
  const takePending = useCallback(() => {
    const q = pending;
    setPending(null);
    return q;
  }, [pending]);

  const value = useMemo(() => ({ open, setOpen, attachment, detached, setAttachment, setDetached, ask, pending, takePending }),
    [open, attachment, detached, setAttachment, ask, pending, takePending]);
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useChat(): ChatState {
  const c = useContext(Ctx);
  if (!c) throw new Error("useChat phải nằm trong <ChatProvider>");
  return c;
}

/** Đặt trong trang có kết quả phân tích: gắn ngữ cảnh cho chatbot khi trang mở, gỡ khi rời trang. */
export function ChatAttach({ attachment }: { attachment: ChatAttachment }) {
  const { setAttachment } = useChat();
  useEffect(() => {
    setAttachment(attachment);
    return () => setAttachment(null);
    // key đại diện cho ngữ cảnh; tránh gắn lại mỗi lần render vì object mới
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [attachment.key, setAttachment]);
  return null;
}
