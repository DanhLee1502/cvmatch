# CVMatch Frontend (Next.js + Tailwind)

> Khung thư mục đã có sẵn. Khi bắt đầu giai đoạn 3, khởi tạo Next.js vào thư mục này:
> `npx create-next-app@latest . --ts --tailwind --app --src-dir`

## Trang (src/app)
| Route | Nội dung |
|---|---|
| `/` | Landing: giới thiệu, nút "Phân tích CV" |
| `/analyze` | Upload CV + dán JD |
| `/result/[id]` | Dashboard: điểm tổng, radar từng tiêu chí, kỹ năng khớp/thiếu, thẻ gợi ý, khung chat bên cạnh |
| `/chat` | Chatbot độc lập (hỏi đáp việc làm) |

## Components (src/components)
- `upload/` — CvDropzone, JdInput
- `result/` — ScoreGauge, ScoreRadar, SkillList, SuggestionCard, AtsWarnings
- `chat/` — ChatPanel, MessageBubble, ChatInput
- `ui/` — shadcn/ui

## Khác
- `src/lib/api.ts` — gọi backend
- `src/types/analysis.ts` — kiểu dữ liệu khớp với `backend/app/schemas`
