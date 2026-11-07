"use client";

import { ChevronRight, History, ScanSearch } from "lucide-react";
import Link from "next/link";
import { useCallback, useEffect, useState } from "react";

import { ConfirmButton } from "@/components/account/ConfirmButton";
import { RequireLogin } from "@/components/account/RequireLogin";
import { scoreTone } from "@/components/result/scoreColor";
import { Button, ErrorAlert, focusRing } from "@/components/ui";
import { deleteAllHistory, deleteHistory, listHistory } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { fmtDate, type HistoryItem } from "@/types/account";

const PAGE = 20;

/** Mục 6 — lịch sử phân tích: danh sách mới nhất trước, xem lại, xoá từng mục / xoá tất cả. */
export default function HistoryPage() {
  return (
    <main className="mx-auto w-full max-w-4xl px-4 py-8 sm:py-12">
      <header className="mb-8">
        <h1 className="flex items-center gap-2 text-2xl font-bold text-slate-900 sm:text-3xl">
          <History className="h-7 w-7 text-brand-600" aria-hidden /> Lịch sử <span className="text-gradient">phân tích</span>
        </h1>
        <p className="mt-1 text-slate-600">Mỗi lần phân tích khi đã đăng nhập được lưu tự động. Bạn có thể xoá bất cứ lúc nào.</p>
      </header>
      <RequireLogin what="lịch sử phân tích"><HistoryList /></RequireLogin>
    </main>
  );
}

function HistoryList() {
  const { user } = useAuth();
  const [items, setItems] = useState<HistoryItem[] | null>(null);
  const [total, setTotal] = useState(0);
  const [loadingMore, setLoadingMore] = useState(false);
  const [error, setError] = useState<string | null>(null);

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
  }

  async function removeAll() {
    await deleteAllHistory();
    setItems([]);
    setTotal(0);
  }

  if (error) return <ErrorAlert message={error} />;
  if (!items) return <div className="h-40 animate-pulse rounded-2xl bg-slate-100" aria-busy="true" aria-label="Đang tải lịch sử" />;

  if (items.length === 0) {
    return (
      <div className="flex flex-col items-center gap-3 rounded-2xl border border-dashed border-slate-300 bg-white px-6 py-14 text-center">
        <span className="flex h-12 w-12 items-center justify-center rounded-2xl bg-brand-50 text-brand-700"><ScanSearch className="h-6 w-6" aria-hidden /></span>
        <p className="font-semibold text-slate-900">Chưa có lần phân tích nào</p>
        <p className="max-w-sm text-sm text-slate-600">Phân tích CV với một JD — kết quả sẽ tự lưu ở đây để bạn xem lại.</p>
        <Link href="/analyze" className={`mt-1 inline-flex min-h-11 items-center rounded-xl bg-gradient-to-r from-brand-600 to-accent-600 px-5 text-sm font-semibold text-white ${focusRing}`}>
          Phân tích CV ngay
        </Link>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <p className="text-sm text-slate-600">{total} lần phân tích</p>
        <ConfirmButton label="Xoá tất cả" confirmLabel="Xoá tất cả" question={`Xoá cả ${total} lần phân tích?`} onConfirm={removeAll} />
      </div>
      <ul className="space-y-3">
        {items.map((it) => {
          const tone = scoreTone(it.overall_score);
          return (
            <li key={it.id} className="flex items-center gap-2 rounded-2xl border border-slate-200 bg-white p-2 pl-3 shadow-sm transition hover:border-brand-200 sm:pl-4">
              <Link href={`/history/${it.id}`} className={`flex min-h-14 min-w-0 flex-1 items-center gap-3 rounded-xl ${focusRing}`}>
                <span className={`flex h-12 w-12 shrink-0 items-center justify-center rounded-xl bg-slate-50 text-lg font-bold ring-1 ring-slate-200 ${tone.text}`}>
                  {Math.round(it.overall_score)}
                </span>
                <span className="min-w-0 flex-1">
                  <span className="block truncate font-semibold text-slate-900">{it.job_title || "(chưa rõ vị trí)"}</span>
                  <span className="block truncate text-sm text-slate-500">
                    <span className={`font-medium ${tone.text}`}>{it.verdict}</span> · {fmtDate(it.created_at)}
                  </span>
                </span>
                <ChevronRight className="h-5 w-5 shrink-0 text-slate-400" aria-hidden />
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
