"use client";

import { ClipboardList } from "lucide-react";

import { RequireLogin } from "@/components/account/RequireLogin";
import { ApplicationsBoard } from "@/components/jobs/ApplicationsBoard";
import { PageHero } from "@/components/PageHero";

/** Theo dõi đơn ứng tuyển: các công việc đã/định nộp, trạng thái, ngày nộp, ghi chú. */
export default function ApplicationsPage() {
  return (
    <PageHero width="md" eyebrow="Đơn ứng tuyển" icon={ClipboardList}
      title={<>Theo dõi <span className="text-gradient">đơn ứng tuyển</span></>}
      desc="Ghi lại các công việc bạn đã nộp hoặc định nộp: trạng thái, ngày nộp, link tin và ghi chú — để không bỏ lỡ lịch phỏng vấn.">
      <RequireLogin what="theo dõi đơn ứng tuyển"><ApplicationsBoard /></RequireLogin>
    </PageHero>
  );
}
