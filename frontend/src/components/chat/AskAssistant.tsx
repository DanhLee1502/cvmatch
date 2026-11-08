"use client";

import { MessageCircle } from "lucide-react";

import { focusRing } from "@/components/ui";
import { ChatAttach, useChat, type ChatAttachment } from "@/lib/chat-context";

const QUICK = ["Vì sao CV của tôi được điểm như vậy?", "Tôi nên ưu tiên sửa gì trước?", "Tôi nên học kỹ năng còn thiếu nào trước?"];

/** Thẻ "Hỏi trợ lý về kết quả này" trên trang kết quả — đồng thời gắn ngữ cảnh cho khung chat. */
export function AskAssistant({ attachment }: { attachment: ChatAttachment }) {
  const { ask } = useChat();
  return (
    <section aria-labelledby="ask-title" className="rounded-3xl border border-brand-100 bg-white shadow-lg shadow-brand-900/5 p-5 sm:p-7">
      <ChatAttach attachment={attachment} />
      <h2 id="ask-title" className="mb-1 flex items-center gap-2 text-lg font-semibold text-slate-900">
        <MessageCircle className="h-5 w-5 text-brand-700" aria-hidden /> Hỏi trợ lý về kết quả này
      </h2>
      <p className="mb-3 text-sm text-slate-600">Trợ lý đã đọc CV, JD và kết quả chấm điểm của bạn.</p>
      <div className="flex flex-wrap gap-2">
        {QUICK.map((q) => (
          <button key={q} type="button" onClick={() => ask(q)}
            className={`min-h-11 rounded-xl border border-slate-200 bg-white px-3 text-left text-sm text-slate-700 transition hover:border-brand-200 hover:bg-brand-50 hover:text-brand-700 ${focusRing}`}>
            {q}
          </button>
        ))}
      </div>
    </section>
  );
}

export function attachmentFor(opts: { key: string; jobTitle: string; score: number; analysisId?: number | null;
  inline?: ChatAttachment["inline"] }): ChatAttachment {
  return {
    key: opts.key,
    label: `${opts.jobTitle || "Kết quả phân tích"} · ${Math.round(opts.score)} điểm`,
    analysisId: opts.analysisId ?? null,
    inline: opts.inline,
  };
}
