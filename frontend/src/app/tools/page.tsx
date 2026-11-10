"use client";

import { FileText, GitCompareArrows, Languages, Mail, MessagesSquare, Mic, PencilLine, Wand2, type LucideIcon } from "lucide-react";
import { useEffect, useState } from "react";

import { CompareTool } from "@/components/tools/CompareTool";
import { CoverLetterTool } from "@/components/tools/CoverLetterTool";
import { InterviewTool } from "@/components/tools/InterviewTool";
import { MockInterviewTool } from "@/components/tools/MockInterviewTool";
import { TranslateTool } from "@/components/tools/TranslateTool";
import { PageHero } from "@/components/PageHero";
import { Card, cardSurface, focusRing } from "@/components/ui";
import { CvInput } from "@/components/upload/CvInput";
import { SaveCvButton } from "@/components/upload/SavedCvs";
import { takeHandoff, type ToolId } from "@/lib/handoff";
import { ConsentGate } from "@/components/consent/ConsentGate";

const TOOLS: { id: ToolId; label: string; icon: LucideIcon }[] = [
  { id: "cover-letter", label: "Thư xin việc", icon: Mail },
  { id: "interview", label: "Câu hỏi phỏng vấn", icon: MessagesSquare },
  { id: "mock-interview", label: "Phỏng vấn thử", icon: Mic },
  { id: "compare", label: "So sánh JD", icon: GitCompareArrows },
  { id: "translate", label: "Dịch CV", icon: Languages },
];

/** Mục 5 — Công cụ bổ trợ: nhập CV một lần, dùng cho cả 4 công cụ. */
export default function ToolsPage() {
  const [cvText, setCvText] = useState("");
  const [cvSource, setCvSource] = useState<string | null>(null);
  const [cvSaved, setCvSaved] = useState(false); // chọn từ "CV đã lưu" thì không cần nút lưu lại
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
    <PageHero
      eyebrow="Công cụ ứng tuyển"
      icon={Wand2}
      title={<>Chuẩn bị hồ sơ <span className="text-gradient">trọn vẹn</span></>}
      desc="Viết thư xin việc, luyện phỏng vấn (cả phỏng vấn thử bằng giọng nói), so sánh nhiều JD và dịch CV — dựa trên chính CV của bạn. Nhập CV một lần, dùng cho cả 5 công cụ."
    >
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
              {!cvSaved && <div className="w-full"><SaveCvButton cvText={cvText} defaultName={cvSource} /></div>}
            </div>
          ) : cvText && editing ? (
            <div className="space-y-3">
              <label htmlFor="tools-cv" className="block text-sm font-medium text-slate-700">Nội dung CV</label>
              <textarea id="tools-cv" rows={12} value={cvText} onChange={(e) => setCvText(e.target.value)}
                className="w-full resize-y rounded-xl border border-slate-300 p-3 font-mono text-sm leading-relaxed focus:border-brand-600 focus:outline-none focus:ring-2 focus:ring-brand-200" />
              <div className="flex flex-wrap gap-3">
                <button type="button" onClick={() => { setEditing(false); setCvSaved(false); }}
                  className={`min-h-11 rounded-xl bg-brand-700 px-4 text-sm font-semibold text-white hover:bg-brand-800 ${focusRing}`}>Xong</button>
                <button type="button" onClick={() => { setCvText(""); setCvSource(null); setEditing(false); }}
                  className={`min-h-11 rounded-xl px-4 text-sm font-medium text-slate-600 hover:bg-danger-50 hover:text-danger-700 ${focusRing}`}>Chọn CV khác</button>
              </div>
            </div>
          ) : (
            <CvInput onExtracted={(r) => {
              setCvText(r.text);
              setCvSource(r.method === "saved" ? `CV đã lưu: ${r.source}` : r.source ?? "CV dán vào");
              setCvSaved(r.method === "saved");
            }} />
          )}
        </Card>

        <nav role="tablist" aria-label="Chọn công cụ" className={`${cardSurface} grid grid-cols-2 gap-1.5 p-1.5 sm:grid-cols-3 lg:grid-cols-5`}>
          {TOOLS.map(({ id, label, icon: Icon }) => (
            <button key={id} type="button" role="tab" aria-selected={tool === id} onClick={() => setTool(id)}
              className={`press group flex min-h-13 items-center justify-center gap-2 rounded-2xl px-3 text-sm font-semibold ${focusRing} ${
                tool === id
                  ? "bg-cta text-brand-950 shadow-md shadow-brand-400/30"
                  : "text-slate-700 hover:bg-brand-50 hover:text-brand-800"
              }`}>
              <Icon className={`h-5 w-5 shrink-0 transition-transform duration-300 ease-[var(--ease-spring)] ${tool === id ? "scale-110" : "group-hover:scale-110"}`} aria-hidden />
              {label}
            </button>
          ))}
        </nav>

        <div role="tabpanel">
          {/* Giữ trạng thái từng công cụ khi chuyển tab: ẩn thay vì huỷ */}
          <div hidden={tool !== "cover-letter"} className="animate-fade-up"><CoverLetterTool cvText={cvText} jdText={jdText} onJdChange={setJdText} /></div>
          <div hidden={tool !== "interview"} className="animate-fade-up"><InterviewTool cvText={cvText} jdText={jdText} onJdChange={setJdText} /></div>
          <div hidden={tool !== "mock-interview"} className="animate-fade-up"><MockInterviewTool cvText={cvText} jdText={jdText} onJdChange={setJdText} /></div>
          <div hidden={tool !== "compare"} className="animate-fade-up"><CompareTool key={compareKey} cvText={cvText} initialJd={jdText} /></div>
          <div hidden={tool !== "translate"} className="animate-fade-up"><TranslateTool cvText={cvText} /></div>
        </div>
      </div>
      </ConsentGate>
    </PageHero>
  );
}
