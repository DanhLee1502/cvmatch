"use client";

import { BookmarkCheck, BookmarkPlus, ChevronDown, FileText, LoaderCircle } from "lucide-react";
import Link from "next/link";
import { useEffect, useId, useState } from "react";

import { ConfirmButton } from "@/components/account/ConfirmButton";
import { CvDocument } from "@/components/cv/CvDocument";
import { CvExportButtons } from "@/components/cv/CvExport";
import { Button, CopyButton, ErrorAlert, focusRing } from "@/components/ui";
import { parseCv, safeFileName } from "@/lib/cvDocument";
import { deleteSavedCv, getSavedCv, listSavedCvs, saveCv } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { fmtDate, type SavedCv, type SavedCvItem } from "@/types/account";
import type { ExtractionResult } from "@/types/extraction";

const errorText = (e: unknown) => (e instanceof Error ? e.message : "Có lỗi xảy ra.");

/** Tải danh sách CV đã lưu của người đang đăng nhập. */
function useSavedCvs() {
  const { user } = useAuth();
  const [items, setItems] = useState<SavedCvItem[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    if (!user) return;
    let alive = true;
    listSavedCvs()
      .then((xs) => { if (alive) setItems(xs); })
      .catch((e) => { if (alive) setError(errorText(e)); });
    return () => { alive = false; };
  }, [user]);
  return { items, setItems, error };
}

/** Tab "CV đã lưu" khi nhập CV: chọn một CV trong tài khoản để dùng ngay (không cần tải file lại). */
export function SavedCvPicker({ onPicked }: { onPicked: (r: ExtractionResult) => void }) {
  const { items, error } = useSavedCvs();
  const [opening, setOpening] = useState<number | null>(null);
  const [openError, setOpenError] = useState<string | null>(null);

  async function pick(it: SavedCvItem) {
    setOpenError(null);
    setOpening(it.id);
    try {
      const cv = await getSavedCv(it.id);
      onPicked({ text: cv.cv_text, method: "saved", char_count: cv.cv_text.length, source: cv.name, warnings: [] });
    } catch (e) {
      setOpenError(errorText(e));
    } finally {
      setOpening(null);
    }
  }

  if (error) return <ErrorAlert message={error} />;
  if (!items) return <div className="h-32 animate-pulse rounded-2xl bg-slate-100" aria-busy="true" aria-label="Đang tải CV đã lưu" />;
  if (items.length === 0) {
    return (
      <p className="rounded-2xl border border-dashed border-slate-300 px-4 py-8 text-center text-sm text-slate-600">
        Bạn chưa lưu CV nào. Sau khi tải CV lên, bấm <b className="text-slate-800">Lưu CV vào tài khoản</b> để lần sau chọn lại ở đây.
      </p>
    );
  }
  return (
    <div className="space-y-2">
      <ul className="space-y-2">
        {items.map((it) => (
          <li key={it.id}>
            <button type="button" disabled={opening !== null} onClick={() => pick(it)}
              className={`flex min-h-14 w-full items-center gap-3 rounded-2xl border border-slate-200 bg-white p-3 text-left transition hover:border-brand-300 hover:bg-brand-50/50 disabled:cursor-wait ${focusRing}`}>
              <span className="grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-brand-50 text-brand-700">
                {opening === it.id ? <LoaderCircle className="h-5 w-5 animate-spin" aria-hidden /> : <FileText className="h-5 w-5" aria-hidden />}
              </span>
              <span className="min-w-0 flex-1">
                <span className="block truncate font-semibold text-slate-900">{it.name}</span>
                <span className="block text-xs text-slate-500">
                  {it.char_count.toLocaleString("vi-VN")} ký tự · cập nhật {fmtDate(it.updated_at)}
                </span>
              </span>
              <span className="shrink-0 text-sm font-semibold text-brand-700">Dùng CV này</span>
            </button>
          </li>
        ))}
      </ul>
      <ErrorAlert message={openError} />
    </div>
  );
}

/** Nút lưu CV đang dùng vào tài khoản (đặt tên để chọn lại sau). Khách thấy lời mời đăng nhập. */
export function SaveCvButton({ cvText, defaultName }: { cvText: string; defaultName?: string | null }) {
  const id = useId();
  const { user, loading } = useAuth();
  const [open, setOpen] = useState(false);
  const [name, setName] = useState("");
  const [busy, setBusy] = useState(false);
  const [savedAs, setSavedAs] = useState<{ name: string; text: string } | null>(null);
  const [error, setError] = useState<string | null>(null);

  if (loading || !cvText.trim()) return null;
  if (!user) {
    return (
      <p className="text-sm text-slate-600">
        <Link href="/login" className={`rounded font-semibold text-brand-700 underline-offset-4 hover:underline ${focusRing}`}>Đăng nhập</Link>
        {" "}để lưu CV này và dùng lại lần sau.
      </p>
    );
  }
  // Đã lưu và chưa sửa nội dung → báo đã lưu; sửa CV sau đó thì cho lưu lại
  if (savedAs && savedAs.text === cvText && !open) {
    return (
      <p role="status" className="flex flex-wrap items-center gap-1.5 text-sm text-success-700">
        <BookmarkCheck className="h-4 w-4" aria-hidden /> Đã lưu vào tài khoản với tên <b>{savedAs.name}</b>.
      </p>
    );
  }

  async function save() {
    setError(null);
    setBusy(true);
    try {
      const cv = await saveCv(name.trim(), cvText);
      setSavedAs({ name: cv.name, text: cvText });
      setOpen(false);
    } catch (e) {
      setError(errorText(e));
    } finally {
      setBusy(false);
    }
  }

  if (!open) {
    return (
      <Button variant="secondary" icon={BookmarkPlus}
        onClick={() => { setName(savedAs?.name || (defaultName || "").replace(/\.(pdf|docx|png|jpe?g|webp)$/i, "").slice(0, 100) || "CV của tôi"); setOpen(true); }}>
        {savedAs ? "Lưu lại bản đã sửa" : "Lưu CV vào tài khoản"}
      </Button>
    );
  }
  return (
    <div className="space-y-2 rounded-2xl border border-brand-100 bg-brand-50/40 p-3">
      <label htmlFor={`${id}-n`} className="block text-sm font-medium text-slate-700">Tên CV <span className="font-normal text-slate-500">(trùng tên sẽ ghi đè bản cũ)</span></label>
      <div className="flex flex-wrap gap-2">
        <input id={`${id}-n`} value={name} maxLength={100} onChange={(e) => setName(e.target.value)}
          onKeyDown={(e) => { if (e.key === "Enter" && name.trim()) save(); }}
          placeholder="Vd: CV Backend 2026"
          className="min-h-11 min-w-0 flex-1 rounded-xl border border-slate-300 bg-white px-3 text-base focus:border-brand-600 focus:outline-none focus:ring-2 focus:ring-brand-200 sm:text-sm" />
        <Button icon={BookmarkPlus} loading={busy} disabled={!name.trim()} onClick={save}>Lưu</Button>
        <button type="button" onClick={() => { setOpen(false); setError(null); }}
          className={`min-h-11 rounded-xl px-3 text-sm font-medium text-slate-600 hover:bg-white ${focusRing}`}>Huỷ</button>
      </div>
      <p className="text-xs text-slate-500">Chỉ lưu phần chữ của CV, không lưu file gốc. Xoá bất cứ lúc nào ở trang Tài khoản.</p>
      <ErrorAlert message={error} />
    </div>
  );
}

/** Nội dung một CV đã lưu: xem theo mẫu, sao chép, tải PDF/Word/.txt. */
function SavedCvView({ cv }: { cv: SavedCv }) {
  const [raw, setRaw] = useState(false);
  const blocks = parseCv(cv.cv_text);
  return (
    <div className="space-y-3 pb-3">
      <div className="flex flex-wrap items-center gap-2">
        <div role="group" aria-label="Cách hiển thị" className="flex gap-1 rounded-xl bg-slate-100 p-1">
          {[{ v: false, label: "Theo mẫu" }, { v: true, label: "Chữ gốc" }].map((o) => (
            <button key={o.label} type="button" aria-pressed={raw === o.v} onClick={() => setRaw(o.v)}
              className={`min-h-9 rounded-lg px-3 text-sm font-semibold ${focusRing} ${raw === o.v ? "bg-white text-brand-800 shadow-sm" : "text-slate-600 hover:text-slate-900"}`}>
              {o.label}
            </button>
          ))}
        </div>
        <CopyButton text={cv.cv_text} label="Sao chép nội dung" />
      </div>
      <div className="max-h-[32rem] overflow-auto rounded-2xl border border-slate-200 bg-slate-50 p-3 sm:p-4">
        {raw ? (
          <pre className="whitespace-pre-wrap break-words font-sans text-sm leading-relaxed text-slate-800">{cv.cv_text}</pre>
        ) : (
          <div className="mx-auto max-w-[48rem] rounded-lg bg-white p-5 shadow-sm ring-1 ring-slate-200 sm:p-8">
            <CvDocument blocks={blocks} />
          </div>
        )}
      </div>
      <CvExportButtons text={cv.cv_text} blocks={blocks} fileName={safeFileName(cv.name)} />
    </div>
  );
}

/** Trang Tài khoản: xem (bấm vào tên CV), tải về và xoá các CV đã lưu. */
export function SavedCvManager() {
  const { items, setItems, error } = useSavedCvs();
  const [delError, setDelError] = useState<string | null>(null);
  const [openId, setOpenId] = useState<number | null>(null);
  const [loaded, setLoaded] = useState<Record<number, SavedCv>>({});
  const [loadingId, setLoadingId] = useState<number | null>(null);
  const [openError, setOpenError] = useState<string | null>(null);

  async function toggle(it: SavedCvItem) {
    setOpenError(null);
    if (openId === it.id) {
      setOpenId(null);
      return;
    }
    // CV vừa được lưu đè (updated_at mới) thì tải lại nội dung
    if (loaded[it.id]?.updated_at === it.updated_at) {
      setOpenId(it.id);
      return;
    }
    setLoadingId(it.id);
    try {
      const cv = await getSavedCv(it.id);
      setLoaded((m) => ({ ...m, [it.id]: cv }));
      setOpenId(it.id);
    } catch (e) {
      setOpenError(errorText(e));
    } finally {
      setLoadingId(null);
    }
  }

  async function remove(cvId: number) {
    setDelError(null);
    try {
      await deleteSavedCv(cvId);
      setItems((xs) => xs?.filter((x) => x.id !== cvId) ?? null);
      if (openId === cvId) setOpenId(null);
    } catch (e) {
      setDelError(errorText(e));
    }
  }

  if (error) return <ErrorAlert message={error} />;
  if (!items) return <div className="h-24 animate-pulse rounded-2xl bg-slate-100" aria-busy="true" aria-label="Đang tải CV đã lưu" />;
  return (
    <div className="space-y-3">
      {items.length === 0 ? (
        <p className="text-sm text-slate-600">
          Chưa có CV nào. Khi phân tích hoặc dùng công cụ, bấm <b className="text-slate-800">Lưu CV vào tài khoản</b> để lần sau
          chọn lại ở tab &ldquo;CV đã lưu&rdquo; mà không cần tải file.
        </p>
      ) : (
        <ul className="divide-y divide-brand-100">
          {items.map((it) => {
            const open = openId === it.id;
            return (
              <li key={it.id}>
                <div className="flex items-center gap-2 py-2">
                  <button type="button" onClick={() => toggle(it)} aria-expanded={open} aria-controls={`saved-cv-${it.id}`}
                    className={`flex min-h-12 min-w-0 flex-1 items-center gap-3 rounded-xl px-2 text-left transition hover:bg-brand-50/60 ${focusRing}`}>
                    {loadingId === it.id
                      ? <LoaderCircle className="h-5 w-5 shrink-0 animate-spin text-brand-700" aria-hidden />
                      : <FileText className="h-5 w-5 shrink-0 text-brand-700" aria-hidden />}
                    <span className="min-w-0 flex-1">
                      <span className="block truncate font-medium text-slate-900">{it.name}</span>
                      <span className="block text-xs text-slate-500">{it.char_count.toLocaleString("vi-VN")} ký tự · cập nhật {fmtDate(it.updated_at)}</span>
                    </span>
                    <span className="hidden shrink-0 text-sm font-semibold text-brand-700 sm:inline">{open ? "Thu gọn" : "Xem"}</span>
                    <ChevronDown className={`h-5 w-5 shrink-0 text-slate-400 transition ${open ? "rotate-180" : ""}`} aria-hidden />
                  </button>
                  <ConfirmButton compact label={`Xoá CV ${it.name}`} confirmLabel="Xoá" question="Xoá CV này?" onConfirm={() => remove(it.id)} />
                </div>
                {open && loaded[it.id] && (
                  <div id={`saved-cv-${it.id}`}><SavedCvView cv={loaded[it.id]} /></div>
                )}
              </li>
            );
          })}
        </ul>
      )}
      <ErrorAlert message={openError} />
      <ErrorAlert message={delError} />
    </div>
  );
}
