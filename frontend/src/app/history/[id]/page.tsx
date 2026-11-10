import { History } from "lucide-react";
import { Suspense } from "react";

import { HistoryDetailView } from "@/components/account/HistoryDetailView";
import { PageHero } from "@/components/PageHero";

/** Xem lại một lần phân tích. id chỉ biết lúc chạy → useParams phải nằm trong Suspense (Cache Components). */
export default function HistoryDetailPage() {
  return (
    <PageHero width="xl" eyebrow="Lịch sử phân tích" icon={History}
      title={<>Xem lại <span className="text-gradient">kết quả</span></>}
      desc="Kết quả được lưu đúng như lúc phân tích; bạn vẫn có thể xin gợi ý sửa và hỏi Cú trợ lý.">
      <Suspense fallback={<div className="h-64 animate-pulse rounded-3xl bg-white/80 shadow-lg shadow-brand-900/5" aria-busy="true" aria-label="Đang tải" />}>
        <HistoryDetailView />
      </Suspense>
    </PageHero>
  );
}
