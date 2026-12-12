"""Test bài nâng cao: B (tool get_current_time) và C (đo latency tự động)."""

from __future__ import annotations

import json
from datetime import UTC, datetime

import pytest

from voice_agent.cli import main
from voice_agent.latency import (
    BOT_STARTED,
    LATENCY,
    USER_STOPPED,
    LatencyTracker,
    compute_latencies,
    make_latency_observer,
    percentile,
    summarize,
)
from voice_agent.prompts import build_system_prompt
from voice_agent.tools import GET_CURRENT_TIME, current_time_tool_schema, get_current_time

# --------------------------------------------------------------- B. get_current_time


def test_current_time_uses_vietnam_timezone():
    # 15:30 UTC = 22:30 giờ Việt Nam, còn 89 phút đến 23:59.
    result = get_current_time(datetime(2026, 12, 12, 15, 30, tzinfo=UTC))
    assert result["time"] == "22:30"
    assert result["date"] == "12/12/2026"
    assert result["weekday"] == "Thứ Bảy"
    assert result["minutes_until_2359_today"] == 89
    assert "1 giờ 29 phút" in result["spoken"]


def test_current_time_crosses_midnight_utc():
    # 18:00 UTC ngày 12 = 01:00 ngày 13 giờ Việt Nam.
    result = get_current_time(datetime(2026, 12, 12, 18, 0, tzinfo=UTC))
    assert result["date"] == "13/12/2026" and result["time"] == "01:00"


def test_current_time_never_negative_after_deadline():
    result = get_current_time(datetime(2026, 12, 12, 16, 59, 30, tzinfo=UTC))  # 23:59:30
    assert result["minutes_until_2359_today"] == 0


def test_time_tool_schema_and_prompt(base_env):
    from voice_agent.config import load_config

    assert current_time_tool_schema().name == GET_CURRENT_TIME
    assert GET_CURRENT_TIME in build_system_prompt(load_config(base_env))


async def test_time_tool_registers_and_answers(base_env):
    from voice_agent.config import load_config
    from voice_agent.services import build_llm
    from voice_agent.tools import make_time_handler

    llm = build_llm(load_config(base_env), "x")
    llm.register_function(GET_CURRENT_TIME, make_time_handler())
    assert llm.has_function(GET_CURRENT_TIME)

    captured = {}

    class Params:
        arguments: dict = {}

        @staticmethod
        async def result_callback(result):
            captured.update(result)

    await make_time_handler()(Params())
    assert captured["timezone"] == "GMT+7" and "spoken" in captured


# ---------------------------------------------------------------- C. latency


def test_tracker_pairs_last_user_stop_with_bot_start():
    t = LatencyTracker()
    assert t.bot_started(1.0) is None  # câu chào: chưa có lượt người dùng
    t.user_stopped(10.0)
    t.user_stopped(10.5)  # ngập ngừng rồi nói tiếp → lấy mốc cuối
    assert t.bot_started(11.7) == pytest.approx(1.2)
    assert t.bot_started(12.0) is None  # không ghép một mốc hai lần


def test_tracker_resets_when_user_speaks_again():
    t = LatencyTracker()
    t.user_stopped(5.0)
    t.user_started()
    assert t.bot_started(6.0) is None


def test_compute_latencies_from_events_and_metrics():
    events = [
        {"ts": 1.0, "role": "event", "event": BOT_STARTED},  # chào
        {"ts": 2.0, "role": "user", "text": "hỏi"},
        {"ts": 3.0, "role": "event", "event": USER_STOPPED},
        {"ts": 4.5, "role": "event", "event": BOT_STARTED},
        {"ts": 9.0, "role": "event", "event": USER_STOPPED},
        {"ts": 10.0, "role": "event", "event": BOT_STARTED},
    ]
    assert compute_latencies(events) == pytest.approx([1.5, 1.0])
    metrics = [{"role": "metric", "event": LATENCY, "latency_s": 0.8}]
    assert compute_latencies(events + metrics) == [0.8]


def test_percentile_and_summary():
    values = [1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0]
    assert percentile(values, 90) == 9.0
    assert percentile(values, 50) == 5.0
    s = summarize(values)
    assert s.count == 10 and s.mean == pytest.approx(5.5) and s.max == 10.0
    assert summarize([]) is None
    with pytest.raises(ValueError):
        percentile([], 90)


async def test_observer_writes_latency_once_per_frame():
    from pipecat.frames.frames import BotStartedSpeakingFrame, UserStoppedSpeakingFrame
    from pipecat.observers.base_observer import FramePushed
    from pipecat.processors.frame_processor import FrameDirection

    rows: list[tuple] = []
    clock = iter([100.0, 101.25])
    observer = make_latency_observer(
        lambda role, text, **extra: rows.append((role, extra)), clock=lambda: next(clock)
    )

    def pushed(frame):
        return FramePushed(
            source=None,
            destination=None,
            frame=frame,
            direction=FrameDirection.DOWNSTREAM,
            timestamp=0,
        )

    # Bản upstream (frame khác id) phải bị bỏ qua.
    await observer.on_push_frame(
        FramePushed(
            source=None,
            destination=None,
            frame=UserStoppedSpeakingFrame(),
            direction=FrameDirection.UPSTREAM,
            timestamp=0,
        )
    )
    stop, start = UserStoppedSpeakingFrame(), BotStartedSpeakingFrame()
    for frame in (stop, stop, start, start):  # mỗi frame đi qua 2 processor
        await observer.on_push_frame(pushed(frame))

    assert observer.latencies == pytest.approx([1.25])
    assert [r[0] for r in rows] == ["event", "event", "metric"]
    assert rows[-1][1]["latency_s"] == 1.25


def test_cli_latency_command(tmp_path, capsys):
    path = tmp_path / "transcript-x.jsonl"
    rows = [{"role": "metric", "event": LATENCY, "latency_s": v} for v in (1.0, 2.0, 3.0)]
    path.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
    assert main(["latency", str(path)]) == 0
    out = capsys.readouterr().out
    assert "3 lượt" in out and "trung bình 2.00s" in out and "p90 3.00s" in out


def test_cli_latency_without_data(tmp_path, capsys):
    path = tmp_path / "transcript-y.jsonl"
    path.write_text(json.dumps({"role": "user", "text": "hi"}), encoding="utf-8")
    assert main(["latency", str(path)]) == 1
