"use client";

import { Check, Copy, Download, ExternalLink, Share2 } from "lucide-react";
import { useMemo, useState } from "react";

import { Button, focusRing } from "@/components/ui";
import { shareUrl, type SharePayload } from "@/lib/share";
import type { AnalysisResult } from "@/types/analysis";

/** Tóm tắt có thể chia sẻ — chỉ điểm, vị trí, mức độ, số yêu cầu bắt buộc đáp ứng, vài kỹ năng. Không có CV. */
export function sharePayloadFrom(result: AnalysisResult): SharePayload {
  const required = result.requirements.filter((r) => r.category === "required_skill");
  return {
    t: result.job_title,
    s: Math.round(result.overall_score),
    v: result.verdict,
    m: required.filter((r) => r.status === "met").length,
    r: required.length,
    k: result.matched_skills.slice(0, 4),
  };
}

/** Chia sẻ kết quả: link (kèm ảnh xem trước cho Facebook/Zalo), nút chia sẻ của điện thoại, tải ảnh. */
export function ShareResult({ result }: { result: AnalysisResult }) {
  const payload = useMemo(() => sharePayloadFrom(result), [result]);
  const url = useMemo(() => shareUrl(payload), [payload]);
  const [copied, setCopied] = useState(false);
  const [busy, setBusy] = useState(false);
  const text = `CV của mình khớp ${payload.s}/100 với vị trí ${payload.t || "mình đang ứng tuyển"} — thử chấm CV của bạn trên CVMatch:`;
  const canShare = typeof navigator !== "undefined" && typeof navigator.share === "function";

  async function copy() {
    try {
      await navigator.clipboard.writeText(url);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      window.prompt("Sao chép đường dẫn này:", url);
    }
  }

  async function downloadImage() {
    setBusy(true);
    try {
      const res = await fetch(`${new URL(url).pathname}/opengraph-image`);
      if (!res.ok) throw new Error(String(res.status));
      const blob = await res.blob();
      const a = document.createElement("a");
      a.href = URL.createObjectURL(blob);
      a.download = `CVMatch-${payload.s}.png`;
      a.click();
      setTimeout(() => URL.revokeObjectURL(a.href), 1000);
    } catch {
      window.open(`${new URL(url).pathname}/opengraph-image`, "_blank", "noopener");
    } finally {
      setBusy(false);
    }
  }

  return (
    <section aria-labelledby="share-heading" className="rounded-3xl border border-brand-100 bg-white p-5 shadow-lg shadow-brand-900/5 sm:p-7">
      <h2 id="share-heading" className="flex items-center gap-2 text-lg font-semibold text-slate-900">
        <Share2 className="h-5 w-5 text-brand-700" aria-hidden /> Chia sẻ kết quả
      </h2>
      <p className="mb-4 mt-1 text-sm text-slate-600">
        Chỉ chia sẻ điểm, vị trí và số yêu cầu đáp ứng — <b className="text-slate-800">không kèm CV, tên hay thông tin liên hệ</b>.
      </p>
      <div className="flex flex-wrap gap-2">
        {canShare && (
          <Button icon={Share2} onClick={() => navigator.share({ title: "Kết quả CVMatch", text, url }).catch(() => {})}>
            Chia sẻ
          </Button>
        )}
        <a href={`https://www.facebook.com/sharer/sharer.php?u=${encodeURIComponent(url)}`} target="_blank" rel="noopener noreferrer"
          className={`inline-flex min-h-11 items-center gap-2 rounded-xl border border-slate-300 bg-white px-4 text-sm font-medium text-slate-700 hover:bg-slate-50 ${focusRing}`}>
          <ExternalLink className="h-4 w-4" aria-hidden /> Facebook<span className="sr-only"> (mở tab mới)</span>
        </a>
        <Button variant="secondary" icon={copied ? Check : Copy} onClick={copy}>{copied ? "Đã sao chép" : "Sao chép link"}</Button>
        <Button variant="secondary" icon={Download} loading={busy} onClick={downloadImage}>Tải ảnh</Button>
      </div>
    </section>
  );
}
