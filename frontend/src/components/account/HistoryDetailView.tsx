"use client";

import { ArrowLeft, ChevronDown } from "lucide-react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import { ConfirmButton } from "@/components/account/ConfirmButton";
import { RequireLogin } from "@/components/account/RequireLogin";
import { AskAssistant, attachmentFor } from "@/components/chat/AskAssistant";
import { FeedbackWidget } from "@/components/result/FeedbackWidget";
import { NextSteps } from "@/components/result/NextSteps";
import { DownloadPdfButton } from "@/components/result/PdfReport";
import { ResultView } from "@/components/result/ResultView";
import { SuggestionPanel } from "@/components/suggest/SuggestionPanel";
import { ErrorAlert, focusRing } from "@/components/ui";
import { deleteHistory, getHistory } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { fmtDate, type HistoryDetail } from "@/types/account";

export function HistoryDetailView() {
  return <RequireLogin what="lần phân tích này"><Detail /></RequireLogin>;
}

function Detail() {
  const { id } = useParams<{ id: string }>();
  const { user } = useAuth();
  const router = useRouter();
  const [item, setItem] = useState<HistoryDetail | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const n = Number(id);
    if (!user || !Number.isInteger(n)) return;
    getHistory(n).then(setItem).catch((e) => setError(e instanceof Error ? e.message : "Có lỗi xảy ra."));
  }, [id, user]);

  const back = (
    <Link href="/history" className={`inline-flex min-h-11 items-center gap-2 rounded-xl border border-slate-300 bg-white px-4 text-sm font-medium text-slate-700 hover:bg-slate-50 ${focusRing}`}>
      <ArrowLeft className="h-4 w-4" aria-hidden /> Lịch sử
    </Link>
  );

  if (error || !Number.isInteger(Number(id))) {
    return <div className="space-y-4">{back}<ErrorAlert message={error ?? "Đường dẫn không hợp lệ."} /></div>;
  }
  if (!item) return <div className="h-64 animate-pulse rounded-3xl bg-white/80 shadow-lg shadow-brand-900/5" aria-busy="true" aria-label="Đang tải" />;

  return (
    <div className="space-y-6">
      <header className="flex flex-wrap items-center justify-between gap-4 rounded-3xl border border-brand-100 bg-white p-4 shadow-lg shadow-brand-900/5 sm:px-6">
        <div className="min-w-0">
          <p className="text-sm text-slate-600">Phân tích lúc {fmtDate(item.created_at)}</p>
          <h2 className="truncate text-xl font-bold text-slate-900">{item.result.job_title || "Kết quả phân tích"}</h2>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          {back}
          <DownloadPdfButton result={item.result} createdAt={item.created_at} />
          <ConfirmButton label="Xoá" confirmLabel="Xoá" question="Xoá lần phân tích này?"
            onConfirm={async () => { await deleteHistory(item.id); router.push("/history"); }} />
        </div>
      </header>

      <ResultView result={item.result} />
      <FeedbackWidget page="history" analysisId={item.id} />
      <SuggestionPanel cvText={item.cv_text} analysis={item.result} />
      <AskAssistant attachment={attachmentFor({
        key: `history:${item.id}`, jobTitle: item.result.job_title, score: item.result.overall_score, analysisId: item.id,
      })} />
      <NextSteps cvText={item.cv_text} jdText={item.jd_text} />

      <div className="grid gap-4 md:grid-cols-2">
        {[{ title: "CV đã dùng", text: item.cv_text }, { title: "JD đã dùng", text: item.jd_text }].map(({ title, text }) => (
          <details key={title} className="group rounded-3xl border border-brand-100 bg-white shadow-lg shadow-brand-900/5">
            <summary className={`flex min-h-12 cursor-pointer list-none items-center justify-between rounded-2xl px-5 font-semibold text-slate-900 [&::-webkit-details-marker]:hidden ${focusRing}`}>
              {title}
              <ChevronDown className="h-5 w-5 text-slate-400 transition group-open:rotate-180" aria-hidden />
            </summary>
            <pre className="max-h-96 overflow-auto whitespace-pre-wrap break-words px-5 pb-5 font-sans text-sm leading-relaxed text-slate-700">{text}</pre>
          </details>
        ))}
      </div>
    </div>
  );
}
