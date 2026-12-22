"""E5: Rhythm & musicality metrics from Kokoro pred_dur and audio amplitude envelope.

Computes:
  - %V, ΔC, nPVI-V, nPVI-C (Ramus et al. 1999; Grabe & Low 2002)
  - Syllable-interval CV (coefficient of variation)
  - 4-5 Hz amplitude-envelope modulation peak sharpness (beat-strength proxy)
  - Light/heavy syllable alternation rate
"""
import numpy as np
from scipy.signal import butter, hilbert, sosfilt

VOWEL_CHARS = set("aeiou")
CONS_CHARS = set("pbtdkɡʧmnŋfvszʃhlrjw")


def compute_interval_metrics(phoneme_str: str, pred_dur: np.ndarray, fps: float = 40.0) -> dict:
    """Compute %V, ΔC (ms), nPVI-V, nPVI-C, and syllable-interval CV from Kokoro pred_dur.

    Kokoro's pred_dur has length len(phoneme_str) + 2 (BOS at index 0, EOS at index -1).
    Each frame is ~25ms (fps=40.0).
    """
    durs = pred_dur.astype(np.float64)
    if len(durs) == len(phoneme_str) + 2:
        durs = durs[1:-1]
    n = min(len(phoneme_str), len(durs))
    if n == 0:
        return {"pct_v": 0.0, "delta_c_ms": 0.0, "npvi_v": 0.0, "npvi_c": 0.0, "syll_cv": 0.0}

    v_intervals = []
    c_intervals = []
    syll_durs = []
    cur_type = None
    cur_dur = 0.0
    cur_syll = 0.0

    for i in range(n):
        ch = phoneme_str[i]
        d_ms = float(durs[i]) * (1000.0 / fps)
        if ch in VOWEL_CHARS:
            t = "V"
        elif ch in CONS_CHARS:
            t = "C"
        else:
            # Flush intervals at punctuation/space boundaries
            if cur_type == "V" and cur_dur > 0:
                v_intervals.append(cur_dur)
            elif cur_type == "C" and cur_dur > 0:
                c_intervals.append(cur_dur)
            cur_type = None
            cur_dur = 0.0
            if cur_syll > 0:
                syll_durs.append(cur_syll)
                cur_syll = 0.0
            continue

        cur_syll += d_ms
        if t == cur_type:
            cur_dur += d_ms
        else:
            if cur_type == "V" and cur_dur > 0:
                v_intervals.append(cur_dur)
                syll_durs.append(cur_syll - d_ms)
                cur_syll = d_ms
            elif cur_type == "C" and cur_dur > 0:
                c_intervals.append(cur_dur)
            cur_type = t
            cur_dur = d_ms

    if cur_type == "V" and cur_dur > 0:
        v_intervals.append(cur_dur)
    elif cur_type == "C" and cur_dur > 0:
        c_intervals.append(cur_dur)
    if cur_syll > 0:
        syll_durs.append(cur_syll)

    tot_v = sum(v_intervals)
    tot_c = sum(c_intervals)
    pct_v = 100.0 * tot_v / max(tot_v + tot_c, 1e-6)
    delta_c = float(np.std(c_intervals)) if len(c_intervals) >= 2 else 0.0

    def npvi(vals: list[float]) -> float:
        if len(vals) < 2:
            return 0.0
        terms = [abs(vals[k] - vals[k + 1]) / max((vals[k] + vals[k + 1]) / 2.0, 1e-6) for k in range(len(vals) - 1)]
        return float(100.0 * np.mean(terms))

    syll_cv = float(np.std(syll_durs) / max(np.mean(syll_durs), 1e-6)) if len(syll_durs) >= 2 else 0.0
    return {
        "pct_v": round(pct_v, 2),
        "delta_c_ms": round(delta_c, 2),
        "npvi_v": round(npvi(v_intervals), 2),
        "npvi_c": round(npvi(c_intervals), 2),
        "syll_cv": round(syll_cv, 4),
    }


def compute_beat_strength(audio_16k: np.ndarray, sr: int = 16000) -> dict:
    """Measure amplitude-envelope modulation spectrum sharpness near 3-6 Hz (beat-strength proxy)."""
    if len(audio_16k) < sr // 2:
        return {"mod_peak_hz": 0.0, "beat_strength": 0.0}
    # Rectify + lowpass at 20 Hz to get syllabic amplitude envelope, downsample to 100 Hz
    env = np.abs(hilbert(audio_16k.astype(np.float64)))
    sos = butter(4, 20.0, btype="lowpass", fs=sr, output="sos")
    env_lp = sosfilt(sos, env)
    step = sr // 100
    env_100 = env_lp[::step]
    env_100 = env_100 - np.mean(env_100)
    if np.std(env_100) < 1e-8:
        return {"mod_peak_hz": 0.0, "beat_strength": 0.0}

    spec = np.abs(np.fft.rfft(env_100 * np.hanning(len(env_100)))) ** 2
    freqs = np.fft.rfftfreq(len(env_100), d=0.01)

    band_2_10 = (freqs >= 2.0) & (freqs <= 10.0)
    band_3_6 = (freqs >= 3.0) & (freqs <= 6.0)
    if not np.any(band_3_6):
        return {"mod_peak_hz": 0.0, "beat_strength": 0.0}

    peak_idx_local = int(np.argmax(spec[band_3_6]))
    peak_hz = float(freqs[band_3_6][peak_idx_local])
    peak_power = float(spec[band_3_6][peak_idx_local])
    mean_bg = float(np.mean(spec[band_2_10])) + 1e-12
    # Sharpness = peak-to-mean ratio in the 2-10 Hz syllabic modulation band
    return {
        "mod_peak_hz": round(peak_hz, 2),
        "beat_strength": round(peak_power / mean_bg, 3),
    }


def light_heavy_alternation(syllables: list[str]) -> float:
    """Fraction of adjacent syllable pairs that alternate between light (open CV/V) and heavy (coda or VV)."""
    if len(syllables) < 2:
        return 0.0
    weights = []
    for s in syllables:
        v_cnt = sum(1 for ch in s if ch in VOWEL_CHARS)
        ends_coda = s[-1] in CONS_CHARS if s else False
        weights.append(1 if (ends_coda or v_cnt >= 2) else 0)
    alts = sum(1 for i in range(len(weights) - 1) if weights[i] != weights[i + 1])
    return round(alts / (len(weights) - 1), 4)
