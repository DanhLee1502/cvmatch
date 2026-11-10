"use client";

import { ChevronDown, Lightbulb, MessagesSquare, Target } from "lucide-react";
import { useState } from "react";

import { Button, Card, ErrorAlert, TextArea, useElapsed } from "@/components/ui";
import { generateInterviewQuestions } from "@/lib/api";
import { AnswerPractice } from "./AnswerPractice";
import { QUESTION_CATEGORY_LABEL, type InterviewQuestion, type QuestionCategory } from "@/types/career";

const CATEGORY_STYLE: Record<QuestionCategory, string> = {
  technical: "bg-brand-50 text-brand-700 ring-brand-200",
  behavioral: "bg-success-50 text-success-700 ring-success-200",
  situational: "bg-slate-100 text-slate-700 ring-slate-200",
  gap: "bg-warning-50 text-warning-800 ring-warning-200",
};

/** 5.2 — Câu hỏi phỏng vấn dự kiến, kèm lý do hỏi, gợi ý trả lời dựa trên CV và ô luyện trả lời có nhận xét (5.2b). */
export function InterviewTool({ cvText, jdText, onJdChange }: { cvText: string; jdText: string; onJdChange: (t: string) => void }) {
  const [count, setCount] = useState(10);
  const [items, setItems] = useState<InterviewQuestion[] | null>(null);
  const [batch, setBatch] = useState(0); // đổi bộ câu hỏi → xoá câu trả lời đang luyện của bộ cũ
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const elapsed = useElapsed(loading);

  async function run() {
    setError(null);
    setLoading(true);
    try {
      const { questions } = await generateInterviewQuestions({ jd_text: jdText, cv_text: cvText.trim() || null, count });
      setItems(questions);
      setBatch((b) => b + 1);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Có lỗi xảy ra.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="space-y-6">
      <Card title="Câu hỏi phỏng vấn dự kiến" icon={MessagesSquare}>
        <div className="space-y-4">
          <TextArea id="iv-jd" label="Mô tả công việc (JD)" rows={8} value={jdText} onChange={(e) => onJdChange(e.target.value)}
            placeholder="Dán JD của vị trí bạn sắp phỏng vấn…" />
          <div className="space-y-1">
            <label htmlFor="iv-count" className="flex justify-between text-sm font-medium text-slate-700">
              <span>Số câu hỏi</span><span className="text-brand-700">{count}</span>
            </label>
            <input id="iv-count" type="range" min={3} max={20} value={count} onChange={(e) => setCount(Number(e.target.value))}
              className="h-11 w-full max-w-sm accent-brand-600" />
          </div>
          <div className="flex flex-wrap items-center gap-3">
            <Button onClick={run} loading={loading} disabled={!jdText.trim()}>
              {loading ? "Đang soạn câu hỏi…" : "Tạo câu hỏi"}
            </Button>
            <span className="text-sm text-slate-600" aria-live="polite">
              {loading ? `${elapsed}s — thường mất 10–40 giây` : cvText.trim() ? "Gợi ý trả lời sẽ dựa trên CV của bạn." : "Có CV thì gợi ý trả lời sát hơn (không bắt buộc)."}
            </span>
          </div>
          <ErrorAlert message={error} />
        </div>
      </Card>

      {items && (
        <Card title={`${items.length} câu hỏi`}>
          <p className="-mt-2 mb-4 text-sm text-slate-600">Mở từng câu để xem gợi ý và tự viết câu trả lời — AI sẽ chấm điểm và nhận xét.</p>
          <ol className="space-y-3">
            {items.map((q, i) => (
              <li key={`${batch}-${i}`}>
                <details className="group rounded-xl border border-slate-200 bg-white open:border-brand-200 open:shadow-sm">
                  <summary className="flex min-h-11 cursor-pointer list-none items-start gap-3 rounded-xl p-4 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-600 [&::-webkit-details-marker]:hidden">
                    <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-brand-50 text-sm font-bold text-brand-700">{i + 1}</span>
                    <span className="min-w-0 flex-1">
                      <span className={`mb-1 inline-block rounded-full px-2.5 py-0.5 text-xs font-medium ring-1 ${CATEGORY_STYLE[q.category]}`}>
                        {QUESTION_CATEGORY_LABEL[q.category]}
                      </span>
                      <span className="block font-medium leading-relaxed text-slate-900">{q.question}</span>
                    </span>
                    <ChevronDown className="mt-1 h-5 w-5 shrink-0 text-slate-400 transition group-open:rotate-180" aria-hidden />
                  </summary>
                  <div className="space-y-3 px-4 pb-4 pl-14 text-sm leading-relaxed">
                    <p className="flex items-start gap-2 text-slate-700">
                      <Target className="mt-0.5 h-4 w-4 shrink-0 text-brand-700" aria-hidden />
                      <span><span className="font-medium text-slate-900">Vì sao hỏi: </span>{q.why_asked}</span>
                    </p>
                    <p className="flex items-start gap-2 text-slate-700">
                      <Lightbulb className="mt-0.5 h-4 w-4 shrink-0 text-warning-700" aria-hidden />
                      <span><span className="font-medium text-slate-900">Gợi ý trả lời: </span>{q.answer_tips}</span>
                    </p>
                    <AnswerPractice question={q} cvText={cvText} jdText={jdText} />
                  </div>
                </details>
              </li>
            ))}
          </ol>
        </Card>
      )}
    </div>
  );
}
