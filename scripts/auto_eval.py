"""Đánh giá end-to-end tự động bằng giọng tổng hợp (không cần người nói vào micro).

Mỗi câu hỏi trong eval/questions.json:
  1. Piper đọc câu hỏi thành WAV (giọng vi_VN) — đây là "người dùng nói".
  2. STT (Groq Whisper, cùng model với agent) chuyển WAV thành chữ.
  3. LLM (cùng system prompt, tool schema, model, temperature, max_tokens trong .env) gọi tool
     search_knowledge / get_current_time thật, rồi trả lời (đo thời gian ra token đầu).
  4. Piper đọc câu đầu của câu trả lời (đo thời gian ra âm thanh đầu).

latency_s = STT + LLM (đến token trả lời đầu tiên, gồm vòng gọi tool) + TTS câu đầu.
KHÔNG gồm thời gian VAD chờ im lặng (VAD_STOP_SECS) và mạng WebRTC — cộng thêm khi so với
số đo qua trình duyệt. Kết quả ghi ra logs/auto-eval-<tag>.jsonl.

Chạy:  python scripts/auto_eval.py --tag cfg3 [--limit 6] [--path eval/questions.json]
"""

from __future__ import annotations

import argparse
import io
import json
import re
import sys
import time
import wave
from pathlib import Path

from groq import Groq
from piper import PiperVoice

from voice_agent.config import PROJECT_ROOT, load_config
from voice_agent.evaluation import load_cases
from voice_agent.knowledge import KnowledgeBase
from voice_agent.prompts import build_system_prompt
from voice_agent.tools import (
    SEARCH_KNOWLEDGE,
    current_time_tool_schema,
    get_current_time,
    knowledge_tool_schema,
    search_knowledge,
)

TOOLS: list[dict] = []
PIPER_DIR = Path.home() / ".cache" / "pipecat" / "piper"
QUESTION_VOICE = "vi_VN-vais1000-medium"


def tool_specs() -> list[dict]:
    """Đúng schema mà agent đăng ký với LLM (tools.py), dạng OpenAI-compatible."""
    return [
        {"type": "function", "function": schema.to_default_dict()}
        for schema in (knowledge_tool_schema(), current_time_tool_schema())
    ]


def synth_wav(voice: PiperVoice, text: str) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        voice.synthesize_wav(text, w)
    return buf.getvalue()


def first_sentence(text: str) -> str:
    parts = re.split(r"(?<=[.!?])\s+", text.strip(), maxsplit=1)
    return parts[0] if parts else text


def ask(client: Groq, cfg, kb, system: str, question: str) -> dict:
    """Một lượt LLM có tool, giống pipeline: lặp tới khi model trả lời bằng chữ."""
    messages = [{"role": "system", "content": system}, {"role": "user", "content": question}]
    tools_called: list[dict] = []
    t0 = time.perf_counter()
    for _ in range(4):
        stream = client.chat.completions.create(
            model=cfg.model_for("llm"),
            messages=messages,
            tools=TOOLS,
            temperature=cfg.llm_temperature,
            max_tokens=cfg.llm_max_tokens,
            reasoning_effort="low",
            stream=True,
        )
        text, first_token, calls = "", None, {}
        for chunk in stream:
            delta = chunk.choices[0].delta if chunk.choices else None
            if delta is None:
                continue
            if delta.content:
                first_token = first_token or time.perf_counter() - t0
                text += delta.content
            for tc in delta.tool_calls or []:
                slot = calls.setdefault(tc.index, {"id": "", "name": "", "args": ""})
                slot["id"] = tc.id or slot["id"]
                if tc.function and tc.function.name:
                    slot["name"] = tc.function.name
                if tc.function and tc.function.arguments:
                    slot["args"] += tc.function.arguments
        if not calls:
            return {"answer": text.strip(), "llm_s": first_token or 0.0, "tools": tools_called}
        messages.append(
            {
                "role": "assistant",
                "content": text or None,
                "tool_calls": [
                    {
                        "id": c["id"],
                        "type": "function",
                        "function": {"name": c["name"], "arguments": c["args"] or "{}"},
                    }
                    for c in calls.values()
                ],
            }
        )
        for c in calls.values():
            args = json.loads(c["args"] or "{}")
            if c["name"] == SEARCH_KNOWLEDGE:
                result = search_knowledge(kb, cfg, str(args.get("query", "")))
                top = result["results"][0] if result["results"] else None
                tools_called.append(
                    {
                        "tool": SEARCH_KNOWLEDGE,
                        "query": args.get("query"),
                        "found": result["found"],
                        "top": top["question"] if top else None,
                        "score": top["score"] if top else None,
                    }
                )
            else:
                result = get_current_time()
                tools_called.append({"tool": "get_current_time"})
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": c["id"],
                    "content": json.dumps(result, ensure_ascii=False),
                }
            )
    return {"answer": "", "llm_s": time.perf_counter() - t0, "tools": tools_called}


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser()
    parser.add_argument("--tag", required=True)
    parser.add_argument("--path", default=PROJECT_ROOT / "eval" / "questions.json")
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument(
        "--text", action="store_true", help="bỏ qua TTS câu hỏi + STT: tách lỗi STT khỏi lỗi LLM"
    )
    parser.add_argument("--pause", type=float, default=2.5, help="giây nghỉ giữa câu (rate limit)")
    args = parser.parse_args()

    cfg = load_config()
    cfg.validate()
    if cfg.llm_provider != "groq" or cfg.stt_provider != "groq":
        raise SystemExit("Harness này dùng Groq cho STT và LLM (LLM_PROVIDER=STT_PROVIDER=groq).")
    kb = KnowledgeBase.from_file(cfg.knowledge_path)
    client = Groq(api_key=cfg.api_key("groq"))
    system = build_system_prompt(cfg)
    global TOOLS
    TOOLS = tool_specs()
    q_voice = PiperVoice.load(PIPER_DIR / f"{QUESTION_VOICE}.onnx")
    a_voice = PiperVoice.load(PIPER_DIR / f"{cfg.tts_voice}.onnx")

    cases = load_cases(Path(args.path))
    if args.limit:
        cases = cases[: args.limit]
    out = PROJECT_ROOT / "logs" / f"auto-eval-{args.tag}.jsonl"
    out.parent.mkdir(exist_ok=True)
    out.write_text("", encoding="utf-8")
    print(f"config: {cfg.summary()['llm']} {cfg.summary()['llm params']} top_k={cfg.kb_top_k}")

    for i, case in enumerate(cases, 1):
        if args.text:
            heard, stt_s = case.question, 0.0
        else:
            audio = synth_wav(q_voice, case.question)
            t0 = time.perf_counter()
            heard = client.audio.transcriptions.create(
                file=("q.wav", audio),
                model=cfg.model_for("stt"),
                language=cfg.language,
                prompt=cfg.stt_prompt or None,
            ).text.strip()
            stt_s = time.perf_counter() - t0
        turn = ask(client, cfg, kb, system, heard)
        t0 = time.perf_counter()
        synth_wav(a_voice, first_sentence(turn["answer"]) or ".")
        tts_s = time.perf_counter() - t0
        record = {
            "n": i,
            "question": case.question,
            "expect": case.expect,
            "heard": heard,
            "answer": turn["answer"],
            "tools": turn["tools"],
            "stt_s": round(stt_s, 3),
            "llm_s": round(turn["llm_s"], 3),
            "tts_s": round(tts_s, 3),
            "latency_s": round(stt_s + turn["llm_s"] + tts_s, 3),
        }
        with out.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, ensure_ascii=False) + "\n")
        print(f"[{i:2}] {record['latency_s']:.2f}s | {heard!r}\n     → {turn['answer'][:160]}")
        time.sleep(args.pause)

    rows = [json.loads(line) for line in out.read_text(encoding="utf-8").splitlines()]
    lat = sorted(r["latency_s"] for r in rows)
    print(
        f"\n{len(rows)} câu, latency TB {sum(lat) / len(lat):.2f}s, "
        f"p90 {lat[max(0, int(0.9 * len(lat)) - 1)]:.2f}s"
    )
    print(f"→ {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
