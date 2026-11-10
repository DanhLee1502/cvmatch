"use client";

import { Check, ChevronRight, GitCompareArrows, History, ScanSearch } from "lucide-react";
import Link from "next/link";
import { useCallback, useEffect, useState } from "react";

import { ConfirmButton } from "@/components/account/ConfirmButton";
import { RequireLogin } from "@/components/account/RequireLogin";
import { scoreTone } from "@/components/result/scoreColor";
import { PageHero } from "@/components/PageHero";
import { Button, ErrorAlert, cardSurface, focusRing } from "@/components/ui";
import { deleteAllHistory, deleteHistory, listHistory } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { fmtDate, type HistoryItem } from "@/types/account";

const PAGE = 20;

/** Mục 6 — lịch sử phân tích: danh sách mới nhất trước, xem lại, xoá từng mục / xoá tất cả. */
export default function HistoryPage() {
  return (
    <PageHero width="md" eyebrow="Lịch sử" icon={History}
      title={<>Lịch sử <span className="text-gradient">phân tích</span></>}
      desc="Mỗi lần phân tích khi đã đăng nhập được lưu tự động. Chọn 2 lần để so sánh trước và sau khi sửa CV.">
      <RequireLogin what="lịch sử phân tích"><HistoryList /></RequireLogin>
    </PageHero>
  );
}

function HistoryList() {
  const { user } = useAuth();
  const [items, setItems] = useState<HistoryItem[] | null>(null);
  const [total, setTotal] = useState(0);
  const [loadingMore, setLoadingMore] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [selected, setSelected] = useState<number[]>([]); // tối đa 2 lần để so sánh

  function toggle(id: number) {
    setSelected((cur) => (cur.includes(id) ? cur.filter((x) => x !== id) : [...cur, id].slice(-2)));
  }

  const load = useCallback(async (offset: number) => {
    const res = await listHistory(PAGE, offset);
    setTotal(res.total);
    setItems((cur) => (offset === 0 || !cur ? res.items : [...cur, ...res.items]));
  }, []);

  useEffect(() => {
    if (!user) return;
    let alive = true;
    listHistory(PAGE, 0)
      .then((res) => { if (alive) { setTotal(res.total); setItems(res.items); } })
      .catch((e) => { if (alive) setError(e instanceof Error ? e.message : "Có lỗi xảy ra."); });
    return () => { alive = false; };
  }, [user]);

  async function more() {
    setLoadingMore(true);
    try { await load(items?.length ?? 0); } catch (e) { setError(e instanceof Error ? e.message : "Có lỗi xảy ra."); }
    finally { setLoadingMore(false); }
  }

  async function remove(id: number) {
    await deleteHistory(id);
    setItems((xs) => xs?.filter((x) => x.id !== id) ?? null);
    setTotal((t) => t - 1);
    setSelected((cur) => cur.filter((x) => x !== id));
  }

  async function removeAll() {
    await deleteAllHistory();
    setItems([]);
    setTotal(0);
    setSelected([]);
  }

  if (error) return <ErrorAlert message={error} />;
  if (!items) return <div className="h-40 animate-pulse rounded-3xl bg-white/80 shadow-lg shadow-brand-900/5" aria-busy="true" aria-label="Đang tải lịch sử" />;

  if (items.length === 0) {
    return (
      <div className="flex flex-col items-center gap-3 rounded-3xl border border-dashed border-brand-200 bg-white shadow-lg shadow-brand-900/5 px-6 py-14 text-center">
        <span className="flex h-12 w-12 items-center justify-center rounded-2xl bg-brand-50 text-brand-700"><ScanSearch className="h-6 w-6" aria-hidden /></span>
        <p className="font-semibold text-slate-900">Chưa có lần phân tích nào</p>
        <p className="max-w-sm text-sm text-slate-600">Phân tích CV với một JD — kết quả sẽ tự lưu ở đây để bạn xem lại.</p>
        <Link href="/analyze" className={`mt-1 inline-flex min-h-11 items-center rounded-xl bg-cta px-5 text-sm font-semibold text-brand-950 ${focusRing}`}>
          Phân tích CV ngay
        </Link>
      </div>
    );
  }

  return (
    <div className={`${cardSurface} space-y-4 p-4 sm:p-6`}>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <p className="text-sm text-slate-600">{total} lần phân tích</p>
        <ConfirmButton label="Xoá tất cả" confirmLabel="Xoá tất cả" question={`Xoá cả ${total} lần phân tích?`} onConfirm={removeAll} />
      </div>
      {items.length >= 2 && (
        <div className="flex flex-wrap items-center gap-3 rounded-2xl bg-brand-50/70 p-3 ring-1 ring-brand-100">
          <GitCompareArrows className="h-5 w-5 shrink-0 text-brand-700" aria-hidden />
          <p className="min-w-[12rem] flex-1 text-sm text-slate-700" aria-live="polite">
            {selected.length === 2 ? "Đã chọn 2 lần phân tích." : `Tick chọn 2 lần phân tích để so sánh (đã chọn ${selected.length}/2).`}
          </p>
          {selected.length === 2 ? (
            <Link href={`/history/compare?a=${selected[0]}&b=${selected[1]}`}
              className={`bg-cta inline-flex min-h-11 items-center gap-2 rounded-full px-5 text-sm font-semibold text-brand-950 shadow-md hover:brightness-105 ${focusRing}`}>
              <GitCompareArrows className="h-4 w-4" aria-hidden /> So sánh
            </Link>
          ) : null}
          {selected.length > 0 && (
            <button type="button" onClick={() => setSelected([])}
              className={`min-h-11 rounded-xl px-3 text-sm font-medium text-slate-600 hover:bg-white ${focusRing}`}>Bỏ chọn</button>
          )}
        </div>
      )}
      <ul className="space-y-3">
        {items.map((it) => {
          const tone = scoreTone(it.overall_score);
          const checked = selected.includes(it.id);
          return (
            <li key={it.id} className={`flex items-center gap-2 rounded-2xl border bg-white p-2 transition hover:border-brand-200 hover:bg-brand-50/40 ${checked ? "border-brand-300 ring-2 ring-brand-100" : "border-brand-100"}`}>
              <label className={`relative flex h-11 w-11 shrink-0 cursor-pointer items-center justify-center rounded-xl hover:bg-brand-50 has-[:focus-visible]:ring-2 has-[:focus-visible]:ring-brand-600`}>
                <input type="checkbox" checked={checked} onChange={() => toggle(it.id)} className="peer sr-only"
                  aria-label={`Chọn để so sánh: ${it.job_title || "lần phân tích"} lúc ${fmtDate(it.created_at)}`} />
                <span className="flex h-5 w-5 items-center justify-center rounded-md border-2 border-slate-300 bg-white text-white peer-checked:border-brand-600 peer-checked:bg-brand-600">
                  <Check className="h-3.5 w-3.5" aria-hidden />
                </span>
              </label>
              <Link href={`/history/${it.id}`} className={`flex min-h-14 min-w-0 flex-1 items-center gap-3 rounded-xl ${focusRing}`}>
                <span className={`flex h-12 w-12 shrink-0 items-center justify-center rounded-xl bg-slate-50 text-lg font-bold ring-1 ring-slate-200 ${tone.text}`}>
                  {Math.round(it.overall_score)}
                </span>
                <span className="min-w-0 flex-1">
                  {/* Tên vị trí xuống dòng tối đa 2 dòng thay vì cắt cụt (màn hình điện thoại hẹp) */}
                  <span className="line-clamp-2 break-words font-semibold leading-snug text-slate-900">{it.job_title || "(chưa rõ vị trí)"}</span>
                  <span className="mt-0.5 flex flex-wrap gap-x-1 text-sm text-slate-500">
                    <span className={`whitespace-nowrap font-medium ${tone.text}`}>{it.verdict}</span><span aria-hidden className="max-sm:hidden">·</span><span className="whitespace-nowrap">{fmtDate(it.created_at)}</span>
                  </span>
                </span>
                <ChevronRight className="h-5 w-5 shrink-0 text-slate-400 max-sm:hidden" aria-hidden />
              </Link>
              <ConfirmButton compact label={`Xoá lần phân tích ${it.job_title || it.id}`} confirmLabel="Xoá" question="Xoá?" onConfirm={() => remove(it.id)} />
            </li>
          );
        })}
      </ul>
      {items.length < total && (
        <div className="flex justify-center">
          <Button variant="secondary" loading={loadingMore} onClick={more}>Xem thêm</Button>
        </div>
      )}
    </div>
  );
}
