"""Smoke test phần Pipecat: dựng service và context mà không cần mạng hay mic.

Fail ở đây thường do (1) đổi provider mà chưa cập nhật services.py, hoặc
(2) nâng version Pipecat làm đổi API.
"""

from __future__ import annotations

import pytest

from voice_agent.config import load_config
from voice_agent.prompts import build_system_prompt
from voice_agent.services import build_llm, build_stt, build_tts, build_vad
from voice_agent.tools import SEARCH_KNOWLEDGE, knowledge_tool_schema, make_knowledge_handler


def test_bot_module_imports():
    import voice_agent.bot as bot

    assert callable(bot.bot)


@pytest.mark.parametrize(
    ("overrides", "stt_cls", "llm_cls", "tts_cls"),
    [
        ({}, "OpenAISTTService", "OpenAILLMService", "OpenAIRealtimeTTSService"),
        (
            {
                "LLM_PROVIDER": "anthropic",
                "ANTHROPIC_API_KEY": "sk-ant-test",
                "STT_PROVIDER": "deepgram",
                "DEEPGRAM_API_KEY": "dg-test",
                "STT_MODEL": "",
                "TTS_PROVIDER": "cartesia",
                "CARTESIA_API_KEY": "ck-test",
                "TTS_MODEL": "",
                "TTS_VOICE": "71a7ad14-091c-4e8e-a314-022ece01c121",
            },
            "DeepgramSTTService",
            "AnthropicLLMService",
            "CartesiaTTSService",
        ),
        (
            # Bộ miễn phí không cần thẻ: Groq (STT) + Gemini (LLM, TTS).
            {
                "OPENAI_API_KEY": "",
                "STT_PROVIDER": "groq",
                "GROQ_API_KEY": "gsk-test",
                "LLM_PROVIDER": "google",
                "GOOGLE_API_KEY": "google-test",
                "TTS_PROVIDER": "google",
                "TTS_VOICE": "Kore",
            },
            "GroqSTTService",
            "GoogleLLMService",
            "GeminiTTSService",
        ),
        (
            {
                "OPENAI_API_KEY": "",
                "STT_PROVIDER": "groq",
                "LLM_PROVIDER": "groq",
                "GROQ_API_KEY": "gsk-test",
                "TTS_PROVIDER": "google",
                "GOOGLE_API_KEY": "google-test",
                "TTS_VOICE": "Puck",
            },
            "GroqSTTService",
            "GroqLLMService",
            "GeminiTTSService",
        ),
    ],
)
def test_service_factory(base_env, overrides, stt_cls, llm_cls, tts_cls):
    cfg = load_config({**base_env, **overrides})
    cfg.validate()
    assert type(build_stt(cfg)).__name__ == stt_cls
    assert type(build_llm(cfg, build_system_prompt(cfg))).__name__ == llm_cls
    assert type(build_tts(cfg)).__name__ == tts_cls
    assert build_vad(cfg) is not None


def test_openai_compatible_base_url(base_env):
    cfg = load_config({**base_env, "LLM_BASE_URL": "http://localhost:11434/v1"})
    llm = build_llm(cfg, "x")
    assert "localhost:11434" in str(llm._client.base_url)


def test_tool_registers_on_llm(base_env):
    from voice_agent.knowledge import KnowledgeBase

    cfg = load_config(base_env)
    llm = build_llm(cfg, "x")
    kb = KnowledgeBase.from_file(cfg.knowledge_path)
    llm.register_function(SEARCH_KNOWLEDGE, make_knowledge_handler(kb, cfg))
    assert llm.has_function(SEARCH_KNOWLEDGE)
    assert knowledge_tool_schema().name == SEARCH_KNOWLEDGE


async def test_tool_handler_returns_result(base_env):
    from voice_agent.knowledge import KnowledgeBase

    cfg = load_config(base_env)
    kb = KnowledgeBase.from_file(cfg.knowledge_path)
    captured = {}

    class Params:
        arguments = {"query": "câu hỏi"}

        @staticmethod
        async def result_callback(result):
            captured.update(result)

    await make_knowledge_handler(kb, cfg)(Params())
    assert captured["found"] is True


def test_system_prompt_enforces_voice_and_grounding(base_env):
    prompt = build_system_prompt(load_config({**base_env, "AGENT_NAME": "Mai"}))
    assert "Mai" in prompt
    assert SEARCH_KNOWLEDGE in prompt
    assert "markdown" in prompt


def test_piper_tts_factory(base_env):
    from pathlib import Path

    voice = "vi_VN-vais1000-medium"
    if not (Path.home() / ".cache/pipecat/piper" / f"{voice}.onnx").exists():
        pytest.skip("Chưa tải giọng Piper (CI không tải 60 MB)")
    cfg = load_config(
        {**base_env, "TTS_PROVIDER": "piper", "TTS_VOICE": voice, "TTS_SPEED": "1.25"}
    )
    cfg.validate()
    tts = build_tts(cfg)
    assert type(tts).__name__ == "PiperTTSService"
    assert tts._settings.length_scale == 0.8


def test_groq_stt_receives_domain_prompt(base_env):
    cfg = load_config(
        {
            **base_env,
            "STT_PROVIDER": "groq",
            "GROQ_API_KEY": "gsk-test",
            "STT_PROMPT": "nộp bài, repo, LMS",
        }
    )
    stt = build_stt(cfg)
    assert stt._settings.prompt == "nộp bài, repo, LMS"
