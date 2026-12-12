# Quy chế Lab Day 26 Voice Agent — FAQ cho học viên

Nguồn: README.md, RUBRIC.md, RULES.md, SUBMISSION.md, CHECKPOINTS.md của chính repo đề bài.
Mỗi mục bắt đầu bằng "## Câu hỏi". Câu trả lời viết để đọc thành tiếng: câu ngắn, không ký hiệu.

## Deadline hay hạn chót nộp bài lab Day 26 là khi nào?
Hạn nộp là 23 giờ 59 phút ngày làm lab, theo giờ Việt Nam. Coach có thể gia hạn thêm tối đa 48 giờ.

## Nộp bài muộn, nộp trễ deadline thì bị xử lý thế nào?
Bài nộp sau deadline, kể cả sau khi đã được gia hạn, được xử lý theo quy định của coach và chương trình. Vì vậy nên nộp đúng hạn.

## Nộp bài ở đâu và nộp những gì?
Mỗi cá nhân tự nộp link repo GitHub lên LMS, kể cả khi làm nhóm. Repo cần có CI xanh và link video demo trong file report README.

## Lab làm cá nhân hay làm nhóm?
Có thể làm cá nhân hoặc làm nhóm từ 2 đến 3 người. Làm nhóm thì chỉ dùng một repo của trưởng nhóm và phải điền đủ file TEAM.

## Đặt tên repo như thế nào?
Bài cá nhân đặt tên theo mẫu K5 gạch lớp gạch Track3 gạch Day26 gạch họ tên gạch mã số sinh viên gạch VoiceAgent. Bài nhóm thay họ tên và mã số bằng tên nhóm. Họ tên viết không dấu, không khoảng trắng.

## Đặt sai tên repo bị trừ bao nhiêu điểm?
Đặt sai tên repo bị trừ 5 điểm.

## Video demo cần quay những gì?
Video dài từ 1 đến 2 phút, quay màn hình có tiếng. Video phải có đủ ba tình huống: một câu trả lời đúng theo tài liệu, một câu ngoài phạm vi bị từ chối và một lần ngắt lời bot.

## Tải video demo lên đâu?
Tải video lên Google Drive, đặt quyền bất kỳ ai có đường liên kết đều xem được, rồi dán link vào file report README. Không commit file video hay ghi âm vào repo.

## Không có link video thì bị trừ điểm thế nào?
Nếu không có link video hoặc link không mở được thì mục demo end to end bị 0 điểm, tức là mất 25 điểm.

## Thang điểm và các tiêu chí chấm gồm những gì?
Thang điểm 100. Demo end to end 25 điểm, grounding 25 điểm, tuning có số liệu 20 điểm, tài liệu kiến trúc và đánh giá 15 điểm, chất lượng repo 15 điểm.

## Điểm bonus được tính như thế nào?
Làm ít nhất một bài nâng cao, có code, test mới và số liệu trước sau thì được bonus tối đa 10 điểm. Bonus dùng để bù điểm bị mất, tổng điểm cuối cùng không quá 100.

## Có những bài nâng cao nào để lấy bonus?
Có năm bài: retrieval bằng embedding, thêm tool thứ hai, đo latency tự động, xử lý im lặng và kết thúc hội thoại, và speech to speech.

## Lỡ commit API key hoặc file env thì sao?
Commit API key hoặc file env thì mục chất lượng repo bị 0 điểm. Phải thu hồi key ngay ở trang của nhà cung cấp, chỉ xoá commit thôi là chưa đủ.

## Có được dùng AI như ChatGPT hay Claude để làm bài không?
Được dùng AI để viết code và tài liệu, nhưng phải khai báo công cụ nào dùng cho phần nào trong file report README. Bạn phải giải thích được mọi phần mình nộp.

## Số liệu latency và transcript có được để AI tạo ra không?
Không. Số liệu latency, transcript và kết quả đánh giá phải đo thật. Số liệu hoặc transcript bịa đặt thì các mục dùng số liệu đó bị 0 điểm.

## Có được chép bài hay knowledge base của nhóm khác không?
Không được chép knowledge base, bộ câu hỏi eval, số liệu, tài liệu hay video của người khác. Được trao đổi ý tưởng và cách gỡ lỗi. Bài mẫu chỉ để tham khảo, không nộp lại.

## Knowledge base file faq cần tối thiểu bao nhiêu mục?
Knowledge base trong file knowledge faq phải có tối thiểu 15 mục, mỗi mục bắt đầu bằng một heading câu hỏi.

## Bộ câu hỏi eval cần những yêu cầu gì?
Bộ eval cần tối thiểu 15 câu, trong đó ít nhất 3 câu ngoài phạm vi. Câu hỏi nên diễn đạt khác heading, ví dụ không dấu hoặc văn nói. Retrieval accuracy phải đạt từ 80 phần trăm trở lên.

## Phần tuning yêu cầu làm gì?
Thử ít nhất 3 cấu hình như VAD, model, giọng đọc hay số token, mỗi cấu hình hỏi cùng ít nhất 5 câu. Đo latency thật và ghi bảng kết quả cùng kết luận vào mục 4 file ARCHITECTURE.

## Lệnh submission check kiểm tra những gì?
Lệnh này kiểm tra file ARCHITECTURE và EVALUATION không còn chữ TODO, knowledge base đủ 15 mục, eval đủ 15 câu, retrieval đạt 80 phần trăm, có link video Google Drive và file env không bị commit.

## Lab chia thành những checkpoint nào và mất bao lâu?
Lab dài 4 giờ, gồm 5 checkpoint. Cài đặt và chạy baseline 30 phút, viết knowledge base 60 phút, viết bộ đánh giá 40 phút, tuning 60 phút, đánh giá bằng giọng nói và nộp bài 50 phút.

## Cần chuẩn bị gì để cài đặt và chạy lab?
Cần Python từ 3.11 đến 3.14, trình duyệt Chrome hoặc Edge có micro và một OpenAI API key. Sau khi cài, chạy lệnh voice agent run rồi mở localhost cổng 7860 đường dẫn client.

## Làm nhóm thì mỗi thành viên phải làm gì?
Mỗi thành viên ghi rõ phần việc của mình trong file TEAM và mỗi người tự nộp cùng một link repo lên LMS. Ai không nộp trên LMS thì bị tính là chưa nộp bài.
