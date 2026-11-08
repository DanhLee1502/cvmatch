"use client";

import { useState } from "react";

import { Button, ErrorAlert } from "@/components/ui";
import { extractJdText, extractJdUrl } from "@/lib/api";
import type { ExtractionResult } from "@/types/extraction";
import { Tabs } from "./Tabs";

interface Props {
  onExtracted: (r: ExtractionResult) => void;
}

/** 1.4 Dán JD dạng text, 1.5 dán link tin tuyển dụng. */
export function JdInput({ onExtracted }: Props) {
  const [mode, setMode] = useState<"text" | "url">("text");
  const [text, setText] = useState("");
  const [url, setUrl] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function submit() {
    setError(null);
    setLoading(true);
    try {
      onExtracted(mode === "text" ? await extractJdText(text) : await extractJdUrl(url.trim()));
    } catch (e) {
      const msg = e instanceof Error ? e.message : "Có lỗi xảy ra.";
      setError(msg);
      // Không lấy được từ link → chuyển sang dán text cho tiện
      if (mode === "url" && msg.includes("dán")) setMode("text");
    } finally {
      setLoading(false);
    }
  }

  const canSubmit = mode === "text" ? text.trim().length > 0 : /^https?:\/\/\S+$/i.test(url.trim());

  return (
    <div className="space-y-3">
      <Tabs
        value={mode}
        onChange={(m) => { setMode(m); setError(null); }}
        options={[
          { value: "text", label: "Dán text" },
          { value: "url", label: "Dán link" },
        ]}
      />

      {mode === "text" ? (
        <textarea
          value={text}
          onChange={(e) => setText(e.target.value)}
          rows={10}
          aria-label="Nội dung JD"
          placeholder="Dán nội dung mô tả công việc (JD): yêu cầu, trách nhiệm, quyền lợi…"
          className="w-full resize-y rounded-xl border border-slate-300 p-3 text-base focus:border-brand-600 focus:outline-none focus:ring-2 focus:ring-brand-200 sm:text-sm"
        />
      ) : (
        <div className="space-y-1">
          <input
            type="url"
            value={url}
            onChange={(e) => setUrl(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && canSubmit && !loading && submit()}
            aria-label="Link tin tuyển dụng"
            placeholder="https://www.topcv.vn/viec-lam/…"
            className="min-h-11 w-full rounded-xl border border-slate-300 px-3 text-base focus:border-brand-600 focus:outline-none focus:ring-2 focus:ring-brand-200 sm:text-sm"
          />
          <p className="text-sm text-slate-500">
            Hỗ trợ đa số trang tuyển dụng công khai. LinkedIn và các trang cần đăng nhập: hãy dán text.
          </p>
        </div>
      )}

      <Button disabled={!canSubmit} loading={loading} onClick={submit}>
        {loading ? (mode === "url" ? "Đang lấy nội dung…" : "Đang xử lý…") : mode === "url" ? "Lấy JD từ link" : "Dùng nội dung này"}
      </Button>

      <ErrorAlert message={error} />
    </div>
  );
}
