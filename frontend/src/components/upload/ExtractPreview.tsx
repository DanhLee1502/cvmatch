"use client";

import { RotateCcw, TriangleAlert } from "lucide-react";

import { AtsIssueList } from "@/components/ats/AtsIssueList";
import { METHOD_LABEL, type ExtractionResult } from "@/types/extraction";

interface Props {
  result: ExtractionResult;
  text: string;
  onTextChange: (t: string) => void;
  onReset: () => void;
}

/** 1.6 — Xem trước nội dung đã trích xuất và sửa nếu đọc sai; 2.7 — cảnh báo bố cục ATS. */
export function ExtractPreview({ result, text, onTextChange, onReset }: Props) {
  const edited = text !== result.text;
  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center gap-2 text-xs">
        <span className="rounded-full bg-brand-50 px-2.5 py-1 font-medium text-brand-700">
          {METHOD_LABEL[result.method]}
        </span>
        {result.source && (
          <span className="max-w-[16rem] truncate text-slate-500" title={result.source}>
            {result.title || result.source}
          </span>
        )}
        {result.page_count ? <span className="text-slate-500">{result.page_count} trang</span> : null}
        <span className="text-slate-500">{text.length.toLocaleString("vi-VN")} ký tự</span>
        {edited && <span className="rounded-full bg-warning-50 px-2.5 py-1 font-medium text-warning-800">Đã chỉnh sửa</span>}
        <button
          type="button"
          onClick={onReset}
          className="ml-auto min-h-9 rounded-lg px-2 font-medium text-slate-600 transition hover:bg-danger-50 hover:text-danger-700 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-600"
        >
          Chọn lại
        </button>
      </div>

      {result.warnings.length > 0 && (
        <ul className="space-y-1.5 rounded-xl border border-warning-200 bg-warning-50 p-3 text-sm text-warning-900">
          {result.warnings.map((w) => (
            <li key={w} className="flex items-start gap-2">
              <TriangleAlert className="mt-0.5 h-4 w-4 shrink-0 text-warning-700" aria-hidden />
              <span>{w}</span>
            </li>
          ))}
        </ul>
      )}

      <AtsIssueList issues={result.ats_issues ?? []} />

      <label className="block">
        <span className="mb-1 block text-sm text-slate-600">Kiểm tra lại nội dung, sửa trực tiếp nếu bị đọc sai:</span>
        <textarea
          value={text}
          onChange={(e) => onTextChange(e.target.value)}
          rows={14}
          className="w-full resize-y rounded-xl border border-slate-300 p-3 font-mono text-sm leading-relaxed focus:border-brand-600 focus:outline-none focus:ring-2 focus:ring-brand-200"
        />
      </label>
      {edited && (
        <button
          type="button"
          onClick={() => onTextChange(result.text)}
          className="inline-flex min-h-9 items-center gap-1.5 rounded-lg px-2 text-sm text-slate-600 transition hover:bg-slate-100 hover:text-slate-900 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-600"
        >
          <RotateCcw className="h-4 w-4" aria-hidden />
          Khôi phục bản gốc
        </button>
      )}
    </div>
  );
}
