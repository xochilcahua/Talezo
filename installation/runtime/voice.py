"""Voice synthesis (Kokoro ONNX / Silent) and multi-channel speaker output via sounddevice."""
from __future__ import annotations

import functools
import hashlib
import os
from pathlib import Path
from typing import Any

from . import language

SAMPLE_RATE = 24000
MAX_STANDARD_WAV_BYTES = 4_000_000_000


class VoiceEngine:
    """Base interface for per-sculpture TTS synthesis."""

    def speak(
        self,
        output_path: Path,
        sculpture: dict[str, Any],
        text: str,
        max_words: int | None = None,
    ) -> dict[str, Any]:
        raise NotImplementedError


class SilentVoice(VoiceEngine):
    """Estimates audio duration without synthesizing WAV files (for accelerated runs and tests)."""

    def speak(
        self,
        output_path: Path,
        sculpture: dict[str, Any],
        text: str,
        max_words: int | None = None,
    ) -> dict[str, Any]:
        spoken = text if max_words is None else " ".join(text.split()[:max_words])
        return {
            "file": None,
            "duration": round(language.estimated_duration(spoken, sculpture["speed"]), 3),
        }


class KokoroVoice(VoiceEngine):
    """Offline Kokoro ONNX synthesizer using direct Talezo IPA phonemes."""

    def __init__(self, models_dir: str | Path):
        self.models_dir = Path(models_dir)

    @functools.cached_property
    def engine(self) -> Any:
        from kokoro_onnx import Kokoro  # type: ignore
        return Kokoro(
            str(self.models_dir / "kokoro-v1.0.int8.onnx"),
            str(self.models_dir / "voices-v1.0.bin"),
        )

    def speak(
        self,
        output_path: Path,
        sculpture: dict[str, Any],
        text: str,
        max_words: int | None = None,
    ) -> dict[str, Any]:
        import numpy as np  # type: ignore
        import soundfile as sf  # type: ignore

        ipa = language.phonemes(text, max_words)
        audio, rate = self.engine.create(
            ipa,
            voice=sculpture["voice"],
            speed=sculpture["speed"],
            lang="es",
            is_phonemes=True,
        )
        if (
            rate != SAMPLE_RATE
            or len(audio) < SAMPLE_RATE // 20
            or not np.isfinite(audio).all()
            or float(np.abs(audio).max()) < 0.005
        ):
            raise ValueError("Kokoro synthesis produced unusable audio")
        if max_words is not None:
            # Clean 20 ms fade-out on True Cut-Off so speakers never click
            fade = min(len(audio), int(0.02 * SAMPLE_RATE))
            audio = audio.copy()
            audio[-fade:] *= np.linspace(1.0, 0.0, fade)

        output_path.parent.mkdir(parents=True, exist_ok=True)
        tmp = output_path.with_suffix(".tmp")
        sf.write(tmp, audio, SAMPLE_RATE, format="WAV", subtype="PCM_16")
        os.replace(tmp, output_path)
        return {
            "file": output_path.name,
            "sha256": hashlib.sha256(output_path.read_bytes()).hexdigest(),
            "duration": round(len(audio) / SAMPLE_RATE, 3),
        }


class MultiChannelSpeakerOutput:
    """Multi-channel audio interface (e.g. USB 7.1): routes each sculpture to its own physical speaker."""

    def __init__(self, device: int | str | None = None, channels: int = 6):
        import sounddevice  # type: ignore

        self.channels = channels
        self.stream = sounddevice.OutputStream(
            samplerate=SAMPLE_RATE,
            device=device,
            channels=channels,
            dtype="float32",
        )
        self.stream.start()

    def play(self, wav_path: Path, channel: int) -> None:
        import numpy as np  # type: ignore
        import soundfile as sf  # type: ignore

        audio, _ = sf.read(wav_path, dtype="float32")
        frame = np.zeros((len(audio), self.channels), dtype="float32")
        frame[:, channel - 1] = audio
        self.stream.write(frame)

    def close(self) -> None:
        self.stream.stop()
        self.stream.close()


class SilentSpeakerOutput:
    """No-op speaker output for headless or browser-only playback."""

    def play(self, wav_path: Path, channel: int) -> None:
        pass

    def close(self) -> None:
        pass


def export_multitrack_wav(
    state: Any,
    session_dir: str | Path,
    dest_path: str | Path,
    start_s: float = 0.0,
    end_s: float | None = None,
) -> Path:
    """Export a session window as a multi-channel WAV/RF64 stem aligned to gallery wall-clock time."""
    import numpy as np  # type: ignore
    import soundfile as sf  # type: ignore

    session_root = Path(session_dir)
    dest = Path(dest_path)
    channels = {f["name"]: f["channel"] for f in state.config["sculptures"]}
    end_s = state.frontier_s if end_s is None else end_s
    turns = [
        t for t in state.turns
        if t.get("audio") and t["t"] < end_s and t["t"] + t["duration"] > start_s
    ]
    width = max(channels.values())
    block = 60 * SAMPLE_RATE
    first_sample, last_sample = int(start_s * SAMPLE_RATE), int(end_s * SAMPLE_RATE)
    fmt = "RF64" if (last_sample - first_sample) * width * 2 > MAX_STANDARD_WAV_BYTES else "WAV"

    with sf.SoundFile(dest, "w", SAMPLE_RATE, width, subtype="PCM_16", format=fmt) as out_file:
        for pos in range(first_sample, last_sample, block):
            limit = min(last_sample, pos + block)
            mix = np.zeros((limit - pos, width), dtype="float32")
            for turn in turns:
                t_start = int(turn["t"] * SAMPLE_RATE)
                if t_start >= limit or t_start + int((turn["duration"] + 1.0) * SAMPLE_RATE) <= pos:
                    continue
                audio, _ = sf.read(session_root / "voices" / turn["audio"]["file"], dtype="float32")
                x, y = max(pos, t_start), min(limit, t_start + len(audio))
                if y > x:
                    mix[x - pos:y - pos, channels[turn["sculpture"]] - 1] += audio[x - t_start:y - t_start]
            out_file.write(mix)
    return dest
