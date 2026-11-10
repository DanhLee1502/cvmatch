"use client";

import { Eye, FilePenLine, PenLine, RotateCcw, TriangleAlert, Undo2 } from "lucide-react";
import { useId, useMemo, useState } from "react";

import { ConfirmButton } from "@/components/account/ConfirmButton";
import { Button, cardSurface, focusRing } from "@/components/ui";
import { SaveCvButton } from "@/components/upload/SavedCvs";
import { cvName, parseCv, safeFileName } from "@/lib/cvDocument";
import { CvDocument } from "./CvDocument";
import { CvExportButtons } from "./CvExport";

/** Bản CV đã sửa: sửa trực tiếp (hoặc nhận gợi ý được "Áp dụng" từ phần gợi ý), xem trước theo mẫu, tải PDF/Word/.txt
 *  và lưu vào tài khoản. Trạng thái nằm ở SuggestionPanel để thẻ gợi ý và ô soạn thảo dùng chung. */
export function CvEditor({ value, onChange, original, canUndo, onUndo, onReset, pending, jobTitle, editorRef }: {
  value: string;
  onChange: (text: string) => void;
  original: string;
  canUndo: boolean;
  onUndo: () => void;
  onReset: () => void;
  pending: { token: string; index: number }[];
  jobTitle: string;
  editorRef: React.RefObject<HTMLTextAreaElement | null>;
}) {
  const id = useId();
  const [tab, setTab] = useState<"edit" | "preview">("edit");
  const blocks = useMemo(() => parseCv(value), [value]);
  const name = useMemo(() => cvName(value), [value]);
  const fileName = safeFileName("CV", name, jobTitle);
  const dirty = value !== original;

  /** Chọn chỗ trống trong ô soạn thảo để người dùng gõ đè số liệu thật. */
  function jumpTo(index: number, length: number) {
    setTab("edit");
    requestAnimationFrame(() => {
      const el = editorRef.current;
      if (!el) return;
      el.focus();
      el.setSelectionRange(index, index + length);
    });
  }

  const tabBtn = (key: "edit" | "preview", label: string, Icon: typeof Eye) => (
    <button
      type="button"
      role="tab"
      id={`${id}-tab-${key}`}
      aria-selected={tab === key}
      aria-controls={`${id}-panel-${key}`}
      onClick={() => setTab(key)}
      className={`inline-flex min-h-11 flex-1 items-center justify-center gap-2 rounded-xl px-4 text-sm font-semibold transition ${focusRing} ${
        tab === key ? "bg-white text-brand-800 shadow-sm" : "text-slate-600 hover:text-slate-900"
      }`}
    >
      <Icon className="h-4 w-4" aria-hidden /> {label}
    </button>
  );

  return (
    <section id="cv-editor" aria-labelledby={`${id}-title`} className={`${cardSurface} scroll-mt-24 p-5 sm:p-7`}>
      <div className="flex items-start gap-3">
        <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-brand-50 text-brand-700 ring-1 ring-brand-100">
          <FilePenLine className="h-5 w-5" aria-hidden />
        </span>
        <div className="min-w-0">
          <h2 id={`${id}-title`} className="text-lg font-semibold text-slate-900">Sửa CV &amp; tải về</h2>
          <p className="mt-0.5 max-w-2xl text-sm leading-relaxed text-slate-600">
            Bấm <b className="font-semibold text-slate-800">Áp dụng vào CV</b> ở từng gợi ý hoặc sửa trực tiếp bên dưới, rồi tải
            về PDF hay Word. File dùng mẫu một cột dễ đọc cho hệ thống lọc hồ sơ (ATS), không giữ bố cục, màu hay ảnh của
            file gốc.
          </p>
        </div>
      </div>

      {/* Điện thoại: chuyển qua lại giữa sửa và xem trước. Màn hình rộng: hiện cả hai cạnh nhau */}
      <div role="tablist" aria-label="Chế độ" className="mt-5 flex gap-1 rounded-2xl bg-slate-100 p-1 lg:hidden">
        {tabBtn("edit", "Sửa", PenLine)}
        {tabBtn("preview", "Xem trước", Eye)}
      </div>

      <div className="mt-4 grid gap-5 lg:mt-5 lg:grid-cols-2">
        <div id={`${id}-panel-edit`} role="tabpanel" aria-labelledby={`${id}-tab-edit`}
          className={`${tab === "edit" ? "flex" : "hidden"} min-w-0 flex-col gap-2 lg:flex`}>
          <div className="flex flex-wrap items-center justify-between gap-2">
            <label htmlFor={`${id}-text`} className="text-sm font-semibold text-slate-800">Nội dung CV</label>
            <div className="flex flex-wrap gap-2">
              <button type="button" onClick={onUndo} disabled={!canUndo}
                className={`inline-flex min-h-11 items-center gap-1.5 rounded-xl border border-slate-300 bg-white px-3 text-sm font-medium text-slate-700 transition hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-50 ${focusRing}`}>
                <Undo2 className="h-4 w-4" aria-hidden /> Hoàn tác
              </button>
              {dirty && (
                <ConfirmButton icon={RotateCcw} label="Khôi phục CV gốc" confirmLabel="Khôi phục"
                  question="Bỏ mọi chỉnh sửa, quay về CV gốc?" onConfirm={async () => onReset()} />
              )}
            </div>
          </div>
          <textarea
            ref={editorRef}
            id={`${id}-text`}
            value={value}
            onChange={(e) => onChange(e.target.value)}
            spellCheck={false}
            aria-describedby={`${id}-hint`}
            className="min-h-[28rem] w-full resize-y rounded-2xl border border-slate-300 bg-white p-4 text-base leading-relaxed text-slate-900 outline-none transition focus:border-brand-600 focus:ring-2 focus:ring-brand-200 sm:text-sm lg:min-h-[36rem]"
          />
          <p id={`${id}-hint`} className="text-xs leading-relaxed text-slate-500">
            Dòng đầu là họ tên. Dòng VIẾT HOA hoặc bắt đầu bằng <code className="rounded bg-slate-100 px-1">#</code> là tiêu đề
            mục; dòng bắt đầu bằng <code className="rounded bg-slate-100 px-1">-</code> là gạch đầu dòng. Xem trước để kiểm
            tra bố cục.
          </p>
        </div>

        <div id={`${id}-panel-preview`} role="tabpanel" aria-labelledby={`${id}-tab-preview`}
          className={`${tab === "preview" ? "block" : "hidden"} min-w-0 lg:block`}>
          <p className="mb-2 hidden text-sm font-semibold text-slate-800 lg:block">Xem trước</p>
          <div className="max-h-[40rem] overflow-auto rounded-2xl border border-slate-200 bg-slate-50 p-3 sm:p-4">
            <div className="mx-auto max-w-[48rem] rounded-lg bg-white p-5 shadow-sm ring-1 ring-slate-200 sm:p-8">
              <CvDocument blocks={blocks} markPlaceholders />
            </div>
          </div>
        </div>
      </div>

      {pending.length > 0 && (
        <div role="status" className="mt-5 rounded-2xl border border-warning-200 bg-warning-50 p-4 text-sm text-warning-900">
          <p className="flex items-start gap-2 font-semibold">
            <TriangleAlert className="mt-0.5 h-4 w-4 shrink-0" aria-hidden />
            Còn {pending.length} chỗ trống chưa điền số liệu thật
          </p>
          <p className="mt-1 leading-relaxed">
            Bấm vào từng chỗ để chọn rồi gõ đè con số thật của bạn. Không có số liệu thật thì xoá phần đó — đừng để nguyên
            hay tự bịa.
          </p>
          <div className="mt-3 flex flex-wrap gap-2">
            {pending.map((p) => (
              <Button key={`${p.index}-${p.token}`} variant="secondary" className="min-h-11 !px-3"
                onClick={() => jumpTo(p.index, p.token.length)}>
                {p.token}
              </Button>
            ))}
          </div>
        </div>
      )}

      <div className="mt-5 flex flex-col gap-4 border-t border-brand-100 pt-5">
        <CvExportButtons text={value} blocks={blocks} fileName={fileName} />
        <SaveCvButton cvText={value} defaultName={safeFileName(name ? `CV ${name}` : "CV đã sửa", jobTitle).slice(0, 100)} />
      </div>
    </section>
  );
}
