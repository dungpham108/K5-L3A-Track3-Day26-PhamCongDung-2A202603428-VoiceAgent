"""Đo latency tự động (bài nâng cao C).

Latency của một lượt = thời điểm bot bắt đầu phát tiếng (``BotStartedSpeakingFrame``) trừ
thời điểm người dùng ngừng nói (``UserStoppedSpeakingFrame``). ``LatencyObserver`` ghi hai mốc
này vào transcript JSONL (role="event") và ghi luôn latency từng lượt (role="metric").

Phần tính toán (``compute_latencies``, ``summarize``) thuần Python để test offline; lệnh
``voice-agent latency logs/transcript-*.jsonl`` in trung bình và p90.
"""

from __future__ import annotations

import math
import time
from collections.abc import Callable, Iterable
from dataclasses import dataclass

USER_STOPPED = "user_stopped_speaking"
BOT_STARTED = "bot_started_speaking"
LATENCY = "latency"


@dataclass(frozen=True)
class LatencySummary:
    count: int
    mean: float
    p50: float
    p90: float
    max: float


class LatencyTracker:
    """Ghép cặp mốc "người dùng ngừng nói" → "bot bắt đầu nói" thành latency (giây).

    Bot nói mà không có lượt người dùng trước đó (câu chào) thì bỏ qua. Người dùng ngừng
    nói nhiều lần trước khi bot đáp (ngập ngừng) thì lấy mốc **cuối cùng**, vì bot chỉ được
    phép trả lời sau lần ngừng nói cuối.
    """

    def __init__(self) -> None:
        self._user_stopped_at: float | None = None

    def user_stopped(self, ts: float) -> None:
        self._user_stopped_at = ts

    def user_started(self) -> None:
        # Người dùng nói tiếp: mốc cũ không còn là "lúc ngừng nói".
        self._user_stopped_at = None

    def bot_started(self, ts: float) -> float | None:
        if self._user_stopped_at is None:
            return None
        latency = ts - self._user_stopped_at
        self._user_stopped_at = None
        return latency if latency >= 0 else None


def compute_latencies(records: Iterable[dict]) -> list[float]:
    """Latency từng lượt từ transcript JSONL.

    Ưu tiên bản ghi ``metric/latency`` mà observer đã tính; nếu file chỉ có các mốc ``event``
    thì tự ghép cặp lại.
    """
    records = list(records)
    metrics = [
        float(r["latency_s"])
        for r in records
        if r.get("role") == "metric" and r.get("event") == LATENCY
    ]
    if metrics:
        return metrics
    tracker = LatencyTracker()
    latencies: list[float] = []
    for r in sorted((r for r in records if r.get("role") == "event"), key=lambda r: r["ts"]):
        if r.get("event") == USER_STOPPED:
            tracker.user_stopped(float(r["ts"]))
        elif r.get("event") == BOT_STARTED:
            value = tracker.bot_started(float(r["ts"]))
            if value is not None:
                latencies.append(value)
    return latencies


def percentile(values: list[float], pct: float) -> float:
    """Percentile kiểu nearest-rank (p90 của 10 giá trị là giá trị lớn thứ 9)."""
    if not values:
        raise ValueError("Không có giá trị để tính percentile")
    ordered = sorted(values)
    rank = max(1, math.ceil(pct / 100 * len(ordered)))
    return ordered[rank - 1]


def summarize(latencies: list[float]) -> LatencySummary | None:
    if not latencies:
        return None
    return LatencySummary(
        count=len(latencies),
        mean=sum(latencies) / len(latencies),
        p50=percentile(latencies, 50),
        p90=percentile(latencies, 90),
        max=max(latencies),
    )


def make_latency_observer(write: Callable[..., None], clock: Callable[[], float] = time.time):
    """Tạo observer Pipecat. ``write(role, text, **extra)`` là ``TranscriptLogger.write``.

    Import Pipecat bên trong hàm để module này vẫn dùng được offline (CLI ``latency``).
    """
    from pipecat.frames.frames import (
        BotStartedSpeakingFrame,
        UserStartedSpeakingFrame,
        UserStoppedSpeakingFrame,
    )
    from pipecat.observers.base_observer import BaseObserver, FramePushed
    from pipecat.processors.frame_processor import FrameDirection

    class LatencyObserver(BaseObserver):
        def __init__(self) -> None:
            # Chỉ cần lần push đầu tiên: mốc thời gian là lúc frame xuất hiện.
            super().__init__(observe_every_push=False)
            self.tracker = LatencyTracker()
            # Phòng hờ: nếu vẫn nhận nhiều lần cùng một frame thì chỉ tính một lần.
            self._seen: set[int] = set()
            self.latencies: list[float] = []

        async def on_push_frame(self, data: FramePushed) -> None:
            frame = data.frame
            if not isinstance(
                frame, UserStartedSpeakingFrame | UserStoppedSpeakingFrame | BotStartedSpeakingFrame
            ):
                return
            # Frame speaking được phát cả upstream lẫn downstream (hai frame khác id):
            # chỉ tính bản downstream để mỗi mốc ghi đúng một lần.
            if data.direction != FrameDirection.DOWNSTREAM or frame.id in self._seen:
                return
            self._seen.add(frame.id)
            now = clock()
            if isinstance(frame, UserStartedSpeakingFrame):
                self.tracker.user_started()
            elif isinstance(frame, UserStoppedSpeakingFrame):
                self.tracker.user_stopped(now)
                write("event", USER_STOPPED, event=USER_STOPPED)
            else:
                write("event", BOT_STARTED, event=BOT_STARTED)
                latency = self.tracker.bot_started(now)
                if latency is not None:
                    self.latencies.append(latency)
                    write("metric", f"{latency:.3f}", event=LATENCY, latency_s=round(latency, 3))

    return LatencyObserver()
