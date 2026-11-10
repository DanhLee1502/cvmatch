import Link from "next/link";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

/** Hiển thị bài cẩm nang (server component, nội dung do CVMatch viết). Link nội bộ dùng <Link>, link ngoài mở tab mới. */
export function ArticleMarkdown({ body }: { body: string }) {
  return (
    <div className="article-body text-[1.0625rem] leading-relaxed text-slate-800">
      <ReactMarkdown
        remarkPlugins={[remarkGfm]}
        skipHtml
        disallowedElements={["img"]}
        components={{
          h2: ({ children }) => <h2 className="mb-3 mt-10 scroll-mt-24 text-2xl font-extrabold tracking-tight text-brand-950">{children}</h2>,
          h3: ({ children }) => <h3 className="mb-2 mt-7 text-lg font-bold text-slate-900">{children}</h3>,
          p: ({ children }) => <p className="my-4">{children}</p>,
          // Danh sách dạng checklist ("- [ ] …", remark-gfm gắn class contains-task-list): bỏ dấu chấm đầu dòng
          ul: ({ children, className }) => className?.includes("contains-task-list")
            ? <ul className="my-4 list-none space-y-2 pl-1">{children}</ul>
            : <ul className="my-4 list-disc space-y-2 pl-6 marker:text-brand-500">{children}</ul>,
          ol: ({ children }) => <ol className="my-4 list-decimal space-y-2 pl-6 marker:font-semibold marker:text-brand-700">{children}</ol>,
          li: ({ children }) => <li className="pl-1">{children}</li>,
          strong: ({ children }) => <strong className="font-semibold text-slate-900">{children}</strong>,
          blockquote: ({ children }) => (
            <blockquote className="my-5 rounded-r-2xl border-l-4 border-brand-400 bg-brand-50/70 px-5 py-1 text-slate-700">{children}</blockquote>
          ),
          code: ({ children }) => <code className="rounded bg-slate-100 px-1.5 py-0.5 text-[0.9em] text-slate-800">{children}</code>,
          table: ({ children }) => (
            <div className="my-5 overflow-x-auto rounded-2xl ring-1 ring-slate-200">
              <table className="w-full text-left text-[0.9375rem]">{children}</table>
            </div>
          ),
          th: ({ children }) => <th className="bg-brand-50 px-4 py-2.5 font-semibold text-slate-900">{children}</th>,
          td: ({ children }) => <td className="border-t border-slate-100 px-4 py-2.5 align-top">{children}</td>,
          input: ({ checked }) => (
            <span aria-hidden className={`mr-2 inline-block h-4 w-4 translate-y-0.5 rounded border-2 ${checked ? "border-success-600 bg-success-600" : "border-slate-400"}`} />
          ),
          a: ({ href, children }) => {
            const cls = "font-semibold text-brand-700 underline underline-offset-4 hover:text-brand-900 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-600 rounded";
            if (href?.startsWith("/")) return <Link href={href} className={cls}>{children}</Link>;
            return <a href={href} target="_blank" rel="noopener noreferrer" className={cls}>{children}</a>;
          },
        }}
      >
        {body}
      </ReactMarkdown>
    </div>
  );
}
