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
**Ngoài phạm vi:** mọi thứ không có trong tài liệu lab (học phí, lịch thi, thời tiết, giá cả…) →
từ chối lịch sự và gợi ý hỏi về quy chế lab.

```mermaid
flowchart LR
    U(["🧑 Học viên"]) -->|giọng nói| T1["SmallWebRTC<br/>localhost:7860/client"]
    T1 --> VAD["Silero VAD + smart-turn"]
    VAD --> STT["OpenAI STT<br/>gpt-4o-transcribe · vi"]
    STT --> UA["User aggregator<br/>(LLMContext)"]
    UA --> LLM["OpenAI LLM<br/>gpt-4.1-mini"]
    LLM <-->|search_knowledge| KB[("📚 knowledge/faq.md<br/>23 mục")]
    LLM <-->|get_current_time| CLK[("🕒 đồng hồ GMT+7")]
    LLM --> TTS["OpenAI Realtime TTS<br/>gpt-realtime-2.1-mini · marin"]
    TTS --> T2["SmallWebRTC"] -->|giọng nói| U
    T2 --> AA["Assistant aggregator"]
    UA -.->|lượt user| LOG[("📝 logs/transcript-*.jsonl")]
    AA -.->|lượt bot, interrupted| LOG
    OBS["LatencyObserver"] -.->|event + metric latency| LOG
```

Thứ tự processor trong `src/voice_agent/bot.py`:
`transport.input → stt → user_aggregator → llm → tts → transport.output → assistant_aggregator`.
`LatencyObserver` (`src/voice_agent/latency.py`) gắn vào `PipelineWorker(observers=...)`, không
nằm trong pipeline nên không làm chậm luồng audio.

## 2. Thành phần và cấu hình chốt

| Thành phần | Provider / model | Tham số chính | Lý do chọn |
| --- | --- | --- | --- |
| STT | OpenAI `gpt-4o-transcribe` | `AGENT_LANGUAGE=vi` | Chỉ cần một OpenAI key; nhận dạng tiếng Việt lẫn thuật ngữ tiếng Anh (deadline, repo, API key) tốt hơn STT chỉ hỗ trợ tiếng Việt |
| LLM | OpenAI `gpt-4.1-mini` | `LLM_TEMPERATURE=0.3`, `LLM_MAX_TOKENS=300` (giá trị chốt cuối cùng xem mục 4) | Model nhỏ, token đầu nhanh, function calling ổn định với 2 tool; temperature thấp để bám tài liệu |
| TTS | OpenAI `gpt-realtime-2.1-mini` | `TTS_VOICE=marin`, `TTS_SPEED=1.0`, `TTS_INSTRUCTIONS` đọc tiếng Việt giọng ấm | TTS streaming qua WebSocket, phát tiếng khi có câu đầu tiên |
| VAD / turn-taking | Silero VAD + smart-turn của Pipecat | `VAD_STOP_SECS`, `VAD_CONFIDENCE=0.7`, `ALLOW_INTERRUPTIONS=true` | Barge-in bắt buộc trong video demo; `VAD_STOP_SECS` chọn theo thí nghiệm mục 4 |
| Knowledge base | 23 mục, viết lại từ `README.md`, `RUBRIC.md`, `RULES.md`, `SUBMISSION.md`, `CHECKPOINTS.md` | `KB_TOP_K=3`, `KB_MIN_SCORE=0.2` | Eval offline 28/28 với ngưỡng 0.2; câu ngoài phạm vi cao nhất chỉ 0.15 nên ngưỡng có biên an toàn |
| Tool thứ hai (bonus B) | `get_current_time` thuần Python | GMT+7, phút còn lại đến 23:59 | Giờ hiện tại thay đổi liên tục, không thể đưa vào KB; giúp trả lời "còn bao lâu đến deadline" |
| Đo latency (bonus C) | `LatencyObserver` + `voice-agent latency` | — | Đo tự động user-stop → bot-start cho từng lượt thay vì bấm giờ tay |

## 3. Grounding và an toàn

```mermaid
flowchart TD
    Q["Câu hỏi đã nhận dạng"] --> C{"Chào hỏi /<br/>cảm ơn?"}
    C -->|có| R1["Trả lời tự nhiên, không gọi tool"]
    C -->|không| T{"Hỏi giờ / ngày?"}
    T -->|có| G["get_current_time()"] --> R4["Đọc giờ GMT+7"]
    T -->|không| S["search_knowledge(query)"]
    S --> F{"found?"}
    F -->|true| R2["Trả lời ≤ 3 câu, chỉ từ results"]
    F -->|false| R3["'Xin lỗi, mình chưa có thông tin này<br/>trong tài liệu' + gợi ý chủ đề khác"]
```

- **System prompt** (`src/voice_agent/prompts.py`): luôn trả lời tiếng Việt; không markdown,
  emoji, bảng, gạch đầu dòng; tối đa 3 câu ngắn; **bắt buộc** gọi `search_knowledge` trước mọi
  câu hỏi kiến thức và chỉ dùng thông tin tool trả về; `found=false` → câu từ chối cố định rồi gợi ý
  chủ đề khác; câu hỏi giờ/ngày → `get_current_time`, không tự đoán; câu mơ hồ → hỏi lại.
- **Tool trả `found` rõ ràng** (`src/voice_agent/tools.py`): khi không có mục nào đạt
  `KB_MIN_SCORE` thì `results=[]`, LLM không có dữ liệu để "sáng tác".
- **Ngưỡng `KB_MIN_SCORE=0.2`**: kiểm chứng bằng `voice-agent eval` — 5/5 câu ngoài phạm vi có điểm
  top-1 ≤ 0.15, câu trong phạm vi thấp nhất 0.29 — ngưỡng 0.2 nằm giữa hai nhóm.
- **Knowledge base viết cho giọng nói:** câu ngắn, đọc số bằng chữ khi cần, không ký hiệu
  (`.env` viết thành "file env", `localhost:7860/client` viết thành lời).
- **Log:** `logs/transcript-*.jsonl` chỉ ghi text từng lượt, cờ `interrupted`, mốc thời gian và
  latency; không ghi audio, không ghi API key (`AgentConfig.summary()` che key). `logs/*` đã nằm
  trong `.gitignore`.

## 4. Thí nghiệm tuning

Đo latency = từ lúc ngừng nói đến lúc nghe tiếng đầu tiên của bot. Đo tự động bằng
`LatencyObserver` (bonus C): mỗi phiên ghi `metric/latency` vào transcript, tổng hợp bằng
`voice-agent latency logs/transcript-*.jsonl`. Mỗi cấu hình hỏi cùng 6 câu: 4 câu trong phạm vi
(hạn chót, đặt tên repo, video demo, bonus), 1 câu ngoài phạm vi (giá vàng), 1 câu có ngập ngừng
("ờ… cho mình hỏi… nộp bài ở đâu").

| # | Thay đổi so với baseline | Latency TB (s) | Số lần bị cắt lời | Đúng / tổng | Nhận xét |
| --- | --- | ---: | ---: | ---: | --- |
| 0 | Baseline (`.env.example`, `VAD_STOP_SECS=0.2`) | TODO | TODO | TODO | TODO |
| 1 | `VAD_STOP_SECS=0.6` | TODO | TODO | TODO | TODO |
| 2 | `LLM_MAX_TOKENS=150`, `KB_TOP_K=2` | TODO | TODO | TODO | TODO |
| 3 | `TTS_SPEED=1.1` | TODO | TODO | TODO | TODO |

Kết luận cấu hình chốt và trade-off: TODO

## 5. Failure policy

| Tình huống | Hành vi mong muốn | Đã kiểm tra? |
| --- | --- | --- |
| Câu hỏi ngoài tài liệu | Từ chối lịch sự, gợi ý chủ đề khác | Offline: 5/5 câu `expect=null` trả `found=false` (`voice-agent eval`). Bằng giọng: TODO |
| STT nghe sai / câu mơ hồ | Hỏi lại một câu ngắn (quy tắc 7 trong prompt) | TODO |
| Người dùng ngắt lời | `ALLOW_INTERRUPTIONS=true`: bot dừng phát ngay, lượt bị ngắt ghi `interrupted=true` trong transcript, rồi trả lời câu mới. Dùng tai nghe để bot không tự ngắt vì tiếng loa | TODO |
| Provider lỗi 401/429/timeout | `voice-agent check --online` báo key sai (HTTP 401) / hết quota (HTTP 429) trước khi chạy; config sai bị `validate()` chặn khi khởi động | TODO |
| Người dùng im lặng lâu | Bot chờ, không tự nói, không tốn token (chưa làm bài nâng cao D) | TODO |

## 6. Reproducibility

- Python 3.13.3 (Windows 11), `pipecat-ai` 1.18.0, cài bằng
  `python -m pip install -e ".[dev]"`.
- Model: `gpt-4o-transcribe` (STT), `gpt-4.1-mini` (LLM), `gpt-realtime-2.1-mini` voice `marin` (TTS).
- Lệnh: `voice-agent check --online` → `voice-agent run` → mở <http://localhost:7860/client>;
  sau mỗi cấu hình: `voice-agent latency logs/transcript-*.jsonl`.
- Offline: `voice-agent eval` (28 câu, 100%), `ruff check .`, `pytest -q`.
- Phần cứng / mạng khi đo latency: TODO (CPU, RAM, loại mạng, tai nghe hay loa ngoài).
