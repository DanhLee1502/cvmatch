"use client";

import { BriefcaseBusiness, FileText, FilesIcon, ShieldCheck, Trash2, Users } from "lucide-react";
import { useRef, useState } from "react";

import { RankingResult } from "@/components/recruiter/RankingResult";
import { Button, Card, ErrorAlert, TextArea, focusRing, useElapsed } from "@/components/ui";
import { rankFiles } from "@/lib/api";
import { MAX_CANDIDATES, type RankingReport } from "@/types/ranking";
import { ConsentGate } from "@/components/consent/ConsentGate";

const ACCEPT = ".pdf,.docx,.png,.jpg,.jpeg,.webp";
const MAX_MB = 10;

const sizeText = (b: number) => (b < 1024 * 1024 ? `${Math.max(1, Math.round(b / 1024))} KB` : `${(b / 1024 / 1024).toFixed(1)} MB`);

/** Mục 7 — Nhà tuyển dụng: xếp hạng tối đa 30 CV cho một JD. */
export default function RecruiterPage() {
  const [jdText, setJdText] = useState("");
  const [files, setFiles] = useState<File[]>([]);
  const [dragging, setDragging] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [report, setReport] = useState<RankingReport | null>(null);
  const [candidatesAgreed, setCandidatesAgreed] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);
  const elapsed = useElapsed(loading);

  function addFiles(list: FileList | null) {
    if (!list) return;
    const incoming = [...list];
    const tooBig = incoming.filter((f) => f.size > MAX_MB * 1024 * 1024);
    setFiles((cur) => {
      const names = new Set(cur.map((f) => f.name));
      const merged = [...cur, ...incoming.filter((f) => f.size <= MAX_MB * 1024 * 1024 && !names.has(f.name))];
      const skipped = merged.length - MAX_CANDIDATES;
      const msgs = [
        tooBig.length ? `Bỏ qua ${tooBig.length} file vượt quá ${MAX_MB}MB.` : "",
        skipped > 0 ? `Chỉ nhận tối đa ${MAX_CANDIDATES} CV mỗi lần — đã bỏ ${skipped} file cuối.` : "",
      ].filter(Boolean);
      setNotice(msgs.join(" ") || null);
      return merged.slice(0, MAX_CANDIDATES);
    });
  }

  async function run() {
    setError(null);
    setLoading(true);
    try {
      setReport(await rankFiles(jdText, files));
      window.scrollTo({ top: 0, behavior: "smooth" });
    } catch (e) {
      setError(e instanceof Error ? e.message : "Có lỗi xảy ra.");
    } finally {
      setLoading(false);
    }
  }

  const ready = jdText.trim().length > 0 && files.length > 0 && candidatesAgreed;

  return (
    <main className="mx-auto max-w-4xl px-4 py-8 sm:py-12">
      <header className="mb-8">
        <h1 className="flex flex-wrap items-center gap-2 text-2xl font-bold text-slate-900 sm:text-3xl">
          <BriefcaseBusiness className="h-7 w-7 text-brand-600" aria-hidden />
          Xếp hạng <span className="text-gradient">ứng viên</span>
        </h1>
        <p className="mt-1 text-slate-600">Dành cho nhà tuyển dụng: chấm và xếp hạng tối đa {MAX_CANDIDATES} CV cho một vị trí.</p>
      </header>

      <div className="space-y-6">
        {report && (
          <div className="space-y-3">
            <RankingResult report={report} />
            <Button variant="secondary" onClick={() => setReport(null)}>Xếp hạng lô khác</Button>
          </div>
        )}

        {!report && (
          <ConsentGate>
          <div className="space-y-6">
            <Card title="1. Mô tả công việc (JD)" icon={FileText}>
              <TextArea id="rk-jd" label="Nội dung JD" rows={8} value={jdText} onChange={(e) => setJdText(e.target.value)}
                placeholder="Dán JD: yêu cầu bắt buộc, ưu tiên, trách nhiệm…" />
            </Card>

            <Card title={`2. CV ứng viên (${files.length}/${MAX_CANDIDATES})`} icon={Users}>
              <div
                role="button"
                tabIndex={0}
                aria-label="Chọn các file CV để tải lên"
                onClick={() => inputRef.current?.click()}
                onKeyDown={(e) => (e.key === "Enter" || e.key === " ") && inputRef.current?.click()}
                onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
                onDragLeave={() => setDragging(false)}
                onDrop={(e) => { e.preventDefault(); setDragging(false); addFiles(e.dataTransfer.files); }}
                className={`flex h-40 cursor-pointer flex-col items-center justify-center gap-2 rounded-2xl border-2 border-dashed px-4 text-center transition ${focusRing} ${
                  dragging ? "border-brand-500 bg-brand-50" : "border-slate-300 hover:border-brand-300 hover:bg-brand-50/40"
                }`}
              >
                <span className="flex h-11 w-11 items-center justify-center rounded-2xl bg-gradient-to-br from-brand-600 to-accent-600 text-white">
                  <FilesIcon className="h-5 w-5" aria-hidden />
                </span>
                <p className="font-medium text-slate-800">Kéo thả nhiều CV vào đây hoặc bấm để chọn</p>
                <p className="text-sm text-slate-500">PDF, DOCX, PNG, JPG, WEBP — mỗi file tối đa {MAX_MB}MB</p>
                <input ref={inputRef} type="file" multiple accept={ACCEPT} className="hidden"
                  onChange={(e) => { addFiles(e.target.files); e.target.value = ""; }} />
              </div>
              {notice && <p className="mt-2 text-sm text-warning-800" aria-live="polite">{notice}</p>}

              {files.length > 0 && (
                <ul className="mt-4 divide-y divide-slate-100 rounded-xl border border-slate-200">
                  {files.map((f) => (
                    <li key={f.name} className="flex items-center gap-3 px-3 py-2">
                      <FileText className="h-4 w-4 shrink-0 text-slate-400" aria-hidden />
                      <span className="min-w-0 flex-1 truncate text-sm text-slate-800" title={f.name}>{f.name}</span>
                      <span className="text-xs text-slate-500">{sizeText(f.size)}</span>
                      <button type="button" aria-label={`Xoá ${f.name}`} onClick={() => setFiles((xs) => xs.filter((x) => x !== f))}
                        className={`flex h-9 w-9 items-center justify-center rounded-lg text-slate-500 hover:bg-danger-50 hover:text-danger-700 ${focusRing}`}>
                        <Trash2 className="h-4 w-4" aria-hidden />
                      </button>
                    </li>
                  ))}
                </ul>
              )}
            </Card>

            <div className="space-y-3 rounded-2xl bg-white p-4 text-sm text-slate-600 ring-1 ring-slate-200">
              <div className="flex items-start gap-2">
                <ShieldCheck className="mt-0.5 h-5 w-5 shrink-0 text-success-600" aria-hidden />
                <p className="leading-relaxed">
                  Họ tên, email, số điện thoại, ngày sinh, giới tính, quê quán… được <b className="text-slate-800">ẩn trước khi AI chấm</b> để
                  giảm thiên kiến. Kết quả chỉ để tham khảo, không dùng để loại ứng viên tự động.
                </p>
              </div>
              <div className="flex items-start gap-3 border-t border-slate-100 pt-3">
                <span className="-m-3 flex h-11 w-11 shrink-0 items-center justify-center">
                  <input id="rk-candidates-agreed" type="checkbox" checked={candidatesAgreed}
                    onChange={(e) => setCandidatesAgreed(e.target.checked)}
                    className={`h-5 w-5 cursor-pointer rounded accent-brand-600 ${focusRing}`} />
                </span>
                <label htmlFor="rk-candidates-agreed" className="cursor-pointer leading-relaxed text-slate-700">
                  Tôi xác nhận <b>các ứng viên đã đồng ý</b> cho tôi xử lý CV của họ, kể cả gửi tới dịch vụ AI ở nước ngoài để chấm điểm.
                </label>
              </div>
            </div>

            <div className="flex flex-col items-center gap-2">
              <Button onClick={run} loading={loading} disabled={!ready} className="min-h-12 px-8 text-base">
                {loading ? "Đang xếp hạng…" : `Xếp hạng ${files.length || ""} CV`}
              </Button>
              <p className="text-sm text-slate-600" aria-live="polite">
                {loading
                  ? `${elapsed}s — khoảng ${Math.max(1, Math.round(files.length * 0.5))}–${Math.max(2, files.length)} phút cho ${files.length} CV`
                  : ready ? "Mỗi lần xếp hạng tính 5 lượt dùng."
                    : !candidatesAgreed && jdText.trim() && files.length ? "Xác nhận ứng viên đã đồng ý ở ô phía trên."
                      : "Dán JD và thêm ít nhất 1 CV."}
              </p>
              <ErrorAlert message={error} />
            </div>
          </div>
          </ConsentGate>
        )}
      </div>
    </main>
  );
}
