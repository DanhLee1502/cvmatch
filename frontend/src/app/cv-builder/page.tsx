"use client";

import { FilePlus2 } from "lucide-react";

import { CvBuilder } from "@/components/cv/CvBuilder";
import { PageHero } from "@/components/PageHero";

/** Tạo CV một cột chuẩn ATS từ đầu (không gọi AI): điền form, xem trước, tải PDF/Word, phân tích ngay với JD. */
export default function CvBuilderPage() {
  return (
    <PageHero width="xl" eyebrow="Tạo CV" icon={FilePlus2}
      title={<>Tạo CV <span className="text-gradient">chuẩn ATS</span></>}
      desc="Chưa có CV? Điền thông tin theo từng mục, CVMatch dựng CV một cột dễ đọc cho cả máy lọc hồ sơ (ATS) lẫn nhà tuyển dụng. Tải về PDF/Word hoặc phân tích ngay với JD.">
      <CvBuilder />
    </PageHero>
  );
}
