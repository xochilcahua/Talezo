"""E11 Part B Acoustics: Paired measurement of duration (ms from Kokoro pred_dur),
RMS intensity (dB), and F0 (semitones via autocorrelation) across 3 compound stress patterns
on 40 locked compound_plus_shield words (R1 + R2 + shield, 7 syllables) x 6 senders (N=240/mode):
  1) primary_r1_only:    ˈ on R1 syll 2 (pos 2)
  2) primary_head_only:  ˈ on R2/Head syll 2 (pos 5)
  3) primary_r1_sec_head: ˈ on R1 syll 2 (pos 2) + ˌ on Head syll 2 (pos 5)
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
E11_DIR = ROOT_DIR / "audition_lab" / "eval_results" / "e11"
SHIELDS = ["ko", "do", "ma"]


def cohens_d_paired(diffs: np.ndarray) -> float:
    x = diffs[np.isfinite(diffs)]
    if len(x) < 2:
        return float("nan")
    sd = float(np.std(x, ddof=1))
    return float(np.mean(x) / sd) if sd > 1e-12 else 0.0


def build_compound_ps(r1: list[str], r2: list[str], sh: str, stress_mode: str) -> str:
    s1 = list(r1)
    s2 = list(r2)
    if stress_mode == "primary_r1_only":
        s1[1] = s1[1][0] + "ˈ" + s1[1][1]
    elif stress_mode == "primary_head_only":
        s2[1] = s2[1][0] + "ˈ" + s2[1][1]
    else:  # primary_r1_sec_head
        s1[1] = s1[1][0] + "ˈ" + s1[1][1]
        s2[1] = s2[1][0] + "ˌ" + s2[1][1]
    return "".join(s1 + s2 + [sh])


def main() -> None:
    E11_DIR.mkdir(parents=True, exist_ok=True)
    lex_df = pd.read_csv(ROOT_DIR / "lexicon_500.csv")
    # 40 compound pairs from indices 200..279
    pairs = []
    for i in range(40):
        r1 = [lex_df.loc[200 + 2 * i, c] for c in ("syll_1", "syll_2", "syll_3")]
        r2 = [lex_df.loc[200 + 2 * i + 1, c] for c in ("syll_1", "syll_2", "syll_3")]
        sh = SHIELDS[i % 3]
        pairs.append((i, r1, r2, sh))

    print("Loading Kokoro-82M on CPU for E11 compound stress acoustics (40 compounds x 6 senders x 3 modes)...")
    model = KModel(repo_id=KOKORO_REPO).to("cpu").eval()
    voice_packs = {
        v: torch.load(hf_hub_download(KOKORO_REPO, f"voices/{v}.pt"), weights_only=True, map_location="cpu")
        for v in SENDERS
    }

    modes = ["primary_r1_only", "primary_head_only", "primary_r1_sec_head"]
    # Store measurements for all 7 vowel positions: meas[(sender, ci, mode)] = [(dur, db, f0) x 7]
    meas = {}
    for v in SENDERS:
        pack = voice_packs[v]
        for ci, r1, r2, sh in pairs:
            for mode in modes:
                target_ps = build_compound_ps(r1, r2, sh, mode)
                carrier = f"danˈemeko, {target_ps}, wofˈuhudo."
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
                if len(v_pos) != 7:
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
                meas[(v, ci, mode)] = m_list

    # 1. Absolute syllable means at key positions: Syll 2 (R1), Syll 5 (Head), Syll 6 (Head final), Syll 7 (Shield)
    abs_rows = []
    for mode in modes:
        for pos_idx, pos_name in [(1, "syll2_R1"), (4, "syll5_Head"), (5, "syll6_HeadFinal"), (6, "syll7_Shield")]:
            durs = [meas[(v, ci, mode)][pos_idx][0] for v in SENDERS for ci in range(40) if (v, ci, mode) in meas]
            dbs = [meas[(v, ci, mode)][pos_idx][1] for v in SENDERS for ci in range(40) if (v, ci, mode) in meas]
            f0s = [meas[(v, ci, mode)][pos_idx][2] for v in SENDERS for ci in range(40) if (v, ci, mode) in meas and np.isfinite(meas[(v, ci, mode)][pos_idx][2])]
            abs_rows.append({
                "stress_mode": mode, "position": pos_name, "n": len(durs),
                "mean_dur_ms": round(float(np.mean(durs)), 1),
                "mean_rms_db": round(float(np.mean(dbs)), 2),
                "mean_f0_hz": round(float(np.mean(f0s)), 1) if f0s else float("nan"),
            })
    abs_df = pd.DataFrame(abs_rows)
    abs_df.to_csv(E11_DIR / "e11_acoustics_by_position.csv", index=False)

    # 2. Direct paired contrasts between stress modes at Syll 2 (R1) and Syll 5 (Head):
    #    - Does secondary stress ˌ on Head (primary_r1_sec_head - primary_r1_only) actually render acoustically?
    #    - Does primary stress ˈ on Head (primary_head_only - primary_r1_only) boost Head & how much does R1 drop?
    contrasts = [
        ("sec_head_effect (r1+sec_head - r1_only)", "primary_r1_sec_head", "primary_r1_only", 4, "syll5_Head"),
        ("pri_head_boost (head_only - r1_only)",    "primary_head_only",   "primary_r1_only", 4, "syll5_Head"),
        ("pri_r1_cost (head_only - r1_only)",       "primary_head_only",   "primary_r1_only", 1, "syll2_R1"),
        ("sec_vs_pri_head (r1+sec_head - head_only)", "primary_r1_sec_head", "primary_head_only", 4, "syll5_Head"),
    ]
    c_rows = []
    for cname, m1, m2, pidx, pname in contrasts:
        d_dur, d_db, d_f0st = [], [], []
        for v in SENDERS:
            for ci in range(40):
                if (v, ci, m1) not in meas or (v, ci, m2) not in meas:
                    continue
                a, b = meas[(v, ci, m1)][pidx], meas[(v, ci, m2)][pidx]
                d_dur.append(a[0] - b[0])
                d_db.append(a[1] - b[1])
                if np.isfinite(a[2]) and np.isfinite(b[2]) and a[2] > 0 and b[2] > 0:
                    d_f0st.append(12.0 * np.log2(a[2] / b[2]))
        d_dur, d_db, d_f0st = np.array(d_dur), np.array(d_db), np.array(d_f0st)
        dl, dh = bootstrap_ci(d_dur)
        bl, bh = bootstrap_ci(d_db)
        fl, fh = bootstrap_ci(d_f0st)
        c_rows.append({
            "contrast": cname, "target": pname,
            "delta_dur_ms": round(float(np.mean(d_dur)), 2), "dur_ci95": f"[{dl:+.1f}, {dh:+.1f}]", "dur_d": round(cohens_d_paired(d_dur), 2),
            "delta_rms_db": round(float(np.mean(d_db)), 2), "rms_ci95": f"[{bl:+.2f}, {bh:+.2f}]", "rms_d": round(cohens_d_paired(d_db), 2),
            "delta_f0_st": round(float(np.mean(d_f0st)), 2), "f0_ci95": f"[{fl:+.2f}, {fh:+.2f}]", "f0_d": round(cohens_d_paired(d_f0st), 2),
        })
    c_df = pd.DataFrame(c_rows)
    c_df.to_csv(E11_DIR / "e11_acoustics_contrasts.csv", index=False)

    print("\n=== E11 COMPOUND ACOUSTICS BY POSITION ===")
    print(abs_df.to_string(index=False))
    print("\n=== E11 PAIRED STRESS CONTRASTS (Duration, Intensity, F0 + Cohen's d) ===")
    print(c_df.to_string(index=False))


if __name__ == "__main__":
    main()
