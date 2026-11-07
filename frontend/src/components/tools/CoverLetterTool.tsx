"use client";

import { Mail } from "lucide-react";
import { useState } from "react";

import { Button, Card, CopyButton, ErrorAlert, Segmented, TextArea, WarningList, useElapsed } from "@/components/ui";
import { writeCoverLetter } from "@/lib/api";
import { TONE_LABEL, type CoverLetter, type Language, type Tone } from "@/types/career";

/** 5.1 — Thư xin việc dựa trên CV + JD; cảnh báo nếu thư có số liệu không có trong CV. */
export function CoverLetterTool({ cvText, jdText, onJdChange }: { cvText: string; jdText: string; onJdChange: (t: string) => void }) {
  const [language, setLanguage] = useState<Language>("vi");
  const [tone, setTone] = useState<Tone>("professional");
  const [company, setCompany] = useState("");
  const [result, setResult] = useState<CoverLetter | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const elapsed = useElapsed(loading);

  async function run() {
    setError(null);
    setLoading(true);
    try {
      setResult(await writeCoverLetter({ cv_text: cvText, jd_text: jdText, language, tone, company_name: company.trim() || null }));
    } catch (e) {
      setError(e instanceof Error ? e.message : "Có lỗi xảy ra.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="space-y-6">
      <Card title="Thư xin việc" icon={Mail}>
        <div className="space-y-4">
          <TextArea id="cl-jd" label="Mô tả công việc (JD)" rows={8} value={jdText} onChange={(e) => onJdChange(e.target.value)}
            placeholder="Dán JD của vị trí bạn ứng tuyển…" />
          <div className="grid gap-4 sm:grid-cols-2">
            <div className="space-y-1">
              <label htmlFor="cl-company" className="block text-sm font-medium text-slate-700">Tên công ty (không bắt buộc)</label>
              <input id="cl-company" value={company} onChange={(e) => setCompany(e.target.value)} maxLength={200}
                placeholder="Vd: FPT Software"
                className="min-h-11 w-full rounded-xl border border-slate-300 px-3 text-base focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-200 sm:text-sm" />
            </div>
            <div className="space-y-1">
              <span className="block text-sm font-medium text-slate-700">Ngôn ngữ</span>
              <Segmented label="Ngôn ngữ thư" value={language} onChange={setLanguage}
                options={[{ value: "vi", label: "Tiếng Việt" }, { value: "en", label: "English" }]} />
            </div>
          </div>
          <div className="space-y-1">
            <span className="block text-sm font-medium text-slate-700">Giọng văn</span>
            <Segmented label="Giọng văn" value={tone} onChange={setTone}
              options={(Object.keys(TONE_LABEL) as Tone[]).map((t) => ({ value: t, label: TONE_LABEL[t] }))} />
          </div>
          <div className="flex flex-wrap items-center gap-3">
            <Button onClick={run} loading={loading} disabled={!cvText.trim() || !jdText.trim()}>
              {loading ? "Đang viết thư…" : "Viết thư xin việc"}
            </Button>
            <span className="text-sm text-slate-600" aria-live="polite">
              {loading ? `${elapsed}s — thường mất 10–40 giây` : !cvText.trim() ? "Nhập CV ở trên trước." : ""}
            </span>
          </div>
          <ErrorAlert message={error} />
        </div>
      </Card>

      {result && (
        <Card title="Thư của bạn" actions={<CopyButton text={result.letter} label="Sao chép thư" />}>
          <WarningList items={result.warnings} title="Kiểm tra trước khi gửi" />
          <article className="mt-3 whitespace-pre-line rounded-xl bg-slate-50 p-4 leading-relaxed text-slate-800 ring-1 ring-slate-200 sm:p-5">
            {result.letter}
          </article>
          <p className="mt-2 text-sm text-slate-500">{result.word_count.toLocaleString("vi-VN")} từ · Hãy đọc lại và chỉnh theo giọng văn của bạn.</p>
        </Card>
      )}
    </div>
  );
}
