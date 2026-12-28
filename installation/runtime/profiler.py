"""Lightweight per-turn hardware and latency profiler for gallery hardware sizing (RTX 4060 Ti 16GB)."""
from __future__ import annotations

import json
import os
import resource
import subprocess
import sys
from pathlib import Path
from typing import Any

# Leave ~1 GB headroom for display/driver/OS on a 16 GB RTX 4060 Ti.
RTX_4060TI_16GB_LIMIT_MB = 15360.0


def _sample_ram_rss_mb() -> float:
    """Return current process peak RSS in MB using stdlib (macOS bytes vs Linux KB)."""
    try:
        import psutil  # type: ignore
        return round(psutil.Process(os.getpid()).memory_info().rss / (1024.0 * 1024.0), 2)
    except Exception:
        usage = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        if sys.platform == "darwin":
            return round(usage / (1024.0 * 1024.0), 2)
        return round(usage / 1024.0, 2)


def _sample_vram_mb() -> tuple[float | None, float | None, float | None]:
    """Return (allocated_mb, reserved_mb, peak_mb) via torch.cuda or nvidia-smi fallback."""
    try:
        import torch  # type: ignore
        if torch.cuda.is_available():
            alloc = torch.cuda.memory_allocated() / (1024.0 * 1024.0)
            res = torch.cuda.memory_reserved() / (1024.0 * 1024.0)
            peak = torch.cuda.max_memory_allocated() / (1024.0 * 1024.0)
            return round(alloc, 2), round(res, 2), round(peak, 2)
    except Exception:
        pass
    try:
        out = subprocess.check_output(
            ["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
            stderr=subprocess.DEVNULL,
            text=True,
            timeout=2.0,
        ).strip()
        if out:
            used = float(out.splitlines()[0].strip())
            return round(used, 2), round(used, 2), round(used, 2)
    except Exception:
        pass
    return None, None, None


class HardwareProfiler:
    """Tracks per-turn GPU VRAM, System RAM, inference/arbiter/TTS latencies, and lead buffer headroom."""

    def __init__(
        self,
        vram_limit_mb: float = RTX_4060TI_16GB_LIMIT_MB,
        log_path: str | Path | None = None,
    ):
        self.vram_limit_mb = vram_limit_mb
        self.log_path = Path(log_path) if log_path is not None else None
        self.records: list[dict[str, Any]] = []
        self._peak_vram_mb: float = 0.0
        self._vram_measured: bool = False
        if self.log_path is not None and self.log_path.exists():
            for line in self.log_path.read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                rec = json.loads(line)
                self.records.append(rec)
                peak = rec.get("vram_peak_mb") or rec.get("vram_allocated_mb")
                if peak is not None:
                    self._vram_measured = True
                    self._peak_vram_mb = max(self._peak_vram_mb, float(peak))

    def record_turn(
        self,
        *,
        turn: int,
        speaker: str,
        prompt_ms: float,
        decode_ms: float,
        completion_tokens: int,
        arbiter_ms: float,
        tts_ms: float,
        lead_buffer_s: float,
        vram_override_mb: tuple[float | None, float | None, float | None] | None = None,
    ) -> dict[str, Any]:
        alloc_mb, res_mb, peak_mb = vram_override_mb if vram_override_mb is not None else _sample_vram_mb()
        if peak_mb is not None:
            self._vram_measured = True
            self._peak_vram_mb = max(self._peak_vram_mb, peak_mb)
        elif alloc_mb is not None:
            self._vram_measured = True
            self._peak_vram_mb = max(self._peak_vram_mb, alloc_mb)

        tps = round(completion_tokens / (decode_ms / 1000.0), 2) if decode_ms > 0 and completion_tokens > 0 else 0.0
        entry = {
            "turn": turn,
            "speaker": speaker,
            "prompt_ms": round(prompt_ms, 2),
            "decode_ms": round(decode_ms, 2),
            "tokens_per_sec": tps,
            "arbiter_ms": round(arbiter_ms, 2),
            "tts_ms": round(tts_ms, 2),
            "lead_buffer_s": round(lead_buffer_s, 3),
            "vram_allocated_mb": alloc_mb,
            "vram_reserved_mb": res_mb,
            "vram_peak_mb": peak_mb,
            "ram_rss_mb": _sample_ram_rss_mb(),
        }
        self.records.append(entry)
        if self.log_path is not None:
            self.log_path.parent.mkdir(parents=True, exist_ok=True)
            with self.log_path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
                fh.flush()
        return entry

    def summary(self) -> dict[str, Any]:
        """Return aggregate hardware and latency summary including RTX 4060 Ti 16GB fit check."""
        n = len(self.records)
        if n == 0:
            return {
                "turns_profiled": 0,
                "vram_measured": self._vram_measured,
                "vram_peak_mb": None,
                "ram_rss_peak_mb": _sample_ram_rss_mb(),
                "avg_prompt_ms": 0.0,
                "avg_decode_ms": 0.0,
                "avg_tokens_per_sec": 0.0,
                "avg_arbiter_ms": 0.0,
                "avg_tts_ms": 0.0,
                "min_lead_buffer_s": 0.0,
                "rtx_4060ti_16gb_fit": True,
            }

        def _avg(key: str) -> float:
            return round(sum(r[key] for r in self.records) / n, 2)

        peak_vram = round(self._peak_vram_mb, 2) if self._vram_measured else None
        fits_4060ti = (peak_vram <= self.vram_limit_mb) if peak_vram is not None else True
        return {
            "turns_profiled": n,
            "vram_measured": self._vram_measured,
            "vram_peak_mb": peak_vram,
            "ram_rss_peak_mb": round(max(r["ram_rss_mb"] for r in self.records), 2),
            "avg_prompt_ms": _avg("prompt_ms"),
            "avg_decode_ms": _avg("decode_ms"),
            "avg_tokens_per_sec": _avg("tokens_per_sec"),
            "avg_arbiter_ms": _avg("arbiter_ms"),
            "avg_tts_ms": _avg("tts_ms"),
            "min_lead_buffer_s": round(min(r["lead_buffer_s"] for r in self.records), 3),
            "rtx_4060ti_16gb_fit": fits_4060ti,
        }

    def save_json(self, path: str | Path) -> Path:
        dest = Path(path)
        dest.parent.mkdir(parents=True, exist_ok=True)
        payload = {"summary": self.summary(), "turns": self.records}
        dest.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        return dest
