"use client";

import { ArrowRight, GitCompareArrows, Languages, Mail, MessagesSquare, type LucideIcon } from "lucide-react";
import Link from "next/link";

import { focusRing } from "@/components/ui";
import { saveHandoff, type ToolId } from "@/lib/handoff";

const STEPS: { tool: ToolId; icon: LucideIcon; title: string; desc: string }[] = [
  { tool: "cover-letter", icon: Mail, title: "Viết thư xin việc", desc: "Dựa trên CV và JD này" },
  { tool: "interview", icon: MessagesSquare, title: "Luyện phỏng vấn", desc: "Câu hỏi dự kiến + gợi ý trả lời" },
  { tool: "compare", icon: GitCompareArrows, title: "So sánh với JD khác", desc: "Xem CV hợp vị trí nào nhất" },
  { tool: "translate", icon: Languages, title: "Dịch CV sang tiếng Anh", desc: "Giữ nguyên số liệu, tên riêng" },
];

/** Gợi ý bước tiếp theo sau khi phân tích — mở trang công cụ với CV/JD đã nhập sẵn. */
export function NextSteps({ cvText, jdText }: { cvText: string; jdText: string }) {
  return (
    <section aria-labelledby="next-title" className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-6">
      <h2 id="next-title" className="mb-4 text-lg font-semibold text-slate-900">Bước tiếp theo</h2>
      <ul className="grid gap-3 sm:grid-cols-2">
        {STEPS.map(({ tool, icon: Icon, title, desc }) => (
          <li key={tool}>
            <Link
              href="/tools"
              onClick={() => saveHandoff({ cvText, jdText, tool })}
              className={`group flex min-h-16 items-center gap-3 rounded-xl border border-slate-200 p-3 transition hover:border-brand-200 hover:bg-brand-50/50 ${focusRing}`}
            >
              <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-brand-50 text-brand-700 transition group-hover:bg-gradient-to-br group-hover:from-brand-600 group-hover:to-accent-600 group-hover:text-white">
                <Icon className="h-5 w-5" aria-hidden />
              </span>
              <span className="min-w-0 flex-1">
                <span className="block font-semibold text-slate-900">{title}</span>
                <span className="block text-sm text-slate-600">{desc}</span>
              </span>
              <ArrowRight className="h-4 w-4 shrink-0 text-slate-400 transition group-hover:translate-x-0.5 group-hover:text-brand-600" aria-hidden />
            </Link>
          </li>
        ))}
      </ul>
    </section>
  );
}
