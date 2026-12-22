"""Within-position E6 check: compare syllable k when stressed vs the EXACT SAME
syllable k when unstressed (removing positional/final-syllable declination confound).
"""
from pathlib import Path
import numpy as np
import pandas as pd
import torch
from huggingface_hub import hf_hub_download
from kokoro import KModel, KPipeline
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from audio_channel import SR_KOKORO
from g2p_mapper import VOWELS_5
from run_e6_acoustics import apply_stress, estimate_f0_hz, bootstrap_ci, SENDERS, KOKORO_REPO, SEED

E6_DIR = Path(__file__).resolve().parent.parent / "eval_results" / "e6"


def main() -> None:
    rng = np.random.default_rng(SEED)
    onsets = ["p", "b", "t", "d", "k", "ɡ", "m", "n", "f", "s", "ʃ", "l", "r"]
    vowels = list(VOWELS_5)
    words = [[str(rng.choice(onsets)) + str(rng.choice(vowels)) for _ in range(3)] for _ in range(30)]

    model = KModel(repo_id=KOKORO_REPO).to("cpu").eval()
    voice_packs = {v: torch.load(hf_hub_download(KOKORO_REPO, f"voices/{v}.pt"), weights_only=True, map_location="cpu") for v in SENDERS}

    # Measure all 3 vowel positions for each (sender, word, stress_mode)
    meas = {}  # (sender, wi, mode) -> list of 3 dicts
    for v in SENDERS:
        pack = voice_packs[v]
        for wi, sylls in enumerate(words):
            for mode in ["initial", "penultimate", "final"]:
                target_ps = apply_stress(sylls, mode)
                carrier = f"pˈata, {target_ps}, kˈamo."
                torch.manual_seed(SEED)
                out = KPipeline.infer(model, carrier, pack, speed=1.0)
                audio = out.audio.detach().cpu().numpy().astype(np.float32)
                pred_dur = out.pred_dur.detach().cpu().numpy().astype(np.float64)
                char_durs = pred_dur[1 : 1 + len(carrier)]
                if len(char_durs) != len(carrier) or np.sum(pred_dur) <= 0:
                    continue
                scale = len(audio) / float(np.sum(pred_dur))
                cum = np.concatenate([[pred_dur[0]], pred_dur[0] + np.cumsum(char_durs)]) * scale
                t_start = carrier.index(", ") + 2
                v_pos = [t_start + j for j, ch in enumerate(target_ps) if ch in VOWELS_5]
                if len(v_pos) != 3:
                    continue
                m_list = []
                for pos in v_pos:
                    s0 = int(max(0, min(len(audio) - 1, round(cum[pos]))))
                    s1 = int(max(s0 + 1, min(len(audio), round(cum[pos + 1]))))
                    seg = audio[s0:s1]
                    dur_ms = (s1 - s0) / SR_KOKORO * 1000.0
                    rms_db = 20.0 * np.log10(float(np.sqrt(np.mean(seg ** 2) + 1e-12)) + 1e-12)
                    f0 = estimate_f0_hz(seg, SR_KOKORO)
                    m_list.append((dur_ms, rms_db, f0))
                meas[(v, wi, mode)] = m_list

    # Within-position contrast: for position k (0=initial, 1=penultimate, 2=final),
    # compare its value when stressed vs mean of its value in the other 2 modes when unstressed!
    modes = ["initial", "penultimate", "final"]
    rows = []
    for k, mode in enumerate(modes):
        other_modes = [m for m in modes if m != mode]
        for v in SENDERS:
            for wi in range(30):
                if (v, wi, mode) not in meas or any((v, wi, om) not in meas for om in other_modes):
                    continue
                st_d, st_db, st_f0 = meas[(v, wi, mode)][k]
                un_d = float(np.mean([meas[(v, wi, om)][k][0] for om in other_modes]))
                un_db = float(np.mean([meas[(v, wi, om)][k][1] for om in other_modes]))
                un_f0s = [meas[(v, wi, om)][k][2] for om in other_modes if np.isfinite(meas[(v, wi, om)][k][2])]
                un_f0 = float(np.mean(un_f0s)) if un_f0s else float("nan")
                f0_st = 12.0 * np.log2(st_f0 / un_f0) if (np.isfinite(st_f0) and np.isfinite(un_f0) and st_f0 > 0 and un_f0 > 0) else float("nan")
                rows.append({
                    "position": mode, "sender": v, "word_idx": wi,
                    "delta_dur_ms": st_d - un_d, "delta_rms_db": st_db - un_db, "delta_f0_st": f0_st,
                })

    df = pd.DataFrame(rows)
    out_rows = []
    for pos, grp in df.groupby("position"):
        d_lo, d_hi = bootstrap_ci(grp["delta_dur_ms"].to_numpy())
        db_lo, db_hi = bootstrap_ci(grp["delta_rms_db"].to_numpy())
        f0_lo, f0_hi = bootstrap_ci(grp["delta_f0_st"].to_numpy())
        out_rows.append({
            "position": pos,
            "n_obs": len(grp),
            "within_pos_delta_dur_ms": round(float(grp["delta_dur_ms"].mean()), 2),
            "dur_ci_95": f"[{d_lo:+.1f}, {d_hi:+.1f}]",
            "within_pos_delta_rms_db": round(float(grp["delta_rms_db"].mean()), 2),
            "rms_ci_95": f"[{db_lo:+.2f}, {db_hi:+.2f}]",
            "within_pos_delta_f0_st": round(float(grp["delta_f0_st"].dropna().mean()), 2),
            "f0_st_ci_95": f"[{f0_lo:+.2f}, {f0_hi:+.2f}]",
        })
    out_df = pd.DataFrame(out_rows)
    out_df.to_csv(E6_DIR / "e6_within_position_stress_effect.csv", index=False)
    print("\n=== E6 WITHIN-POSITION STRESS EFFECT (Same Syllable Stressed - Unstressed) ===")
    print(out_df.to_string(index=False))


if __name__ == "__main__":
    main()
