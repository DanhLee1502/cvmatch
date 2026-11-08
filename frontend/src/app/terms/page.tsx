import { Ban, Bot, FileText, Gauge, Mail, RefreshCw, Scale, ShieldCheck, UserCheck, Users, type LucideIcon } from "lucide-react";
import type { Metadata } from "next";
import Link from "next/link";

export const metadata: Metadata = {
  title: "Điều khoản sử dụng — CVMatch",
  description: "Điều kiện sử dụng CVMatch: độ tuổi, nội dung bạn gửi, giới hạn của kết quả AI và trách nhiệm của các bên.",
};

const CONTACT_EMAIL = process.env.NEXT_PUBLIC_CONTACT_EMAIL ?? "";
// Đổi ngày + CONSENT_VERSION (frontend/src/lib/consent.ts, backend config) khi sửa nội dung → người dùng được hỏi lại
const UPDATED = "08/11/2026";

const link = "rounded font-medium text-brand-700 underline underline-offset-4 hover:text-brand-600 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-500 focus-visible:ring-offset-2";

function Section({ icon: Icon, n, title, children }: { icon: LucideIcon; n: number; title: string; children: React.ReactNode }) {
  return (
    <section id={`muc-${n}`} className="scroll-mt-24 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-6">
      <h2 className="mb-3 flex items-center gap-2 text-lg font-semibold text-slate-900">
        <Icon className="h-5 w-5 shrink-0 text-brand-600" aria-hidden /> {n}. {title}
      </h2>
      <div className="space-y-3 leading-relaxed text-slate-700 [&_li]:ml-5 [&_li]:list-disc [&_ul]:space-y-1.5">{children}</div>
    </section>
  );
}

/** Điều khoản sử dụng — đi cùng trang /privacy; người dùng đồng ý cả hai qua ô tick (lib/consent.ts). */
export default function TermsPage() {
  return (
    <main className="mx-auto w-full max-w-3xl px-4 py-8 sm:py-12">
      <header className="mb-8">
        <h1 className="flex items-center gap-2 text-2xl font-bold text-slate-900 sm:text-3xl">
          <Scale className="h-7 w-7 text-brand-600" aria-hidden /> Điều khoản sử dụng
        </h1>
        <p className="mt-2 text-slate-600">
          Khi dùng CVMatch, bạn đồng ý với các điều khoản dưới đây và <Link href="/privacy" className={link}>Chính sách quyền riêng tư</Link>.
          Cập nhật {UPDATED}.
        </p>
      </header>

      <div className="space-y-6">
        <Section icon={FileText} n={1} title="CVMatch là gì">
          <p>
            CVMatch là công cụ miễn phí, phi thương mại, giúp bạn đánh giá mức độ phù hợp giữa CV và mô tả công việc (JD), gợi ý cách
            sửa CV một cách trung thực, cung cấp công cụ ứng tuyển, trợ lý hỏi đáp và chức năng xếp hạng CV cho nhà tuyển dụng.
          </p>
        </Section>

        <Section icon={UserCheck} n={2} title="Độ tuổi và tài khoản">
          <ul>
            <li>Bạn cần <b>đủ 16 tuổi trở lên</b> để dùng CVMatch. Nếu chưa đủ 16 tuổi, vui lòng không gửi CV hay tạo tài khoản.</li>
            <li>Bạn chịu trách nhiệm giữ bí mật mật khẩu. Hãy dùng mật khẩu riêng, không trùng với trang web khác, và đổi ngay ở trang <Link href="/account" className={link}>Tài khoản</Link> nếu nghi bị lộ.</li>
            <li>Mỗi người nên dùng một tài khoản. Không tạo nhiều tài khoản để vượt giới hạn lượt dùng.</li>
          </ul>
        </Section>

        <Section icon={ShieldCheck} n={3} title="Nội dung bạn gửi">
          <ul>
            <li>Bạn chỉ gửi CV của <b>chính bạn</b>, hoặc CV của người khác khi đã được họ đồng ý.</li>
            <li>Bạn đồng ý để CVMatch gửi nội dung CV, JD và câu hỏi tới các dịch vụ AI bên thứ ba (Groq, Google Gemini) có máy chủ ở nước ngoài để xử lý, như mô tả trong <Link href="/privacy" className={link}>Chính sách quyền riêng tư</Link>.</li>
            <li>Không đưa vào CV thông tin nhạy cảm không cần thiết như số CCCD, tài khoản ngân hàng, tình trạng sức khoẻ.</li>
            <li>Bạn vẫn giữ mọi quyền với nội dung của mình. CVMatch không dùng nội dung đó cho mục đích nào khác ngoài việc trả kết quả cho bạn.</li>
          </ul>
        </Section>

        <Section icon={Users} n={4} title="Dành cho nhà tuyển dụng">
          <ul>
            <li>Chỉ tải lên CV của ứng viên khi họ <b>đã đồng ý</b> cho bạn xử lý hồ sơ, kể cả việc gửi tới dịch vụ AI ở nước ngoài. Bạn là bên chịu trách nhiệm với dữ liệu của ứng viên.</li>
            <li>Kết quả xếp hạng chỉ để tham khảo. Không dùng làm căn cứ duy nhất để loại ứng viên, và không dùng để phân biệt đối xử theo giới tính, tuổi, quê quán, tôn giáo hay đặc điểm cá nhân khác.</li>
          </ul>
        </Section>

        <Section icon={Bot} n={5} title="Giới hạn của kết quả AI">
          <ul>
            <li>Điểm số, nhận xét và gợi ý do AI tạo ra, <b>có thể sai hoặc thiếu</b>. Đây không phải tư vấn tuyển dụng, pháp lý hay nghề nghiệp chuyên nghiệp.</li>
            <li>CVMatch không bảo đảm bạn sẽ được gọi phỏng vấn hay trúng tuyển.</li>
            <li>Chỉ đưa vào CV những gì đúng sự thật. Chỗ nào gợi ý có <code className="rounded bg-slate-100 px-1">[?]</code> hoặc ô cần điền, hãy dùng số liệu thật của bạn hoặc bỏ đi.</li>
          </ul>
        </Section>

        <Section icon={Ban} n={6} title="Hành vi không được phép">
          <ul>
            <li>Tìm cách vượt giới hạn lượt dùng, dùng công cụ tự động gửi yêu cầu hàng loạt, hoặc gây quá tải hệ thống.</li>
            <li>Tấn công, dò lỗ hổng, truy cập trái phép dữ liệu của người khác, hoặc chèn chỉ dẫn vào CV để thao túng kết quả chấm điểm.</li>
            <li>Gửi nội dung vi phạm pháp luật Việt Nam, xâm phạm quyền của người khác, hoặc dữ liệu cá nhân của người khác khi chưa được đồng ý.</li>
          </ul>
          <p>CVMatch có thể chặn hoặc xoá tài khoản vi phạm.</p>
        </Section>

        <Section icon={Gauge} n={7} title="Giới hạn lượt dùng và gián đoạn dịch vụ">
          <p>
            CVMatch chạy trên hạ tầng và dịch vụ AI ở gói miễn phí, nên có giới hạn số lượt mỗi người mỗi ngày, đôi khi phải chờ
            hoặc tạm ngừng hoạt động. Chức năng và giới hạn có thể thay đổi mà không báo trước.
          </p>
        </Section>

        <Section icon={RefreshCw} n={8} title="Thay đổi điều khoản">
          <p>
            Khi điều khoản hoặc chính sách quyền riêng tư thay đổi, ngày cập nhật ở đầu trang sẽ đổi và CVMatch sẽ hỏi lại sự đồng ý
            của bạn trước lần gửi CV tiếp theo. Bạn có thể ngừng sử dụng và <Link href="/account" className={link}>xoá tài khoản</Link> bất cứ lúc nào.
          </p>
        </Section>

        <Section icon={Mail} n={9} title="Luật áp dụng và liên hệ">
          <p>Điều khoản này được hiểu và áp dụng theo pháp luật Việt Nam.</p>
          {CONTACT_EMAIL ? (
            <p>Thắc mắc về điều khoản: <a href={`mailto:${CONTACT_EMAIL}`} className={link}>{CONTACT_EMAIL}</a>.</p>
          ) : (
            <p>Thắc mắc về điều khoản: xem mục Liên hệ trong <Link href="/privacy#lien-he" className={link}>Chính sách quyền riêng tư</Link>.</p>
          )}
        </Section>
      </div>
    </main>
  );
}
