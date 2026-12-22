"""Re-run E6 on the locked 500-word 3-syllable C_V_none lexicon (lexicon_500.csv).
Measures paired duration (ms), RMS intensity (dB), and F0 (semitones & Hz)
for initial (syll 1), medial (syll 2), and final (syll 3) stress across all 6 senders
on 40 locked words (240 observations per placement), reporting both raw differences,
bootstrap 95% CIs, and paired Cohen's d effect sizes (both whole-word and within-position).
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
from run_e6_acoustics import estimate_f0_hz, bootstrap_ci, SENDERS, KOKORO_REPO, SEED

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
E6_DIR = ROOT_DIR / "audition_lab" / "eval_results" / "e6"


def cohens_d_paired(diffs: np.ndarray) -> float:
    x = diffs[np.isfinite(diffs)]
    if len(x) < 2:
        return float("nan")
    sd = float(np.std(x, ddof=1))
    return float(np.mean(x) / sd) if sd > 1e-12 else 0.0


def main() -> None:
    E6_DIR.mkdir(parents=True, exist_ok=True)
    lex_df = pd.read_csv(ROOT_DIR / "lexicon_500.csv")
    # Sample 40 words evenly across the 500-word locked lexicon
    sample_df = lex_df.iloc[::12].head(40).reset_index(drop=True)

    print(f"Running E6 on {len(sample_df)} locked 3-syllable C_V_none words x {len(SENDERS)} senders x 3 stress placements...")
    model = KModel(repo_id=KOKORO_REPO).to("cpu").eval()
    voice_packs = {
        v: torch.load(hf_hub_download(KOKORO_REPO, f"voices/{v}.pt"), weights_only=True, map_location="cpu")
        for v in SENDERS
    }

    modes = [("initial", "ipa_initial", 0), ("medial", "ipa_medial", 1), ("final", "ipa_final", 2)]
    meas = {}  # (sender, wi, mode) -> [(dur_ms, rms_db, f0_hz) x 3]
    ww_rows = []

    for v in SENDERS:
        pack = voice_packs[v]
        for wi, r in sample_df.iterrows():
            for mode_name, col_name, stress_idx in modes:
                target_ps = str(r[col_name])
                # Use locked C_V_none carrier words (daneme, fuhowu)
                carrier = f"danˈeme, {target_ps}, fuhˈowu."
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
                meas[(v, wi, mode_name)] = m_list

                un_idxs = [k for k in range(3) if k != stress_idx]
                st_d, st_db, st_f0 = m_list[stress_idx]
                un_d = float(np.mean([m_list[k][0] for k in un_idxs]))
                un_db = float(np.mean([m_list[k][1] for k in un_idxs]))
                un_f0s = [m_list[k][2] for k in un_idxs if np.isfinite(m_list[k][2])]
                un_f0 = float(np.mean(un_f0s)) if un_f0s else float("nan")
                f0_st = 12.0 * np.log2(st_f0 / un_f0) if (np.isfinite(st_f0) and np.isfinite(un_f0) and st_f0 > 0 and un_f0 > 0) else float("nan")
                ww_rows.append({
                    "stress_mode": mode_name, "sender": v, "word_id": int(r["word_id"]), "spelling": r["spelling"],
                    "delta_dur_ms": st_d - un_d, "dur_ratio": st_d / max(un_d, 1.0),
                    "delta_rms_db": st_db - un_db, "delta_f0_st": f0_st,
                    "delta_f0_hz": (st_f0 - un_f0) if (np.isfinite(st_f0) and np.isfinite(un_f0)) else float("nan"),
                })

    # Within-position contrast (same syllable k stressed minus unstressed)
    wp_rows = []
    mode_names = ["initial", "medial", "final"]
    for k, mode_name in enumerate(mode_names):
        others = [m for m in mode_names if m != mode_name]
        for v in SENDERS:
            for wi in range(len(sample_df)):
                if (v, wi, mode_name) not in meas or any((v, wi, om) not in meas for om in others):
                    continue
                st_d, st_db, st_f0 = meas[(v, wi, mode_name)][k]
                un_d = float(np.mean([meas[(v, wi, om)][k][0] for om in others]))
                un_db = float(np.mean([meas[(v, wi, om)][k][1] for om in others]))
                un_f0s = [meas[(v, wi, om)][k][2] for om in others if np.isfinite(meas[(v, wi, om)][k][2])]
                un_f0 = float(np.mean(un_f0s)) if un_f0s else float("nan")
                f0_st = 12.0 * np.log2(st_f0 / un_f0) if (np.isfinite(st_f0) and np.isfinite(un_f0) and st_f0 > 0 and un_f0 > 0) else float("nan")
                wp_rows.append({
                    "position": mode_name, "sender": v, "word_idx": wi,
                    "delta_dur_ms": st_d - un_d, "delta_rms_db": st_db - un_db, "delta_f0_st": f0_st,
                })

    def summarize(df_in: pd.DataFrame, group_col: str) -> pd.DataFrame:
        out = []
        for g in ["initial", "medial", "final"]:
            grp = df_in[df_in[group_col] == g]
            d_arr = grp["delta_dur_ms"].to_numpy()
            db_arr = grp["delta_rms_db"].to_numpy()
            f0_arr = grp["delta_f0_st"].to_numpy()
            d_lo, d_hi = bootstrap_ci(d_arr)
            db_lo, db_hi = bootstrap_ci(db_arr)
            f0_lo, f0_hi = bootstrap_ci(f0_arr)
            out.append({
                "stress_mode": g,
                "n_obs": len(grp),
                "delta_dur_ms": round(float(np.nanmean(d_arr)), 2),
                "dur_ci95": f"[{d_lo:+.1f}, {d_hi:+.1f}]",
                "dur_cohens_d": round(cohens_d_paired(d_arr), 2),
                "delta_rms_db": round(float(np.nanmean(db_arr)), 2),
                "rms_ci95": f"[{db_lo:+.2f}, {db_hi:+.2f}]",
                "rms_cohens_d": round(cohens_d_paired(db_arr), 2),
                "delta_f0_st": round(float(np.nanmean(f0_arr)), 2),
                "f0_st_ci95": f"[{f0_lo:+.2f}, {f0_hi:+.2f}]",
                "f0_cohens_d": round(cohens_d_paired(f0_arr), 2),
            })
        return pd.DataFrame(out)

    ww_df = pd.DataFrame(ww_rows)
    wp_df = pd.DataFrame(wp_rows)
    ww_sum = summarize(ww_df, "stress_mode")
    wp_sum = summarize(wp_df, "position")

    ww_sum.to_csv(E6_DIR / "e6_locked_3syll_wholeword.csv", index=False)
    wp_sum.to_csv(E6_DIR / "e6_locked_3syll_withinpos.csv", index=False)

    print("\n=== E6 LOCKED 3-SYLLABLE C_V_none: WHOLE-WORD PROMINENCE (Stressed - Unstressed) ===")
    print(ww_sum.to_string(index=False))
    print("\n=== E6 LOCKED 3-SYLLABLE C_V_none: WITHIN-POSITION EFFECT (Same Syllable Stressed - Unstressed) ===")
    print(wp_sum.to_string(index=False))


if __name__ == "__main__":
    main()
