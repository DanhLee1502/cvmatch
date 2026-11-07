import { Bot, Cookie, Database, FileText, Mail, ShieldCheck, Trash2, TriangleAlert, type LucideIcon } from "lucide-react";
import type { Metadata } from "next";
import Link from "next/link";

export const metadata: Metadata = {
  title: "Quyền riêng tư — CVMatch",
  description: "CVMatch thu thập gì, gửi CV tới đâu, lưu bao lâu và cách bạn xoá dữ liệu của mình.",
};

const CONTACT_EMAIL = process.env.NEXT_PUBLIC_CONTACT_EMAIL ?? "";
const UPDATED = "06/11/2026";

const link = "rounded font-medium text-brand-700 underline underline-offset-4 hover:text-brand-600 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-500 focus-visible:ring-offset-2";

function Section({ icon: Icon, title, children }: { icon: LucideIcon; title: string; children: React.ReactNode }) {
  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-6">
      <h2 className="mb-3 flex items-center gap-2 text-lg font-semibold text-slate-900">
        <Icon className="h-5 w-5 shrink-0 text-brand-600" aria-hidden /> {title}
      </h2>
      <div className="space-y-3 leading-relaxed text-slate-700 [&_li]:ml-5 [&_li]:list-disc [&_ul]:space-y-1.5">{children}</div>
    </section>
  );
}

/** Chính sách quyền riêng tư — nội dung phải khớp cách backend thực sự xử lý dữ liệu (xem docs/DEPLOY.md). */
export default function PrivacyPage() {
  return (
    <main className="mx-auto w-full max-w-3xl px-4 py-8 sm:py-12">
      <header className="mb-8">
        <h1 className="flex items-center gap-2 text-2xl font-bold text-slate-900 sm:text-3xl">
          <ShieldCheck className="h-7 w-7 text-brand-600" aria-hidden /> Quyền riêng tư
        </h1>
        <p className="mt-2 text-slate-600">CV chứa nhiều thông tin cá nhân. Trang này nói rõ CVMatch làm gì với dữ liệu của bạn. Cập nhật {UPDATED}.</p>
      </header>

      <div className="space-y-6">
        <div className="flex items-start gap-3 rounded-2xl border border-warning-200 bg-warning-50 p-5 text-warning-900">
          <TriangleAlert className="mt-0.5 h-5 w-5 shrink-0 text-warning-700" aria-hidden />
          <div className="space-y-1.5 leading-relaxed">
            <p className="font-semibold">Điều quan trọng nhất</p>
            <p>
              Để phân tích, nội dung CV và JD được gửi tới dịch vụ AI của <b>Groq</b> và <b>Google (Gemini)</b> ở <b>gói miễn phí</b>.
              Theo điều khoản gói miễn phí, nhà cung cấp có thể lưu và dùng nội dung gửi lên để cải thiện sản phẩm của họ.
              Bạn nên <b>xoá số điện thoại, địa chỉ nhà, ngày sinh, số CCCD</b> khỏi CV trước khi tải lên. Những thông tin này không ảnh hưởng tới điểm.
            </p>
          </div>
        </div>

        <Section icon={FileText} title="CV và JD bạn gửi">
          <ul>
            <li><b>Khi chưa đăng nhập:</b> file CV chỉ được đọc trong bộ nhớ để lấy chữ, không lưu xuống máy chủ. Sau khi trả kết quả, CVMatch không giữ lại CV, JD hay kết quả.</li>
            <li><b>Khi đã đăng nhập:</b> mỗi lần phân tích được lưu vào <Link href="/history" className={link}>lịch sử</Link> gồm chữ của CV, JD và kết quả (tối đa 200 lần gần nhất), để bạn xem lại. Bạn có thể xoá từng mục hoặc xoá tất cả.</li>
            <li><b>Trợ lý chat:</b> không lưu hội thoại. Câu hỏi của bạn, kèm CV/JD đang xem nếu bạn để nguyên, được gửi tới AI để trả lời.</li>
            <li><b>Xếp hạng nhiều CV (nhà tuyển dụng):</b> họ tên và thông tin liên hệ được ẩn trước khi gửi đi chấm điểm. Kết quả xếp hạng không được lưu.</li>
            <li><b>Phản hồi &ldquo;Kết quả có hữu ích không?&rdquo;:</b> lưu lựa chọn, góp ý bạn viết và trang đang mở, không kèm nội dung CV.</li>
          </ul>
        </Section>

        <Section icon={Bot} title="Dịch vụ AI bên thứ ba">
          <ul>
            <li><b>Groq:</b> nhà cung cấp chính, dùng cho chấm điểm, gợi ý, công cụ và trợ lý chat.</li>
            <li><b>Google Gemini:</b> đọc CV dạng ảnh/bản scan, và thay Groq khi Groq quá tải hoặc hết lượt.</li>
          </ul>
          <p>CVMatch không bán dữ liệu và không gửi dữ liệu cho bên quảng cáo nào.</p>
        </Section>

        <Section icon={Database} title="Tài khoản và nhật ký sử dụng">
          <ul>
            <li><b>Tài khoản:</b> email, tên hiển thị và mật khẩu ở dạng băm (scrypt). Không ai, kể cả quản trị viên, đọc được mật khẩu gốc.</li>
            <li><b>Giới hạn lượt dùng:</b> để chống lạm dụng, mỗi lượt dùng AI được ghi kèm địa chỉ IP <b>đã băm một chiều</b> (không lưu IP gốc) hoặc mã tài khoản. Bản ghi này tự xoá sau 2 ngày.</li>
            <li><b>Chi phí AI:</b> ghi số token, model và chức năng của mỗi lần gọi AI (không có nội dung CV), tự xoá sau 90 ngày.</li>
          </ul>
        </Section>

        <Section icon={Cookie} title="Cookie">
          <p>
            CVMatch chỉ dùng một cookie phiên đăng nhập (httpOnly, chỉ gửi qua HTTPS). Không có cookie quảng cáo, không có công cụ theo dõi hay phân tích của bên thứ ba.
            Khi bạn mở công cụ từ trang kết quả, CV/JD được chuyển qua bộ nhớ tạm của tab trình duyệt (sessionStorage) và xoá ngay sau khi đọc.
          </p>
        </Section>

        <Section icon={Trash2} title="Xoá dữ liệu của bạn">
          <ul>
            <li>Xoá từng lần phân tích hoặc toàn bộ lịch sử ở trang <Link href="/history" className={link}>Lịch sử</Link>.</li>
            <li>Xoá tài khoản ở trang <Link href="/account" className={link}>Tài khoản</Link>. Thao tác này xoá vĩnh viễn tài khoản cùng toàn bộ lịch sử.</li>
            <li>Dữ liệu đã gửi tới Groq/Google nằm ngoài quyền kiểm soát của CVMatch và tuân theo chính sách của các nhà cung cấp đó.</li>
          </ul>
        </Section>

        <Section icon={Mail} title="Liên hệ">
          {CONTACT_EMAIL ? (
            <p>Thắc mắc hoặc yêu cầu về dữ liệu: <a href={`mailto:${CONTACT_EMAIL}`} className={link}>{CONTACT_EMAIL}</a>.</p>
          ) : (
            <p>Thắc mắc hoặc yêu cầu về dữ liệu: liên hệ người quản trị trang web này.</p>
          )}
        </Section>
      </div>
    </main>
  );
}
