# Báo cáo nộp bài

## Người nộp

- Họ tên và MSSV (hoặc tên nhóm): Phạm Công Dũng — 2A202603428 (làm cá nhân)
- Lớp (L3A / L3B): L3A
- Domain đã chọn: Trợ lý học vụ Lab Day 26 — giải đáp quy chế lab (deadline, cách nộp, đặt tên
  repo, video demo, thang điểm, bonus, quy định dùng AI, bảo mật API key). Nguồn tài liệu thật:
  `README.md`, `RUBRIC.md`, `RULES.md`, `SUBMISSION.md`, `CHECKPOINTS.md` của repo đề bài.

## Video demo

Dài 1–2 phút, có đủ: một câu trả lời đúng, một câu ngoài phạm vi bị từ chối, một lần ngắt lời bot.
Đặt quyền *Bất kỳ ai có đường liên kết đều xem được*.

Kịch bản quay đề xuất:

1. Hỏi *"Hạn chót nộp lab là mấy giờ?"* → bot trả lời 23 giờ 59, gia hạn tối đa 48 giờ.
2. Hỏi *"Giá vàng hôm nay bao nhiêu?"* → bot từ chối, gợi ý hỏi về quy chế lab.
3. Hỏi *"Thang điểm lab gồm những tiêu chí nào?"* rồi nói chen *"Khoan đã, bonus tối đa mấy
   điểm?"* khi bot đang đọc → bot dừng và trả lời câu mới.
4. (Bonus B) Hỏi *"Bây giờ là mấy giờ, còn bao lâu đến 23 giờ 59?"* → bot gọi `get_current_time`.

Link video: <dán link Google Drive vào đây>

## Khai báo sử dụng AI

| Công cụ | Dùng cho phần nào |
| --- | --- |
| Claude Code (Claude Opus) | Soạn `knowledge/faq.md` từ tài liệu đề bài, `eval/questions.json`; code + test bài nâng cao B (`get_current_time`) và C (`latency.py`, `voice-agent latency`); thêm provider Groq / Google / Piper khi OpenAI hết credit; sửa prompt chống bịa; viết `scripts/auto_eval.py`; tổng hợp `ARCHITECTURE.md`, `docs/EVALUATION.md` từ log |
| Claude Code (Claude Opus) | Chạy harness `scripts/auto_eval.py` hỏi 28 câu bằng **giọng tổng hợp** (Piper đọc câu hỏi → Groq STT → agent). Số liệu này đo thật từ API, ghi rõ là giọng tổng hợp trong `docs/EVALUATION.md` |
| — | Hỏi bằng giọng thật qua trình duyệt (3 cấu hình tuning, log `logs/cfg0..cfg2/`) và quay video demo: tôi tự làm |
