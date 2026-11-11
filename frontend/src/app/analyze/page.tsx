"use client";

import { ArrowLeft, Check, CircleAlert, LoaderCircle, ScanSearch, ShieldCheck, Sparkles } from "lucide-react";
import Link from "next/link";
import { useEffect, useState } from "react";

import { AskAssistant, attachmentFor } from "@/components/chat/AskAssistant";
import { ConsentGate } from "@/components/consent/ConsentGate";
import { PageHero, heroButton } from "@/components/PageHero";
import { FeedbackWidget } from "@/components/result/FeedbackWidget";
import { SaveToApplications } from "@/components/jobs/ApplicationsBoard";
import { JobSearchLinks } from "@/components/jobs/JobSearchLinks";
import { NextSteps } from "@/components/result/NextSteps";
import { ProgressCard, type Round } from "@/components/result/ProgressCard";
import { ShareResult } from "@/components/result/ShareResult";
import { DownloadPdfButton } from "@/components/result/PdfReport";
import { ResultView } from "@/components/result/ResultView";
import { SavedNotice } from "@/components/result/SavedNotice";
import { SuggestionPanel } from "@/components/suggest/SuggestionPanel";
import { cardSurface } from "@/components/ui";
import { CvInput } from "@/components/upload/CvInput";
import { ExtractPreview } from "@/components/upload/ExtractPreview";
import { JdInput } from "@/components/upload/JdInput";
import { SaveCvButton } from "@/components/upload/SavedCvs";
import { analyze } from "@/lib/api";
import { takeAnalyzeCv } from "@/lib/cvBuilder";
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

/** Cuộn mượt tới mục và nháy viền một lần để biết đang ở đâu. */
function goTo(id: string) {
  const el = document.getElementById(id);
  if (!el) return;
  const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  el.classList.remove("animate-flash");
  // Nháy viền sau khi cuộn xong để không chạy chồng lên chuyển động cuộn
  let done = false;
  const flash = () => {
    if (done) return;
    done = true;
    window.removeEventListener("scrollend", flash);
    void el.offsetWidth; // chạy lại hiệu ứng nếu bấm liên tiếp
    el.classList.add("animate-flash");
    setTimeout(() => el.classList.remove("animate-flash"), 900);
  };
  const before = window.scrollY;
  el.scrollIntoView({ behavior: reduce ? "auto" : "smooth", block: "center" });
  window.addEventListener("scrollend", flash, { once: true });
  // Không cuộn (đã ở đúng chỗ) hoặc trình duyệt chưa có scrollend
  setTimeout(() => { if (window.scrollY === before) flash(); }, 80);
  setTimeout(flash, 900);
}

function Step({ id, n, title, hint, done, children }: {
  id: string; n: number; title: string; hint: string; done: boolean; children: React.ReactNode;
}) {
  return (
    <section id={id} className={`${cardSurface} relative scroll-mt-24 p-5 sm:p-7`}>
      <h2 className="mb-5 flex items-center gap-3">
        <span
          className={`grid h-11 w-11 shrink-0 place-items-center rounded-full text-base font-extrabold ring-4 ${
            done ? "bg-success-600 text-white ring-success-100" : "bg-cta text-brand-950 ring-brand-50"
          }`}
        >
          {done ? <Check className="h-5 w-5" aria-label="Đã xong" /> : n}
        </span>
        <span className="min-w-0">
          <span className="block text-lg font-bold text-slate-900">{title}</span>
          <span className="block text-sm font-normal text-slate-600">{hint}</span>
        </span>
      </h2>
      {children}
    </section>
  );
}

/** Chỉ báo 3 bước trên dải đầu trang. */
function StepPills({ steps, onSelect }: {
  steps: { label: string; target: StepId; done: boolean; active: boolean }[];
  onSelect: (id: StepId) => void;
}) {
  return (
    <ol className="flex flex-wrap items-center gap-2" aria-label="Tiến độ">
      {steps.map((s, i) => (
        <li key={s.label} className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => { onSelect(s.target); goTo(s.target); }}
            aria-label={`Đến mục ${i + 1}: ${s.label}`}
            className={`press inline-flex min-h-11 items-center gap-2 rounded-full px-4 text-sm font-semibold shadow-sm hover:-translate-y-0.5 hover:shadow-md focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-600 focus-visible:ring-offset-2 ${
              s.active ? "bg-brand-950 text-white" : s.done ? "bg-white text-success-700" : "bg-white/70 text-slate-700 hover:bg-white"
            }`}
            aria-current={s.active ? "step" : undefined}
          >
            {s.done ? <Check className="h-4 w-4" aria-hidden /> : <span aria-hidden>{i + 1}</span>}
            {s.label}
            <span className="sr-only">{[s.done && " (đã xong)", s.active && " (đang xem)"].filter(Boolean).join("")}</span>
          </button>
          {i < steps.length - 1 && <span className="hidden h-px w-6 bg-brand-300 sm:block" aria-hidden />}
        </li>
      ))}
    </ol>
  );
}

const STEP_IDS = ["buoc-1", "buoc-2", "buoc-3"] as const;
type StepId = (typeof STEP_IDS)[number];

/** Mục người dùng đang ở: bấm/nhập trong mục, cuộn tới mục (đường giữa màn hình), hoặc bấm nút bước. */
function useCurrentStep(enabled: boolean) {
  const [current, setCurrent] = useState<StepId | null>(null);
  useEffect(() => {
    if (!enabled) return;
    const sectionOf = (t: EventTarget | null) =>
      (t instanceof Element ? t.closest(STEP_IDS.map((id) => `#${id}`).join(",")) : null)?.id as StepId | undefined;
    const onInteract = (e: Event) => { const id = sectionOf(e.target); if (id) setCurrent(id); };
    let raf = 0;
    const onScroll = () => {
      cancelAnimationFrame(raf);
      raf = requestAnimationFrame(() => {
        const mid = window.innerHeight / 2;
        const hit = STEP_IDS.filter((id) => {
          const r = document.getElementById(id)?.getBoundingClientRect();
          return r && r.top <= mid && r.bottom >= mid;
        });
        // Bước 1 và 2 nằm cạnh nhau trên màn rộng → giữ mục vừa thao tác nếu nó vẫn ở giữa màn hình
        if (hit.length) setCurrent((c) => (c && hit.includes(c) ? c : hit[0]));
      });
    };
    document.addEventListener("pointerdown", onInteract);
    document.addEventListener("focusin", onInteract);
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => {
      cancelAnimationFrame(raf);
      document.removeEventListener("pointerdown", onInteract);
      document.removeEventListener("focusin", onInteract);
      window.removeEventListener("scroll", onScroll);
    };
  }, [enabled]);
  return [current, setCurrent] as const;
}

export default function AnalyzePage() {
  const [cv, setCv] = useState<ExtractionResult | null>(null);
  const [cvText, setCvText] = useState("");
  const [jd, setJd] = useState<ExtractionResult | null>(null);
  const [jdText, setJdText] = useState("");

  const [analyzing, setAnalyzing] = useState(false);
  const [result, setResult] = useState<AnalysisResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  // Theo dõi tiến bộ: lần phân tích đầu tiên (CV gốc) + số lần đã phân tích lại CV đã sửa
  const [first, setFirst] = useState<Round | null>(null);
  const [rounds, setRounds] = useState(0);
  const [reanalyzing, setReanalyzing] = useState(false);
  const [reanalyzeError, setReanalyzeError] = useState<string | null>(null);
  const elapsed = useElapsed(analyzing);
  const [step, setStep] = useCurrentStep(!result);

  // CV vừa tạo ở trang "Tạo CV" (sessionStorage, đọc xong xoá) → điền sẵn bước 1
  useEffect(() => {
    const built = takeAnalyzeCv();
    if (!built) return;
    /* eslint-disable-next-line react-hooks/set-state-in-effect -- đọc dữ liệu chuyển trang sau khi hydrate */
    setCv({ text: built, method: "plain_text", char_count: built.length, title: "CV tạo theo mẫu", warnings: [] });
    setCvText(built);
  }, []);

  const ready = cvText.trim().length > 0 && jdText.trim().length > 0;
  /** Bước chưa xong đầu tiên — dùng khi chưa thao tác, và để chuyển tiếp sau khi xong một bước. */
  const nextStep = (cvDone: boolean, jdDone: boolean): StepId => (!cvDone ? "buoc-1" : !jdDone ? "buoc-2" : "buoc-3");
  const currentStep = step ?? nextStep(!!cv, !!jd);
  const progress = [...PROGRESS_STEPS].reverse().find((s) => elapsed >= s.after)!.text;

  async function runAnalysis() {
    setError(null);
    setAnalyzing(true);
    try {
      setResult(await analyze(cvText, jdText));
      setFirst(null);
      setRounds(0);
      window.scrollTo({ top: 0, behavior: "smooth" });
    } catch (e) {
      setError(e instanceof Error ? e.message : "Có lỗi xảy ra.");
    } finally {
      setAnalyzing(false);
    }
  }

  /** Phân tích lại CV đã sửa (cùng JD), giữ lần đầu tiên để so sánh. */
  async function reanalyze(edited: string) {
    if (!result) return;
    setReanalyzeError(null);
    setReanalyzing(true);
    try {
      const next = await analyze(edited, jdText);
      setFirst((f) => f ?? { result, cvText, jdText, at: Date.now() / 1000 - 1 });
      setRounds((n) => n + 1);
      setCvText(edited);
      setResult(next);
      window.scrollTo({ top: 0, behavior: "smooth" });
    } catch (e) {
      setReanalyzeError(e instanceof Error ? e.message : "Có lỗi xảy ra.");
    } finally {
      setReanalyzing(false);
    }
  }

  if (result) {
    return (
      <PageHero
        width="xl"
        eyebrow="Kết quả phân tích"
        icon={Sparkles}
        title={result.job_title
          ? <>Độ phù hợp với <span className="text-gradient">{result.job_title}</span></>
          : <>Kết quả <span className="text-gradient">phân tích</span></>}
        desc={<SavedNotice historyId={result.history_id ?? null} />}
        actions={
          <>
            <button type="button" onClick={() => setResult(null)} className={heroButton}>
              <ArrowLeft className="h-4 w-4" aria-hidden />
              Sửa CV / JD
            </button>
            <DownloadPdfButton result={result} />
          </>
        }
      >
        {first && (
          <div className="mb-6">
            <ProgressCard first={first} current={{ result, cvText, jdText, at: first.at + rounds }} rounds={rounds} />
          </div>
        )}
        <ResultView result={result} />
        <div className="mt-6 space-y-6">
          <FeedbackWidget page="analyze" analysisId={result.history_id} />
          <ShareResult result={result} />
          {/* key: mỗi lần phân tích lại, bảng gợi ý / bản nháp bắt đầu từ CV mới */}
          <SuggestionPanel key={rounds} cvText={cvText} analysis={result} onReanalyze={reanalyze} reanalyzing={reanalyzing} />
          {reanalyzeError && (
            <p role="alert" className="flex items-start gap-2 rounded-xl bg-danger-50 p-3 text-sm text-danger-700 ring-1 ring-danger-200">
              <CircleAlert className="mt-0.5 h-4 w-4 shrink-0" aria-hidden />
              {reanalyzeError}
            </p>
          )}
          <AskAssistant attachment={attachmentFor({
            key: `analyze:${result.history_id ?? `${result.job_title}:${result.overall_score}`}`,
            jobTitle: result.job_title, score: result.overall_score, analysisId: result.history_id,
            inline: { cv_text: cvText, jd_text: jdText, analysis: result },
          })} />
          <NextSteps cvText={cvText} jdText={jdText} />
          <section aria-label="Lưu và tìm việc" className="grid gap-6 lg:grid-cols-[1fr_1.4fr]">
            <div className="rounded-3xl border border-brand-100 bg-white p-5 shadow-lg shadow-brand-900/5 sm:p-7">
              <h2 className="text-lg font-semibold text-slate-900">Theo dõi công việc này</h2>
              <p className="mb-4 mt-1 text-sm text-slate-600">
                Lưu vị trí và điểm phù hợp vào danh sách Đơn ứng tuyển, cập nhật trạng thái khi nộp, phỏng vấn, nhận kết quả.
              </p>
              <SaveToApplications position={result.job_title} score={result.overall_score} analysisId={result.history_id ?? null} />
            </div>
            <JobSearchLinks defaultQuery={result.job_title} />
          </section>
        </div>
      </PageHero>
    );
  }

  return (
    <PageHero
      width="xl"
      eyebrow="Phân tích CV"
      icon={ScanSearch}
      title={<>Phân tích CV <span className="text-gradient">theo JD</span></>}
      desc={
        <>
          <p>Tải CV, nhập JD, kiểm tra lại nội dung rồi bấm phân tích. Thường mất 20–60 giây.</p>
          <p className="mt-2 flex items-start gap-2 text-sm text-slate-700">
            <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0 text-brand-700" aria-hidden />
            <span>
              CV được gửi tới dịch vụ AI để phân tích. Nên xoá số điện thoại, địa chỉ nhà trước khi tải lên.{" "}
              <Link href="/privacy" className="rounded font-semibold text-brand-800 underline underline-offset-4 hover:text-brand-950 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-600">
                Quyền riêng tư
              </Link>
            </span>
          </p>
        </>
      }
      aside={
        <StepPills steps={[
          { label: "CV của bạn", target: "buoc-1", done: !!cv, active: currentStep === "buoc-1" },
          { label: "Mô tả công việc", target: "buoc-2", done: !!jd, active: currentStep === "buoc-2" },
          { label: "Phân tích", target: "buoc-3", done: false, active: currentStep === "buoc-3" },
        ]} onSelect={setStep} />
      }
    >
      <ConsentGate>
        <div className="grid gap-6 lg:grid-cols-2">
          <Step id="buoc-1" n={1} title="CV của bạn" hint="PDF, DOCX, ảnh chụp hoặc dán chữ" done={!!cv}>
            {cv ? (
              <div className="space-y-3">
                <ExtractPreview
                  result={cv}
                  text={cvText}
                  onTextChange={setCvText}
                  onReset={() => { setCv(null); setCvText(""); setStep("buoc-1"); }}
                />
                {cv.method !== "saved" || cvText !== cv.text ? <SaveCvButton cvText={cvText} defaultName={cv.title || cv.source} /> : null}
              </div>
            ) : (
              <div className="space-y-3">
                <CvInput onExtracted={(r) => { setCv(r); setCvText(r.text); setStep(nextStep(true, !!jd)); }} />
                <p className="text-sm text-slate-600">
                  Chưa có CV?{" "}
                  <Link href="/cv-builder" className="rounded font-semibold text-brand-700 underline underline-offset-4 hover:text-brand-900 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-600">
                    Tạo CV chuẩn ATS theo mẫu
                  </Link>
                </p>
              </div>
            )}
          </Step>

          <Step id="buoc-2" n={2} title="Mô tả công việc (JD)" hint="Dán nội dung, link tin tuyển dụng hoặc tải file" done={!!jd}>
            {jd ? (
              <ExtractPreview
                result={jd}
                text={jdText}
                onTextChange={setJdText}
                onReset={() => { setJd(null); setJdText(""); setStep("buoc-2"); }}
              />
            ) : (
              <JdInput onExtracted={(r) => { setJd(r); setJdText(r.text); setStep(nextStep(!!cv, true)); }} />
            )}
          </Step>
        </div>
      </ConsentGate>

      <div id="buoc-3" className={`${cardSurface} relative scroll-mt-24 mt-6 flex flex-col items-center gap-4 p-5 text-center sm:flex-row sm:p-6 sm:text-left`}>
        <span className={`grid h-12 w-12 shrink-0 place-items-center rounded-2xl ${ready ? "bg-cta text-brand-950" : "bg-brand-50 text-brand-700"}`}>
          <Sparkles className="h-6 w-6" aria-hidden />
        </span>
        <div className="min-w-0 flex-1">
          <p className="font-bold text-slate-900">Bước 3 · Phân tích độ phù hợp</p>
          <p className="text-sm text-slate-600" aria-live="polite">
            {analyzing
              ? `${progress} (${elapsed}s — thường mất 20–60 giây)`
              : ready
                ? "Đã sẵn sàng. Kết quả gồm điểm tổng, 6 tiêu chí và từng yêu cầu của JD."
                : "Hoàn tất cả hai bước trên để tiếp tục."}
          </p>
        </div>
        <button
          type="button"
          disabled={!ready || analyzing}
          onClick={runAnalysis}
          className="press group inline-flex min-h-12 shrink-0 items-center gap-2 rounded-full bg-cta px-7 text-base font-bold text-brand-950 shadow-lg shadow-brand-400/30 hover:-translate-y-0.5 hover:shadow-xl hover:brightness-105 disabled:translate-y-0 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-600 focus-visible:ring-offset-2 disabled:cursor-not-allowed disabled:bg-none disabled:bg-slate-200 disabled:text-slate-600 disabled:shadow-none"
        >
          {analyzing ? <LoaderCircle className="h-5 w-5 animate-spin" aria-hidden /> : <Sparkles className="h-5 w-5 transition-transform duration-500 ease-[var(--ease-spring)] group-enabled:group-hover:rotate-12 group-enabled:group-hover:scale-125" aria-hidden />}
          {analyzing ? "Đang phân tích…" : "Phân tích ngay"}
        </button>
      </div>
      {error && (
        <p role="alert" className="mx-auto mt-4 flex max-w-xl items-start gap-2 rounded-xl bg-danger-50 p-3 text-sm text-danger-700 ring-1 ring-danger-200">
          <CircleAlert className="mt-0.5 h-4 w-4 shrink-0" aria-hidden />
          {error}
        </p>
      )}
    </PageHero>
  );
}
