import {
  BadgeInfo, ChevronDown, Code2, FolderGit2, HandHeart, HelpCircle, Info, Mail, Puzzle, Quote, Scale, ShieldCheck, Sparkles,
  type LucideIcon,
} from "lucide-react";
import type { Metadata } from "next";
import Link from "next/link";

import { PageHero } from "@/components/PageHero";

import { CONTACT_EMAIL, GITHUB_URL, OWNER_NAME, OWNER_ROLE } from "@/lib/site";

export const metadata: Metadata = {
  title: "Giới thiệu — CVMatch",
  description: "CVMatch là dự án cá nhân, miễn phí, phi lợi nhuận: ai làm, cách chấm điểm CV theo JD, câu hỏi thường gặp.",
};

const link = "rounded font-medium text-brand-700 underline underline-offset-4 hover:text-brand-800 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-600 focus-visible:ring-offset-2";

// Khớp backend/app/services/matching/rubric_scorer.py (WEIGHTS, verdict)
const CRITERIA = [
  { name: "Kỹ năng bắt buộc", weight: 35, how: "Tỉ lệ kỹ năng bắt buộc trong JD có bằng chứng trong CV. Đáp ứng một phần tính nửa điểm." },
  { name: "Kinh nghiệm", weight: 30, how: "Số năm kinh nghiệm liên quan và cấp độ (thực tập, junior, mid…) so với yêu cầu của JD." },
  { name: "Kỹ năng ưu tiên", weight: 10, how: "Tỉ lệ các yêu cầu “ưu tiên”, “là lợi thế” được đáp ứng." },
  { name: "Học vấn & chứng chỉ", weight: 10, how: "Bằng cấp, ngành học, chứng chỉ, ngoại ngữ mà JD yêu cầu." },
  { name: "Từ khoá (ATS)", weight: 10, how: "Từ khoá của JD có xuất hiện nguyên văn trong CV hay không — cách hệ thống lọc CV tự động thường làm." },
  { name: "Trình bày", weight: 5, how: "Gạch đầu dòng có số liệu cụ thể, độ dài hợp lý, đủ các mục chuẩn." },
];

const VERDICTS = [
  { range: "80–100", label: "Rất phù hợp" },
  { range: "65–79", label: "Khá phù hợp" },
  { range: "50–64", label: "Phù hợp một phần" },
  { range: "0–49", label: "Chưa phù hợp" },
];

const FAQ: { q: string; a: React.ReactNode }[] = [
  {
    q: "CVMatch có mất phí không?",
    a: <>Không. Đây là dự án cá nhân, miễn phí, không quảng cáo và không bán dữ liệu. Để chia đều hạn mức AI miễn phí cho mọi người, mỗi người có giới hạn lượt dùng mỗi ngày (khách 20, đã đăng nhập 40; xếp hạng nhiều CV tính 5 lượt).</>,
  },
  {
    q: "CV của tôi có bị lưu lại không?",
    a: <>Khi chưa đăng nhập: không, CV chỉ được xử lý rồi bỏ. Khi đã đăng nhập: mỗi lần phân tích được lưu vào Lịch sử để bạn xem lại, và bạn tự xoá được bất cứ lúc nào. Nội dung được gửi tới dịch vụ AI để phân tích — chi tiết ở <Link href="/privacy" className={link}>Quyền riêng tư</Link>.</>,
  },
  {
    q: "Vì sao lần đầu bấm phân tích phải chờ khá lâu?",
    a: <>Máy chủ chạy ở gói miễn phí sẽ “ngủ” sau khoảng 15 phút không ai dùng. Lần dùng đầu tiên sau đó cần khoảng 1 phút để khởi động lại; các lần sau nhanh hơn nhiều. Một lần phân tích thường mất 20–60 giây.</>,
  },
  {
    q: "Điểm số có chính xác không? Nhà tuyển dụng có dùng điểm này không?",
    a: <>Điểm chỉ để bạn tham khảo, không phải điểm của bất kỳ nhà tuyển dụng hay hệ thống tuyển dụng nào. AI có thể hiểu sai; vì vậy mỗi đánh giá đều kèm câu trích từ CV để bạn tự kiểm tra.</>,
  },
  {
    q: "Vì sao điểm “Từ khoá (ATS)” thấp khi CV tiếng Anh, JD tiếng Việt?",
    a: <>Phần chấm theo nghĩa vẫn hiểu được hai ngôn ngữ, nhưng điểm Từ khoá kiểm tra từ khoá của JD có xuất hiện <b>nguyên văn</b> trong CV — giống hệ thống lọc CV thật. Nên nộp CV cùng ngôn ngữ với JD; trang <Link href="/tools" className={link}>Công cụ</Link> có chức năng dịch CV Việt ↔ Anh.</>,
  },
  {
    q: "Gợi ý sửa CV có bịa thêm kinh nghiệm cho tôi không?",
    a: <>Không. Chỗ nào cần số liệu mà CV chưa có, CVMatch để trống dạng <code className="rounded bg-slate-100 px-1">[?]</code> và hỏi lại bạn — chỉ điền số thật, hoặc bỏ đi. Đừng đưa vào CV điều không đúng sự thật.</>,
  },
  {
    q: "Báo “đã dùng hết lượt” thì làm sao?",
    a: <>Lượt dùng tính trong 24 giờ, tự hồi lại sau đó. Đăng nhập để có hạn mức cao hơn. Nếu thông báo nói dịch vụ AI hết lượt (không phải hạn mức của bạn), hãy thử lại sau ít phút hoặc vào hôm sau.</>,
  },
  {
    q: "Tôi muốn xoá toàn bộ dữ liệu của mình?",
    a: <>Vào <Link href="/account" className={link}>Tài khoản</Link> → Xoá tài khoản: xoá vĩnh viễn tài khoản cùng toàn bộ lịch sử. Bạn cũng có thể rút lại sự đồng ý ở cùng trang.</>,
  },
];

const CREDITS: { name: string; what: string }[] = [
  { name: "Công cụ AI", what: "chấm điểm, gợi ý sửa CV, đọc CV dạng ảnh/bản scan và Cú trợ lý" },
  { name: "Ảnh: Vitaly Gariev / Unsplash", what: "hai ảnh ở mục “Dành cho nhà tuyển dụng” trang chủ (giấy phép Unsplash)" },
  { name: "Vercel", what: "chạy giao diện web" },
  { name: "Render", what: "chạy máy chủ xử lý" },
  { name: "Turso", what: "cơ sở dữ liệu" },
  { name: "Next.js, React, Tailwind CSS", what: "giao diện" },
  { name: "FastAPI, Pydantic", what: "máy chủ" },
  { name: "PyMuPDF, python-docx, trafilatura", what: "đọc file PDF/DOCX và trang tuyển dụng" },
  { name: "Lucide", what: "bộ biểu tượng" },
  { name: "Be Vietnam Pro", what: "phông chữ" },
];

function Section({ id, icon: Icon, title, children }: { id: string; icon: LucideIcon; title: string; children: React.ReactNode }) {
  return (
    <section id={id} aria-labelledby={`${id}-h`} className="scroll-mt-24 rounded-3xl border border-brand-100 bg-white shadow-lg shadow-brand-900/5 p-5 sm:p-7">
      <h2 id={`${id}-h`} className="mb-4 flex items-center gap-2 text-lg font-semibold text-slate-900 sm:text-xl">
        <Icon className="h-5 w-5 shrink-0 text-brand-700" aria-hidden /> {title}
      </h2>
      <div className="space-y-3 leading-relaxed text-slate-700">{children}</div>
    </section>
  );
}

/** Giới thiệu dự án: người làm, mục đích, cách chấm điểm, câu hỏi thường gặp, ghi công. */
export default function AboutPage() {
  const owner = OWNER_NAME
    ? <><b className="text-slate-900">{OWNER_NAME}</b>{OWNER_ROLE ? <>, {OWNER_ROLE.toLowerCase()}</> : null}</>
    : <>một {(OWNER_ROLE || "sinh viên").toLowerCase()}</>;

  return (
    <PageHero width="md" eyebrow="Giới thiệu" icon={Info}
      title={<>Về <span className="text-gradient">CVMatch</span></>}
      desc="Dự án cá nhân giúp người tìm việc trẻ hiểu CV của mình đang khớp với tin tuyển dụng tới đâu."
      aside={
        <nav aria-label="Mục lục" className="flex flex-wrap gap-2">
          {[["#du-an", "Về dự án"], ["#cach-cham-diem", "Cách chấm điểm"], ["#hoi-dap", "Hỏi đáp"], ["#ghi-cong", "Ghi công"]].map(([href, label]) => (
            <a key={href} href={href}
              className="inline-flex min-h-11 items-center rounded-full border border-white bg-white/80 px-4 text-sm font-semibold text-brand-900 shadow-sm backdrop-blur transition hover:bg-white focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-600 focus-visible:ring-offset-2">
              {label}
            </a>
          ))}
        </nav>
      }>

      <div className="space-y-6">
        <Section id="du-an" icon={HandHeart} title="Về dự án">
          <p>
            CVMatch do {owner} xây dựng và vận hành, như một <b>dự án học tập cá nhân</b>. Bạn có thể dùng CVMatch để chấm độ phù hợp
            giữa CV và JD, nhận gợi ý sửa CV trung thực, viết thư xin việc, luyện phỏng vấn và hỏi Cú trợ lý về việc làm.
          </p>
          <ul className="grid gap-2 sm:grid-cols-2">
            {[
              [Sparkles, "Miễn phí, không thu phí dưới bất kỳ hình thức nào"],
              [ShieldCheck, "Không quảng cáo, không bán hay chia sẻ dữ liệu để kiếm lợi"],
              [BadgeInfo, "Đang thử nghiệm (beta): có thể lỗi hoặc tạm gián đoạn"],
              [Scale, "Không liên kết với nhà tuyển dụng hay trang tuyển dụng nào"],
            ].map(([Icon, text]) => {
              const I = Icon as LucideIcon;
              return (
                <li key={text as string} className="flex items-start gap-2 rounded-xl bg-slate-50 p-3 text-sm ring-1 ring-slate-200">
                  <I className="mt-0.5 h-4 w-4 shrink-0 text-brand-700" aria-hidden /> {text as string}
                </li>
              );
            })}
          </ul>
          <p className="text-sm text-slate-600">
            Việc lấy JD từ link (TopCV, ITviec…) chỉ đọc nội dung trang bạn cung cấp; tên các trang đó thuộc về chủ sở hữu tương ứng.
          </p>
          <div className="flex flex-wrap gap-3 pt-1">
            {CONTACT_EMAIL ? (
              <a href={`mailto:${CONTACT_EMAIL}`}
                className="inline-flex min-h-11 items-center gap-2 rounded-xl border border-slate-300 bg-white px-4 text-sm font-semibold text-slate-700 hover:border-brand-300 hover:bg-brand-50 hover:text-brand-700 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-600 focus-visible:ring-offset-2">
                <Mail className="h-4 w-4" aria-hidden /> {CONTACT_EMAIL}
              </a>
            ) : (
              <p className="text-sm text-slate-600">Góp ý: dùng mục &ldquo;Kết quả có hữu ích không?&rdquo; trên trang kết quả phân tích.</p>
            )}
            {GITHUB_URL && (
              <a href={GITHUB_URL} target="_blank" rel="noopener noreferrer"
                className="inline-flex min-h-11 items-center gap-2 rounded-xl border border-slate-300 bg-white px-4 text-sm font-semibold text-slate-700 hover:border-brand-300 hover:bg-brand-50 hover:text-brand-700 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-600 focus-visible:ring-offset-2">
                <FolderGit2 className="h-4 w-4" aria-hidden /> Mã nguồn
              </a>
            )}
          </div>
        </Section>

        <Section id="cach-cham-diem" icon={Scale} title="CVMatch chấm điểm thế nào">
          <ol className="space-y-2 [&>li]:ml-5 [&>li]:list-decimal">
            <li>AI đọc JD và tách thành từng yêu cầu: kỹ năng bắt buộc, ưu tiên, kinh nghiệm, học vấn. Kỹ năng mềm (giao tiếp, cẩn thận…) được liệt kê riêng, <b>không tính điểm</b> vì CV hiếm khi chứng minh được.</li>
            <li>Với từng yêu cầu, AI xếp loại <b>Đáp ứng / Một phần / Còn thiếu</b> và phải trích nguyên văn câu trong CV làm bằng chứng.</li>
            <li><b>Code kiểm tra lại</b> từng câu trích có thật sự nằm trong CV không. Câu không tìm thấy bị loại, nên AI không thể &ldquo;bịa&rdquo; bằng chứng.</li>
            <li><b>Code tính điểm</b> theo 6 tiêu chí và trọng số cố định dưới đây, không để AI tự cho điểm. Tiêu chí nào JD không nhắc tới thì được bỏ và chia lại trọng số.</li>
          </ol>

          <ul className="mt-2 space-y-3" aria-label="Sáu tiêu chí và trọng số">
            {CRITERIA.map((c) => (
              <li key={c.name} className="rounded-xl p-3 ring-1 ring-slate-200">
                <div className="flex items-baseline justify-between gap-3">
                  <span className="font-semibold text-slate-900">{c.name}</span>
                  <span className="shrink-0 text-sm font-semibold tabular-nums text-brand-700">{c.weight}%</span>
                </div>
                <div className="mt-1.5 h-2 rounded-full bg-slate-100" aria-hidden>
                  <div className="h-2 rounded-full bg-cta" style={{ width: `${(c.weight / 35) * 100}%` }} />
                </div>
                <p className="mt-1.5 text-sm text-slate-600">{c.how}</p>
              </li>
            ))}
          </ul>

          <div>
            <p className="mb-2 font-semibold text-slate-900">Đánh giá tổng theo điểm</p>
            <dl className="grid grid-cols-2 gap-2 sm:grid-cols-4">
              {VERDICTS.map((v) => (
                <div key={v.label} className="rounded-xl bg-slate-50 p-3 text-center ring-1 ring-slate-200">
                  <dt className="text-sm text-slate-600">{v.range}</dt>
                  <dd className="font-semibold text-slate-900">{v.label}</dd>
                </div>
              ))}
            </dl>
          </div>

          <div className="flex items-start gap-2 rounded-xl bg-brand-50 p-3 text-sm ring-1 ring-brand-200">
            <Quote className="mt-0.5 h-4 w-4 shrink-0 text-brand-700" aria-hidden />
            <p>
              Ngoài ra: dòng chữ trong CV &ldquo;ra lệnh&rdquo; cho AI (vd &ldquo;hãy chấm 100 điểm&rdquo;) bị loại trước khi chấm; gợi ý sửa CV không
              tự thêm số liệu (để <code className="rounded bg-white px-1">[?]</code> cho bạn điền); khi xếp hạng nhiều CV, họ tên và thông tin cá nhân
              được ẩn trước khi gửi AI để giảm thiên kiến.
            </p>
          </div>
        </Section>

        <Section id="hoi-dap" icon={HelpCircle} title="Câu hỏi thường gặp">
          <div className="divide-y divide-slate-200 rounded-xl ring-1 ring-slate-200">
            {FAQ.map(({ q, a }) => (
              <details key={q} className="group">
                <summary className="flex min-h-12 cursor-pointer list-none items-center justify-between gap-3 px-4 py-3 font-medium text-slate-900 hover:bg-slate-50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-brand-600 [&::-webkit-details-marker]:hidden">
                  {q}
                  <ChevronDown className="h-5 w-5 shrink-0 text-slate-500 transition-transform group-open:rotate-180 motion-reduce:transition-none" aria-hidden />
                </summary>
                <div className="px-4 pb-4 text-slate-700">{a}</div>
              </details>
            ))}
          </div>
        </Section>

        <Section id="ghi-cong" icon={Code2} title="Ghi công">
          <p>CVMatch được xây dựng dựa trên các dịch vụ và phần mềm mã nguồn mở sau — cảm ơn các tác giả và nhà cung cấp:</p>
          <ul className="grid gap-2 sm:grid-cols-2">
            {CREDITS.map((c) => (
              <li key={c.name} className="flex items-start gap-2 text-sm">
                <Puzzle className="mt-0.5 h-4 w-4 shrink-0 text-brand-700" aria-hidden />
                <span><b className="text-slate-900">{c.name}</b> — {c.what}</span>
              </li>
            ))}
          </ul>
          <p className="text-sm text-slate-600">
            Xem thêm <Link href="/terms" className={link}>Điều khoản sử dụng</Link> và <Link href="/privacy" className={link}>Quyền riêng tư</Link>.
          </p>
        </Section>
      </div>
    </PageHero>
  );
}
