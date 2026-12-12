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

Video dài 67 giây. Agent thật chạy bằng `voice-agent run` với cấu hình chốt (Groq Whisper → Groq
`gpt-oss-120b` + `search_knowledge` → Piper, VAD 0.6 s). **Người hỏi là client tự động**
[`scripts/demo_client.py`](../scripts/demo_client.py): câu hỏi do Piper đọc (giọng tổng hợp), phát
vào agent qua đúng đường WebRTC mà trình duyệt dùng (`POST /api/offer`). Tiếng bot được ghi
nguyên bản. Phụ đề lấy từ transcript thật `logs/transcript-5a3c4f12.jsonl` (13/12/2026 01:53).

| Thời điểm | Tình huống | Người hỏi → STT nghe được | Bot (transcript) | Latency |
| --- | --- | --- | --- | ---: |
| 0:20 | Trả lời đúng | "Hạn chót nộp lab là mấy giờ?" → "Hạn chót 1 lăm là mấy giờ?" | Hạn nộp 23 giờ 59 ngày làm lab, gia hạn tối đa 48 giờ | 1.00 s |
| 0:32 | Từ chối | "Giá vàng hôm nay bao nhiêu?" (`found=False`) | Xin lỗi, mình chưa có thông tin này trong tài liệu… | 1.15 s |
| 0:43 | Ngắt lời | "Tiêu chí chấm điểm lab gồm mấy phần?" → bot đọc "Thang điểm 100…", bị chen "Khoan đã, bonus tối đa được cộng mấy điểm?" | Lượt cũ `interrupted=true`; trả lời "Bonus tối đa được cộng 10 điểm." | 0.67 s / 0.64 s |

Link video: https://drive.google.com/file/d/1Sq5qGcBTod4_dePceBlIEYtWWmuJw9zD/view?usp=sharing

## Khai báo sử dụng AI

| Công cụ | Dùng cho phần nào |
| --- | --- |
| Claude Code (Claude Opus) | Soạn `knowledge/faq.md` từ tài liệu đề bài, `eval/questions.json`; code + test bài nâng cao B (`get_current_time`) và C (`latency.py`, `voice-agent latency`); thêm provider Groq / Google / Piper khi OpenAI hết credit; sửa prompt chống bịa; viết `scripts/auto_eval.py`; tổng hợp `ARCHITECTURE.md`, `docs/EVALUATION.md` từ log |
| Claude Code (Claude Opus) | Chạy harness `scripts/auto_eval.py` hỏi 28 câu bằng **giọng tổng hợp** (Piper đọc câu hỏi → Groq STT → agent). Số liệu này đo thật từ API, ghi rõ là giọng tổng hợp trong `docs/EVALUATION.md` |
| Claude Code (Claude Opus) | Viết `scripts/demo_client.py` (client WebRTC tự động, giọng hỏi Piper) và dựng video demo bằng ffmpeg từ audio + transcript thật của phiên chạy agent |
| — | Hỏi bằng giọng thật qua trình duyệt (3 cấu hình tuning, log `logs/cfg0..cfg2/`): tôi tự làm |
