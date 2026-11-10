// Khớp với backend/app/schemas/extraction.py

export type ExtractMethod = "pdf_text" | "docx" | "ocr" | "plain_text" | "web" | "saved"; // saved: chỉ ở frontend

export interface ExtractionResult {
  text: string;
  method: ExtractMethod;
  char_count: number;
  page_count?: number | null;
  source?: string | null;
  title?: string | null;
  warnings: string[];
  ats_issues?: AtsIssue[]; // vấn đề bố cục khiến ATS đọc sai (chỉ có khi đọc từ file CV)
}

export type AtsSeverity = "high" | "medium" | "low";

export interface AtsIssue {
  code: string;
  severity: AtsSeverity;
  message: string;
  tip: string;
}

export const METHOD_LABEL: Record<ExtractMethod, string> = {
  pdf_text: "Đọc từ PDF",
  docx: "Đọc từ DOCX",
  ocr: "Đọc bằng OCR",
  plain_text: "Text dán vào",
  web: "Lấy từ trang web",
  saved: "CV đã lưu",
};
