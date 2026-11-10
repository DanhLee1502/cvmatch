import { GitCompareArrows } from "lucide-react";
import { Suspense } from "react";

import { HistoryCompareView } from "@/components/account/HistoryCompareView";
import { PageHero } from "@/components/PageHero";

/** So sánh hai lần phân tích (?a=<id>&b=<id>). Tham số chỉ biết lúc chạy → useSearchParams nằm trong Suspense. */
export default function HistoryComparePage() {
  return (
    <PageHero width="xl" eyebrow="Lịch sử phân tích" icon={GitCompareArrows}
      title={<>So sánh <span className="text-gradient">hai lần phân tích</span></>}
      desc="Xem điểm, từng tiêu chí và từng yêu cầu thay đổi thế nào sau khi bạn sửa CV.">
      <Suspense fallback={<div className="h-64 animate-pulse rounded-3xl bg-white/80 shadow-lg shadow-brand-900/5" aria-busy="true" aria-label="Đang tải" />}>
        <HistoryCompareView />
      </Suspense>
    </PageHero>
  );
}
