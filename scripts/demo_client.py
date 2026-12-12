"""Client WebRTC tự động để quay video demo với agent THẬT đang chạy (`voice-agent run`).

Giọng người hỏi do Piper tổng hợp, được phát vào agent qua đúng đường WebRTC mà trình duyệt
dùng (`POST /api/offer`). Tiếng bot nhận về qua track audio. Script ghi lại hai track
(`user.wav`, `bot.wav`) cùng mốc thời gian (`timeline.json`) để dựng video bằng ffmpeg.

    voice-agent run                     # cửa sổ 1
    python scripts/demo_client.py out/  # cửa sổ 2
"""

from __future__ import annotations

import asyncio
import fractions
import io
import json
import sys
import time
import wave
from pathlib import Path

import aiohttp
import numpy as np
from aiortc import MediaStreamTrack, RTCPeerConnection, RTCSessionDescription
from av import AudioFrame
from piper import PiperVoice

PIPER_DIR = Path.home() / ".cache" / "pipecat" / "piper"
VOICE = "vi_VN-vais1000-medium"
SR = 48000
FRAME = 960  # 20 ms
SERVER = "http://localhost:7860"

SCRIPT = [
    ("answer", "Hạn chót nộp lab là mấy giờ?"),
    ("refuse", "Giá vàng hôm nay bao nhiêu?"),
    ("long", "Tiêu chí chấm điểm lab gồm mấy phần?"),
    ("barge", "Khoan đã, bonus tối đa được cộng mấy điểm?"),
]


def synth(voice: PiperVoice, text: str) -> np.ndarray:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        voice.synthesize_wav(text, w)
    buf.seek(0)
    with wave.open(buf) as w:
        rate = w.getframerate()
        pcm = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32)
    idx = np.arange(0, len(pcm), rate / SR)
    return np.interp(idx, np.arange(len(pcm)), pcm).astype(np.int16)


class MicTrack(MediaStreamTrack):
    """Track micro giả: phát im lặng, hoặc clip đã xếp hàng."""

    kind = "audio"

    def __init__(self, t0: float):
        super().__init__()
        self.t0 = t0
        self.queue: list[np.ndarray] = []
        self.pts = 0
        self.record: list[np.ndarray] = []

    def play(self, clip: np.ndarray) -> None:
        self.queue.append(clip.copy())

    async def recv(self) -> AudioFrame:
        target = self.t0 + self.pts / SR
        delay = target - time.perf_counter()
        if delay > 0:
            await asyncio.sleep(delay)
        chunk = np.zeros(FRAME, dtype=np.int16)
        if self.queue:
            clip = self.queue[0]
            n = min(FRAME, len(clip))
            chunk[:n] = clip[:n]
            self.queue[0] = clip[n:]
            if len(self.queue[0]) == 0:
                self.queue.pop(0)
        self.record.append(chunk)
        frame = AudioFrame.from_ndarray(chunk.reshape(1, -1), format="s16", layout="mono")
        frame.sample_rate = SR
        frame.pts = self.pts
        frame.time_base = fractions.Fraction(1, SR)
        self.pts += FRAME
        return frame

    @property
    def busy(self) -> bool:
        return bool(self.queue)


class BotRecorder:
    def __init__(self, t0: float):
        self.t0 = t0
        self.buf = np.zeros(SR * 300, dtype=np.int16)
        self.last_voice = 0.0
        self.speaking_since: float | None = None

    async def run(self, track) -> None:
        while True:
            try:
                frame = await track.recv()
            except Exception:
                return
            arr = frame.to_ndarray()
            if frame.format.name != "s16":
                arr = (arr * 32767).astype(np.int16)
            ch = len(frame.layout.channels)
            mono = arr.reshape(-1, ch).mean(axis=1) if ch > 1 else arr.reshape(-1)
            if frame.sample_rate != SR:
                idx = np.arange(0, len(mono), frame.sample_rate / SR)
                mono = np.interp(idx, np.arange(len(mono)), mono)
            mono = mono.astype(np.int16)
            now = time.perf_counter() - self.t0
            start = int((now - len(mono) / SR) * SR)
            if start >= 0 and start + len(mono) < len(self.buf):
                self.buf[start : start + len(mono)] = mono
            if np.sqrt(np.mean(mono.astype(np.float32) ** 2)) > 300:
                if self.speaking_since is None:
                    self.speaking_since = now
                self.last_voice = now
            elif now - self.last_voice > 0.4:
                self.speaking_since = None

    def now(self) -> float:
        return time.perf_counter() - self.t0

    async def wait_silent(self, quiet: float = 1.5, timeout: float = 40) -> None:
        end = self.now() + timeout
        while self.now() < end:
            if self.last_voice > 0 and self.now() - self.last_voice > quiet:
                return
            await asyncio.sleep(0.1)

    async def wait_speaking_for(self, secs: float, timeout: float = 20) -> None:
        end = self.now() + timeout
        while self.now() < end:
            if self.speaking_since is not None and self.now() - self.speaking_since > secs:
                return
            await asyncio.sleep(0.05)


async def main(out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    voice = PiperVoice.load(PIPER_DIR / f"{VOICE}.onnx")
    clips = {tag: synth(voice, text) for tag, text in SCRIPT}

    t0 = time.perf_counter() + 0.5
    mic = MicTrack(t0)
    bot = BotRecorder(t0)
    timeline: list[dict] = []

    pc = RTCPeerConnection()
    pc.addTrack(mic)
    dc = pc.createDataChannel("chat")
    tasks: list[asyncio.Task] = []

    @pc.on("track")
    def on_track(track):
        if track.kind == "audio":
            tasks.append(asyncio.create_task(bot.run(track)))

    await pc.setLocalDescription(await pc.createOffer())
    async with aiohttp.ClientSession() as http:
        resp = await http.post(
            f"{SERVER}/api/offer",
            json={"sdp": pc.localDescription.sdp, "type": pc.localDescription.type},
        )
        answer = await resp.json()
    await pc.setRemoteDescription(RTCSessionDescription(sdp=answer["sdp"], type=answer["type"]))

    while dc.readyState != "open":
        await asyncio.sleep(0.05)
    dc.send(
        json.dumps(
            {
                "label": "rtvi-ai",
                "type": "client-ready",
                "id": "demo-1",
                "data": {"version": "1.0.0", "about": {"library": "demo_client.py"}},
            }
        )
    )

    async def ping():
        while True:
            dc.send(f"ping: {time.time()}")
            await asyncio.sleep(1)

    tasks.append(asyncio.create_task(ping()))

    def say(tag: str) -> None:
        text = dict(SCRIPT)[tag]
        timeline.append({"tag": tag, "text": text, "start": bot.now(), "dur": len(clips[tag]) / SR})
        print(f"{bot.now():6.1f}s  USER: {text}", flush=True)
        mic.play(clips[tag])

    await bot.wait_speaking_for(0.3, timeout=20)  # lời chào
    await bot.wait_silent(1.5)
    for tag in ("answer", "refuse"):
        say(tag)
        await bot.wait_speaking_for(0.3, timeout=20)
        await bot.wait_silent(1.8)
    say("long")
    await bot.wait_speaking_for(4.0, timeout=25)
    say("barge")
    await asyncio.sleep(len(clips["barge"]) / SR + 0.3)
    bot.speaking_since = None
    await bot.wait_speaking_for(0.3, timeout=20)  # câu trả lời cho câu ngắt lời
    await bot.wait_silent(2.0)
    await asyncio.sleep(1.0)
    end = bot.now()

    for t in tasks:
        t.cancel()
    await pc.close()

    def write(path: Path, data: np.ndarray) -> None:
        with wave.open(str(path), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(SR)
            w.writeframes(data.tobytes())

    user = np.concatenate(mic.record)[: int(end * SR) + int(0.5 * SR)]
    write(out / "user.wav", user)
    write(out / "bot.wav", bot.buf[: int(end * SR)])
    (out / "timeline.json").write_text(
        json.dumps({"end": end, "events": timeline}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"done {end:.1f}s → {out}")


if __name__ == "__main__":
    asyncio.run(main(Path(sys.argv[1] if len(sys.argv) > 1 else "demo-out")))
