"use client";

import { CircleCheck, Send, ThumbsDown, ThumbsUp } from "lucide-react";
import { useId, useState } from "react";

import { Button, ErrorAlert, focusRing } from "@/components/ui";
import { sendFeedback } from "@/lib/api";

type Rating = "helpful" | "not_helpful";

const COPY: Record<Rating, { label: string; placeholder: string }> = {
  helpful: {
    label: "Phần nào hữu ích nhất, hoặc bạn muốn có thêm gì?",
    placeholder: "Vd: Phần đối chiếu từng yêu cầu rất rõ, mong có thêm gợi ý khoá học cho kỹ năng còn thiếu…",
  },
  not_helpful: {
    label: "Chỗ nào chưa đúng?",
    placeholder: "Vd: CV có Docker nhưng bị chấm là còn thiếu…",
  },
};

/** Mục 8 — "Kết quả này có hữu ích không?" — khách cũng gửi được. Chọn 👍 hay 👎 đều mở ô góp ý (không bắt buộc). */
export function FeedbackWidget({ page, analysisId }: { page: string; analysisId?: number | null }) {
  const id = useId();
  const [rating, setRating] = useState<Rating | null>(null);
  const [comment, setComment] = useState("");
  const [sent, setSent] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function send() {
    if (!rating) return;
    setError(null);
    setBusy(true);
    try {
      await sendFeedback({ rating, comment: comment.trim(), page, analysis_id: analysisId ?? null });
      setSent(true);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Có lỗi xảy ra.");
    } finally {
      setBusy(false);
    }
  }

  if (sent) {
    return (
      <p role="status" className="flex items-center gap-2 rounded-2xl border border-success-200 bg-success-50 p-4 text-sm text-success-800">
        <CircleCheck className="h-4 w-4" aria-hidden /> Cảm ơn bạn! Phản hồi giúp CVMatch chấm điểm chính xác hơn.
      </p>
    );
  }

  const choice = (r: Rating, label: string, Icon: typeof ThumbsUp) => (
    <button type="button" aria-pressed={rating === r} disabled={busy} onClick={() => setRating(r)}
      className={`inline-flex min-h-11 items-center gap-2 rounded-xl border px-4 text-sm font-medium transition ${focusRing} ${
        rating === r ? "border-brand-300 bg-brand-50 text-brand-700" : "border-slate-300 bg-white text-slate-700 hover:bg-slate-50"
      }`}>
      <Icon className="h-4 w-4" aria-hidden /> {label}
    </button>
  );

  return (
    <section aria-labelledby={`${id}-q`} className="rounded-3xl border border-brand-100 bg-white shadow-lg shadow-brand-900/5 p-4 sm:p-5">
      <div className="flex flex-wrap items-center gap-3">
        <p id={`${id}-q`} className="mr-auto font-medium text-slate-900">Kết quả này có hữu ích không?</p>
        {choice("helpful", "Hữu ích", ThumbsUp)}
        {choice("not_helpful", "Chưa đúng", ThumbsDown)}
      </div>
      {rating && (
        <div className="animate-msg-in mt-3 space-y-2">
          <label htmlFor={`${id}-c`} className="block text-sm text-slate-700">
            {COPY[rating].label} <span className="text-slate-500">(không bắt buộc, đừng ghi thông tin cá nhân)</span>
          </label>
          <textarea id={`${id}-c`} rows={3} maxLength={1000} value={comment} onChange={(e) => setComment(e.target.value)}
            placeholder={COPY[rating].placeholder}
            className="w-full resize-y rounded-xl border border-slate-300 p-3 text-base focus:border-brand-600 focus:outline-none focus:ring-2 focus:ring-brand-200 sm:text-sm" />
          <Button icon={Send} loading={busy} onClick={send}>{comment.trim() ? "Gửi góp ý" : "Gửi đánh giá"}</Button>
        </div>
      )}
      <div className="mt-2"><ErrorAlert message={error} /></div>
    </section>
  );
}
