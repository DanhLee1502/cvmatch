"use client";

import { BookOpen, FileSearch, RotateCcw, SendHorizontal, Square, X } from "lucide-react";
import { useCallback, useEffect, useId, useRef, useState } from "react";

import { AssistantMark } from "@/components/chat/AssistantMark";
import { ConsentCheckbox } from "@/components/consent/ConsentGate";
import { focusRing } from "@/components/ui";
import { useConsent } from "@/lib/consent";
import { streamChat, type ChatTurn } from "@/lib/chat";
import { useChat } from "@/lib/chat-context";
import { ChatMarkdown } from "./ChatMarkdown";

interface Msg {
  id: number;
  role: "user" | "assistant";
  content: string;
  sources?: string[];
  error?: string;
  streaming?: boolean;
}

const GENERAL_QUESTIONS = [
  "Sinh viên chưa có kinh nghiệm nên viết CV thế nào?",
  "CV 2 cột có bị ATS đọc sai không?",
  "Cách trả lời câu hỏi phỏng vấn theo STAR?",
  "Khi được hỏi lương mong muốn nên trả lời sao?",
];
const CONTEXT_QUESTIONS = [
  "Vì sao CV của tôi được điểm như vậy?",
  "Tôi nên ưu tiên sửa gì trước?",
  "Tôi nên học kỹ năng còn thiếu nào trước?",
  "Viết lại phần tóm tắt CV cho hợp JD này",
];

let nextId = 1;

/** Mục 4 — "Cú trợ lý" (trợ lý AI của CVMatch): nút nổi góc dưới phải, trả lời dạng chữ chạy dần, biết kết quả phân tích đang xem. */
export function ChatWidget() {
  const { open, setOpen, attachment, detached, setDetached, takePending, pending } = useChat();
  const [messages, setMessages] = useState<Msg[]>([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const abortRef = useRef<AbortController | null>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);
  const launcherRef = useRef<HTMLButtonElement>(null);
  const listRef = useRef<HTMLDivElement>(null);
  const titleId = useId();
  const withContext = !!attachment && !detached;

  const [closing, setClosing] = useState(false);
  const close = useCallback(() => {
    setClosing(true);
    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    window.setTimeout(() => {
      setClosing(false);
      setOpen(false);
      requestAnimationFrame(() => launcherRef.current?.focus());
    }, reduce ? 0 : 170);
  }, [setOpen]);

  // Mở → đưa con trỏ vào ô nhập; Esc → đóng
  useEffect(() => {
    if (!open) return;
    inputRef.current?.focus();
    const onKey = (e: KeyboardEvent) => { if (e.key === "Escape") close(); };
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [open, close]);

  // Tự cuộn xuống tin mới nhất
  useEffect(() => {
    listRef.current?.scrollTo({ top: listRef.current.scrollHeight, behavior: "smooth" });
  }, [messages]);

  const agreed = useConsent();

  const send = useCallback(async (text: string) => {
    const question = text.trim();
    if (!question || busy || !agreed) return;
    const history: ChatTurn[] = messages.filter((m) => !m.error && m.content).map((m) => ({ role: m.role, content: m.content }));
    const userMsg: Msg = { id: nextId++, role: "user", content: question };
    const botId = nextId++;
    setMessages((ms) => [...ms, userMsg, { id: botId, role: "assistant", content: "", streaming: true }]);
    setInput("");
    setBusy(true);
    const update = (fn: (m: Msg) => Msg) => setMessages((ms) => ms.map((m) => (m.id === botId ? fn(m) : m)));
    const controller = new AbortController();
    abortRef.current = controller;
    try {
      await streamChat(
        {
          message: question,
          history,
          analysis_id: withContext ? attachment?.analysisId ?? null : null,
          context: withContext && !attachment?.analysisId ? attachment?.inline ?? null : null,
        },
        (e) => {
          if (e.type === "sources") update((m) => ({ ...m, sources: e.sources }));
          else if (e.type === "delta") update((m) => ({ ...m, content: m.content + e.text }));
          else if (e.type === "error") update((m) => ({ ...m, error: e.message }));
        },
        controller.signal,
      );
    } catch (err) {
      update((m) => ({ ...m, error: err instanceof Error ? err.message : "Có lỗi xảy ra." }));
    } finally {
      update((m) => ({ ...m, streaming: false }));
      setBusy(false);
      abortRef.current = null;
    }
  }, [busy, messages, withContext, attachment, agreed]);

  // Câu hỏi gửi sẵn từ nơi khác (vd nút "Hỏi trợ lý" trên trang kết quả)
  useEffect(() => {
    if (!open || !pending || busy || !agreed) return; // câu hỏi gửi sẵn chờ người dùng đồng ý
    const q = takePending();
    if (q) void send(q);
  }, [open, pending, busy, agreed, takePending, send]);

  function retry(botId: number) {
    const idx = messages.findIndex((m) => m.id === botId);
    const question = messages[idx - 1]?.content;
    if (!question) return;
    setMessages((ms) => ms.filter((_, i) => i !== idx && i !== idx - 1));
    void send(question);
  }

  const suggestions = withContext ? CONTEXT_QUESTIONS : GENERAL_QUESTIONS;

  return (
    <>
      {!open && (
        <button ref={launcherRef} type="button" onClick={() => setOpen(true)} aria-label="Mở Cú trợ lý" aria-haspopup="dialog"
          className={`press group animate-launcher-in fixed bottom-4 right-4 z-50 flex h-14 w-14 items-center justify-center gap-2 rounded-full bg-cta font-semibold text-brand-950 shadow-lg shadow-brand-500/30 hover:-translate-y-1 hover:shadow-xl hover:shadow-brand-500/40 hover:brightness-105 sm:bottom-6 sm:right-6 sm:w-auto sm:pl-2 sm:pr-5 ${focusRing}`}>
          <span aria-hidden className="animate-ping-soft pointer-events-none absolute inset-0 rounded-full bg-brand-400" />
          <AssistantMark className="relative h-11 w-11 drop-shadow-sm transition-transform duration-300 ease-[var(--ease-spring)] group-hover:-rotate-12 group-hover:scale-110" />
          <span className="relative hidden sm:inline">Hỏi Cú trợ lý</span>
        </button>
      )}

      {open && (
        <div role="dialog" aria-labelledby={titleId}
          className={`fixed inset-0 z-50 flex origin-bottom-right flex-col bg-white sm:inset-auto sm:bottom-6 sm:right-6 sm:h-[min(42.5rem,calc(100vh-6rem))] sm:w-[26.25rem] sm:overflow-hidden sm:rounded-3xl sm:border sm:border-brand-100 sm:shadow-2xl sm:shadow-brand-900/20 ${
            closing ? "animate-pop-out" : "animate-pop-in"}`}>
          <header className="flex items-center gap-3 border-b border-brand-100 bg-gradient-to-r from-brand-50 to-white px-4 py-3">
            <AssistantMark className="h-10 w-10" />
            <div className="min-w-0 flex-1">
              <h2 id={titleId} className="font-semibold text-slate-900">Cú trợ lý</h2>
              <p className="truncate text-xs text-slate-500">Hỏi về CV, JD, phỏng vấn, việc làm</p>
            </div>
            {messages.length > 0 && (
              <button type="button" onClick={() => { abortRef.current?.abort(); setMessages([]); }} aria-label="Cuộc trò chuyện mới"
                className={`press group flex h-11 w-11 items-center justify-center rounded-xl text-slate-500 hover:bg-white hover:text-slate-800 ${focusRing}`}>
                <RotateCcw className="h-5 w-5 transition-transform duration-500 ease-[var(--ease-out-soft)] group-hover:-rotate-180" aria-hidden />
              </button>
            )}
            <button type="button" onClick={close} aria-label="Đóng Cú trợ lý"
              className={`press group flex h-11 w-11 items-center justify-center rounded-xl text-slate-500 hover:bg-white hover:text-slate-800 ${focusRing}`}>
              <X className="h-5 w-5 transition-transform duration-300 ease-[var(--ease-out-soft)] group-hover:rotate-90" aria-hidden />
            </button>
          </header>

          {attachment && (
            <div className="border-b border-slate-200 bg-brand-50/50 px-4 py-2 text-sm">
              {detached ? (
                <button type="button" onClick={() => setDetached(false)} className={`inline-flex min-h-9 items-center gap-1.5 rounded-lg font-medium text-brand-700 hover:underline ${focusRing}`}>
                  <FileSearch className="h-4 w-4" aria-hidden /> Hỏi về kết quả: {attachment.label}
                </button>
              ) : (
                <div className="flex items-center gap-2">
                  <FileSearch className="h-4 w-4 shrink-0 text-brand-700" aria-hidden />
                  <span className="min-w-0 flex-1 truncate text-slate-700">Đang hỏi về: <b className="text-slate-900">{attachment.label}</b></span>
                  <button type="button" onClick={() => setDetached(true)} aria-label="Gỡ kết quả phân tích khỏi cuộc trò chuyện"
                    className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-lg text-slate-500 hover:bg-white hover:text-slate-800 ${focusRing}`}>
                    <X className="h-4 w-4" aria-hidden />
                  </button>
                </div>
              )}
            </div>
          )}

          <div ref={listRef} role="log" aria-live="polite" aria-busy={busy} className="flex-1 space-y-4 overflow-y-auto px-4 py-4">
            {messages.length === 0 && (
              <div className="space-y-3">
                <p className="animate-msg-in rounded-2xl rounded-bl-md bg-slate-100 px-3.5 py-2.5 text-sm leading-relaxed text-slate-700 [animation-delay:120ms]">
                  Xin chào! Mình là Cú trợ lý của CVMatch. Mình có thể giúp bạn hiểu kết quả chấm điểm, sửa CV, đọc JD hay chuẩn bị phỏng vấn.
                  {withContext ? " Mình đang xem kết quả phân tích của bạn." : " Phân tích CV trước để mình trả lời sát với hồ sơ của bạn hơn."}
                </p>
                <div className="flex flex-col gap-2">
                  {suggestions.map((q, i) => (
                    <button key={q} type="button" onClick={() => send(q)} disabled={!agreed} style={{ animationDelay: `${200 + i * 70}ms` }}
                      className={`press animate-msg-in min-h-11 rounded-xl border border-slate-200 bg-white px-3 py-2 text-left text-sm text-slate-700 hover:translate-x-1 hover:border-brand-200 hover:bg-brand-50 hover:text-brand-700 disabled:cursor-not-allowed disabled:opacity-50 disabled:hover:border-slate-200 disabled:hover:bg-white disabled:hover:text-slate-700 ${focusRing}`}>
                      {q}
                    </button>
                  ))}
                </div>
              </div>
            )}

            {messages.map((m) => m.role === "user" ? (
              <div key={m.id} className="animate-msg-in flex origin-bottom-right justify-end">
                <p className="max-w-[85%] whitespace-pre-wrap rounded-2xl rounded-br-md bg-cta px-3.5 py-2 text-sm text-brand-950 shadow-sm shadow-brand-500/20">{m.content}</p>
              </div>
            ) : (
              <div key={m.id} className="animate-msg-in max-w-[95%] origin-bottom-left space-y-2 [animation-delay:80ms]">
                {(m.content || !m.error) && (
                  <div className="rounded-2xl rounded-bl-md bg-slate-100 px-3.5 py-2.5 text-sm leading-relaxed text-slate-800">
                    {m.content ? (
                      <>
                        <ChatMarkdown text={m.content} />
                        {m.streaming && <span aria-hidden className="animate-caret ml-0.5 inline-block h-4 w-[3px] translate-y-0.5 rounded-full bg-brand-600" />}
                      </>
                    ) : (
                      <span className="inline-flex items-center gap-1 py-1" role="status" aria-label="Đang soạn câu trả lời">
                        {[0, 1, 2].map((d) => (
                          <span key={d} aria-hidden className="animate-typing h-2 w-2 rounded-full bg-brand-500" style={{ animationDelay: `${d * 160}ms` }} />
                        ))}
                      </span>
                    )}
                  </div>
                )}
                {m.error && (
                  <div role="alert" className="animate-msg-in rounded-xl bg-danger-50 px-3 py-2 text-sm text-danger-700 ring-1 ring-danger-200">
                    {m.error}{" "}
                    {!busy && <button type="button" onClick={() => retry(m.id)} className={`rounded font-semibold underline ${focusRing}`}>Thử lại</button>}
                  </div>
                )}
                {!m.streaming && m.sources && m.sources.length > 0 && (
                  <details className="text-xs text-slate-500">
                    <summary className={`inline-flex cursor-pointer items-center gap-1 rounded ${focusRing}`}>
                      <BookOpen className="h-3.5 w-3.5" aria-hidden /> Tham khảo cẩm nang CVMatch ({m.sources.length})
                    </summary>
                    <ul className="mt-1 list-disc pl-5">{m.sources.map((s) => <li key={s}>{s}</li>)}</ul>
                  </details>
                )}
              </div>
            ))}
          </div>

          <form onSubmit={(e) => { e.preventDefault(); void send(input); }} className="border-t border-slate-200 p-3">
            {!agreed && (
              <div className="mb-3 rounded-xl bg-brand-50 p-3 ring-1 ring-brand-200">
                <p className="mb-1.5 text-sm font-semibold text-slate-900">Đồng ý trước khi hỏi Cú trợ lý</p>
                <ConsentCheckbox />
              </div>
            )}
            <div className="flex items-end gap-2">
              <label htmlFor={`${titleId}-input`} className="sr-only">Câu hỏi cho Cú trợ lý</label>
              <textarea ref={inputRef} id={`${titleId}-input`} rows={1} value={input} maxLength={2000} disabled={!agreed}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) { e.preventDefault(); void send(input); } }}
                placeholder="Nhập câu hỏi… (Enter để gửi)"
                className="max-h-32 min-h-11 flex-1 resize-none rounded-xl border border-slate-300 px-3 py-2.5 transition-[border-color,box-shadow] duration-200 text-base leading-snug field-sizing-content focus:border-brand-600 focus:outline-none focus:ring-2 focus:ring-brand-200 disabled:cursor-not-allowed disabled:bg-slate-50 sm:text-sm" />
              {busy ? (
                <button type="button" onClick={() => abortRef.current?.abort()} aria-label="Dừng trả lời"
                  className={`press animate-launcher-in flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-slate-800 text-white hover:bg-slate-900 ${focusRing}`}>
                  <Square className="h-4 w-4" aria-hidden />
                </button>
              ) : (
                <button type="submit" disabled={!input.trim() || !agreed} aria-label="Gửi câu hỏi"
                  className={`press group flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-cta text-brand-950 shadow-md shadow-brand-500/30 hover:brightness-105 disabled:bg-none disabled:bg-slate-300 disabled:text-slate-600 disabled:shadow-none ${focusRing}`}>
                  <SendHorizontal className="h-5 w-5 transition-transform duration-300 ease-[var(--ease-spring)] group-enabled:group-hover:translate-x-0.5 group-enabled:group-hover:-rotate-12" aria-hidden />
                </button>
              )}
            </div>
            <p className="mt-1.5 text-center text-xs text-slate-500">Cú trợ lý là AI, có thể sai — hãy kiểm tra lại thông tin quan trọng.</p>
          </form>
        </div>
      )}
    </>
  );
}
