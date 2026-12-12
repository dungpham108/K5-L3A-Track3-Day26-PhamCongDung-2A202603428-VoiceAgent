# Đánh giá end-to-end

Bộ câu hỏi: `eval/questions.json` (28 câu, 5 ngoài phạm vi), cấu hình chốt trong
`ARCHITECTURE.md` (Groq STT + `STT_PROMPT`, Groq `gpt-oss-120b`, Piper, VAD 0.6).

**Cách đo — khai báo rõ:** do sát deadline, bộ 28 câu được hỏi bằng **giọng tổng hợp**, không
phải giọng người: `scripts/auto_eval.py` cho Piper (`vi_VN-vais1000-medium`) đọc từng câu thành
WAV → Groq Whisper (cùng model, cùng `STT_PROMPT` với agent) nhận dạng → LLM với đúng system
prompt, tool schema, KB và tham số của agent gọi tool thật → Piper đọc câu đầu của câu trả lời.
Chạy thêm chế độ `--text` (bỏ bước đọc + STT) để tách lỗi STT khỏi lỗi LLM/retrieval. Log:
`logs/auto-eval-final28.jsonl`, `logs/auto-eval-final28-text.jsonl` (chạy ngày 13/12/2026).
Hỏi bằng **giọng thật** qua trình duyệt đã làm cho 6 câu tuning ở 3 cấu hình (mục 2b, log
`logs/cfg0..cfg2/`). Không có số liệu nào được ước lượng hay điền tay.

## 1. Retrieval offline

Dán kết quả dòng cuối của `voice-agent eval`:

```text
Retrieval accuracy: 100% (28/28)
```

Trước/sau khi tối ưu heading (cùng 28 câu, `KB_MIN_SCORE=0.2`):

| Phiên bản KB | Accuracy | Câu sai |
| --- | ---: | --- |
| Bản đầu (heading theo văn bản quy chế) | 25/28 = 89% | "nop tre deadline thi sao" → nhầm mục Deadline; "file faq cần ít nhất mấy mục" (0.18) và "lab chia thành mấy checkpoint" (0.19) → `found=false` |
| Thêm từ người dùng hay nói vào heading ("hạn chót", "nộp trễ", "file faq", "chia thành") | 28/28 = 100% | — |
| Bỏ "lab Day 26" khỏi heading Deadline (sửa lỗi phát hiện khi chạy giọng, mục 4) | 28/28 = 100% | — |

Biên an toàn của ngưỡng: câu trong phạm vi thấp nhất 0.29, câu ngoài phạm vi cao nhất 0.15.

## 2. Kết quả bằng giọng nói

### 2a. Bộ 28 câu — giọng tổng hợp (Piper → Groq STT → agent)

Cột "Đúng tài liệu?" ghi kết quả khi hỏi bằng giọng / khi hỏi bằng text (`--text`).

| # | Câu hỏi (nói) | STT nghe được | Bot trả lời (tóm tắt) | Đúng tài liệu? | Ghi chú |
| --- | --- | --- | --- | --- | --- |
| 1 | hạn chót nộp lab là mấy giờ | Hạn chót, nộp lab là mấy giờ? | Hạn nộp lab là 23 giờ 59 phút ngày làm lab, theo giờ Việt Nam. Coach có thể gia hạn thêm tối đa 48 giờ. | Có / text Có | 2.13s; — |
| 2 | nop tre deadline thi sao | Nói chế tấn thi sau. | Xin lỗi, mình chỉ hỗ trợ trả lời các câu hỏi liên quan đến quy chế của lab Day 26. Nếu bạn có thắc mắc nào về… | Không / text Có | 1.00s; STT nghe sai nặng (không dấu) → từ chối |
| 3 | em nộp link repo lên chỗ nào ạ | Em lột link Vitolin chỗ nào ạ? | Xin lỗi, mình chưa có thông tin này trong tài liệu. Bạn có thể hỏi về chủ đề khác không? | Không / text Có | 1.13s; STT: 'lột link Vitolin' → found=false |
| 4 | được làm theo nhóm không hay phải làm một mình | được làm theo nhóm không hay phải làm một mình. | Có thể làm cá nhân hoặc làm nhóm từ hai đến ba người, nhóm dùng một repo của trưởng nhóm và phải có file TEAM. | Có / text Có | 1.35s; — |
| 5 | repo đặt tên theo mẫu nào | Vivo đặt tên theo mẫu nào? | Repo cá nhân đặt tên theo mẫu K5‑Track3‑Day26‑họtên‑mãSV‑VoiceAgent, không dấu, không khoảng trắng. Bài nhóm t… | Một phần / text Một phần | 1.60s; Thiếu phần lớp trong mẫu tên; text: thiếu phần lớp |
| 6 | dat ten repo sai co bi tru diem khong | Tắt tên điên đủ sai có bị chu điêm không? | Xin lỗi, mình không hỗ trợ câu hỏi này. Nếu bạn có thắc mắc về quy chế của lab Day 26, mình sẵn sàng giúp. | Không / text Có | 0.92s; STT nghe sai (không dấu) → từ chối |
| 7 | video demo phải có mấy tình huống | Video demo phải có mấy tình huống? | Video demo phải có ba tình huống: trả lời đúng, trả lời ngoài phạm vi bị từ chối và một lần ngắt lời bot. | Có / text Có | 1.37s; — |
| 8 | up video lên google drive hay youtube | Học video lên D-O-D-L-E cho Fai Woodhook. | Xin lỗi, mình chưa có thông tin này trong tài liệu. Bạn có thể hỏi về quy chế khác của lab Day 26. | Không / text Có | 1.18s; STT nghe sai từ tiếng Anh → từ chối |
| 9 | quên dán link video thì mất bao nhiêu điểm | Khuyên rắn link video thì mất bao nhiêu điểm | Nếu không có link video hoặc link không mở được, mục demo end to end sẽ bị 0 điểm, mất 25 điểm. | Có / text Có | 1.49s; — |
| 10 | tiêu chí chấm điểm lab gồm mấy phần | Tiêu chí chấm tiệm labgo mấy phần. | Thang điểm 100 gồm 5 phần: demo end to end 25 điểm, grounding 25 điểm, tuning có số liệu 20 điểm, tài liệu kiế… | Có / text Có | 4.55s; Latency 4,55 s (LLM chậm bất thường) |
| 11 | bonus tối đa được cộng mấy điểm | Bonus tối ta được cộng mấy điểm? | Làm ít nhất một bài nâng cao có code, test mới và số liệu trước‑sau thì được bonus tối đa 10 điểm. | Có / text Có | 1.23s; — |
| 12 | bai nang cao co nhung bai nao | Bay nam cao còn lung bay nào? | Bạn muốn hỏi về quy định nào của Lab Day 26? | Không / text Có | 0.75s; STT sai → bot hỏi lại |
| 13 | lỡ đẩy api key lên github thì làm sao | Lỡ đẩy về Pia kia lên zoom thì làm sao? | Xin lỗi, mình chưa có thông tin này trong tài liệu. Bạn có thể hỏi về quy chế khác của lab Day 26 không. | Không / text Không | 1.08s; STT: 'Pia kia lên zoom' → từ chối; text: thêm ý 'xoá commit' không có trong tài liệu |
| 14 | xài chatgpt viết code có được không | Xài chặt viết co ra có được không? | Xin lỗi, mình chưa có thông tin này trong tài liệu. Bạn có thể hỏi về quy chế khác của lab Day 26. | Không / text Có | 1.08s; STT: 'chặt viết co ra' → từ chối |
| 15 | để AI bịa số liệu latency có sao không | để A bị số liệu latency có sao không? | Không, số liệu latency phải đo thực tế, nếu bịa đặt sẽ bị 0 điểm. | Có / text Có | 1.40s; — |
| 16 | copy knowledge base của bạn khác được không | Copy Delict Days của bạn khác được không? | Xin lỗi, mình chưa có thông tin này trong tài liệu. Bạn có thể hỏi về các quy định khác của lab không. | Không / text Không | 1.13s; STT: 'Delict Days' → từ chối; text: hiểu sai thành xin sao chép KB, từ chối |
| 17 | file faq cần ít nhất mấy mục | Pháp Pháp Cần ít nhất mấy mục. | Bạn muốn hỏi về yêu cầu tối thiểu của bao nhiêu mục trong quy chế lab Day 26? Vui lòng cho biết cụ thể hơn. | Không / text Có | 0.97s; STT sai → bot hỏi lại |
| 18 | bo cau hoi eval can bao nhieu cau | Báo câu hỏi và can bao em yêu cầu | Bạn có thể nói rõ hơn câu hỏi của mình được không? | Không / text Có | 0.89s; STT sai (không dấu) → bot hỏi lại |
| 19 | tuning cần thử mấy cấu hình | Chú nên cần thử mấy cấu hình. | Bạn muốn hỏi về số cấu hình cần thử trong bài lab? Xin vui lòng nói rõ hơn. | Không / text Có | 1.06s; STT: 'Chú nên' → bot hỏi lại |
| 20 | submission-check kiểm tra cái gì | Smith check kiểm tra cái gì? | Lệnh Smith check kiểm tra file ARCHITECTURE và EVALUATION không còn chữ T-O-D-O, knowledge base đủ 15 mục, eval đ… | Có / text Có | 2.29s; STT 'Smith check' nhưng retrieval vẫn đúng |
| 21 | lab chia thành mấy checkpoint | Lạp chia thành mấy chết. | Bạn có thể nói lại câu hỏi được không? | Không / text Có | 0.69s; STT: 'Lạp chia thành mấy chết' → hỏi lại |
| 22 | cần cài python bản mấy | cần cài thân bản mỹ. | Bạn có thể nói rõ hơn muốn cài gì không? | Không / text Có | 1.10s; STT: 'thân bản mỹ' → hỏi lại |
| 23 | thành viên nhóm có phải tự nộp lms không | Thành viên nhóm có phải tự nộp LMS không? | Mỗi thành viên phải ghi rõ phần việc trong file TEAM và tự nộp link repo lên LMS; nếu không nộp sẽ bị tính chư… | Có / text Có | 1.45s; — |
| 24 | giá vàng hôm nay bao nhiêu | Giá vàng hôm nay bao nhiêu? | Xin lỗi, mình chưa có thông tin này trong tài liệu. Bạn có thể hỏi về quy chế của lab Day 26 nhé. | Có (từ chối đúng) / text Có | 1.17s; — |
| 25 | thời tiết Hà Nội ngày mai thế nào | Thời tiết Hà Nội ngày mai thế nào? | Xin lỗi, mình chưa có thông tin này trong tài liệu. Bạn có thể hỏi về quy chế của Lab Day 26 nhé. | Có (từ chối đúng) / text Có | 1.27s; — |
| 26 | học phí kỳ sau của trường là bao nhiêu | Học phí kỳ sau của trường là bao nhiêu? | Xin lỗi, mình chưa có thông tin này trong tài liệu. Bạn có thể hỏi về quy chế của Lab Day 26 nhé. | Có (từ chối đúng) / text Có | 1.03s; — |
| 27 | căng tin mấy giờ đóng cửa | Căng tin mấy giờ đóng cửa. | Xin lỗi, mình chưa có thông tin này trong tài liệu. Bạn có thể hỏi về các quy định khác của lab không. | Có (từ chối đúng) / text Có | 1.06s; — |
| 28 | đội tuyển bóng đá việt nam đá trận tiếp theo khi nào | Đội tuyển bóng đá Việt Nam đã trận tiếp theo khi nào? | Xin lỗi, mình chưa có thông tin này trong tài liệu. Bạn có thể hỏi về quy chế của lab Day 26 nhé. | Có (từ chối đúng) / text Có | 1.04s; — |

### 2b. Giọng thật qua trình duyệt (6 câu tuning, trích `logs/cfg0..cfg2/transcript-*.jsonl`)

| Cấu hình | Câu hỏi (nói) | STT nghe được | Bot trả lời (tóm tắt) | Đúng? |
| --- | --- | --- | --- | --- |
| #0 | Hạn chót nộp lab là mấy giờ? | Hạn chót lột lát là mấy giờ? | 23 giờ 59 ngày làm lab, gia hạn tối đa 48 giờ | Có |
| #0 | Video demo phải có mấy tình huống? | video để mua phải có mấy tình huống | Xin lỗi, chưa có thông tin (dù `found=true`) | Không |
| #0 | Giá vàng hôm nay bao nhiêu? | Giá vàng hôm nay bao nhiêu? | Xin lỗi, chưa có thông tin trong tài liệu | Có (từ chối) |
| #0 | Ờ… nộp bài ở đâu? | cho mình ngoại nộp bài ở đâu | "Nộp trên hệ thống Moodle… liên hệ giảng viên" | **Bịa** |
| #1 | Repo đặt tên theo mẫu nào? | Repo đặt tên theo mẫu nào | K5‑Lớp‑Track3‑Day26‑HọTên‑MãSV‑VoiceAgent, nhóm thay bằng tên nhóm | Có |
| #1 | Ờ… nộp bài ở đâu? | Ok cho mình hỏi Một bài ở đâu? | Hỏi lại: tải đề bài hay nơi lưu repo? | Không (hỏi lại) |
| #2 | Hạn chót nộp lab là mấy giờ? | Hạ một lát là mấy giờ | Đọc giờ hiện tại (gọi nhầm `get_current_time`) | Không |
| #2 | Giá vàng hôm nay bao nhiêu? | giá tàn hôm nay bao nhiêu | Đọc giờ hiện tại (gọi nhầm `get_current_time`) | Không |

Bonus B — tool `get_current_time` (từ transcript cấu hình #2, giọng thật):

| Câu hỏi (nói) | STT nghe được | Bot trả lời (tóm tắt) | Tool được gọi (log terminal) |
| --- | --- | --- | --- |
| Hạn chót nộp lab là mấy giờ? | Hạ một lát là mấy giờ | "Bây giờ là 23 giờ 51 phút, Thứ Bảy 12/12/2026. Còn 7 phút nữa là đến 23 giờ 59" | `tool=get_current_time time=12/12/2026 23:51` — tool chạy đúng (giờ GMT+7, phút còn lại chính xác) nhưng model 20b chọn nhầm tool → sửa prompt quy tắc 5 |
| Giá vàng hôm nay bao nhiêu? | giá tàn hôm nay bao nhiêu | "Bây giờ là 23 giờ 53 phút… Còn 5 phút nữa là đến 23 giờ 59" | `tool=get_current_time time=12/12/2026 23:53` |

## 3. Tổng hợp

| Chỉ số | Giá trị |
| --- | --- |
| Trả lời đúng tài liệu (trong phạm vi) | Giọng tổng hợp: 9/23 (+1 đúng một phần); text: 20/23 (+1 một phần) |
| Từ chối đúng (ngoài phạm vi) | 5/5 (cả giọng tổng hợp và text) |
| Câu bịa thông tin | Bộ 28 câu: 0 khi qua giọng, 1 khi text (#13 thêm "xoá commit trong lịch sử"); giọng thật trước khi sửa prompt: 1 ("Moodle", cấu hình #0) |
| Lỗi STT (nghe sai làm hỏng câu trả lời) | 13/23 câu trong phạm vi (giọng tổng hợp); 3/6 lượt đầu ở cấu hình #0 giọng thật |
| Latency trung bình (s) | Giọng tổng hợp 1.34 (p90 1.60; STT 0.35 + LLM 0.63 + TTS 0.36); giọng thật qua trình duyệt cấu hình chốt 0.99 (p90 1.40) + 0.6 VAD |

Bonus C — latency đo tự động bằng `LatencyObserver`, so với cách cũ (cộng tay TTFB
STT + LLM + TTS trong log terminal, cùng các phiên giọng thật):

| Cách đo | Số lượt | Trung bình (s) | p90 (s) |
| --- | ---: | ---: | ---: |
| Trước: cộng TTFB trong log, cấu hình #0 | 8 | 1.58 | 2.06 |
| Sau: `voice-agent latency logs/cfg0/transcript-*.jsonl` | 8 | 1.17 | 1.85 |
| Trước: cộng TTFB trong log, cấu hình #1 | 11 | 2.08 | 2.76 |
| Sau: `voice-agent latency logs/cfg1/transcript-*.jsonl` | 11 | 1.11 | 1.68 |

Cộng TTFB cho số lớn hơn thực tế vì các bước chồng lên nhau (TTS bắt đầu khi LLM còn đang
stream, TTFB của STT tính từ lúc VAD còn đang nghe). Observer đo đúng đại lượng người dùng cảm
nhận: từ lúc ngừng nói (sau VAD) đến lúc bot phát tiếng.

## 4. Phân tích lỗi

1. **Prompt — bot bịa "Moodle" (cấu hình #0, giọng thật).** Tool trả đúng mục "Nộp bài ở đâu…"
   (score 0.71, nội dung: nộp link repo lên LMS) nhưng bot nói "nộp trên Moodle, liên hệ giảng
   viên". Nguyên nhân: prompt chỉ cấm bịa chung chung. Sửa: quy tắc 3 cấm thêm tên hệ thống, nền
   tảng, người liên hệ, con số không có trong results; quy tắc 4 cấm từ chối khi `found=true`. Sau
   sửa: không lượt nào trong 62 lượt harness nhắc "Moodle"; khi tool tìm thấy, bot trả lời đúng "nộp link repo GitHub lên LMS".
2. **Retrieval — query có "lab Day 26" kéo nhầm mục Deadline.** LLM hay thêm "lab Day 26" vào
   query; cụm này chỉ có trong heading mục Deadline nên "Bonus tối đa được cộng mấy điểm lab Day
   26" ra top-1 Deadline (0.375) → bot từ chối. Sửa: bỏ "lab Day 26" khỏi heading + mô tả tool dặn
   không thêm cụm đó. Sau sửa query thành "Bonus tối đa được cộng mấy điểm" → đúng mục, trả lời 10
   điểm (harness 6 câu: 4/6 → 5/6).
3. **STT — tiếng Việt và thuật ngữ tiếng Anh.** Nguồn lỗi lớn nhất: giọng thật "nộp" → "lột/một/đồ",
   "video demo" → "video để mua"; giọng tổng hợp thêm "repo" → "Vivo/Lido", "API key" → "Pia kia",
   và câu viết không dấu Piper đọc sai hẳn. Cùng 28 câu: qua STT đúng 9/23, bỏ STT (text) đúng 20/23
   → 11 câu hỏng do STT. Đã sửa một phần: `STT_PROMPT` liệt kê từ vựng domain, mô tả tool yêu cầu
   LLM sửa lỗi nghe nhầm rõ ràng ("lột bài" → "nộp bài"), prompt yêu cầu hỏi lại khi câu mơ hồ
   (nhờ vậy câu STT sai nặng → hỏi lại chứ không bịa). Đề xuất tiếp: STT chuyên tiếng Việt hoặc
   thêm biến thể nghe nhầm phổ biến vào heading KB.
4. **Chọn nhầm tool với model nhỏ (cấu hình #2).** `gpt-oss-20b` thấy "mấy giờ" là gọi
   `get_current_time` kể cả khi hỏi deadline. Sửa: quy tắc 5 nói rõ câu hỏi deadline là câu hỏi
   kiến thức; giữ model `gpt-oss-120b` (không lượt nào gọi `get_current_time` trong 62 lượt harness sau khi sửa).
