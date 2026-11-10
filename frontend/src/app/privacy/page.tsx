import { BadgeCheck, Bot, Cookie, Database, FileText, Globe, Mail, ShieldAlert, ShieldCheck, Trash2, TriangleAlert, UserCheck, type LucideIcon } from "lucide-react";
import type { Metadata } from "next";
import Link from "next/link";

import { PageHero } from "@/components/PageHero";

import { CONTACT_EMAIL, ownerLabel } from "@/lib/site";

export const metadata: Metadata = {
  title: "Quyền riêng tư — CVMatch",
  description: "CVMatch thu thập gì, gửi CV tới đâu, lưu bao lâu và cách bạn xoá dữ liệu của mình.",
};

// Đổi ngày + CONSENT_VERSION (frontend/src/lib/consent.ts, backend config) khi sửa nội dung → người dùng được hỏi lại
const UPDATED = "09/11/2026";

const link = "rounded font-medium text-brand-700 underline underline-offset-4 hover:text-brand-800 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-600 focus-visible:ring-offset-2";

function Section({ icon: Icon, title, id, children }: { icon: LucideIcon; title: string; id?: string; children: React.ReactNode }) {
  return (
    <section id={id} className="scroll-mt-24 rounded-3xl border border-brand-100 bg-white shadow-lg shadow-brand-900/5 p-5 sm:p-7">
      <h2 className="mb-3 flex items-center gap-2 text-lg font-semibold text-slate-900">
        <Icon className="h-5 w-5 shrink-0 text-brand-700" aria-hidden /> {title}
      </h2>
      <div className="space-y-3 leading-relaxed text-slate-700 [&_li]:ml-5 [&_li]:list-disc [&_ul]:space-y-1.5">{children}</div>
    </section>
  );
}

/** Chính sách quyền riêng tư — nội dung phải khớp cách backend thực sự xử lý dữ liệu (xem docs/DEPLOY.md). */
export default function PrivacyPage() {
  return (
    <PageHero width="md" eyebrow="Chính sách" icon={ShieldCheck}
      title={<>Quyền <span className="text-gradient">riêng tư</span></>}
      desc={<>
          CV chứa nhiều thông tin cá nhân. Trang này nói rõ CVMatch làm gì với dữ liệu của bạn, theo Luật Bảo vệ dữ liệu cá nhân và
          các văn bản hướng dẫn. Xem thêm <Link href="/terms" className={link}>Điều khoản sử dụng</Link>. Cập nhật {UPDATED}.
      </>}>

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

        <Section icon={BadgeCheck} title="Sự đồng ý của bạn" id="dong-y">
          <ul>
            <li>CVMatch chỉ gửi CV, JD hay câu hỏi của bạn tới AI <b>sau khi bạn tick ô đồng ý</b> (khi đăng ký, hoặc phía trên khu vực nhập CV / trong khung chat của Cú trợ lý).</li>
            <li>Máy chủ ghi lại <b>thời điểm bạn đồng ý lần đầu</b> với từng phiên bản chính sách, kèm mã tài khoản hoặc IP đã băm. Bản ghi của tài khoản bị xoá khi bạn xoá tài khoản; bản ghi của khách tự xoá sau 12 tháng.</li>
            <li><b>Rút lại đồng ý</b> bất cứ lúc nào: bỏ tick ở trang <Link href="/account" className={link}>Tài khoản</Link> hoặc ở ô đồng ý trên trang phân tích. Sau đó CVMatch không gửi dữ liệu của bạn tới AI nữa. Việc rút lại không ảnh hưởng tới các lần xử lý trước đó.</li>
            <li>Khi chính sách thay đổi, bạn sẽ được hỏi đồng ý lại.</li>
          </ul>
        </Section>

        <Section icon={FileText} title="CV và JD bạn gửi">
          <ul>
            <li><b>Khi chưa đăng nhập:</b> file CV chỉ được đọc trong bộ nhớ để lấy chữ, không lưu xuống máy chủ. Sau khi trả kết quả, CVMatch không giữ lại CV, JD hay kết quả.</li>
            <li><b>Khi đã đăng nhập:</b> mỗi lần phân tích được lưu vào <Link href="/history" className={link}>lịch sử</Link> gồm chữ của CV, JD và kết quả (tối đa 200 lần gần nhất), để bạn xem lại. Bạn có thể xoá từng mục hoặc xoá tất cả.</li>
            <li><b>CV đã lưu:</b> chỉ khi bạn bấm &ldquo;Lưu CV vào tài khoản&rdquo;, CVMatch lưu phần chữ của CV (không lưu file gốc) cùng tên bạn đặt, tối đa 10 CV, để bạn chọn lại lần sau. Xoá từng CV ở trang <Link href="/account" className={link}>Tài khoản</Link>.</li>
            <li><b>Đơn ứng tuyển:</b> công ty, vị trí, link tin, trạng thái, ngày nộp, ghi chú và điểm phù hợp bạn tự lưu — chỉ bạn xem được, không gửi tới AI, xoá được từng mục và bị xoá cùng tài khoản. CVMatch không tự lấy tin tuyển dụng từ trang khác; nút &quot;Tìm việc phù hợp&quot; chỉ mở trang tìm kiếm của trang đó.</li>
            <li><b>Hồ sơ tài khoản:</b> tên, ảnh đại diện và phần giới thiệu bản thân, mục tiêu, định hướng nghề nghiệp bạn tự điền được lưu trong tài khoản, chỉ bạn xem được và không gửi tới AI. Ảnh đại diện được cắt vuông, thu nhỏ và mã hoá lại (xoá thông tin kèm theo ảnh như vị trí chụp). Khi đổi email, mã xác nhận được gửi về email cũ qua Brevo; đổi xong, các thiết bị khác bị đăng xuất.</li>
            <li><b>Sửa CV &amp; tải về:</b> việc sửa CV và áp dụng gợi ý diễn ra ngay trên trình duyệt của bạn. Tải PDF và .txt được tạo trên máy bạn; tải Word gửi nội dung CV tới máy chủ CVMatch để dựng file trong bộ nhớ rồi trả về ngay, không lưu lại và không gửi tới AI. Bản đã sửa chỉ được lưu khi bạn bấm &ldquo;Lưu CV vào tài khoản&rdquo;.</li>
            <li><b>Phỏng vấn thử bằng giọng nói:</b> giọng nói được chuyển thành chữ ngay trên trình duyệt (Chrome gửi âm thanh tới Google, Edge tới Microsoft để nhận dạng, theo chính sách của họ). Trình duyệt không hỗ trợ (vd Safari, Firefox) thì đoạn ghi âm của từng câu được gửi tới Groq để chuyển thành chữ; CVMatch không lưu âm thanh. Câu hỏi và chữ câu trả lời được gửi tới AI để chấm, không lưu vào lịch sử. Video (nếu bật camera) chỉ nằm trong trình duyệt của bạn, không gửi đi đâu và mất khi tải lại trang.</li>
            <li><b>Cú trợ lý (chat):</b> không lưu hội thoại. Câu hỏi của bạn, kèm CV/JD đang xem nếu bạn để nguyên, được gửi tới AI để trả lời.</li>
            <li><b>Xếp hạng nhiều CV (nhà tuyển dụng):</b> họ tên và thông tin liên hệ được ẩn trước khi gửi đi chấm điểm. Kết quả xếp hạng không được lưu.</li>
            <li><b>Phản hồi &ldquo;Kết quả có hữu ích không?&rdquo;:</b> lưu lựa chọn, góp ý bạn viết và trang đang mở, không kèm nội dung CV.</li>
          </ul>
        </Section>

        <Section icon={Bot} title="Dịch vụ AI bên thứ ba">
          <ul>
            <li><b>Groq:</b> nhà cung cấp chính, dùng cho chấm điểm, gợi ý, công cụ và Cú trợ lý.</li>
            <li><b>Google Gemini:</b> đọc CV dạng ảnh/bản scan, chấm phỏng vấn thử, và thay Groq khi Groq quá tải hoặc hết lượt.</li>
          </ul>
          <p>CVMatch không bán dữ liệu và không gửi dữ liệu cho bên quảng cáo nào.</p>
        </Section>

        <Section icon={Globe} title="Nơi lưu trữ và chuyển dữ liệu ra nước ngoài">
          <p>CVMatch dùng các dịch vụ có máy chủ <b>ngoài Việt Nam</b>. Khi bạn đồng ý sử dụng, dữ liệu được chuyển tới:</p>
          <ul>
            <li><b>Vercel</b>: hiển thị trang web và chuyển tiếp yêu cầu tới máy chủ xử lý.</li>
            <li><b>Render</b> (Singapore): máy chủ xử lý CV, JD và câu hỏi.</li>
            <li><b>Turso</b>: cơ sở dữ liệu lưu tài khoản, lịch sử phân tích, CV bạn chủ động lưu (khi bạn đăng nhập) và nhật ký sử dụng.</li>
            <li><b>Groq</b> (Mỹ), <b>Google</b>: dịch vụ AI phân tích nội dung (xem mục bên dưới).</li>
            <li><b>Brevo</b>: chỉ nhận <b>địa chỉ email</b> của bạn để gửi mã xác nhận khi đăng ký, đổi email, hoặc khi bạn dùng chức năng &quot;Quên mật khẩu&quot;. Trong lúc chờ bạn nhập mã đăng ký (tối đa 15 phút), email, tên và mật khẩu đã băm được giữ tạm rồi tự xoá nếu không xác nhận.</li>
          </ul>
          <p>Dữ liệu luôn được truyền qua kết nối mã hoá HTTPS.</p>
        </Section>

        <Section icon={Database} title="Tài khoản và nhật ký sử dụng">
          <ul>
            <li><b>Tài khoản:</b> email, tên hiển thị và mật khẩu ở dạng băm (scrypt). Không ai, kể cả quản trị viên, đọc được mật khẩu gốc.</li>
            <li><b>Thống kê lượt xem (ẩn danh):</b> khi bạn mở một trang, CVMatch ghi trang đã xem, thời điểm, nguồn truy cập (chỉ tên miền như google.com), loại thiết bị và quốc gia, để biết web được dùng thế nào. Không dùng cookie, không lưu IP: để đếm số khách trong ngày, IP và trình duyệt được băm cùng một chuỗi ngẫu nhiên của riêng ngày đó, chuỗi này bị xoá khi sang ngày mới nên không thể lần lại bạn là ai hay nối các ngày với nhau. Trình duyệt bật &ldquo;Do Not Track&rdquo; sẽ không bị ghi. Dữ liệu tự xoá sau 90 ngày.</li>
            <li><b>Giới hạn lượt dùng:</b> để chống lạm dụng, mỗi lượt dùng AI được ghi kèm địa chỉ IP <b>đã băm một chiều</b> (không lưu IP gốc) hoặc mã tài khoản. Bản ghi này tự xoá sau 2 ngày.</li>
            <li><b>Chi phí AI:</b> ghi số token, model và chức năng của mỗi lần gọi AI (không có nội dung CV), tự xoá sau 90 ngày.</li>
          </ul>
        </Section>

        <Section icon={Cookie} title="Cookie">
          <p>
            CVMatch chỉ dùng một cookie phiên đăng nhập (httpOnly, chỉ gửi qua HTTPS). Không có cookie quảng cáo, không có công cụ theo dõi hay phân tích của bên thứ ba.
            Khi bạn mở công cụ từ trang kết quả, CV/JD được chuyển qua bộ nhớ tạm của tab trình duyệt (sessionStorage) và xoá ngay sau khi đọc.
            Ở trang &ldquo;Tạo CV&rdquo;, bản nháp được lưu trong trình duyệt của bạn (localStorage) để tải lại trang không mất — không gửi lên máy chủ; bấm &ldquo;Xoá hết&rdquo; để xoá.
          </p>
        </Section>

        <Section icon={Trash2} title="Xoá dữ liệu của bạn">
          <ul>
            <li>Xoá từng lần phân tích hoặc toàn bộ lịch sử ở trang <Link href="/history" className={link}>Lịch sử</Link>.</li>
            <li>Xoá tài khoản ở trang <Link href="/account" className={link}>Tài khoản</Link>. Thao tác này xoá vĩnh viễn tài khoản cùng toàn bộ lịch sử và CV đã lưu.</li>
            <li>Dữ liệu đã gửi tới Groq/Google nằm ngoài quyền kiểm soát của CVMatch và tuân theo chính sách của các nhà cung cấp đó.</li>
          </ul>
        </Section>

        <Section icon={UserCheck} title="Quyền của bạn và độ tuổi">
          <ul>
            <li><b>Xem và sao chép</b> dữ liệu đã lưu: trang <Link href="/history" className={link}>Lịch sử</Link> hiển thị đầy đủ CV, JD và kết quả từng lần phân tích.</li>
            <li><b>Xoá</b>: tự xoá từng mục, toàn bộ lịch sử hoặc cả tài khoản (mục bên trên).</li>
            <li><b>Rút lại đồng ý</b>, <b>phản đối</b> hoặc <b>hạn chế</b> việc xử lý; <b>yêu cầu cung cấp thông tin</b> về cách dữ liệu được xử lý; <b>khiếu nại</b>: gửi yêu cầu qua mục Liên hệ. CVMatch phản hồi trong thời hạn pháp luật quy định.</li>
            <li>CVMatch dành cho người <b>đủ 16 tuổi trở lên</b>. Nếu phát hiện dữ liệu của người dưới 16 tuổi, chúng tôi sẽ xoá khi được thông báo.</li>
          </ul>
        </Section>

        <Section icon={ShieldAlert} title="Bảo vệ dữ liệu và sự cố">
          <ul>
            <li>Mật khẩu băm scrypt, cookie phiên chỉ gửi qua HTTPS, IP chỉ lưu dạng băm, giới hạn lượt dùng, tạm khoá khi đăng nhập sai nhiều lần.</li>
            <li>Nếu xảy ra sự cố lộ lọt dữ liệu có thể gây hại cho bạn, CVMatch sẽ <b>thông báo cho cơ quan chuyên trách bảo vệ dữ liệu cá nhân trong vòng 72 giờ</b> kể từ khi phát hiện, theo quy định, và báo cho người dùng bị ảnh hưởng.</li>
          </ul>
        </Section>

        <Section icon={Mail} title="Liên hệ" id="lien-he">
          <p>
            <b>Bên chịu trách nhiệm xử lý dữ liệu:</b> {ownerLabel() || "người làm dự án (một sinh viên)"} — CVMatch là dự án cá nhân,
            phi lợi nhuận. <Link href="/about" className={link}>Giới thiệu dự án</Link>.
          </p>
          {CONTACT_EMAIL ? (
            <p>Thắc mắc, yêu cầu về dữ liệu hoặc khiếu nại: <a href={`mailto:${CONTACT_EMAIL}`} className={link}>{CONTACT_EMAIL}</a>. Vui lòng ghi rõ email tài khoản và yêu cầu của bạn.</p>
          ) : (
            <p>Thắc mắc, yêu cầu về dữ liệu hoặc khiếu nại: gửi qua mục góp ý &ldquo;Kết quả có hữu ích không?&rdquo; trên trang kết quả, hoặc liên hệ người quản trị trang web này.</p>
          )}
        </Section>
      </div>
    </PageHero>
  );
}
