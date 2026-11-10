/** Bài viết "Cẩm nang" (SEO): hướng dẫn viết CV, tối ưu ATS, phỏng vấn cho sinh viên & fresher Việt Nam.
 *  Cùng nguyên tắc với cẩm nang chatbot (backend/knowledge_base): trung thực, không bịa số liệu, không nhồi từ khoá.
 *  Nội dung Markdown; ví dụ trong bài là minh hoạ — người đọc thay bằng thông tin thật của mình. */

export interface Article {
  slug: string;
  title: string;
  description: string; // thẻ meta description (≤ 160 ký tự)
  keywords: string[];
  published: string;   // YYYY-MM-DD
  updated: string;
  readMinutes: number;
  body: string;        // Markdown
}

export const ARTICLES: Article[] = [
  {
    slug: "cach-viet-cv-thuc-tap-data-analyst",
    title: "Cách viết CV thực tập Data Analyst (kèm mẫu cho sinh viên)",
    description: "Hướng dẫn viết CV thực tập Data Analyst khi chưa có nhiều kinh nghiệm: chọn dự án, viết gạch đầu dòng có số liệu, từ khoá SQL, Python, Power BI.",
    keywords: ["cv data analyst", "cv thực tập data analyst", "cv phân tích dữ liệu", "cv sinh viên"],
    published: "2026-11-10", updated: "2026-11-10", readMinutes: 6,
    body: `
Vị trí thực tập Data Analyst thường nhận rất nhiều CV, và nhà tuyển dụng chỉ đọc lướt vài chục giây cho mỗi CV. Tin tốt là họ không kỳ vọng sinh viên có nhiều năm kinh nghiệm — họ muốn thấy **bạn đã thật sự làm việc với dữ liệu** và **biết dùng đúng công cụ**.

## 1. Bố cục: một trang, một cột

- **Một trang** là đủ cho sinh viên. Bố cục **một cột**, không bảng, không biểu đồ kỹ năng dạng thanh %: hệ thống lọc CV (ATS) dễ đọc sai thứ tự hoặc bỏ sót.
- Thứ tự gợi ý: Thông tin liên hệ → Mục tiêu (2–3 câu) → **Dự án** → Kinh nghiệm/Thực tập → Học vấn → Kỹ năng → Chứng chỉ.
- Khi chưa có kinh nghiệm đi làm, hãy đưa **Dự án** lên trước — đây là bằng chứng mạnh nhất của bạn.

## 2. Dự án là "kinh nghiệm" của sinh viên

Chọn 2–3 dự án gần với công việc Data Analyst nhất: đồ án môn học, bài phân tích trên bộ dữ liệu công khai, dashboard cho câu lạc bộ… Mỗi dự án nên trả lời được: **câu hỏi kinh doanh là gì, bạn dùng dữ liệu và công cụ gì, kết quả ra sao**.

Ví dụ (thay số trong ngoặc bằng số thật của bạn):

- Phân tích **[số]** đơn hàng thương mại điện tử bằng **SQL** và **Python (pandas)** để tìm nhóm khách hàng mua lại nhiều nhất.
- Xây dựng **dashboard Power BI** theo dõi doanh thu theo tuần cho câu lạc bộ, giúp ban điều hành bớt **[x] giờ** làm báo cáo thủ công mỗi tuần.
- Trình bày kết quả cho giảng viên và nhóm 5 người, đề xuất 2 hướng tăng tỷ lệ mua lại.

Nếu không nhớ chính xác số liệu, **đừng bịa** — hãy mô tả định tính hoặc dùng con số bạn có thể giải thích khi phỏng vấn.

## 3. Viết gạch đầu dòng: động từ + công cụ + kết quả

Bắt đầu bằng động từ mạnh: *Phân tích, Xây dựng, Làm sạch, Tự động hoá, Trực quan hoá, Đề xuất*. Tránh câu chung chung như "Tham gia dự án phân tích dữ liệu" — không ai biết bạn đã làm gì.

| Chưa tốt | Tốt hơn |
|---|---|
| Làm báo cáo bằng Excel | Tự động hoá báo cáo doanh thu tuần bằng Excel (Power Query), giảm thời gian tổng hợp từ [x] xuống [y] phút |
| Biết SQL | Viết truy vấn SQL (JOIN, GROUP BY, window function) để tính tỷ lệ khách quay lại theo tháng |

## 4. Từ khoá mà JD Data Analyst hay nhắc

Đọc kỹ JD, nhưng các từ sau xuất hiện rất thường xuyên: **SQL, Excel, Python (pandas), Power BI, Tableau, Google Sheets, thống kê, trực quan hoá dữ liệu, A/B testing, dashboard, KPI**. Quy tắc:

- **Chỉ ghi kỹ năng bạn thật sự có.** Phỏng vấn Data Analyst gần như luôn có bài kiểm tra SQL/Excel.
- Viết đúng tên như JD (JD ghi "Power BI" thì đừng chỉ ghi "công cụ BI").
- Kỹ năng quan trọng nên xuất hiện ở **mục Kỹ năng** và **trong ít nhất một dự án** — chỉ liệt kê mà không có ví dụ thì kém thuyết phục.

## 5. Học vấn, chứng chỉ, portfolio

- Ghi GPA nếu từ khá trở lên; môn học liên quan (Thống kê, Cơ sở dữ liệu, Kinh tế lượng) có thể nêu ngắn.
- Chứng chỉ có giá trị khi liên quan trực tiếp (Google Data Analytics, Microsoft PL-300…). Không cần liệt kê mọi khoá học ngắn.
- Link **GitHub hoặc portfolio** với 2–3 dự án có mô tả rõ ràng thường thuyết phục hơn một danh sách kỹ năng dài.

## 6. Kiểm tra trước khi nộp

1. Đọc lại JD, đánh dấu yêu cầu bắt buộc — CV đã thể hiện được bao nhiêu?
2. Kiểm tra chính tả, ngày tháng thống nhất (vd 06/2025 – 09/2025).
3. Xuất **PDF có chữ thật** (bôi đen được), đặt tên file \`Ho_Ten_CV_Data_Analyst.pdf\`.

Bạn có thể [tạo CV một cột chuẩn ATS](/cv-builder) rồi [chấm độ phù hợp với JD](/analyze) để biết CV còn thiếu yêu cầu nào trước khi nộp.
`,
  },
  {
    slug: "tu-khoa-ats-cho-cv-marketing",
    title: "Từ khoá ATS cho CV Marketing: chọn từ nào và đặt ở đâu",
    description: "Danh sách từ khoá thường gặp trong JD Marketing (SEO, Facebook Ads, Google Analytics, content…) và cách đưa vào CV tự nhiên, không nhồi nhét.",
    keywords: ["từ khoá ats marketing", "cv marketing", "cv digital marketing", "ats"],
    published: "2026-11-10", updated: "2026-11-10", readMinutes: 5,
    body: `
Nhiều công ty dùng hệ thống lọc CV (ATS) để tìm hồ sơ theo từ khoá. Với ngành Marketing — nơi một vị trí có thể gồm content, quảng cáo, SEO, social — chọn đúng từ khoá giúp CV của bạn **được tìm thấy** và **được đọc tiếp**.

## Từ khoá thường gặp trong JD Marketing

Không phải JD nào cũng cần tất cả; hãy chọn theo đúng tin bạn ứng tuyển.

- **Kênh & hình thức:** SEO, SEM, content marketing, social media, email marketing, KOL/KOC, influencer marketing, PR, event.
- **Quảng cáo:** Facebook Ads (Meta Ads), Google Ads, TikTok Ads, performance marketing, A/B testing, remarketing.
- **Đo lường:** Google Analytics (GA4), Google Tag Manager, KPI, CTR, CPC, CPA, ROAS, conversion rate, funnel.
- **Công cụ:** Canva, Figma, Meta Business Suite, HubSpot, Mailchimp, Google Search Console, CapCut.
- **Chiến lược:** brand awareness, customer insight, marketing plan, go-to-market, campaign.

## Cách tìm từ khoá quan trọng nhất

1. Copy JD, đánh dấu các từ nằm trong phần **"Yêu cầu"**.
2. Từ nào JD **nhắc nhiều lần** thường là quan trọng nhất.
3. Ghi lại cách viết chính xác: JD ghi "Meta Ads" thì CV nên có "Meta Ads (Facebook Ads)".

[CVMatch](/analyze) đếm số lần JD nhắc từng từ khoá và cho biết CV của bạn đã có ở mục nào.

## Đặt từ khoá ở đâu

- **Mục tiêu / Tóm tắt (đầu CV):** 2–3 câu lồng tự nhiên 2–3 từ khoá quan trọng nhất. Ví dụ: *"Sinh viên Marketing có kinh nghiệm chạy Facebook Ads và viết content cho fanpage [số] lượt theo dõi…"*
- **Kinh nghiệm / Dự án — quan trọng nhất:** cho thấy bạn **đã dùng** kỹ năng đó và kết quả ra sao.
  - Lên kế hoạch và chạy **Facebook Ads** cho chiến dịch tuyển thành viên câu lạc bộ, đạt **CPA [số] đồng** (thấp hơn mục tiêu [x]%).
  - Viết **content** cho fanpage, tăng tương tác trung bình mỗi bài từ [a] lên [b] trong 2 tháng.
- **Kỹ năng:** liệt kê gọn, nhóm theo loại (Quảng cáo / Đo lường / Công cụ).

Một từ khoá quan trọng nên xuất hiện **2–4 lần** ở các mục khác nhau, viết tự nhiên.

## Đừng nhồi từ khoá

- Lặp máy móc "SEO, SEO content, chuyên gia SEO, SEO marketing" hay **chèn chữ trắng ẩn** đều bị nhà tuyển dụng nhận ra ngay và đánh giá rất thấp.
- **Chỉ ghi kỹ năng bạn thật sự có.** Marketing thường có bài test (viết content, đọc số liệu quảng cáo) — kỹ năng "khai khống" sẽ lộ.

## Số liệu là "từ khoá" thuyết phục nhất

Marketing là ngành đo lường. Một dòng có **CTR, ROAS, lượt tiếp cận, tỷ lệ chuyển đổi** thật luôn mạnh hơn mười tính từ "sáng tạo, năng động". Không có số liệu chính xác? Hãy ghi kết quả định tính trung thực, đừng tự nghĩ ra con số.

👉 [Chấm CV Marketing của bạn theo JD](/analyze) để xem còn thiếu từ khoá nào.
`,
  },
  {
    slug: "cv-chuan-ats-la-gi",
    title: "CV chuẩn ATS là gì? 9 lỗi khiến CV bị loại tự động",
    description: "ATS là hệ thống lọc CV tự động. Tìm hiểu cách ATS đọc CV và 9 lỗi bố cục, định dạng thường gặp khiến CV bị đọc sai hoặc bỏ sót.",
    keywords: ["cv chuẩn ats", "ats là gì", "hệ thống lọc cv", "lỗi cv"],
    published: "2026-11-10", updated: "2026-11-10", readMinutes: 5,
    body: `
**ATS (Applicant Tracking System)** là phần mềm nhiều công ty dùng để nhận, lưu và lọc hồ sơ. Hệ thống đọc nội dung CV, tách thành các phần (liên hệ, kinh nghiệm, học vấn, kỹ năng) và cho phép nhà tuyển dụng tìm theo từ khoá.

Không có "điểm ATS" chuẩn chung — mỗi hệ thống hoạt động khác nhau. Một **CV chuẩn ATS** đơn giản là CV mà **cả máy lẫn người đều đọc đúng và dễ dàng**.

## 9 lỗi thường gặp

### 1. Bố cục nhiều cột
CV hai cột trông đẹp nhưng máy có thể đọc lẫn thứ tự giữa hai cột. Phần Kinh nghiệm và Kỹ năng nên ở **một cột**.

### 2. Đặt nội dung trong bảng hoặc text box
Kỹ năng nằm trong bảng, thông tin nằm trong khung text box dễ bị bỏ sót khi trích xuất.

### 3. Thông tin liên hệ trong header/footer
Email, số điện thoại đặt ở đầu/chân trang (header/footer) có thể không được đọc. Hãy để ở **dòng đầu phần thân CV**.

### 4. Kỹ năng dạng biểu đồ, thanh %
"Python ■■■■□" không có ý nghĩa với máy và cũng khó hiểu với người. Ghi rõ tên kỹ năng và **ví dụ đã dùng ở đâu**.

### 5. PDF dạng ảnh hoặc bản scan
Nếu không bôi đen được chữ trong PDF, máy phải đoán chữ (OCR) và dễ sai. Xuất PDF trực tiếp từ Word/Google Docs/Canva.

### 6. Tên mục "sáng tạo"
"Hành trình của tôi", "Những gì tôi mang lại" — người hiểu nhưng máy có thể không. Dùng tên quen thuộc: **Kinh nghiệm làm việc, Học vấn, Kỹ năng, Dự án**.

### 7. Ngày tháng nhiều kiểu
Trộn "Tháng 3/2022", "Mar 2022", "2022-03" có thể khiến hệ thống tính sai thời gian làm việc. Chọn một kiểu, ví dụ **03/2022 – 12/2023**.

### 8. Không dùng đúng tên kỹ năng như JD
JD ghi "Power BI" mà CV ghi "công cụ trực quan hoá" thì dễ bị bỏ sót. Viết đúng tên ít nhất một lần, viết đầy đủ từ viết tắt: "Search Engine Optimization (SEO)".

### 9. Nhồi từ khoá, chữ trắng ẩn
Lặp từ khoá máy móc hoặc chèn chữ trắng để "lừa" ATS đều phản tác dụng: nhà tuyển dụng nhìn thấy khi đọc, và nhiều hệ thống phát hiện được. [CVMatch](/analyze) sẽ cảnh báo nếu CV có chữ bị ẩn.

## Checklist nhanh

- [ ] Một cột, không bảng/text box cho nội dung chính
- [ ] Liên hệ ở dòng đầu thân CV
- [ ] PDF có chữ thật, tên file \`Ho_Ten_CV_ViTri.pdf\`
- [ ] Tên mục quen thuộc, ngày tháng thống nhất
- [ ] Từ khoá đúng như JD, không nhồi nhét

Bạn có thể [tạo CV một cột chuẩn ATS](/cv-builder) trong vài phút, hoặc [tải CV hiện tại lên](/analyze) để CVMatch kiểm tra bố cục và đối chiếu với JD.
`,
  },
  {
    slug: "viet-cv-khi-chua-co-kinh-nghiem",
    title: "Viết CV khi chưa có kinh nghiệm: hướng dẫn cho sinh viên & fresher",
    description: "Chưa đi làm vẫn có CV thuyết phục: cách dùng dự án, thực tập, hoạt động câu lạc bộ, viết mục tiêu nghề nghiệp và trình bày kỹ năng trung thực.",
    keywords: ["cv không có kinh nghiệm", "cv sinh viên", "cv fresher", "cv xin thực tập"],
    published: "2026-11-10", updated: "2026-11-10", readMinutes: 6,
    body: `
"Chưa có kinh nghiệm thì viết gì vào CV?" là câu hỏi phổ biến nhất của sinh viên năm cuối. Câu trả lời: nhà tuyển dụng vị trí thực tập, fresher **không đòi hỏi bạn đã đi làm** — họ tìm người **có nền tảng, chịu học và đã thử làm thật**.

## Mục tiêu nghề nghiệp: 2–3 câu, cụ thể

Tránh câu chung chung "Mong muốn làm việc trong môi trường năng động để phát triển bản thân". Thay bằng: **bạn là ai + giỏi gì + muốn làm gì**.

> Sinh viên năm cuối ngành Hệ thống thông tin, đã làm 3 dự án phân tích dữ liệu bằng SQL và Python. Mong muốn thực tập Data Analyst để áp dụng vào bài toán kinh doanh thực tế.

## Những thứ "đáng giá như kinh nghiệm"

- **Dự án môn học, đồ án tốt nghiệp:** mô tả như một công việc — mục tiêu, công cụ, vai trò của bạn, kết quả.
- **Dự án cá nhân:** web nhỏ, bài phân tích dữ liệu, kênh nội dung… có link GitHub/portfolio càng tốt.
- **Thực tập, cộng tác viên, việc làm thêm:** kể cả bán hàng, gia sư — nêu kỹ năng chuyển đổi được (giao tiếp, xử lý tình huống, quản lý thời gian).
- **Câu lạc bộ, tình nguyện, sự kiện:** vai trò cụ thể và kết quả đo được (số người tham gia, ngân sách, số bài đăng…).

Mỗi mục viết **2–4 gạch đầu dòng**, bắt đầu bằng động từ: *Tổ chức, Xây dựng, Phân tích, Thiết kế, Điều phối*.

## Kỹ năng: trung thực về mức độ

- Ghi đúng mức: "Đã làm dự án cá nhân với Docker" trung thực hơn "Thành thạo Docker".
- Ưu tiên kỹ năng **xuất hiện trong JD** và bạn **có ví dụ** chứng minh.
- Kỹ năng mềm nên thể hiện qua ví dụ trong dự án/hoạt động thay vì chỉ liệt kê "giao tiếp tốt, làm việc nhóm tốt".

## Học vấn: đưa lên trước nếu là điểm mạnh

Với sinh viên, Học vấn có thể đặt ngay sau Mục tiêu: trường, ngành, thời gian, GPA (nếu từ khá trở lên), học bổng, môn học liên quan.

## Những điều nên bỏ

- Ngày sinh đầy đủ, giới tính, tình trạng hôn nhân, quê quán, số CCCD — không cần thiết và làm lộ thông tin cá nhân.
- Sở thích chung chung (đọc sách, nghe nhạc) — chỉ giữ nếu liên quan tới công việc.
- Mọi kỹ năng/kinh nghiệm bạn **không thật sự có**.

## Một CV cho mỗi loại vị trí

Đừng gửi một CV cho mọi nơi. Với mỗi JD, hãy đưa dự án và kỹ năng liên quan nhất lên đầu, dùng đúng từ khoá của tin tuyển dụng.

Bắt đầu với [mẫu CV một cột chuẩn ATS](/cv-builder), rồi [chấm CV theo JD](/analyze) để biết còn thiếu gì trước khi nộp.
`,
  },
  {
    slug: "cach-doc-jd-de-quyet-dinh-ung-tuyen",
    title: "Cách đọc JD (mô tả công việc) để biết có nên ứng tuyển",
    description: "Đọc JD đúng cách: phân biệt yêu cầu bắt buộc và ưu tiên, nhận ra dấu hiệu JD mơ hồ hoặc đáng ngờ, và quyết định có nên nộp CV khi chưa đáp ứng đủ.",
    keywords: ["cách đọc jd", "mô tả công việc", "có nên ứng tuyển", "jd là gì"],
    published: "2026-11-10", updated: "2026-11-10", readMinutes: 5,
    body: `
**JD (Job Description)** là bản mô tả công việc trong tin tuyển dụng. Đọc kỹ JD giúp bạn tiết kiệm thời gian: biết vị trí có hợp không, CV cần nhấn vào đâu, và chuẩn bị phỏng vấn đúng trọng tâm.

## Ba phần chính của một JD

1. **Mô tả công việc:** bạn sẽ làm gì hằng ngày. Đọc để biết công việc thật sự là gì — đôi khi tên vị trí rất "kêu" nhưng nhiệm vụ lại khác.
2. **Yêu cầu:** kỹ năng, kinh nghiệm, bằng cấp. Đây là phần quyết định CV có qua vòng lọc hay không.
3. **Quyền lợi:** lương, chế độ, môi trường. Đọc để xem có phù hợp với bạn không.

## Phân biệt "bắt buộc" và "ưu tiên"

- Từ như **"bắt buộc", "yêu cầu", "must have", "tối thiểu"** → yêu cầu bắt buộc.
- Từ như **"ưu tiên", "là một lợi thế", "nice to have", "biết thêm"** → không bắt buộc.
- Yêu cầu được nhắc **nhiều lần** hoặc nằm đầu danh sách thường quan trọng nhất.

## Có nên ứng tuyển khi chưa đáp ứng đủ?

Không có quy tắc tuyệt đối, nhưng có thể tham khảo:

- Đáp ứng **phần lớn yêu cầu bắt buộc** và có thể học nhanh phần còn thiếu → **nên nộp**, và nói rõ trong CV/thư xin việc bạn đã làm gì liên quan.
- Thiếu **chứng chỉ hành nghề, giấy phép** hoặc kỹ năng cốt lõi của công việc → cân nhắc kỹ hoặc tìm vị trí cấp thấp hơn.
- Yêu cầu số năm kinh nghiệm cao hơn một chút (vd JD ghi 1 năm, bạn có 6 tháng thực tập liên quan) → vẫn có thể thử.

[CVMatch](/analyze) đánh dấu từng yêu cầu của JD là **Đáp ứng / Một phần / Còn thiếu** kèm câu trích từ CV, và gợi ý có nên nộp hay không.

## Dấu hiệu JD cần cảnh giác

- **Lương "cực cao" cho việc đơn giản**, không cần kinh nghiệm — đặc biệt khi yêu cầu **nộp phí, đặt cọc**, hay chuyển tiền trước. Đây là dấu hiệu lừa đảo phổ biến.
- **Mô tả quá mơ hồ:** không rõ công việc, không rõ công ty, chỉ có số điện thoại/Zalo cá nhân.
- **Khối lượng việc vô lý:** một vị trí ôm việc của 3–4 người, "chịu được áp lực cao" xuất hiện nhiều lần.
- Yêu cầu thông tin cá nhân nhạy cảm (CCCD, tài khoản ngân hàng) ngay khi nộp CV.

Gặp các dấu hiệu này, hãy tìm hiểu kỹ công ty trước khi gửi thông tin.

## Dùng JD để sửa CV

Sau khi đọc JD, đưa kỹ năng và dự án **liên quan nhất** lên đầu CV, dùng đúng tên kỹ năng như JD — nhưng **chỉ những gì bạn thật sự có**.

👉 [Dán JD và CV vào CVMatch](/analyze) để xem bạn đáp ứng bao nhiêu yêu cầu.
`,
  },
  {
    slug: "tra-loi-phong-van-theo-phuong-phap-star",
    title: "Trả lời phỏng vấn theo phương pháp STAR (kèm ví dụ cho fresher)",
    description: "Phương pháp STAR (Tình huống – Nhiệm vụ – Hành động – Kết quả) giúp trả lời câu hỏi phỏng vấn hành vi rõ ràng, có ví dụ cụ thể. Kèm mẫu cho sinh viên.",
    keywords: ["phương pháp star", "trả lời phỏng vấn", "câu hỏi phỏng vấn hành vi", "phỏng vấn fresher"],
    published: "2026-11-10", updated: "2026-11-10", readMinutes: 5,
    body: `
Câu hỏi như *"Kể về một lần bạn gặp khó khăn khi làm việc nhóm"* hay *"Bạn đã xử lý deadline gấp thế nào?"* là **câu hỏi hành vi**. Nhà tuyển dụng muốn nghe một **ví dụ thật**, không phải lý thuyết. Phương pháp **STAR** giúp bạn kể ngắn gọn và đủ ý.

## STAR là gì

- **S — Situation (Tình huống):** bối cảnh ngắn gọn — ở đâu, khi nào, chuyện gì xảy ra.
- **T — Task (Nhiệm vụ):** bạn chịu trách nhiệm phần nào, mục tiêu là gì.
- **A — Action (Hành động):** **bạn** đã làm gì — phần quan trọng nhất, nói "tôi/em", không chỉ "nhóm em".
- **R — Result (Kết quả):** kết quả ra sao, có số liệu càng tốt, và bạn rút ra điều gì.

Một câu trả lời tốt dài khoảng **1,5–2 phút**. Hành động nên chiếm khoảng một nửa thời gian.

## Ví dụ cho sinh viên

**Câu hỏi:** *"Kể về một lần bạn phải xử lý xung đột trong nhóm."*

- **S:** Trong đồ án môn Phân tích dữ liệu, nhóm 5 người của em còn 2 tuần trước hạn nộp nhưng hai bạn bất đồng về cách xử lý dữ liệu thiếu.
- **T:** Em là nhóm trưởng, cần giúp nhóm thống nhất để kịp tiến độ.
- **A:** Em đề nghị mỗi bạn chạy thử cách của mình trên cùng một phần dữ liệu và so kết quả theo tiêu chí giảng viên đưa ra. Em chia lại việc để hai bạn làm song song phần khác, và đặt lịch họp ngắn 15 phút mỗi tối để cập nhật.
- **R:** Nhóm chọn được cách cho kết quả ổn định hơn, nộp đúng hạn và đạt điểm [điểm]. Em rút ra rằng dùng dữ liệu để quyết định giúp tránh tranh cãi cảm tính.

## Lỗi thường gặp

- Kể dài phần Tình huống, nói rất ít về Hành động của **chính bạn**.
- Thiếu Kết quả, hoặc kết quả mơ hồ ("mọi việc ổn").
- **Bịa câu chuyện hoặc số liệu** — người phỏng vấn sẽ hỏi sâu và dễ nhận ra.
- Chọn ví dụ mà bạn là người gây ra vấn đề nhưng không cho thấy đã học được gì.

## Chuẩn bị trước 5–6 câu chuyện

Viết sẵn 5–6 tình huống theo STAR từ học tập, dự án, câu lạc bộ, làm thêm: làm việc nhóm, giải quyết vấn đề, deadline gấp, thất bại và bài học, chủ động học kỹ năng mới. Một câu chuyện có thể dùng cho nhiều câu hỏi.

## Luyện nói, không chỉ luyện viết

Nói to câu trả lời và bấm giờ giúp bạn bớt "ờ, à" và nói đủ ý trong 2 phút. [Phỏng vấn thử của CVMatch](/tools) đọc câu hỏi theo JD, ghi lại câu trả lời của bạn và chấm điểm, chỉ ra tốc độ nói và từ đệm.
`,
  },
];

export function getArticle(slug: string): Article | undefined {
  return ARTICLES.find((a) => a.slug === slug);
}
