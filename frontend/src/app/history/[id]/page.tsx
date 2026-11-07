import { Suspense } from "react";

import { HistoryDetailView } from "@/components/account/HistoryDetailView";

/** Xem lại một lần phân tích. id chỉ biết lúc chạy → useParams phải nằm trong Suspense (Cache Components). */
export default function HistoryDetailPage() {
  return (
    <main className="mx-auto w-full max-w-6xl px-4 py-8 sm:py-12">
      <Suspense fallback={<div className="h-64 animate-pulse rounded-2xl bg-slate-100" aria-busy="true" aria-label="Đang tải" />}>
        <HistoryDetailView />
      </Suspense>
    </main>
  );
}
