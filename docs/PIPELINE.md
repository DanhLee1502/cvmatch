# CVMatch — Pipeline xử lý

## 1. Pipeline phân tích CV ↔ JD

```
[Upload CV (PDF/DOCX/ảnh)]          [Nhập JD (text/link)]
          │                                   │
          ▼                                   ▼
 ① Extract text                      ① Clean text / crawl link
   services/parsing/                   services/parsing/
          │                                   │
          ▼                                   ▼
 ② Structure CV → JSON               ③ Structure JD → JSON
   services/structuring/cv             services/structuring/jd
          │                                   │
          └──────────────┬────────────────────┘
                         ▼
              ④ Matching (3 lớp)
                 services/matching/
                 a. Chuẩn hoá kỹ năng   (skill_normalizer)
                 b. So khớp ngữ nghĩa    (semantic – embedding)
                 c. Chấm theo rubric     (rubric_scorer – LLM + bằng chứng)
                         │
                         ▼
              ⑤ Sinh gợi ý chỉnh sửa
                 services/suggestion/
                 - Gap analysis (thiếu / chưa thể hiện rõ)
                 - Viết lại bullet (STAR/XYZ) — KHÔNG bịa thông tin
                 - Kiểm tra ATS & từ khoá
                         │
                         ▼
              ⑥ Lưu DB + trả kết quả cho dashboard
```

Điều phối: `backend/app/pipeline/analyze_pipeline.py`
Chạy bất đồng bộ: `backend/app/workers/tasks.py` (Celery/RQ + Redis)

### Kết quả trả về (tóm tắt)
```json
{
  "overall_score": 0,
  "breakdown": { "skills": 0, "experience": 0, "education": 0, "keywords": 0 },
  "matched_skills": [],
  "missing_skills": { "required": [], "nice_to_have": [] },
  "suggestions": [ { "section": "", "issue": "", "before": "", "after": "", "priority": "high" } ],
  "ats_warnings": []
}
```

## 2. Pipeline chatbot (RAG)

```
Câu hỏi người dùng
      │
      ▼
 Phân loại ý định (services/chatbot/intent.py)
      ├─ about_my_cv      → nạp CV/JD đã parse + kết quả phân tích vào context
      ├─ career_knowledge → RAG: tìm trong knowledge_base (vector DB)
      ├─ action           → tool calling: re-evaluate, rewrite_section, interview_questions
      └─ out_of_scope     → từ chối lịch sự
      │
      ▼
 LLM trả lời (streaming) + trích nguồn  (services/chatbot/chat_service.py)
```

## 3. Nguyên tắc an toàn
- Nội dung CV/JD luôn được bọc như **dữ liệu**, không phải chỉ thị (chống prompt injection, chữ ẩn).
- Che thông tin liên hệ (PII) trước khi gửi LLM khi không cần thiết.
- Không dùng tuổi, giới tính, ảnh, quê quán để chấm điểm.
- Gợi ý chỉ dựa trên thông tin có thật trong CV; thiếu thì hỏi lại người dùng.

## 4. Lộ trình
| Giai đoạn | Nội dung |
|---|---|
| 0 | Rubric chấm điểm + bộ CV–JD mẫu (`docs/samples/`) |
| 1 | Lõi AI: parsing → structuring → matching → suggestion |
| 2 | Backend API, DB, worker |
| 3 | Frontend: upload, dashboard, gợi ý |
| 4 | Chatbot + RAG |
| 5 | Auth, lịch sử, xuất PDF, rate limit |
