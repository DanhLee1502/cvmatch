"use client";

import { FileUp, LoaderCircle } from "lucide-react";
import { useRef, useState } from "react";

import { Button, ErrorAlert, focusRing } from "@/components/ui";
import { extractCvFile, extractCvText } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import type { ExtractionResult } from "@/types/extraction";
import { SavedCvPicker } from "./SavedCvs";
import { Tabs } from "./Tabs";

const ACCEPT = ".pdf,.docx,.png,.jpg,.jpeg,.webp";
const MAX_MB = 10;

interface Props {
  onExtracted: (r: ExtractionResult) => void;
}

/** 1.1 Upload CV (kéo thả), 1.2 dán CV dạng text, 1.3 ảnh/scan (OCR ở backend), CV đã lưu trong tài khoản. */
export function CvInput({ onExtracted }: Props) {
  const { user } = useAuth();
  const [mode, setMode] = useState<"file" | "text" | "saved">("file");
  const [text, setText] = useState("");
  const [dragging, setDragging] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  async function run(task: () => Promise<ExtractionResult>) {
    setError(null);
    setLoading(true);
    try {
      onExtracted(await task());
    } catch (e) {
      setError(e instanceof Error ? e.message : "Có lỗi xảy ra.");
    } finally {
      setLoading(false);
    }
  }

  function handleFile(file: File | undefined) {
    if (!file) return;
    if (file.size > MAX_MB * 1024 * 1024) {
      setError(`File vượt quá ${MAX_MB}MB.`);
      return;
    }
    run(() => extractCvFile(file));
  }

  return (
    <div className="space-y-3">
      <Tabs
        value={mode}
        onChange={(m) => { setMode(m); setError(null); }}
        options={[
          { value: "file", label: "Upload file" },
          { value: "text", label: "Dán text" },
          ...(user ? [{ value: "saved" as const, label: "CV đã lưu" }] : []),
        ]}
      />

      {mode === "saved" && user ? (
        <SavedCvPicker onPicked={onExtracted} />
      ) : mode === "file" ? (
        <div
          role="button"
          tabIndex={0}
          aria-busy={loading}
          onClick={() => !loading && inputRef.current?.click()}
          onKeyDown={(e) => (e.key === "Enter" || e.key === " ") && !loading && inputRef.current?.click()}
          onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
          onDragLeave={() => setDragging(false)}
          onDrop={(e) => { e.preventDefault(); setDragging(false); if (!loading) handleFile(e.dataTransfer.files[0]); }}
          aria-label="Chọn file CV để tải lên"
          className={`flex h-56 cursor-pointer flex-col items-center justify-center gap-2 rounded-2xl border-2 border-dashed px-4 text-center transition ${focusRing} ${
            dragging ? "border-brand-600 bg-brand-50" : "border-slate-300 hover:border-brand-300 hover:bg-brand-50/40"
          } ${loading ? "cursor-wait opacity-70" : ""}`}
        >
          {loading ? (
            <>
              <LoaderCircle className="h-8 w-8 animate-spin text-brand-700" aria-hidden />
              <p className="text-sm text-slate-600">Đang gửi và đọc CV… (CV dạng ảnh/scan có thể mất 10–30 giây)</p>
            </>
          ) : (
            <>
              <span className="flex h-12 w-12 items-center justify-center rounded-2xl bg-cta text-brand-950 shadow-sm">
                <FileUp className="h-6 w-6" aria-hidden />
              </span>
              <p className="font-medium text-slate-800">Kéo thả CV vào đây hoặc bấm để chọn file</p>
              <p className="text-sm text-slate-500">PDF, DOCX, PNG, JPG, WEBP — tối đa {MAX_MB}MB</p>
              <p className="text-xs text-slate-500">Chụp ảnh: đủ sáng, chụp thẳng và lấy trọn trang CV</p>
            </>
          )}
          <input
            ref={inputRef}
            type="file"
            accept={ACCEPT}
            className="hidden"
            onChange={(e) => { handleFile(e.target.files?.[0]); e.target.value = ""; }}
          />
        </div>
      ) : (
        <div className="space-y-2">
          <textarea
            value={text}
            onChange={(e) => setText(e.target.value)}
            rows={10}
            aria-label="Nội dung CV"
            placeholder="Dán toàn bộ nội dung CV vào đây…"
            className="w-full resize-y rounded-xl border border-slate-300 p-3 text-base focus:border-brand-600 focus:outline-none focus:ring-2 focus:ring-brand-200 sm:text-sm"
          />
          <Button disabled={!text.trim()} loading={loading} onClick={() => run(() => extractCvText(text))}>
            {loading ? "Đang xử lý…" : "Dùng nội dung này"}
          </Button>
        </div>
      )}

      <ErrorAlert message={error} />
    </div>
  );
}
