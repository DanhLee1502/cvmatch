import { PLACEHOLDER, type CvBlock } from "@/lib/cvDocument";

/** Tô màu chỗ trống [..] chưa điền để người dùng thấy trước khi xuất file. */
function withMarks(text: string, mark: boolean) {
  if (!mark) return text;
  const out: React.ReactNode[] = [];
  let last = 0;
  for (const m of text.matchAll(PLACEHOLDER)) {
    if (m.index! > last) out.push(text.slice(last, m.index));
    out.push(<mark key={m.index} className="rounded bg-warning-200 px-0.5 font-semibold text-warning-900">{m[0]}</mark>);
    last = m.index! + m[0].length;
  }
  if (last < text.length) out.push(text.slice(last));
  return out;
}

/** Gom các gạch đầu dòng liền nhau thành một danh sách. */
function group(blocks: CvBlock[]): (CvBlock | CvBlock[])[] {
  const out: (CvBlock | CvBlock[])[] = [];
  for (const b of blocks) {
    const prev = out.at(-1);
    if (b.type === "bullet" && Array.isArray(prev)) prev.push(b);
    else out.push(b.type === "bullet" ? [b] : b);
  }
  return out;
}

/** Bản CV theo mẫu một cột của CVMatch — dùng cho xem trước và bản in PDF (cùng một giao diện). */
export function CvDocument({ blocks, markPlaceholders = false }: { blocks: CvBlock[]; markPlaceholders?: boolean }) {
  return (
    <div className="cv-doc font-sans text-[0.8125rem] leading-relaxed text-slate-900">
      {group(blocks).map((g, i) => {
        if (Array.isArray(g)) {
          return (
            <ul key={i} className="list-disc space-y-0.5 pl-5 marker:text-brand-700">
              {g.map((b, j) => <li key={j}>{withMarks(b.text, markPlaceholders)}</li>)}
            </ul>
          );
        }
        const t = withMarks(g.text, markPlaceholders);
        switch (g.type) {
          case "name":
            return <h1 key={i} className="text-[1.375rem] font-extrabold leading-tight text-brand-950">{t}</h1>;
          case "contact":
            return <p key={i} className="text-[0.75rem] text-slate-600">{t}</p>;
          case "heading":
            return (
              <h2 key={i} className="mt-4 mb-1.5 border-b border-brand-700 pb-0.5 text-[0.8125rem] font-bold uppercase tracking-wide text-brand-800">
                {t}
              </h2>
            );
          case "item":
            return <p key={i} className="mt-1 font-semibold">{t}</p>;
          case "gap":
            return <div key={i} className="h-2" aria-hidden />;
          default:
            return <p key={i}>{t}</p>;
        }
      })}
      {blocks.length === 0 && <p className="text-slate-500">CV đang trống.</p>}
    </div>
  );
}
