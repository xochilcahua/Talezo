"""Fix E6: direct paired acoustic measurement of stressed vs unstressed syllables
(duration in ms from Kokoro pred_dur, RMS intensity in dB, and F0 in Hz via autocorrelation)
across all 6 senders x 3 fixed stress placements (initial, penultimate, final).
"""
from pathlib import Path
import json
import numpy as np
import pandas as pd
import torch
from huggingface_hub import hf_hub_download
from kokoro import KModel, KPipeline

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from audio_channel import SR_KOKORO
from g2p_mapper import VOWELS_5

LAB_DIR = Path(__file__).resolve().parent.parent
RESULTS_DIR = LAB_DIR / "eval_results"
E6_DIR = RESULTS_DIR / "e6"
KOKORO_REPO = "hexgrad/Kokoro-82M"
SENDERS = ["af_heart", "am_michael", "ef_dora", "ff_siwis", "if_sara", "jf_alpha"]
SEED = 42


def estimate_f0_hz(sig: np.ndarray, sr: int = SR_KOKORO, fmin: float = 75.0, fmax: float = 420.0) -> float:
    """Autocorrelation pitch tracker on a vowel segment (returns NaN if unvoiced/too short)."""
    if len(sig) < int(sr / fmin) * 2:
        return float("nan")
    x = sig.astype(np.float64)
    x = x - np.mean(x)
    energy = np.dot(x, x)
    if energy < 1e-8:
        return float("nan")
    # Windowed normalized autocorrelation via FFT
    n = 1 << int(np.ceil(np.log2(2 * len(x) - 1)))
    spec = np.fft.rfft(x, n=n)
    ac = np.fft.irfft(spec * np.conj(spec), n=n)[: len(x)]
    ac /= ac[0] + 1e-12
    lag_min = max(1, int(sr / fmax))
    lag_max = min(len(ac) - 1, int(sr / fmin))
    if lag_max <= lag_min:
        return float("nan")
    seg = ac[lag_min : lag_max + 1]
    peak_idx = int(np.argmax(seg))
    peak_val = float(seg[peak_idx])
    if peak_val < 0.25:
        return float("nan")
    lag = lag_min + peak_idx
    return float(sr / lag)


def apply_stress(sylls: list[str], mode: str) -> str:
    n = len(sylls)
    idx = 0 if mode == "initial" else (n - 1 if mode == "final" else max(0, n - 2))
    out = []
    for i, s in enumerate(sylls):
        if i == idx:
            pos = next((j for j, ch in enumerate(s) if ch in VOWELS_5), 0)
            out.append(s[:pos] + "ˈ" + s[pos:])
        else:
            out.append(s)
    return "".join(out)


def bootstrap_ci(arr: np.ndarray, n_boot: int = 2000, seed: int = 42) -> tuple[float, float]:
    rng = np.random.default_rng(seed)
    arr = arr[np.isfinite(arr)]
    if len(arr) == 0:
        return (float("nan"), float("nan"))
    means = [float(np.mean(rng.choice(arr, size=len(arr), replace=True))) for _ in range(n_boot)]
    return (float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5)))


def main() -> None:
    E6_DIR.mkdir(parents=True, exist_ok=True)
    # Use 30 3-syllable words (so initial, penultimate, final are all distinct!)
    rng = np.random.default_rng(SEED)
    onsets = ["p", "b", "t", "d", "k", "ɡ", "m", "n", "f", "s", "ʃ", "l", "r"]
    vowels = list(VOWELS_5)
    words = []
    for _ in range(30):
        sylls = [str(rng.choice(onsets)) + str(rng.choice(vowels)) for _ in range(3)]
        words.append(sylls)

    print("Loading Kokoro-82M on CPU for E6 paired acoustic stress measurement...")
    model = KModel(repo_id=KOKORO_REPO).to("cpu").eval()
    voice_packs = {}
    for v in SENDERS:
        vp = hf_hub_download(repo_id=KOKORO_REPO, filename=f"voices/{v}.pt")
        voice_packs[v] = torch.load(vp, weights_only=True, map_location="cpu")

    rows = []
    for mode in ["initial", "penultimate", "final"]:
        stress_idx = 0 if mode == "initial" else (2 if mode == "final" else 1)
        for v in SENDERS:
            pack = voice_packs[v]
            for wi, sylls in enumerate(words):
                # Render inside a 3-word carrier to avoid short-clip clipping artifacts
                target_ps = apply_stress(sylls, mode)
                carrier = f"pˈata, {target_ps}, kˈamo."
                torch.manual_seed(SEED)
                out = KPipeline.infer(model, carrier, pack, speed=1.0)
                audio = out.audio.detach().cpu().numpy().astype(np.float32)
                pred_dur = out.pred_dur.detach().cpu().numpy().astype(np.float64)
                # pred_dur has [BOS, *chars, EOS]; align character indices to audio samples
                # Map each char in carrier to sample span proportionally to pred_dur[1:-1]
                char_durs = pred_dur[1 : 1 + len(carrier)]
                if len(char_durs) != len(carrier) or np.sum(char_durs) <= 0:
                    continue
                total_samples = len(audio)
                scale = total_samples / float(np.sum(pred_dur))
                # Start offset includes BOS frame
                cum = np.concatenate([[pred_dur[0]], pred_dur[0] + np.cumsum(char_durs)]) * scale

                # Locate target_ps in carrier
                t_start = carrier.index(", ") + 2
                # Find the 3 vowel indices inside target_ps
                v_positions = [t_start + j for j, ch in enumerate(target_ps) if ch in VOWELS_5]
                if len(v_positions) != 3:
                    continue

                v_durs_ms = []
                v_rms_db = []
                v_f0_hz = []
                for pos in v_positions:
                    s0 = int(max(0, min(total_samples - 1, round(cum[pos]))))
                    s1 = int(max(s0 + 1, min(total_samples, round(cum[pos + 1]))))
                    dur_ms = (s1 - s0) / SR_KOKORO * 1000.0
                    seg = audio[s0:s1]
                    rms = float(np.sqrt(np.mean(seg ** 2) + 1e-12))
                    rms_db = 20.0 * np.log10(rms + 1e-12)
                    f0 = estimate_f0_hz(seg, SR_KOKORO)
                    v_durs_ms.append(dur_ms)
                    v_rms_db.append(rms_db)
                    v_f0_hz.append(f0)

                unstressed_idxs = [i for i in range(3) if i != stress_idx]
                st_dur = v_durs_ms[stress_idx]
                un_dur = float(np.mean([v_durs_ms[i] for i in unstressed_idxs]))
                st_db = v_rms_db[stress_idx]
                un_db = float(np.mean([v_rms_db[i] for i in unstressed_idxs]))
                st_f0 = v_f0_hz[stress_idx]
                un_f0_vals = [v_f0_hz[i] for i in unstressed_idxs if np.isfinite(v_f0_hz[i])]
                un_f0 = float(np.mean(un_f0_vals)) if un_f0_vals else float("nan")
                f0_diff_st = (
                    12.0 * np.log2(st_f0 / un_f0)
                    if (np.isfinite(st_f0) and np.isfinite(un_f0) and st_f0 > 0 and un_f0 > 0)
                    else float("nan")
                )

                rows.append(
                    {
                        "stress_mode": mode,
                        "sender": v,
                        "word_idx": wi,
                        "st_dur_ms": round(st_dur, 2),
                        "un_dur_ms": round(un_dur, 2),
                        "delta_dur_ms": round(st_dur - un_dur, 2),
                        "dur_ratio": round(st_dur / max(un_dur, 1.0), 3),
                        "st_rms_db": round(st_db, 2),
                        "un_rms_db": round(un_db, 2),
                        "delta_rms_db": round(st_db - un_db, 2),
                        "st_f0_hz": round(st_f0, 1) if np.isfinite(st_f0) else np.nan,
                        "un_f0_hz": round(un_f0, 1) if np.isfinite(un_f0) else np.nan,
                        "delta_f0_hz": round(st_f0 - un_f0, 1) if (np.isfinite(st_f0) and np.isfinite(un_f0)) else np.nan,
                        "delta_f0_semitones": round(f0_diff_st, 2) if np.isfinite(f0_diff_st) else np.nan,
                    }
                )

    df = pd.DataFrame(rows)
    df.to_csv(E6_DIR / "e6_acoustic_paired_raw.csv", index=False)

    summary_rows = []
    for mode, grp in df.groupby("stress_mode"):
        d_lo, d_hi = bootstrap_ci(grp["delta_dur_ms"].to_numpy())
        db_lo, db_hi = bootstrap_ci(grp["delta_rms_db"].to_numpy())
        f0_lo, f0_hi = bootstrap_ci(grp["delta_f0_semitones"].to_numpy())
        summary_rows.append(
            {
                "stress_mode": mode,
                "n_obs": len(grp),
                "mean_delta_dur_ms": round(float(grp["delta_dur_ms"].mean()), 2),
                "dur_ci_95": f"[{d_lo:+.1f}, {d_hi:+.1f}]",
                "mean_dur_ratio": round(float(grp["dur_ratio"].mean()), 3),
                "mean_delta_rms_db": round(float(grp["delta_rms_db"].mean()), 2),
                "rms_ci_95": f"[{db_lo:+.2f}, {db_hi:+.2f}]",
                "mean_delta_f0_st": round(float(grp["delta_f0_semitones"].dropna().mean()), 2),
                "f0_st_ci_95": f"[{f0_lo:+.2f}, {f0_hi:+.2f}]",
                "mean_delta_f0_hz": round(float(grp["delta_f0_hz"].dropna().mean()), 1),
            }
        )
    sum_df = pd.DataFrame(summary_rows)
    sum_df.to_csv(E6_DIR / "e6_acoustic_summary_by_mode.csv", index=False)

    by_sender_rows = []
    for (mode, sender), grp in df.groupby(["stress_mode", "sender"]):
        by_sender_rows.append(
            {
                "stress_mode": mode,
                "sender": sender,
                "delta_dur_ms": round(float(grp["delta_dur_ms"].mean()), 1),
                "delta_rms_db": round(float(grp["delta_rms_db"].mean()), 2),
                "delta_f0_st": round(float(grp["delta_f0_semitones"].dropna().mean()), 2),
            }
        )
    by_sender_df = pd.DataFrame(by_sender_rows)
    by_sender_df.to_csv(E6_DIR / "e6_acoustic_by_sender.csv", index=False)

    print("\n=== E6 PAIRED ACOUSTIC STRESS DIFFERENCES (Stressed - Unstressed) ===")
    print(sum_df.to_string(index=False))
    print("\n=== BY SENDER (final stress) ===")
    print(by_sender_df[by_sender_df["stress_mode"] == "final"].to_string(index=False))


if __name__ == "__main__":
    main()
