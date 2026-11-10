"use client";

import { FileDown, FileText, FileType } from "lucide-react";
import { useEffect, useState } from "react";
import { createPortal } from "react-dom";

import { Button, ErrorAlert } from "@/components/ui";
import { exportCvDocx } from "@/lib/api";
import type { CvBlock } from "@/lib/cvDocument";
import { CvDocument } from "./CvDocument";

function saveBlob(blob: Blob, fileName: string) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = fileName;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

/** Tải PDF: dựng CV theo mẫu cho khổ A4 rồi mở hộp thoại in của trình duyệt (chọn "Lưu dưới dạng PDF"),
 *  giống nút tải báo cáo (components/result/PdfReport.tsx) — chữ tiếng Việt đúng font, không cần thư viện PDF. */
function PrintCvButton({ blocks, fileName, disabled }: { blocks: CvBlock[]; fileName: string; disabled: boolean }) {
  const [printing, setPrinting] = useState(false);

  useEffect(() => {
    if (!printing) return;
    const html = document.documentElement;
    const oldTitle = document.title;
    let finished = false;
    const finish = () => {
      if (finished) return;
      finished = true;
      html.classList.remove("printing-cv");
      document.title = oldTitle;
      setPrinting(false);
    };
    html.classList.add("printing-cv");
    document.title = fileName; // trình duyệt lấy tiêu đề trang làm tên file PDF
    window.addEventListener("afterprint", finish, { once: true });
    const raf = requestAnimationFrame(() => requestAnimationFrame(() => window.print()));
    return () => {
      cancelAnimationFrame(raf);
      window.removeEventListener("afterprint", finish);
      finish();
    };
  }, [printing, fileName]);

  return (
    <>
      <Button icon={FileDown} disabled={disabled || printing} onClick={() => setPrinting(true)}>Tải PDF</Button>
      {printing && createPortal(
        <div id="print-cv" className="bg-white"><CvDocument blocks={blocks} /></div>,
        document.body,
      )}
    </>
  );
}

/** Các nút tải CV đã sửa: PDF (in từ trình duyệt), Word (máy chủ dựng file), .txt (tạo ngay trên máy). */
export function CvExportButtons({ text, blocks, fileName }: { text: string; blocks: CvBlock[]; fileName: string }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const empty = !text.trim();

  async function docx() {
    setError(null);
    setBusy(true);
    try {
      saveBlob(await exportCvDocx(blocks, fileName), `${fileName}.docx`);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Không tạo được file Word.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-2">
      <div className="flex flex-wrap gap-2">
        <PrintCvButton blocks={blocks} fileName={fileName} disabled={empty} />
        <Button variant="secondary" icon={FileType} loading={busy} disabled={empty} onClick={docx}>Tải Word (.docx)</Button>
        <Button variant="secondary" icon={FileText} disabled={empty}
          onClick={() => saveBlob(new Blob(["﻿", text], { type: "text/plain;charset=utf-8" }), `${fileName}.txt`)}>
          Tải .txt
        </Button>
      </div>
      <p className="text-xs leading-relaxed text-slate-500">
        PDF: ở hộp thoại in, chọn <b className="font-semibold text-slate-700">Lưu dưới dạng PDF</b> và bỏ chọn
        &ldquo;Đầu trang và chân trang&rdquo; để file gọn. Trên điện thoại, chọn máy in &ldquo;Lưu thành PDF&rdquo;.
      </p>
      <ErrorAlert message={error} />
    </div>
  );
}
