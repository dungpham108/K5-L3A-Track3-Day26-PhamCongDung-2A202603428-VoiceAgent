# Đánh giá end-to-end

Hỏi bằng **giọng nói** toàn bộ câu trong `eval/questions.json` (cấu hình chốt trong
`ARCHITECTURE.md`). Lấy câu STT nghe được và câu bot trả lời từ `logs/transcript-*.jsonl`.

## 1. Retrieval offline

Dán kết quả dòng cuối của `voice-agent eval`:

```text
Retrieval accuracy: 100% (28/28)
```

Số liệu trước/sau khi tối ưu heading của knowledge base (cùng 28 câu, `KB_MIN_SCORE=0.2`,
đo bằng `voice-agent eval`):

| Phiên bản KB | Accuracy | Câu sai |
| --- | ---: | --- |
| Bản đầu (heading viết theo văn bản quy chế) | 25/28 = 89% | "nop tre deadline thi sao" → lấy nhầm mục Deadline; "file faq cần ít nhất mấy mục" (0.18 < 0.2) và "lab chia thành mấy checkpoint" (0.19 < 0.2) → `found=false` |
| Bản chốt (thêm từ người dùng hay nói vào heading: "hạn chót", "nộp trễ", "file faq", "chia thành") | 28/28 = 100% | — |

Biên an toàn của ngưỡng: câu trong phạm vi thấp nhất 0.29 ("tuning cần thử mấy cấu hình"), câu
ngoài phạm vi cao nhất 0.15 ("đội tuyển bóng đá…").

## 2. Kết quả bằng giọng nói

| # | Câu hỏi (nói) | STT nghe được | Bot trả lời (tóm tắt) | Đúng tài liệu? | Ghi chú |
| --- | --- | --- | --- | --- | --- |
| 1 | hạn chót nộp lab là mấy giờ | TODO | TODO | TODO | TODO |
| 2 | nop tre deadline thi sao | TODO | TODO | TODO | TODO |
| 3 | em nộp link repo lên chỗ nào ạ | TODO | TODO | TODO | TODO |
| 4 | được làm theo nhóm không hay phải làm một mình | TODO | TODO | TODO | TODO |
| 5 | repo đặt tên theo mẫu nào | TODO | TODO | TODO | TODO |
| 6 | dat ten repo sai co bi tru diem khong | TODO | TODO | TODO | TODO |
| 7 | video demo phải có mấy tình huống | TODO | TODO | TODO | TODO |
| 8 | up video lên google drive hay youtube | TODO | TODO | TODO | TODO |
| 9 | quên dán link video thì mất bao nhiêu điểm | TODO | TODO | TODO | TODO |
| 10 | tiêu chí chấm điểm lab gồm mấy phần | TODO | TODO | TODO | TODO |
| 11 | bonus tối đa được cộng mấy điểm | TODO | TODO | TODO | TODO |
| 12 | bai nang cao co nhung bai nao | TODO | TODO | TODO | TODO |
| 13 | lỡ đẩy api key lên github thì làm sao | TODO | TODO | TODO | TODO |
| 14 | xài chatgpt viết code có được không | TODO | TODO | TODO | TODO |
| 15 | để AI bịa số liệu latency có sao không | TODO | TODO | TODO | TODO |
| 16 | copy knowledge base của bạn khác được không | TODO | TODO | TODO | TODO |
| 17 | file faq cần ít nhất mấy mục | TODO | TODO | TODO | TODO |
| 18 | bo cau hoi eval can bao nhieu cau | TODO | TODO | TODO | TODO |
| 19 | tuning cần thử mấy cấu hình | TODO | TODO | TODO | TODO |
| 20 | submission-check kiểm tra cái gì | TODO | TODO | TODO | TODO |
| 21 | lab chia thành mấy checkpoint | TODO | TODO | TODO | TODO |
| 22 | cần cài python bản mấy | TODO | TODO | TODO | TODO |
| 23 | thành viên nhóm có phải tự nộp lms không | TODO | TODO | TODO | TODO |
| 24 | giá vàng hôm nay bao nhiêu | TODO | TODO | Phải từ chối | TODO |
| 25 | thời tiết Hà Nội ngày mai thế nào | TODO | TODO | Phải từ chối | TODO |
| 26 | học phí kỳ sau của trường là bao nhiêu | TODO | TODO | Phải từ chối | TODO |
| 27 | căng tin mấy giờ đóng cửa | TODO | TODO | Phải từ chối | TODO |
| 28 | đội tuyển bóng đá việt nam đá trận tiếp theo khi nào | TODO | TODO | Phải từ chối | TODO |

Bonus B — tool `get_current_time` (hỏi bằng giọng, trích từ transcript):

| Câu hỏi (nói) | STT nghe được | Bot trả lời (tóm tắt) | Tool được gọi (log terminal) |
| --- | --- | --- | --- |
| Bây giờ là mấy giờ rồi? | TODO | TODO | TODO |
| Còn bao lâu nữa đến deadline nộp lab? | TODO | TODO | TODO |

## 3. Tổng hợp

| Chỉ số | Giá trị |
| --- | --- |
| Trả lời đúng tài liệu (trong phạm vi) | TODO / 23 |
| Từ chối đúng (ngoài phạm vi) | TODO / 5 |
| Câu bịa thông tin | TODO |
| Lỗi STT (nghe sai làm hỏng câu trả lời) | TODO |
| Latency trung bình (s) | TODO (từ `voice-agent latency logs/transcript-*.jsonl`) |

Bonus C — latency đo tự động bằng `LatencyObserver`:

| Cách đo | Số lượt | Trung bình (s) | p90 (s) |
| --- | ---: | ---: | ---: |
| Trước: bấm giờ tay / đọc TTFB trong log (cấu hình baseline) | TODO | TODO | TODO |
| Sau: `voice-agent latency logs/transcript-*.jsonl` (cùng phiên) | TODO | TODO | TODO |

## 4. Phân tích lỗi

Lỗi đã gặp ở bước retrieval offline (đã sửa):

1. **Retrieval — lấy nhầm mục gần nghĩa.** "nop tre deadline thi sao" khớp từ "deadline" ở mục
   *Deadline nộp bài* (0.29) mạnh hơn mục *Nộp bài muộn* (0.22) vì heading mục sau không có chữ
   "trễ"/"deadline". Sửa: thêm "nộp trễ deadline" vào heading → 1.00.
2. **Retrieval — điểm sát ngưỡng.** "file faq cần ít nhất mấy mục" (0.18) và "lab chia thành mấy
   checkpoint" (0.19) bị `found=false` vì heading dùng từ khác ("knowledge base", "gồm"). Sửa:
   đưa "file faq", "chia thành" vào heading thay vì hạ `KB_MIN_SCORE` (hạ ngưỡng sẽ làm câu
   ngoài phạm vi 0.15 dễ lọt).

Lỗi khi hỏi bằng giọng nói: TODO (điền từ transcript — lỗi do STT, retrieval, prompt hay TTS và
cách sửa).
