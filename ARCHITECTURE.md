# Voice Agent Architecture Record

Team cập nhật tài liệu này cùng source. Ghi quyết định kiểm chứng được (số liệu, file, lệnh),
không ghi API key. `voice-agent submission-check` fail nếu còn chữ `TODO`.

## 1. System overview

**Domain:** Trợ lý học vụ Lab Day 26 — hỏi đáp quy chế của chính bài lab Voice Agent.
**Người dùng mục tiêu:** học viên K5 Track 3 đang làm lab, cần hỏi nhanh bằng giọng nói mà không
phải mở 5 file Markdown (deadline, cách nộp, đặt tên repo, video, thang điểm…).
**Phạm vi trả lời:** deadline và nộp muộn, nơi nộp, làm cá nhân/nhóm, đặt tên repo, video demo,
thang điểm và mức trừ điểm, bonus và bài nâng cao, quy định dùng AI và sao chép, bảo mật API key,
yêu cầu knowledge base / eval / tuning, `submission-check`, checkpoint, cài đặt; cộng thêm giờ
hiện tại qua tool `get_current_time`.
**Ngoài phạm vi:** mọi thứ không có trong tài liệu lab (học phí, thời tiết, giá cả…) → từ chối
lịch sự và gợi ý hỏi về quy chế lab.

```mermaid
flowchart LR
    U(["🧑 Học viên"]) -->|giọng nói| T1["SmallWebRTC<br/>localhost:7860/client"]
    T1 --> VAD["Silero VAD (stop 0.6s)<br/>+ smart-turn"]
    VAD --> STT["Groq STT<br/>whisper-large-v3-turbo · vi<br/>+ STT_PROMPT"]
    STT --> UA["User aggregator<br/>(LLMContext)"]
    UA --> LLM["Groq LLM<br/>openai/gpt-oss-120b · effort low"]
    LLM <-->|search_knowledge| KB[("📚 knowledge/faq.md<br/>23 mục")]
    LLM <-->|get_current_time| CLK[("🕒 đồng hồ GMT+7")]
    LLM --> TTS["Piper TTS (CPU, local)<br/>vi_VN-vais1000-medium"]
    TTS --> T2["SmallWebRTC"] -->|giọng nói| U
    T2 --> AA["Assistant aggregator"]
    UA -.->|lượt user| LOG[("📝 logs/transcript-*.jsonl")]
    AA -.->|lượt bot, interrupted| LOG
    OBS["LatencyObserver"] -.->|event + metric latency| LOG
```

Thứ tự processor trong `src/voice_agent/bot.py`:
`transport.input → stt → user_aggregator → llm → tts → transport.output → assistant_aggregator`.
`LatencyObserver` (`src/voice_agent/latency.py`) gắn vào `PipelineWorker(observers=...)`, chỉ
nghe frame downstream, không nằm trong pipeline nên không làm chậm luồng audio.

**Vì sao không dùng OpenAI như starter kit:** tài khoản OpenAI hết credit (HTTP 429
`You have no credits remaining`, log 12/12 22:45) và không có thẻ để nạp. Đã thử Gemini (Google AI
Studio, miễn phí): LLM + TTS chạy được nhưng quota free quá nhỏ cho voice — Gemini TTS 3
request/phút và 10 request/ngày, LLM 20 request/ngày (102 lỗi 429 trong một phiên, log lưu tại
`logs/archive-gemini/`). Chốt bộ không cần thẻ, không giới hạn thực tế: **Groq** (STT + LLM, key
miễn phí) và **Piper** (TTS chạy trên CPU, không cần key). Code vẫn hỗ trợ `openai`, `anthropic`,
`deepgram`, `cartesia`, `google` — chỉ đổi `.env`.

## 2. Thành phần và cấu hình chốt

| Thành phần | Provider / model | Tham số chính | Lý do chọn |
| --- | --- | --- | --- |
| STT | Groq `whisper-large-v3-turbo` | `AGENT_LANGUAGE=vi`, `STT_PROMPT` (từ vựng domain) | Miễn phí, TTFB 0,55–0,9 s; `STT_PROMPT` giảm nghe nhầm "nộp" → "lột/một" |
| LLM | Groq `openai/gpt-oss-120b` | `reasoning_effort=low`, `LLM_TEMPERATURE=0.3`, `LLM_MAX_TOKENS=300` | TTFB 0,18–0,45 s; đúng 5/6 vs 3/6 của `gpt-oss-20b` (mục 4); Llama 3.3 đã bị Groq gỡ (404) |
| TTS | Piper `vi_VN-vais1000-medium` (local) | `TTS_SPEED=1.0` → `length_scale=1.0` | Không quota, TTFB 0,27–0,76 s trên CPU; giọng kém tự nhiên hơn Gemini nhưng nghe rõ |
| VAD / turn-taking | Silero VAD + smart-turn của Pipecat | `VAD_STOP_SECS=0.6`, `VAD_CONFIDENCE=0.7`, `ALLOW_INTERRUPTIONS=true` | 0.2 tách câu ngập ngừng thành nhiều lượt (mục 4); barge-in cần cho video demo |
| Knowledge base | 23 mục, viết lại từ `README.md`, `RUBRIC.md`, `RULES.md`, `SUBMISSION.md`, `CHECKPOINTS.md` | `KB_TOP_K=3`, `KB_MIN_SCORE=0.2` | Eval offline 28/28; câu ngoài phạm vi cao nhất 0.15 < 0.2 < câu trong phạm vi thấp nhất 0.29 |
| Tool thứ hai (bonus B) | `get_current_time` thuần Python | GMT+7, phút còn lại đến 23:59 | Giờ thay đổi liên tục, không đưa được vào KB |
| Đo latency (bonus C) | `LatencyObserver` + `voice-agent latency` | — | Đo tự động user-stop → bot-start mỗi lượt |

## 3. Grounding và an toàn

```mermaid
flowchart TD
    Q["Câu hỏi đã nhận dạng"] --> C{"Chào hỏi /<br/>cảm ơn?"}
    C -->|có| R1["Trả lời tự nhiên, không gọi tool"]
    C -->|không| T{"Hỏi giờ hiện tại?"}
    T -->|có| G["get_current_time()"] --> R4["Đọc giờ GMT+7"]
    T -->|không, kể cả hỏi deadline| S["search_knowledge(query đã sửa lỗi nghe nhầm)"]
    S --> F{"found?"}
    F -->|true| R2["Trả lời ≤ 3 câu, chỉ từ results,<br/>không được từ chối"]
    F -->|false| R3["'Xin lỗi, mình chưa có thông tin này<br/>trong tài liệu' + gợi ý chủ đề khác"]
```

- **System prompt** (`src/voice_agent/prompts.py`): luôn tiếng Việt; không markdown, emoji, bảng;
  tối đa 3 câu; **bắt buộc** gọi `search_knowledge` cho mọi câu hỏi kiến thức, kể cả câu nghe như
  ngoài phạm vi; **cấm thêm tên hệ thống, nền tảng, người liên hệ, con số không có trong results**
  (thêm sau khi bot bịa "Moodle" ở cấu hình #0); `found=true` thì không được từ chối (thêm sau khi
  bot từ chối dù tool tìm thấy); hỏi deadline là câu hỏi kiến thức, không dùng `get_current_time`
  (thêm sau khi `gpt-oss-20b` đọc giờ hiện tại thay cho deadline).
- **Mô tả tool** (`src/voice_agent/tools.py`): yêu cầu LLM sửa lỗi nghe nhầm rõ ràng khi viết
  query ("lột bài" → "nộp bài") và không thêm "lab Day 26" vào query (cụm này từng kéo mục
  Deadline lên top-1 cho câu hỏi bonus).
- **Tool trả `found` rõ ràng:** không mục nào đạt `KB_MIN_SCORE` thì `results=[]`.
- **Log:** `logs/` chỉ ghi text, cờ `interrupted`, mốc thời gian, latency; không ghi audio, không
  ghi key (`AgentConfig.summary()` che key; log server lưu kèm đã che `gsk_****`). `logs/*` nằm
  trong `.gitignore`.

## 4. Thí nghiệm tuning

Mỗi cấu hình hỏi cùng 6 câu (`eval/tuning6.json`): hạn chót, đặt tên repo, video demo, bonus,
giá vàng (ngoài phạm vi), một câu ngập ngừng ("Ờ… cho mình hỏi… nộp bài ở đâu"). Nền chung: Groq
STT + Groq `gpt-oss-120b` + Piper, `max_tokens=300`, `top_k=3`.

**A. Hỏi bằng giọng thật qua trình duyệt** (`voice-agent run`, latency đo bởi `LatencyObserver`
= user-ngừng-nói → bot-bắt-đầu-nói; *chưa gồm* thời gian VAD chờ im lặng, nên độ trễ cảm nhận ≈
số đo + `VAD_STOP_SECS`). "Bị cắt lời" = số lượt user bị tách thành mảnh trong transcript (vd "Ok"
đứng riêng một lượt). Đúng/tổng tính theo lần hỏi đầu tiên mỗi câu.

| # | Thay đổi so với baseline | Latency TB (s) | Số lần bị cắt lời | Đúng / tổng | Nhận xét |
| --- | --- | ---: | ---: | ---: | --- |
| 0 | Baseline `VAD_STOP_SECS=0.2` | 1.17 (p90 1.85, 8 lượt) | 1 | 4/6 | Bot bịa "nộp qua Moodle, liên hệ giảng viên"; từ chối "video để mua" dù `found=true`. Phiên Gemini trước đó với 0.2: mỗi tiếng "à" thành một lượt riêng |
| 1 | `VAD_STOP_SECS=0.6` | 0.99 (p90 1.40, 9 lượt) | 0 | 5/6 | Câu ngập ngừng giữ nguyên một lượt; câu nộp bài STT nghe "một bài" → bot hỏi lại thay vì bịa |
| 2 | #1 + `LLM_MODEL=openai/gpt-oss-20b` | 1.55 (p90 1.72, 8 lượt) | 0 | 3/6 | Model nhỏ gọi nhầm `get_current_time` 2 lần (đọc giờ thay cho deadline / giá vàng); LLM TTFB 0,35–0,5 s, chậm hơn 120b (≈0,19 s) |

**B. Harness tự động** (`scripts/auto_eval.py`, cùng 6 câu): Piper đọc câu hỏi → Groq STT →
LLM + tool thật → Piper đọc câu đầu. Latency = STT + LLM token đầu + TTS câu đầu (không có VAD,
WebRTC, nên không so trực tiếp với bảng A).

| # | Cấu hình | Latency TB (s) | Đúng / tổng | Nhận xét |
| --- | --- | ---: | ---: | --- |
| 1 | `max_tokens=300`, `top_k=3` | 1.25 (p90 1.56) | 4/6 | STT nghe "Video đặt tên", "tối ta"; query có "lab Day 26" kéo nhầm mục Deadline |
| 3 | `max_tokens=150`, `top_k=2` | 1.85 (p90 1.95) | 5/6 | Câu trả lời ngắn hơn ("Bonus tối đa được cộng 10 điểm.") nhưng LLM không nhanh hơn (0,7–1,3 s, dao động của Groq); câu sai do STT ("Hạn chất nột lăm") |
| chốt | #1 + `STT_PROMPT` + sửa prompt/tool + heading KB | 2.01 (p90 2.51) | 5/6 | Hết lỗi kéo nhầm mục; câu sai còn lại do STT ("Giá vẳng hôn nay") → bot hỏi lại, không bịa |

```mermaid
xychart-beta
    title "Giọng thật qua trình duyệt: latency TB (s) và số câu đúng / 6"
    x-axis ["#0 VAD 0.2", "#1 VAD 0.6", "#2 gpt-oss-20b"]
    y-axis "giá trị" 0 --> 6
    bar [1.17, 0.99, 1.55]
    line [4, 5, 3]
```

**Kết luận cấu hình chốt:** `VAD_STOP_SECS=0.6` + `gpt-oss-120b` + `max_tokens=300` + `top_k=3`
+ `STT_PROMPT` + prompt chống bịa. Trade-off: VAD 0.6 làm người dùng chờ thêm ≈0,4 s so với 0.2
(phần VAD không nằm trong số đo), đổi lại không còn tách câu ngập ngừng và đúng 5/6 thay vì 4/6 —
bị cắt lời làm hỏng câu hỏi còn tệ hơn chậm một chút. Model nhỏ `gpt-oss-20b` vừa chậm hơn vừa
chọn nhầm tool nên loại. `max_tokens=150`/`top_k=2` không giảm latency đo được (1,85 s vs 1,25 s); chênh lệch
4/6 vs 5/6 đến từ STT nghe nhầm khác nhau giữa hai lần chạy, không phải do tham số, nên giữ 300/3
để câu trả lời đủ ý. Latency đo được (≈1–1,2 s + 0,6 s VAD) đủ cho hội
thoại; nút thắt lớn nhất còn lại là **STT tiếng Việt** (xem `docs/EVALUATION.md`).

## 5. Failure policy

| Tình huống | Hành vi mong muốn | Đã kiểm tra? |
| --- | --- | --- |
| Câu hỏi ngoài tài liệu | Từ chối lịch sự, gợi ý chủ đề khác | Có: offline 5/5 `found=false`; harness 28 câu (giọng tổng hợp và text) 5/5 từ chối; giọng thật "Giá vàng hôm nay" bị từ chối ở #0, #1 |
| STT nghe sai / câu mơ hồ | Hỏi lại một câu ngắn (quy tắc 7) | Có: #1 "cho mình hỏi Một bài ở đâu" → bot hỏi lại; harness: 6 câu STT nghe sai nặng → bot hỏi lại, không bịa |
| Người dùng ngắt lời | `ALLOW_INTERRUPTIONS=true`: bot dừng phát ngay, lượt bị ngắt ghi `interrupted=true`, rồi trả lời câu mới; dùng tai nghe để bot không tự ngắt vì tiếng loa | Có cấu hình và cờ `interrupted` trong transcript; chưa có lượt bị ngắt trong các phiên đo (sẽ thể hiện trong video demo) |
| Provider lỗi 401/429/timeout | `voice-agent check --online` báo trước khi chạy; lỗi giữa phiên: Pipecat đẩy `ErrorFrame`, phiên không crash nhưng lượt đó không có tiếng | Có: OpenAI 429 hết credit (12/12 22:45); Gemini 429 quota free (102 lần, bot im lặng các lượt đó) → lý do chuyển sang Groq + Piper |
| Người dùng im lặng lâu | Bot chờ, không tự nói, không tốn token (chưa làm bài nâng cao D) | Có: các khoảng im lặng giữa câu trong phiên đo, bot không tự nói |

## 6. Reproducibility

- Windows 11, Intel Core i5-10300H, 16 GB RAM, Wi-Fi gia đình; server chạy local, tai nghe.
- Python 3.13.3, `pipecat-ai` 1.18.0 (extras `google,groq,piper`), cài bằng
  `python -m pip install -e ".[dev]"`. Giọng Piper tự tải lần đầu về `~/.cache/pipecat/piper`.
- `.env` chốt: `STT_PROVIDER=groq`, `LLM_PROVIDER=groq`, `LLM_MODEL=` (mặc định
  `openai/gpt-oss-120b`), `TTS_PROVIDER=piper`, `TTS_VOICE=vi_VN-vais1000-medium`,
  `VAD_STOP_SECS=0.6`, `LLM_MAX_TOKENS=300`, `KB_TOP_K=3`, `STT_PROMPT=…` (xem `.env.example`),
  cần `GROQ_API_KEY`.
- Lệnh: `voice-agent check --online` → `voice-agent run` → <http://localhost:7860/client>;
  `voice-agent latency logs/transcript-*.jsonl`;
  `python scripts/auto_eval.py --tag final28` (giọng tổng hợp) và `--text` (bỏ STT).
- Offline: `voice-agent eval` (28/28), `ruff check .`, `pytest -q`.
