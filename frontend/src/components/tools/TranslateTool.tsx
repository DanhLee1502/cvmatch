"use client";

import { Languages } from "lucide-react";
import { useState } from "react";

import { Button, Card, CopyButton, ErrorAlert, Segmented, WarningList, useElapsed } from "@/components/ui";
import { translateCv } from "@/lib/api";
import type { Language, TranslatedCV } from "@/types/career";

/** 5.4 — Dịch CV Việt ↔ Anh, giữ nguyên số liệu; cảnh báo nếu bản dịch làm mất/thêm số. */
export function TranslateTool({ cvText }: { cvText: string }) {
  const [target, setTarget] = useState<Language>("en");
  const [result, setResult] = useState<TranslatedCV | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const elapsed = useElapsed(loading);

  async function run() {
    setError(null);
    setLoading(true);
    try {
      setResult(await translateCv(cvText, target));
    } catch (e) {
      setError(e instanceof Error ? e.message : "Có lỗi xảy ra.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="space-y-6">
      <Card title="Dịch CV" icon={Languages}>
        <div className="space-y-4">
          <div className="space-y-1">
            <span className="block text-sm font-medium text-slate-700">Dịch sang</span>
            <Segmented label="Ngôn ngữ đích" value={target} onChange={setTarget}
              options={[{ value: "en", label: "Tiếng Anh" }, { value: "vi", label: "Tiếng Việt" }]} />
          </div>
          <div className="flex flex-wrap items-center gap-3">
            <Button onClick={run} loading={loading} disabled={!cvText.trim()}>
              {loading ? "Đang dịch…" : "Dịch CV"}
            </Button>
            <span className="text-sm text-slate-600" aria-live="polite">
              {loading ? `${elapsed}s — thường mất 15–60 giây` : !cvText.trim() ? "Nhập CV ở trên trước." : "Tên riêng, công nghệ và số liệu được giữ nguyên."}
            </span>
          </div>
          <ErrorAlert message={error} />
        </div>
      </Card>

      {result && (
        <Card title={target === "en" ? "CV tiếng Anh" : "CV tiếng Việt"} actions={<CopyButton text={result.text} label="Sao chép bản dịch" />}>
          <WarningList items={result.warnings} title="Cần kiểm tra" />
          <pre className="mt-3 whitespace-pre-wrap break-words rounded-xl bg-slate-50 p-4 font-sans text-sm leading-relaxed text-slate-800 ring-1 ring-slate-200 sm:p-5">
            {result.text}
          </pre>
        </Card>
      )}
    </div>
  );
}
