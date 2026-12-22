"""Deterministic on-the-fly room acoustics + speaker/mic bandpass + noise degradation."""
import hashlib
import numpy as np
from scipy.signal import butter, fftconvolve, resample_poly, sosfilt

SR_KOKORO = 24000
SR_ASR = 16000


def resample_to_16k(audio_24k: np.ndarray) -> np.ndarray:
    if len(audio_24k) == 0:
        return np.zeros(0, dtype=np.float32)
    return resample_poly(audio_24k.astype(np.float32), 2, 3).astype(np.float32)


def _deterministic_seed(key: str, base_seed: int = 42) -> int:
    h = hashlib.sha256(f"{base_seed}:{key}".encode("utf-8")).digest()
    return int.from_bytes(h[:4], "little")


def _synthetic_room_ir(sr: int = SR_ASR, rt60: float = 0.35, rng: np.random.Generator | None = None) -> np.ndarray:
    """Synthetic room impulse response: direct + early reflections + exponential diffuse tail."""
    if rng is None:
        rng = np.random.default_rng(42)
    ir_len = int(rt60 * sr)
    t = np.arange(ir_len, dtype=np.float64) / sr
    decay = np.exp(-6.907755 * t / rt60)  # -60 dB at rt60
    ir = rng.standard_normal(ir_len) * decay * 0.18
    # Direct path
    ir[0] = 1.0
    # Early reflections (8ms, 15ms, 23ms, 34ms)
    for ms, amp in [(8, 0.38), (15, 0.27), (23, 0.19), (34, 0.13)]:
        idx = int(ms * sr / 1000)
        if idx < ir_len:
            ir[idx] += amp
    # Normalize unit energy
    norm = np.sqrt(np.sum(ir ** 2))
    return (ir / max(norm, 1e-8)).astype(np.float32)


def _pink_noise(n: int, rng: np.random.Generator) -> np.ndarray:
    """Generate 1/f pink-shaped noise (closer to room/babble noise than white noise)."""
    white = rng.standard_normal(n)
    freqs = np.fft.rfftfreq(n, d=1.0 / SR_ASR)
    spec = np.fft.rfft(white)
    scale = 1.0 / np.maximum(freqs, 20.0) ** 0.5
    scale[0] = 0.0
    pink = np.fft.irfft(spec * scale, n=n)
    return pink.astype(np.float32)


def apply_channel(audio_16k: np.ndarray, condition: str, clip_key: str, base_seed: int = 42) -> np.ndarray:
    """Apply pre-registered channel condition deterministically.

    Conditions:
      - 'clean': untouched 16 kHz audio
      - 'room_20db': RT60=0.35s IR + 300-3400Hz bandpass + 20 dB SNR pink noise
      - 'room_10db': RT60=0.35s IR + 300-3400Hz bandpass + 10 dB SNR pink noise
      - 'room_5db':  RT60=0.35s IR + 300-3400Hz bandpass + 5 dB SNR pink noise
    """
    if condition == "clean" or len(audio_16k) == 0:
        return audio_16k.astype(np.float32)

    snr_map = {"room_20db": 20.0, "room_10db": 10.0, "room_5db": 5.0}
    if condition not in snr_map:
        raise ValueError(f"Unknown channel condition: {condition}")
    snr_db = snr_map[condition]

    rng = np.random.default_rng(_deterministic_seed(f"{clip_key}:{condition}", base_seed))

    # 1. Room reverberation
    ir = _synthetic_room_ir(SR_ASR, rt60=0.35, rng=rng)
    rev = fftconvolve(audio_16k.astype(np.float64), ir.astype(np.float64), mode="full")[: len(audio_16k)]

    # 2. Cheap speaker/mic 300-3400 Hz bandpass
    sos = butter(4, [300.0, 3400.0], btype="bandpass", fs=SR_ASR, output="sos")
    band = sosfilt(sos, rev)

    # 3. Additive pink noise at target SNR relative to active speech frames
    frame_len = int(0.02 * SR_ASR)
    n_frames = max(1, len(band) // frame_len)
    frames = band[: n_frames * frame_len].reshape(n_frames, frame_len)
    frame_rms = np.sqrt(np.mean(frames ** 2, axis=1))
    active = frame_rms[frame_rms > np.percentile(frame_rms, 30)]
    sig_rms = float(np.sqrt(np.mean(active ** 2))) if len(active) > 0 else float(np.sqrt(np.mean(band ** 2)))
    sig_rms = max(sig_rms, 1e-6)

    noise = _pink_noise(len(band), rng)
    noise_rms = float(np.sqrt(np.mean(noise ** 2)))
    target_noise_rms = sig_rms / (10.0 ** (snr_db / 20.0))
    degraded = band + noise * (target_noise_rms / max(noise_rms, 1e-8))

    # Peak-safe normalization (avoid clipping while preserving dynamics)
    peak = float(np.max(np.abs(degraded)))
    if peak > 0.95:
        degraded = degraded * (0.95 / peak)
    return degraded.astype(np.float32)
