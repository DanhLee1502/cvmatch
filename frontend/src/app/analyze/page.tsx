"use client";

import { ArrowLeft, Check, CircleAlert, LoaderCircle, ShieldCheck, Sparkles } from "lucide-react";
import Link from "next/link";
import { useEffect, useState } from "react";

import { AskAssistant, attachmentFor } from "@/components/chat/AskAssistant";
import { FeedbackWidget } from "@/components/result/FeedbackWidget";
import { NextSteps } from "@/components/result/NextSteps";
import { ResultView } from "@/components/result/ResultView";
import { SavedNotice } from "@/components/result/SavedNotice";
import { SuggestionPanel } from "@/components/suggest/SuggestionPanel";
import { CvInput } from "@/components/upload/CvInput";
import { ExtractPreview } from "@/components/upload/ExtractPreview";
import { JdInput } from "@/components/upload/JdInput";
import { analyze } from "@/lib/api";
import type { AnalysisResult } from "@/types/analysis";
import type { ExtractionResult } from "@/types/extraction";

const PROGRESS_STEPS = [
  { after: 0, text: "Đang đọc yêu cầu trong JD…" },
  { after: 8, text: "Đang đối chiếu từng yêu cầu với CV…" },
  { after: 30, text: "Đang kiểm tra bằng chứng và tính điểm…" },
  { after: 60, text: "Sắp xong, vui lòng chờ thêm chút…" },
];

function useElapsed(running: boolean) {
  const [seconds, setSeconds] = useState(0);
  useEffect(() => {
    if (!running) return;
    const start = Date.now();
    const id = setInterval(() => setSeconds(Math.floor((Date.now() - start) / 1000)), 1000);
    return () => { clearInterval(id); setSeconds(0); };
  }, [running]);
  return seconds;
}

function Step({ n, title, done, children }: { n: number; title: string; done: boolean; children: React.ReactNode }) {
  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-6">
      <h2 className="mb-4 flex items-center gap-3 text-lg font-semibold text-slate-900">
        <span
          className={`flex h-8 w-8 items-center justify-center rounded-full text-sm font-bold ${
            done ? "bg-success-600 text-white" : "bg-gradient-to-br from-brand-600 to-accent-600 text-white"
          }`}
        >
          {done ? <Check className="h-4 w-4" aria-label="Đã xong" /> : n}
        </span>
        {title}
      </h2>
      {children}
    </section>
  );
}

export default function AnalyzePage() {
  const [cv, setCv] = useState<ExtractionResult | null>(null);
  const [cvText, setCvText] = useState("");
  const [jd, setJd] = useState<ExtractionResult | null>(null);
  const [jdText, setJdText] = useState("");

  const [analyzing, setAnalyzing] = useState(false);
  const [result, setResult] = useState<AnalysisResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const elapsed = useElapsed(analyzing);

  const ready = cvText.trim().length > 0 && jdText.trim().length > 0;
  const progress = [...PROGRESS_STEPS].reverse().find((s) => elapsed >= s.after)!.text;

  async function runAnalysis() {
    setError(null);
    setAnalyzing(true);
    try {
      setResult(await analyze(cvText, jdText));
      window.scrollTo({ top: 0, behavior: "smooth" });
    } catch (e) {
      setError(e instanceof Error ? e.message : "Có lỗi xảy ra.");
    } finally {
      setAnalyzing(false);
    }
  }

  if (result) {
    return (
      <main className="mx-auto max-w-6xl px-4 py-8 sm:py-12">
        <header className="mb-8 flex flex-wrap items-end justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-slate-900 sm:text-3xl">Kết quả phân tích</h1>
            <SavedNotice historyId={result.history_id ?? null} />
          </div>
          <button
            type="button"
            onClick={() => setResult(null)}
            className="inline-flex min-h-11 items-center gap-2 rounded-xl border border-slate-300 bg-white px-4 text-sm font-medium text-slate-700 transition hover:bg-slate-50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-500 focus-visible:ring-offset-2"
          >
            <ArrowLeft className="h-4 w-4" aria-hidden />
            Sửa CV / JD
          </button>
        </header>
        <ResultView result={result} />
        <div className="mt-6 space-y-6">
          <FeedbackWidget page="analyze" analysisId={result.history_id} />
          <SuggestionPanel cvText={cvText} analysis={result} />
          <AskAssistant attachment={attachmentFor({
            key: `analyze:${result.history_id ?? `${result.job_title}:${result.overall_score}`}`,
            jobTitle: result.job_title, score: result.overall_score, analysisId: result.history_id,
            inline: { cv_text: cvText, jd_text: jdText, analysis: result },
          })} />
          <NextSteps cvText={cvText} jdText={jdText} />
        </div>
      </main>
    );
  }

  return (
    <main className="mx-auto max-w-6xl px-4 py-8 sm:py-12">
      <header className="mb-8">
        <h1 className="text-2xl font-bold text-slate-900 sm:text-3xl">
          Phân tích CV <span className="text-gradient">theo JD</span>
        </h1>
        <p className="mt-1 text-slate-600">Tải CV và nhập JD, kiểm tra lại nội dung rồi bắt đầu phân tích.</p>
        <p className="mt-3 flex items-start gap-2 text-sm text-slate-500">
          <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0 text-brand-600" aria-hidden />
          <span>
            CV được gửi tới dịch vụ AI (Groq, Google Gemini) để phân tích. Nên xoá số điện thoại, địa chỉ nhà trước khi tải lên.{" "}
            <Link href="/privacy" className="rounded font-medium text-brand-700 underline-offset-4 hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-500">Quyền riêng tư</Link>
          </span>
        </p>
      </header>

      <div className="grid gap-6 lg:grid-cols-2">
        <Step n={1} title="CV của bạn" done={!!cv}>
          {cv ? (
            <ExtractPreview
              result={cv}
              text={cvText}
              onTextChange={setCvText}
              onReset={() => { setCv(null); setCvText(""); }}
            />
          ) : (
            <CvInput onExtracted={(r) => { setCv(r); setCvText(r.text); }} />
          )}
        </Step>

        <Step n={2} title="Mô tả công việc (JD)" done={!!jd}>
          {jd ? (
            <ExtractPreview
              result={jd}
              text={jdText}
              onTextChange={setJdText}
              onReset={() => { setJd(null); setJdText(""); }}
            />
          ) : (
            <JdInput onExtracted={(r) => { setJd(r); setJdText(r.text); }} />
          )}
        </Step>
      </div>

      <div className="mt-8 flex flex-col items-center gap-2">
        <button
          type="button"
          disabled={!ready || analyzing}
          onClick={runAnalysis}
          className="inline-flex min-h-12 items-center gap-2 rounded-xl bg-gradient-to-r from-brand-600 to-accent-600 px-8 text-base font-semibold text-white shadow-md transition hover:shadow-lg hover:brightness-110 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-500 focus-visible:ring-offset-2 disabled:cursor-not-allowed disabled:from-slate-300 disabled:to-slate-300 disabled:shadow-none"
        >
          {analyzing ? <LoaderCircle className="h-5 w-5 animate-spin" aria-hidden /> : <Sparkles className="h-5 w-5" aria-hidden />}
          {analyzing ? "Đang phân tích…" : "Phân tích độ phù hợp"}
        </button>
        <p className="text-sm text-slate-500" aria-live="polite">
          {analyzing
            ? `${progress} (${elapsed}s — thường mất 20–60 giây)`
            : ready
              ? "Đã sẵn sàng."
              : "Hoàn tất cả hai bước trên để tiếp tục."}
        </p>
        {error && (
          <p role="alert" className="flex max-w-xl items-start gap-2 rounded-xl bg-danger-50 p-3 text-sm text-danger-700 ring-1 ring-danger-200">
            <CircleAlert className="mt-0.5 h-4 w-4 shrink-0" aria-hidden />
            {error}
          </p>
        )}
      </div>
    </main>
  );
}
