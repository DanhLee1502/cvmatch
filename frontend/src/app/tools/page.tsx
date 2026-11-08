"use client";

import { FileText, GitCompareArrows, Languages, Mail, MessagesSquare, PencilLine, type LucideIcon } from "lucide-react";
import { useEffect, useState } from "react";

import { CompareTool } from "@/components/tools/CompareTool";
import { CoverLetterTool } from "@/components/tools/CoverLetterTool";
import { InterviewTool } from "@/components/tools/InterviewTool";
import { TranslateTool } from "@/components/tools/TranslateTool";
import { Card, focusRing } from "@/components/ui";
import { CvInput } from "@/components/upload/CvInput";
import { takeHandoff, type ToolId } from "@/lib/handoff";
import { ConsentGate } from "@/components/consent/ConsentGate";

const TOOLS: { id: ToolId; label: string; icon: LucideIcon }[] = [
  { id: "cover-letter", label: "Thư xin việc", icon: Mail },
  { id: "interview", label: "Câu hỏi phỏng vấn", icon: MessagesSquare },
  { id: "compare", label: "So sánh JD", icon: GitCompareArrows },
  { id: "translate", label: "Dịch CV", icon: Languages },
];

/** Mục 5 — Công cụ bổ trợ: nhập CV một lần, dùng cho cả 4 công cụ. */
export default function ToolsPage() {
  const [cvText, setCvText] = useState("");
  const [cvSource, setCvSource] = useState<string | null>(null);
  const [editing, setEditing] = useState(false);
  const [jdText, setJdText] = useState("");
  const [tool, setTool] = useState<ToolId>("cover-letter");
  const [compareKey, setCompareKey] = useState(0);

  useEffect(() => {
    const h = takeHandoff();
    if (!h) return;
    /* eslint-disable react-hooks/set-state-in-effect -- nhận dữ liệu từ trang kết quả đúng một lần khi mở trang */
    setCvText(h.cvText);
    setCvSource("Từ lần phân tích vừa rồi");
    setJdText(h.jdText);
    setTool(h.tool);
    setCompareKey((k) => k + 1);
    /* eslint-enable react-hooks/set-state-in-effect */
  }, []);

  return (
    <main className="mx-auto max-w-4xl px-4 py-8 sm:py-12">
      <header className="mb-8">
        <h1 className="text-2xl font-bold text-slate-900 sm:text-3xl">
          Công cụ <span className="text-gradient">ứng tuyển</span>
        </h1>
        <p className="mt-1 text-slate-600">Viết thư xin việc, luyện phỏng vấn, so sánh nhiều JD và dịch CV — dựa trên chính CV của bạn.</p>
      </header>

      <ConsentGate>
      <div className="space-y-6">
        <Card title="CV của bạn" icon={FileText}>
          {cvText && !editing ? (
            <div className="flex flex-wrap items-center gap-3">
              <span className="rounded-full bg-success-50 px-3 py-1 text-sm font-medium text-success-700 ring-1 ring-success-200">
                Đã có CV · {cvText.length.toLocaleString("vi-VN")} ký tự
              </span>
              {cvSource && <span className="text-sm text-slate-500">{cvSource}</span>}
              <button type="button" onClick={() => setEditing(true)}
                className={`ml-auto inline-flex min-h-11 items-center gap-1.5 rounded-xl px-3 text-sm font-medium text-slate-700 hover:bg-slate-100 ${focusRing}`}>
                <PencilLine className="h-4 w-4" aria-hidden /> Xem / sửa CV
              </button>
            </div>
          ) : cvText && editing ? (
            <div className="space-y-3">
              <label htmlFor="tools-cv" className="block text-sm font-medium text-slate-700">Nội dung CV</label>
              <textarea id="tools-cv" rows={12} value={cvText} onChange={(e) => setCvText(e.target.value)}
                className="w-full resize-y rounded-xl border border-slate-300 p-3 font-mono text-sm leading-relaxed focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-200" />
              <div className="flex flex-wrap gap-3">
                <button type="button" onClick={() => setEditing(false)}
                  className={`min-h-11 rounded-xl bg-brand-600 px-4 text-sm font-semibold text-white hover:bg-brand-700 ${focusRing}`}>Xong</button>
                <button type="button" onClick={() => { setCvText(""); setCvSource(null); setEditing(false); }}
                  className={`min-h-11 rounded-xl px-4 text-sm font-medium text-slate-600 hover:bg-danger-50 hover:text-danger-700 ${focusRing}`}>Chọn CV khác</button>
              </div>
            </div>
          ) : (
            <CvInput onExtracted={(r) => { setCvText(r.text); setCvSource(r.source ?? "CV dán vào"); }} />
          )}
        </Card>

        <nav role="tablist" aria-label="Chọn công cụ" className="grid grid-cols-2 gap-2 sm:grid-cols-4">
          {TOOLS.map(({ id, label, icon: Icon }) => (
            <button key={id} type="button" role="tab" aria-selected={tool === id} onClick={() => setTool(id)}
              className={`flex min-h-14 items-center justify-center gap-2 rounded-2xl border px-3 text-sm font-semibold transition ${focusRing} ${
                tool === id
                  ? "border-transparent bg-gradient-to-r from-brand-600 to-accent-600 text-white shadow-md"
                  : "border-slate-200 bg-white text-slate-700 hover:border-brand-200 hover:bg-brand-50 hover:text-brand-700"
              }`}>
              <Icon className="h-5 w-5 shrink-0" aria-hidden />
              {label}
            </button>
          ))}
        </nav>

        <div role="tabpanel">
          {/* Giữ trạng thái từng công cụ khi chuyển tab: ẩn thay vì huỷ */}
          <div hidden={tool !== "cover-letter"}><CoverLetterTool cvText={cvText} jdText={jdText} onJdChange={setJdText} /></div>
          <div hidden={tool !== "interview"}><InterviewTool cvText={cvText} jdText={jdText} onJdChange={setJdText} /></div>
          <div hidden={tool !== "compare"}><CompareTool key={compareKey} cvText={cvText} initialJd={jdText} /></div>
          <div hidden={tool !== "translate"}><TranslateTool cvText={cvText} /></div>
        </div>
      </div>
      </ConsentGate>
    </main>
  );
}
