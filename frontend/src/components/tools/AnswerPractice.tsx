"use client";

import { CircleCheck, MessageSquareText, PenLine, RotateCcw, TrendingUp } from "lucide-react";
import { useId, useState } from "react";

import { scoreTone } from "@/components/result/scoreColor";
import { Button, CopyButton, ErrorAlert, WarningList, useElapsed } from "@/components/ui";
import { gradeInterviewAnswer } from "@/lib/api";
import type { InterviewAnswerFeedback, InterviewQuestion } from "@/types/career";

/** 5.2b — Người dùng viết câu trả lời cho một câu hỏi phỏng vấn, AI chấm 0–10 và nhận xét, kèm bản viết lại. */
export function AnswerPractice({ question, cvText, jdText, initialAnswer = "" }: {
  question: InterviewQuestion; cvText: string; jdText: string; initialAnswer?: string;
}) {
  const id = useId();
  const [answer, setAnswer] = useState(initialAnswer);
  const [feedback, setFeedback] = useState<InterviewAnswerFeedback | null>(null);
  const [gradedAnswer, setGradedAnswer] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const elapsed = useElapsed(loading);

  async function grade() {
    setError(null);
    setLoading(true);
    try {
      const fb = await gradeInterviewAnswer({
        question: question.question, answer, category: question.category,
        jd_text: jdText.trim() || null, cv_text: cvText.trim() || null,
      });
      setFeedback(fb);
      setGradedAnswer(answer);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Có lỗi xảy ra.");
    } finally {
      setLoading(false);
    }
  }

  // Thang 0–10 → dùng chung bảng màu với điểm 0–100
  const tone = feedback ? scoreTone(feedback.score * 10) : null;
  const edited = feedback !== null && answer.trim() !== gradedAnswer.trim();

  return (
    <div className="space-y-3 rounded-xl border border-brand-100 bg-brand-50/40 p-3 sm:p-4">
      <label htmlFor={`${id}-a`} className="flex items-center gap-2 text-sm font-semibold text-slate-900">
        <PenLine className="h-4 w-4 text-brand-700" aria-hidden /> Luyện trả lời
      </label>
      <p className="text-xs text-slate-600">Viết như khi bạn nói trong buổi phỏng vấn. AI sẽ chấm điểm và chỉ ra chỗ cần sửa.</p>
      <textarea id={`${id}-a`} rows={5} maxLength={6000} value={answer} onChange={(e) => setAnswer(e.target.value)}
        placeholder="Câu trả lời của bạn…"
        className="w-full resize-y rounded-xl border border-slate-300 bg-white p-3 text-base leading-relaxed text-slate-900 focus:border-brand-600 focus:outline-none focus:ring-2 focus:ring-brand-200 sm:text-sm" />
      <div className="flex flex-wrap items-center gap-3">
        <Button icon={feedback ? RotateCcw : MessageSquareText} loading={loading} disabled={!answer.trim()} onClick={grade}>
          {loading ? "Đang nhận xét…" : feedback ? "Nhận xét lại" : "Nhận xét câu trả lời"}
        </Button>
        <span className="text-sm text-slate-600" aria-live="polite">
          {loading ? `${elapsed}s — thường mất 5–20 giây` : edited ? "Bạn đã sửa câu trả lời — bấm nhận xét lại để chấm bản mới." : ""}
        </span>
      </div>
      <ErrorAlert message={error} />

      {feedback && tone && (
        <div className="animate-msg-in space-y-3 rounded-xl border border-slate-200 bg-white p-4" aria-live="polite">
          <div className="flex items-center gap-3">
            <span className={`flex h-14 w-14 shrink-0 flex-col items-center justify-center rounded-2xl bg-slate-50 ring-1 ring-slate-200 ${tone.text}`}>
              <span className="text-xl font-extrabold leading-none">{feedback.score}</span>
              <span className="text-[0.6875rem] font-medium text-slate-500">/ 10</span>
            </span>
            <p className="font-medium leading-relaxed text-slate-900">{feedback.verdict}</p>
          </div>

          {feedback.strengths.length > 0 && (
            <div>
              <p className="mb-1 text-xs font-semibold uppercase tracking-wide text-success-700">Làm tốt</p>
              <ul className="space-y-1">
                {feedback.strengths.map((s) => (
                  <li key={s} className="flex items-start gap-2 text-slate-700">
                    <CircleCheck className="mt-0.5 h-4 w-4 shrink-0 text-success-600" aria-hidden />{s}
                  </li>
                ))}
              </ul>
            </div>
          )}

          {feedback.improvements.length > 0 && (
            <div>
              <p className="mb-1 text-xs font-semibold uppercase tracking-wide text-warning-800">Cần cải thiện</p>
              <ul className="space-y-1">
                {feedback.improvements.map((s) => (
                  <li key={s} className="flex items-start gap-2 text-slate-700">
                    <TrendingUp className="mt-0.5 h-4 w-4 shrink-0 text-warning-700" aria-hidden />{s}
                  </li>
                ))}
              </ul>
            </div>
          )}

          {feedback.improved_answer && (
            <div className="space-y-2">
              <p className="text-xs font-semibold uppercase tracking-wide text-brand-700">Gợi ý cách trả lời tốt hơn</p>
              <p className="whitespace-pre-line rounded-xl bg-brand-50/60 p-3 leading-relaxed text-slate-800">{feedback.improved_answer}</p>
              <p className="text-xs text-slate-500">Chỗ trong [ngoặc vuông] là thông tin bạn cần tự điền bằng số liệu, kết quả thật của mình.</p>
              <div className="flex flex-wrap gap-2">
                <CopyButton text={feedback.improved_answer} />
                <Button variant="secondary" icon={PenLine} onClick={() => setAnswer(feedback.improved_answer)}>Dùng làm bản nháp</Button>
              </div>
            </div>
          )}

          <WarningList items={feedback.warnings} />
        </div>
      )}
    </div>
  );
}
