"use client";

import ReactMarkdown from "react-markdown";

/** Hiển thị câu trả lời của chatbot. react-markdown không chạy HTML thô (an toàn với nội dung do AI tạo);
 *  link mở tab mới với rel an toàn; ảnh không hiển thị. */
export function ChatMarkdown({ text }: { text: string }) {
  return (
    <ReactMarkdown
      skipHtml
      disallowedElements={["img"]}
      components={{
        p: ({ children }) => <p className="mb-2 last:mb-0">{children}</p>,
        ul: ({ children }) => <ul className="mb-2 list-disc space-y-1 pl-5 last:mb-0">{children}</ul>,
        ol: ({ children }) => <ol className="mb-2 list-decimal space-y-1 pl-5 last:mb-0">{children}</ol>,
        li: ({ children }) => <li className="pl-0.5 [&>ul]:mt-1 [&>ol]:mt-1">{children}</li>,
        strong: ({ children }) => <strong className="font-semibold text-slate-900">{children}</strong>,
        h1: ({ children }) => <p className="mb-1 font-semibold text-slate-900">{children}</p>,
        h2: ({ children }) => <p className="mb-1 font-semibold text-slate-900">{children}</p>,
        h3: ({ children }) => <p className="mb-1 font-semibold text-slate-900">{children}</p>,
        code: ({ children }) => <code className="rounded bg-slate-100 px-1 py-0.5 text-[0.9em]">{children}</code>,
        a: ({ children, href }) => (
          <a href={href} target="_blank" rel="noopener noreferrer nofollow" className="font-medium text-brand-700 underline underline-offset-2">
            {children}
          </a>
        ),
        table: ({ children }) => <div className="mb-2 overflow-x-auto"><table className="text-sm">{children}</table></div>,
      }}
    >
      {text}
    </ReactMarkdown>
  );
}
