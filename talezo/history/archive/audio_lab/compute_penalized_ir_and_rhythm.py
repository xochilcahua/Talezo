"""Compute Error-Penalized Information Rate (Fano / symmetric-channel mutual information)
and check E5 rhythm metrics against cited published natural-language ranges.
"""
from pathlib import Path
import math
import pandas as pd

RESULTS_DIR = Path(__file__).resolve().parent.parent / "eval_results"


def binary_entropy(p: float) -> float:
    if p <= 0.0 or p >= 1.0:
        return 0.0
    return -p * math.log2(p) - (1.0 - p) * math.log2(1.0 - p)


def mutual_info_bits(acc: float, n_words: int) -> float:
    """Symmetric-channel mutual information lower bound (Fano):
    I(X; Y) = log2(N) - H2(p_e) - p_e * log2(N - 1), clamped at 0.
    """
    p_e = max(0.0, min(1.0, 1.0 - acc))
    if p_e >= 1.0 - 1.0 / n_words:
        return 0.0
    mi = math.log2(n_words) - binary_entropy(p_e) - p_e * math.log2(max(1, n_words - 1))
    return max(0.0, mi)


def raw_ir_bps(acc: float, n_words: int, mean_dur_s: float) -> float:
    return (acc * math.log2(n_words)) / max(mean_dur_s, 1e-6)


def penalized_ir_bps(acc: float, n_words: int, mean_dur_s: float) -> float:
    return mutual_info_bits(acc, n_words) / max(mean_dur_s, 1e-6)


# Published natural-language rhythm reference ranges (with primary citations):
# 1. Ramus, Nespor & Mehler (1999), Cognition 73(3), 265-292:
#    - %V:  English 40.1, Dutch 42.3, Polish 41.0, French 43.6, Spanish 43.8, Italian 45.2, Catalan 45.6, Japanese 53.1
#      Published range across 8 languages: 40.1% - 53.1%
#    - ΔC:  Japanese 35.6 ms, French 43.9 ms, Catalan 45.2 ms, Spanish 47.4 ms, Italian 48.1 ms, Dutch 53.3 ms, English 53.5 ms, Polish 79.1 ms
#      Published range across 8 languages: 35.6 - 79.1 ms (core Romance/English/Japanese: 35.6 - 53.5 ms)
# 2. Grabe & Low (2002), Laboratory Phonology 7, 515-546:
#    - nPVI-V: Spanish 29.7, French 43.5, Japanese 40.9, Mandarin 27.0, Singapore English 52.3, British English 57.2, Dutch 65.5, German 59.7
#      Published range across 18 languages: ~27 - 70
# 3. Ding et al. (2017), Neuroscience & Biobehavioral Reviews 81, 181-187:
#    - Universal speech envelope modulation spectrum peak: 4.0 - 5.5 Hz across 9 languages (peak ~4.3 - 5.4 Hz)


def main() -> None:
    e2 = pd.read_csv(RESULTS_DIR / "e2" / "e2_dev_tournament.csv")
    e5 = pd.read_csv(RESULTS_DIR / "e5" / "e5_rhythm_summary.csv")
    merged = e2.merge(e5[["gid", "mean_word_dur_s", "pct_v", "delta_c_ms", "npvi_v", "mod_peak_hz"]], on="gid", how="left")
    merged["ir_raw_bps"] = [round(raw_ir_bps(r.mean_acc, 500, r.mean_word_dur_s), 3) for _, r in merged.iterrows()]
    merged["ir_penalized_bps"] = [round(penalized_ir_bps(r.mean_acc, 500, r.mean_word_dur_s), 3) for _, r in merged.iterrows()]
    merged["rank_raw"] = merged["ir_raw_bps"].rank(ascending=False).astype(int)
    merged["rank_penalized"] = merged["ir_penalized_bps"].rank(ascending=False).astype(int)

    # Flag whether rhythm metrics fall inside cited published natural ranges
    merged["pct_v_in_ramus"] = merged["pct_v"].between(40.1, 53.1)
    merged["delta_c_in_ramus_all8"] = merged["delta_c_ms"].between(35.6, 79.1)
    merged["delta_c_in_core"] = merged["delta_c_ms"].between(35.6, 53.5)
    merged["npvi_v_in_grabe"] = merged["npvi_v"].between(27.0, 70.0)
    merged["mod_in_ding"] = merged["mod_peak_hz"].between(3.5, 5.5)

    out = merged.sort_values("ir_penalized_bps", ascending=False)
    out.to_csv(RESULTS_DIR / "e2" / "e2_ir_penalized_and_rhythm_check.csv", index=False)
    cols = ["gid", "n_sylls", "mean_acc", "mean_word_dur_s", "ir_raw_bps", "rank_raw", "ir_penalized_bps", "rank_penalized", "pct_v", "pct_v_in_ramus", "delta_c_ms", "npvi_v", "mod_peak_hz"]
    print(out[cols].to_string(index=False))


if __name__ == "__main__":
    main()
