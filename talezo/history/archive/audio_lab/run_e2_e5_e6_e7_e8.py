"""Run E2 (12-Grammar Phonotactic Tournament), E5 (Rhythm), E6 (Fixed Stress Placement),
E7 (Speaking-Rate Sweep), and E8 (Punctuation Pacing) strictly per PREREG.md.
"""
from pathlib import Path
import json
import math
import random
import time
import numpy as np
import pandas as pd
import soundfile as sf
import statsmodels.formula.api as smf
import torch
from huggingface_hub import hf_hub_download
from kokoro import KModel, KPipeline
from numba import njit
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_score

from audio_channel import SR_KOKORO, apply_channel, resample_to_16k
from decoder import build_lexicon_arrays, viterbi_segment_stream, weighted_edit_distance, word_sequence_accuracy
from g2p_mapper import CONSONANTS_20, PHONEMES_25, PHONEME_TO_ID, VOWELS_5
from rhythm_metrics import compute_beat_strength, compute_interval_metrics, light_heavy_alternation
from whisper_runner import RECEIVER_LANGS, Wav2Vec2Control, transcribe_whisper

LAB_DIR = Path(__file__).resolve().parent.parent
RESULTS_DIR = LAB_DIR / "eval_results"
E2_DIR = RESULTS_DIR / "e2"
E5_DIR = RESULTS_DIR / "e5"
E6_DIR = RESULTS_DIR / "e6"
E7_DIR = RESULTS_DIR / "e7"
E8_DIR = RESULTS_DIR / "e8"
SPOT_DIR = RESULTS_DIR / "spot_checks"

KOKORO_REPO = "hexgrad/Kokoro-82M"
SENDERS = ["af_heart", "am_michael", "ef_dora", "ff_siwis", "if_sara", "jf_alpha"]
SEED = 42

ONSETS_C = [c for c in CONSONANTS_20 if c != "ŋ"]
# Ban typologically marked alveolar-stop + lateral onsets (tl, dl) per revision
ONSETS_CL = ONSETS_C + [s + l for s in ["p", "b", "t", "d", "k", "ɡ", "f"] for l in ["l", "r"] if (s + l) not in ("tl", "dl")]
MAP_PROMPT_ASCII = {"ʧ": "ch", "ʃ": "sh", "ŋ": "ng", "ɡ": "g", "j": "y"}


def word_to_prompt_ascii(sylls: list[str]) -> str:
    return "".join(MAP_PROMPT_ASCII.get(ch, ch) for s in sylls for ch in s)


def apply_fixed_stress(sylls: list[str], mode: str = "penultimate") -> str:
    """Apply pre-vowel stress ˈ (D10) according to fixed placement rule (D11)."""
    n = len(sylls)
    if mode == "initial":
        idx = 0
    elif mode == "final":
        idx = n - 1
    else:  # penultimate
        idx = max(0, n - 2)
    out = []
    for i, s in enumerate(sylls):
        if i == idx:
            # Put ˈ immediately before the first vowel of syllable s
            pos = next((j for j, ch in enumerate(s) if ch in VOWELS_5), 0)
            out.append(s[:pos] + "ˈ" + s[pos:])
        else:
            out.append(s)
    return "".join(out)


def assimilate_nasal(coda: str, next_onset: str | None) -> str:
    if coda not in ("m", "n", "ŋ"):
        return coda
    if next_onset is None:
        return "ŋ" if coda == "ŋ" else coda
    first = next_onset[0]
    if first in ("p", "b"):
        return "m"
    if first in ("k", "ɡ"):
        return "ŋ"
    return "n"


def generate_candidate_words(
    onset_mode: str,
    nucleus_mode: str,
    coda_mode: str,
    admitted_vv: list[str],
    illegal_junctions: set[str],
    n_sylls: int,
    pool_size: int,
    rng: random.Random,
) -> list[list[str]]:
    onsets = ONSETS_C if onset_mode == "C" else ONSETS_CL
    nuclei = list(VOWELS_5) if nucleus_mode == "V" else (list(VOWELS_5) + admitted_vv)
    if coda_mode == "none":
        codas = [""]
    elif coda_mode == "nasal_assim":
        codas = ["", "", "m", "n", "ŋ"]  # ~60% closed/40% open or balanced
    else:  # nasal_lrs
        codas = ["", "", "m", "n", "ŋ", "l", "r", "s"]

    seen = set()
    pool = []
    attempts = 0
    max_attempts = pool_size * 25
    while len(pool) < pool_size and attempts < max_attempts:
        attempts += 1
        sylls = []
        raw_onsets = [rng.choice(onsets) for _ in range(n_sylls)]
        raw_nuclei = [rng.choice(nuclei) for _ in range(n_sylls)]
        raw_codas = [rng.choice(codas) for _ in range(n_sylls)]

        ok = True
        for i in range(n_sylls):
            nxt_on = raw_onsets[i + 1] if i + 1 < n_sylls else None
            coda = assimilate_nasal(raw_codas[i], nxt_on) if coda_mode != "none" else ""
            # Check E4 illegal junctions at syllable boundary
            if coda and nxt_on:
                j_key = f"{coda}+{nxt_on[0]}"
                if j_key in illegal_junctions or coda == nxt_on[0]:
                    ok = False
                    break
            sylls.append(raw_onsets[i] + raw_nuclei[i] + coda)
        if not ok:
            continue
        w_str = "".join(sylls)
        if w_str not in seen:
            seen.add(w_str)
            pool.append(sylls)
    return pool


@njit(cache=True)
def greedy_maxmin_select(
    pool_mat: np.ndarray,
    pool_lens: np.ndarray,
    sub_cost: np.ndarray,
    del_cost: np.ndarray,
    ins_cost: np.ndarray,
    target_n: int,
) -> tuple[np.ndarray, float]:
    """Farthest-point max-min sampling under E1 confusion-weighted edit distance."""
    M = len(pool_lens)
    target_n = min(target_n, M)
    selected = np.empty(target_n, dtype=np.int32)
    min_dist = np.full(M, np.float32(1e9), dtype=np.float32)
    used = np.zeros(M, dtype=np.int8)

    selected[0] = 0
    used[0] = 1
    min_dist[0] = -1.0

    last = 0
    worst_sep = np.float32(1e9)
    for k in range(1, target_n):
        wl = pool_lens[last]
        best_idx = -1
        best_d = np.float32(-1.0)
        for i in range(M):
            if used[i]:
                continue
            d = weighted_edit_distance(
                pool_mat[last], wl, pool_mat[i], 0, pool_lens[i], sub_cost, del_cost, ins_cost
            )
            if d < min_dist[i]:
                min_dist[i] = d
            if min_dist[i] > best_d:
                best_d = min_dist[i]
                best_idx = i
        if best_idx < 0:
            break
        selected[k] = best_idx
        used[best_idx] = 1
        if best_d < worst_sep:
            worst_sep = best_d
        last = best_idx
    return selected, float(worst_sep)


def build_grammar_lexicon(
    onset_mode: str,
    nucleus_mode: str,
    coda_mode: str,
    admitted_vv: list[str],
    illegal_junctions: set[str],
    pooled_costs: tuple[np.ndarray, np.ndarray, np.ndarray],
    target_n: int = 500,
    min_sep_threshold: float = 1.6,
    seed: int = SEED,
) -> dict:
    """Choose shortest syllable count where target_n words stay separated >= min_sep_threshold."""
    rng = random.Random(seed)
    sub_c, del_c, ins_c = pooled_costs
    chosen_sylls = None
    chosen_n_syll = 2
    achieved_sep = 0.0

    for n_syll in [2, 3, 4]:
        pool_size = max(target_n * 5, 3000)
        pool = generate_candidate_words(
            onset_mode, nucleus_mode, coda_mode, admitted_vv, illegal_junctions, n_syll, pool_size, rng
        )
        if len(pool) < target_n:
            continue
        ids_list = [[PHONEME_TO_ID[ch] for s in w for ch in s] for w in pool]
        mat, lens = build_lexicon_arrays(ids_list)
        sel_idxs, sep = greedy_maxmin_select(mat, lens, sub_c, del_c, ins_c, target_n)
        chosen_sylls = [pool[int(i)] for i in sel_idxs]
        chosen_n_syll = n_syll
        achieved_sep = sep
        if sep >= min_sep_threshold:
            break

    words_ids = [[PHONEME_TO_ID[ch] for s in w for ch in s] for w in chosen_sylls]
    lex_mat, lex_lens = build_lexicon_arrays(words_ids)
    return {
        "n_words": len(chosen_sylls),
        "n_sylls": chosen_n_syll,
        "min_sep": round(achieved_sep, 3),
        "words_syllables": chosen_sylls,
        "words_ids": words_ids,
        "lex_mat": lex_mat,
        "lex_lens": lex_lens,
    }


def bootstrap_ci(values: np.ndarray, n_boot: int = 1000, seed: int = SEED) -> tuple[float, float]:
    rng = np.random.default_rng(seed)
    if len(values) == 0:
        return 0.0, 0.0
    means = [float(np.mean(rng.choice(values, size=len(values), replace=True))) for _ in range(n_boot)]
    return round(float(np.percentile(means, 2.5)), 4), round(float(np.percentile(means, 97.5)), 4)


def build_carriers_from_lexicon(lex: dict, word_indices: list[int], stress_mode: str = "penultimate", group_size: int = 5) -> list[dict]:
    carriers = []
    for i in range(0, len(word_indices), group_size):
        idxs = word_indices[i : i + group_size]
        if len(idxs) < group_size:
            continue
        ps = ", ".join(apply_fixed_stress(lex["words_syllables"][w], stress_mode) for w in idxs) + "."
        prompt_words = [word_to_prompt_ascii(lex["words_syllables"][w]) for w in idxs]
        carriers.append({"carrier_id": len(carriers), "word_idxs": idxs, "kokoro_ps": ps, "prompt_words": prompt_words})
    return carriers


def main() -> None:
    for d in (E2_DIR, E5_DIR, E6_DIR, E7_DIR, E8_DIR, SPOT_DIR):
        d.mkdir(parents=True, exist_ok=True)

    # Load upstream pre-registered artifacts (E0, E1, E3, E4)
    e0_sum = json.loads((RESULTS_DIR / "e0" / "e0_summary.json").read_text(encoding="utf-8"))
    locked_floor = float(e0_sum["locked_e2_e7_floor"])
    e1_costs_raw = json.loads((RESULTS_DIR / "e1" / "e1_confusion_costs.json").read_text(encoding="utf-8"))
    e3_data = json.loads((RESULTS_DIR / "e3" / "e3_admitted.json").read_text(encoding="utf-8"))
    e4_data = json.loads((RESULTS_DIR / "e4" / "e4_illegal_junctions.json").read_text(encoding="utf-8"))

    admitted_vv = e3_data["admitted_vv"]
    vv_note = "E3-admitted"
    if not admitted_vv:
        # Fallback sensitivity if E3 admitted 0 pairs: pick top 3 non-identical pairs from E3 CSV and log transparently
        e3_df = pd.read_csv(RESULTS_DIR / "e3" / "e3_vowel_admission.csv")
        admitted_vv = e3_df[e3_df["identical"] == False].head(3)["pair"].tolist()
        vv_note = f"E3 admitted 0; fallback top-3 sensitivity {admitted_vv}"
    illegal_junctions = set(e4_data["illegal_junctions"])

    print(f"Loaded E0 locked floor={locked_floor:.3f}, E3 VV={admitted_vv} ({vv_note}), E4 illegal={len(illegal_junctions)}")

    # Parse per-receiver cost matrices + pooled cost matrix for max-min lexicon generation
    rx_costs = {}
    for rx, d in e1_costs_raw.items():
        rx_costs[rx] = (
            np.array(d["sub_cost"], dtype=np.float32),
            np.array(d["del_cost"], dtype=np.float32),
            np.array(d["ins_cost"], dtype=np.float32),
        )
    pooled_sub = np.mean([rx_costs[r][0] for r in RECEIVER_LANGS], axis=0).astype(np.float32)
    pooled_del = np.mean([rx_costs[r][1] for r in RECEIVER_LANGS], axis=0).astype(np.float32)
    pooled_ins = np.mean([rx_costs[r][2] for r in RECEIVER_LANGS], axis=0).astype(np.float32)
    pooled_costs = (pooled_sub, pooled_del, pooled_ins)

    print("Loading Kokoro-82M + 6 senders + wav2vec2 control...")
    model = KModel(repo_id=KOKORO_REPO).to("cpu").eval()
    voice_packs = {}
    for v in SENDERS:
        vp = hf_hub_download(repo_id=KOKORO_REPO, filename=f"voices/{v}.pt", local_files_only=True)
        voice_packs[v] = torch.load(vp, weights_only=True, map_location="cpu")
    w2v = Wav2Vec2Control(LAB_DIR / "asr_vocab.json")

    # =========================================================================
    # E2 + E5: 12-GRAMMAR DEV SWEEP (N = 500)
    # =========================================================================
    t0 = time.time()
    grammars = []
    for onset in ["C", "CL"]:
        for nucleus in ["V", "VV"]:
            for coda in ["none", "nasal_assim", "nasal_lrs"]:
                gid = f"{onset}_{nucleus}_{coda}"
                grammars.append({"gid": gid, "onset": onset, "nucleus": nucleus, "coda": coda})

    lexicons_500 = {}
    dev_ckpt_path = E2_DIR / "e2_dev_raw.csv"
    e5_ckpt_path = E5_DIR / "e5_rhythm_summary.csv"
    if dev_ckpt_path.exists() and e5_ckpt_path.exists():
        dev_rows = pd.read_csv(dev_ckpt_path).to_dict(orient="records")
        e5_rows = pd.read_csv(e5_ckpt_path).to_dict(orient="records")
        done_gids = {r["gid"] for r in e5_rows}
        print(f"[E2/E5] Resuming from checkpoint: {len(done_gids)}/12 grammars already saved.")
    else:
        dev_rows = []
        e5_rows = []
        done_gids = set()

    print(f"\n[E2/E5] Running 12-grammar dev sweep (N=500, 60 dev words x 6 senders = 360 words/marginal)...")
    for g_idx, g in enumerate(grammars):
        t_g = time.time()
        gid = g["gid"]
        lex = build_grammar_lexicon(
            g["onset"], g["nucleus"], g["coda"], admitted_vv, illegal_junctions, pooled_costs, target_n=500, seed=SEED + g_idx
        )
        lexicons_500[gid] = lex
        if gid in done_gids:
            print(f"  [{g_idx+1:2d}/12] {gid:20s} | loaded from disk checkpoint (skipped)")
            continue

        # Strict dev (indices 0..59) vs held-out (indices 60..259) split
        dev_carriers = build_carriers_from_lexicon(lex, list(range(0, 60)), stress_mode="penultimate", group_size=5)
        prompt_vocab = ", ".join(word_to_prompt_ascii(lex["words_syllables"][i]) for i in range(60))

        # Render 12 dev carriers x 6 senders + compute E5 rhythm metrics
        rendered_dev = []
        word_durs = []
        rhythm_acc = []
        for s in SENDERS:
            for c in dev_carriers:
                torch.manual_seed(SEED)
                out = KPipeline.infer(model, c["kokoro_ps"], voice_packs[s], speed=1.0)
                a24 = out.audio.detach().cpu().numpy().astype(np.float32)
                a16 = resample_to_16k(a24)
                dur_per_word = (len(a24) / float(SR_KOKORO)) / 5.0
                word_durs.append(dur_per_word)

                # E5 metrics from Kokoro pred_dur + audio envelope
                im = compute_interval_metrics(c["kokoro_ps"], out.pred_dur.detach().cpu().numpy())
                bs = compute_beat_strength(a16)
                all_sylls = [sy for wi in c["word_idxs"] for sy in lex["words_syllables"][wi]]
                lh = light_heavy_alternation(all_sylls)
                rhythm_acc.append({**im, **bs, "lh_alt": lh})
                rendered_dev.append((s, c, a16, dur_per_word))

        # Decode on all 6 Whisper languages (large-v3-turbo, room_10db, primed + unprimed) + wav2vec2 control
        for lang in RECEIVER_LANGS:
            sub_c, del_c, ins_c = rx_costs[lang]
            for primed in [True, False]:
                # Run primed on 100% (12 carriers x 6 senders = 360 words/rx); unprimed on 50% (180 words/rx) for contrast
                for s, c, a16, wdur in rendered_dev:
                    if not primed and (c["carrier_id"] % 2 == 1):
                        continue
                    wav = apply_channel(a16, "room_10db", f"e2_{gid}_{s}_{c['carrier_id']}", SEED)
                    _, hyp = transcribe_whisper(wav, size="large-v3-turbo", lang=lang, initial_prompt=(prompt_vocab if primed else None))
                    hyp_ids = np.array([PHONEME_TO_ID[p] for p in hyp], dtype=np.int32)
                    dec = viterbi_segment_stream(hyp_ids, lex["lex_mat"], lex["lex_lens"], sub_c, del_c, ins_c, word_penalty=0.25).tolist()
                    acc = word_sequence_accuracy(c["word_idxs"], dec)
                    dev_rows.append(
                        {
                            **g,
                            "n_sylls": lex["n_sylls"],
                            "min_sep": lex["min_sep"],
                            "sender": s,
                            "receiver": lang,
                            "whisper_size": "large-v3-turbo",
                            "condition": "room_10db",
                            "primed": primed,
                            "carrier_id": c["carrier_id"],
                            "word_acc": round(acc, 4),
                            "word_dur_s": round(wdur, 4),
                        }
                    )

        # wav2vec2 control on dev
        sub_c, del_c, ins_c = rx_costs["wav2vec2"]
        for s, c, a16, wdur in rendered_dev:
            wav = apply_channel(a16, "room_10db", f"e2_{gid}_{s}_{c['carrier_id']}", SEED)
            _, hyp = w2v.transcribe_to_25(wav)
            hyp_ids = np.array([PHONEME_TO_ID[p] for p in hyp], dtype=np.int32)
            dec = viterbi_segment_stream(hyp_ids, lex["lex_mat"], lex["lex_lens"], sub_c, del_c, ins_c, word_penalty=0.25).tolist()
            acc = word_sequence_accuracy(c["word_idxs"], dec)
            dev_rows.append(
                {
                    **g,
                    "n_sylls": lex["n_sylls"],
                    "min_sep": lex["min_sep"],
                    "sender": s,
                    "receiver": "wav2vec2",
                    "whisper_size": "wav2vec2",
                    "condition": "room_10db",
                    "primed": False,
                    "carrier_id": c["carrier_id"],
                    "word_acc": round(acc, 4),
                    "word_dur_s": round(wdur, 4),
                }
            )

        rdf = pd.DataFrame(rhythm_acc)
        e5_rows.append(
            {
                **g,
                "n_sylls": lex["n_sylls"],
                "mean_word_dur_s": round(float(np.mean(word_durs)), 4),
                "pct_v": round(float(rdf["pct_v"].mean()), 2),
                "delta_c_ms": round(float(rdf["delta_c_ms"].mean()), 2),
                "npvi_v": round(float(rdf["npvi_v"].mean()), 2),
                "npvi_c": round(float(rdf["npvi_c"].mean()), 2),
                "syll_cv": round(float(rdf["syll_cv"].mean()), 4),
                "mod_peak_hz": round(float(rdf["mod_peak_hz"].mean()), 2),
                "beat_strength": round(float(rdf["beat_strength"].mean()), 3),
                "lh_alt": round(float(rdf["lh_alt"].mean()), 4),
            }
        )

        # Quick live progress log
        g_primed = pd.DataFrame([r for r in dev_rows if r["gid"] == gid and r["primed"] == True])
        mean_acc = g_primed["word_acc"].mean()
        worst_rx = g_primed.groupby("receiver")["word_acc"].mean().min()
        worst_tx = g_primed.groupby("sender")["word_acc"].mean().min()
        ir = (math.log2(500) / float(np.mean(word_durs))) * mean_acc
        print(
            f"  [{g_idx+1:2d}/12] {gid:20s} | syll={lex['n_sylls']} sep={lex['min_sep']:.2f} | "
            f"acc={100*mean_acc:5.1f}% worst_rx={100*worst_rx:5.1f}% worst_tx={100*worst_tx:5.1f}% | "
            f"IR={ir:5.2f} bps | {time.time()-t_g:.1f}s"
        )
        # Incremental disk checkpoint after every grammar
        pd.DataFrame(dev_rows).to_csv(dev_ckpt_path, index=False)
        pd.DataFrame(e5_rows).to_csv(e5_ckpt_path, index=False)

    dev_df = pd.DataFrame(dev_rows)
    dev_df.to_csv(E2_DIR / "e2_dev_raw.csv", index=False)
    e5_df = pd.DataFrame(e5_rows)
    e5_df.to_csv(E5_DIR / "e5_rhythm_summary.csv", index=False)

    # Aggregate E2 dev tournament table
    primed_dev = dev_df[(dev_df["primed"] == True) & (dev_df["whisper_size"] == "large-v3-turbo")]
    unprimed_dev = dev_df[(dev_df["primed"] == False) & (dev_df["whisper_size"] == "large-v3-turbo")]
    w2v_dev = dev_df[dev_df["whisper_size"] == "wav2vec2"]

    tourn_rows = []
    for g in grammars:
        gid = g["gid"]
        sub = primed_dev[primed_dev["gid"] == gid]
        sub_u = unprimed_dev[unprimed_dev["gid"] == gid]
        sub_w = w2v_dev[w2v_dev["gid"] == gid]
        r5 = e5_df[e5_df["gid"] == gid].iloc[0]

        mean_acc = float(sub["word_acc"].mean())
        ci_lo, ci_hi = bootstrap_ci(sub["word_acc"].to_numpy())
        by_rx = sub.groupby("receiver")["word_acc"].mean()
        by_tx = sub.groupby("sender")["word_acc"].mean()
        worst_rx_lang = str(by_rx.idxmin())
        worst_rx_acc = float(by_rx.min())
        worst_tx_name = str(by_tx.idxmin())
        worst_tx_acc = float(by_tx.min())
        worst_marginal = min(worst_rx_acc, worst_tx_acc)
        mean_dur = float(sub["word_dur_s"].mean())
        ir = (math.log2(500) / max(mean_dur, 0.05)) * mean_acc

        tourn_rows.append(
            {
                **g,
                "n_sylls": int(r5["n_sylls"]),
                "mean_acc": round(mean_acc, 4),
                "acc_ci_lo": ci_lo,
                "acc_ci_hi": ci_hi,
                "unprimed_acc": round(float(sub_u["word_acc"].mean()), 4),
                "w2v_ctrl_acc": round(float(sub_w["word_acc"].mean()), 4),
                "worst_rx": f"{worst_rx_lang} ({100*worst_rx_acc:.1f}%)",
                "worst_rx_acc": round(worst_rx_acc, 4),
                "worst_tx": f"{worst_tx_name} ({100*worst_tx_acc:.1f}%)",
                "worst_tx_acc": round(worst_tx_acc, 4),
                "worst_marginal": round(worst_marginal, 4),
                "meets_floor": bool(worst_marginal >= locked_floor),
                "mean_dur_s": round(mean_dur, 4),
                "info_rate_bps": round(ir, 3),
                "beat_strength": float(r5["beat_strength"]),
                "pct_v": float(r5["pct_v"]),
                "npvi_v": float(r5["npvi_v"]),
            }
        )

    tourn_df = pd.DataFrame(tourn_rows)
    # Factorial main effects OLS on dev primed word_acc
    ols = smf.ols("word_acc ~ C(onset) + C(nucleus) + C(coda) + C(sender) + C(receiver)", data=primed_dev).fit()
    (E2_DIR / "e2_factorial_ols.txt").write_text(str(ols.summary()), encoding="utf-8")

    # Select finalists per pre-registered rule
    passing = tourn_df[tourn_df["meets_floor"] == True].copy()
    floor_fallback_used = False
    if len(passing) == 0:
        floor_fallback_used = True
        top_wm = float(tourn_df["worst_marginal"].max())
        passing = tourn_df[tourn_df["worst_marginal"] >= top_wm - 0.05].copy()

    # Sort by info_rate_bps desc, applying E5 beat_strength tie-breaker within 5% relative IR
    passing = passing.sort_values("info_rate_bps", ascending=False).reset_index(drop=True)
    top_ir = float(passing.iloc[0]["info_rate_bps"])
    within_5pct = passing[passing["info_rate_bps"] >= top_ir * 0.95].sort_values("beat_strength", ascending=False)
    winner_gid = str(within_5pct.iloc[0]["gid"])
    # Runner-up: next best distinct grammar from passing (or overall if passing has 1)
    rem = passing[passing["gid"] != winner_gid]
    if len(rem) == 0:
        rem = tourn_df[tourn_df["gid"] != winner_gid].sort_values("info_rate_bps", ascending=False)
    runner_up_gid = str(rem.iloc[0]["gid"])

    tourn_df = tourn_df.sort_values(["meets_floor", "info_rate_bps"], ascending=[False, False])
    tourn_df.to_csv(E2_DIR / "e2_dev_tournament.csv", index=False)
    print(f"\n=== E2 DEV WINNER: {winner_gid} | RUNNER-UP: {runner_up_gid} (fallback={floor_fallback_used}) ===")

    # Save winner lexicon for E9 tokenizer probe
    win_lex = lexicons_500[winner_gid]
    (E2_DIR / "winner_lexicon_500.json").write_text(
        json.dumps(
            {
                "winner_gid": winner_gid,
                "runner_up_gid": runner_up_gid,
                "n_words": win_lex["n_words"],
                "n_sylls": win_lex["n_sylls"],
                "words_syllables": win_lex["words_syllables"],
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    # =========================================================================
    # E2 HELD-OUT FINALIST CONFIRMATION (>= 200 words per sender-receiver pair!)
    # + N=2000 SENSITIVITY CHECK
    # =========================================================================
    print(f"\n[E2 HELD-OUT] Confirming {winner_gid} & {runner_up_gid} on 200 held-out words per sender-receiver pair...")
    t_ho = time.time()
    heldout_rows = []
    sens_rows = []

    for gid in [winner_gid, runner_up_gid]:
        g_meta = next(x for x in grammars if x["gid"] == gid)
        lex500 = lexicons_500[gid]
        # Build N=2000 sensitivity lexicon containing the exact 200 held-out words + 1800 additional max-min words
        lex2000 = build_grammar_lexicon(
            g_meta["onset"], g_meta["nucleus"], g_meta["coda"], admitted_vv, illegal_junctions, pooled_costs, target_n=2000, seed=SEED + 2000
        )
        # Ensure indices 60..259 of lex500 are embedded at indices 0..199 of lex2000_eval for exact sensitivity decoding
        ho_sylls = [lex500["words_syllables"][i] for i in range(60, 260)]
        ho_ids = [lex500["words_ids"][i] for i in range(60, 260)]
        extra_ids = [w for w in lex2000["words_ids"] if w not in ho_ids][:1800]
        sens_mat, sens_lens = build_lexicon_arrays(ho_ids + extra_ids)

        ho_carriers = build_carriers_from_lexicon(lex500, list(range(60, 260)), stress_mode="penultimate", group_size=5)
        prompt_ho = ", ".join(word_to_prompt_ascii(lex500["words_syllables"][i]) for i in range(60, 120))

        # Render 40 held-out carriers x 6 senders = 240 clips
        rendered_ho = []
        for s in SENDERS:
            for c in ho_carriers:
                torch.manual_seed(SEED)
                out = KPipeline.infer(model, c["kokoro_ps"], voice_packs[s], speed=1.0)
                a24 = out.audio.detach().cpu().numpy().astype(np.float32)
                a16 = resample_to_16k(a24)
                wdur = (len(a24) / float(SR_KOKORO)) / 5.0
                rendered_ho.append((s, c, a16, wdur))
                # Save 1 spot-check WAV per sender for carrier 0
                if c["carrier_id"] == 0:
                    sf.write(SPOT_DIR / f"{gid}_{s}_sample.wav", a24, SR_KOKORO, subtype="PCM_16")

        for lang in RECEIVER_LANGS:
            sub_c, del_c, ins_c = rx_costs[lang]
            for s, c, a16, wdur in rendered_ho:
                wav = apply_channel(a16, "room_10db", f"ho_{gid}_{s}_{c['carrier_id']}", SEED)
                _, hyp = transcribe_whisper(wav, size="large-v3-turbo", lang=lang, initial_prompt=prompt_ho)
                hyp_ids = np.array([PHONEME_TO_ID[p] for p in hyp], dtype=np.int32)
                dec500 = viterbi_segment_stream(hyp_ids, lex500["lex_mat"], lex500["lex_lens"], sub_c, del_c, ins_c, word_penalty=0.25).tolist()
                acc500 = word_sequence_accuracy(c["word_idxs"], dec500)
                heldout_rows.append(
                    {
                        "gid": gid,
                        "sender": s,
                        "receiver": lang,
                        "whisper_size": "large-v3-turbo",
                        "carrier_id": c["carrier_id"],
                        "word_acc_500": round(acc500, 4),
                        "word_dur_s": round(wdur, 4),
                    }
                )
                # N=2000 sensitivity on first 20 carriers (100 words/pair)
                if c["carrier_id"] < 20:
                    ref_local = [w - 60 for w in c["word_idxs"]]
                    dec2000 = viterbi_segment_stream(hyp_ids, sens_mat, sens_lens, sub_c, del_c, ins_c, word_penalty=0.25).tolist()
                    acc2000 = word_sequence_accuracy(ref_local, dec2000)
                    sens_rows.append({"gid": gid, "sender": s, "receiver": lang, "word_acc_2000": round(acc2000, 4), "word_dur_s": round(wdur, 4)})

    ho_df = pd.DataFrame(heldout_rows)
    ho_df.to_csv(E2_DIR / "e2_heldout_finalists.csv", index=False)
    sens_df = pd.DataFrame(sens_rows)
    sens_df.to_csv(E2_DIR / "e2_n2000_sensitivity.csv", index=False)

    ho_summary = {}
    for gid in [winner_gid, runner_up_gid]:
        sub = ho_df[ho_df["gid"] == gid]
        pair_means = sub.groupby(["sender", "receiver"])["word_acc_500"].mean()
        worst_pair = pair_means.idxmin()
        mean_acc = float(sub["word_acc_500"].mean())
        ci_lo, ci_hi = bootstrap_ci(sub["word_acc_500"].to_numpy())
        mean_dur = float(sub["word_dur_s"].mean())
        ir500 = (math.log2(500) / max(mean_dur, 0.05)) * mean_acc

        sub2k = sens_df[sens_df["gid"] == gid]
        acc2k = float(sub2k["word_acc_2000"].mean())
        ir2k = (math.log2(2000) / max(mean_dur, 0.05)) * acc2k
        ho_summary[gid] = {
            "mean_acc_500": round(mean_acc, 4),
            "ci_95": [ci_lo, ci_hi],
            "worst_pair": f"{worst_pair[0]}->{worst_pair[1]}",
            "worst_pair_acc": round(float(pair_means.min()), 4),
            "worst_rx_marginal": round(float(sub.groupby("receiver")["word_acc_500"].mean().min()), 4),
            "worst_tx_marginal": round(float(sub.groupby("sender")["word_acc_500"].mean().min()), 4),
            "mean_dur_s": round(mean_dur, 4),
            "info_rate_500_bps": round(ir500, 3),
            "n2000_mean_acc": round(acc2k, 4),
            "n2000_ir_bps": round(ir2k, 3),
        }
    (E2_DIR / "e2_heldout_summary.json").write_text(json.dumps(ho_summary, indent=2), encoding="utf-8")
    print(f"[E2 HELD-OUT] Done in {time.time()-t_ho:.1f}s!\n{json.dumps(ho_summary, indent=2)}")

    # =========================================================================
    # E6: FIXED STRESS PLACEMENT & ACOUSTIC RENDER VERIFICATION (ON WINNER)
    # =========================================================================
    print(f"\n[E6] Testing fixed stress placements (initial, penultimate, final) on {winner_gid}...")
    t_e6 = time.time()
    e6_rows = []
    stress_features_by_sender = {s: ([], []) for s in SENDERS}
    prompt_win = ", ".join(word_to_prompt_ascii(win_lex["words_syllables"][i]) for i in range(60, 110))

    for smode in ["initial", "penultimate", "final"]:
        e6_carriers = build_carriers_from_lexicon(win_lex, list(range(60, 110)), stress_mode=smode, group_size=5)
        accs = []
        beats = []
        for s in SENDERS:
            for c in e6_carriers:
                torch.manual_seed(SEED)
                out = KPipeline.infer(model, c["kokoro_ps"], voice_packs[s], speed=1.0)
                a24 = out.audio.detach().cpu().numpy().astype(np.float32)
                a16 = resample_to_16k(a24)
                beats.append(compute_beat_strength(a16)["beat_strength"])
                # Extract simple acoustic feature vector from pred_dur split across syllables for render check
                pdur = out.pred_dur.detach().cpu().numpy()[1:-1]
                if len(pdur) >= 6:
                    thirds = np.array_split(pdur, 3)
                    feat = [float(np.mean(t)) for t in thirds] + [float(np.max(t)) for t in thirds]
                    stress_features_by_sender[s][0].append(feat)
                    stress_features_by_sender[s][1].append(smode)
                # Decode on 3 representative receivers (en, ja, zh) for speed + accuracy check
                for lang in ["en", "ja", "zh"]:
                    sub_c, del_c, ins_c = rx_costs[lang]
                    wav = apply_channel(a16, "room_10db", f"e6_{smode}_{s}_{c['carrier_id']}", SEED)
                    _, hyp = transcribe_whisper(wav, size="large-v3-turbo", lang=lang, initial_prompt=prompt_win)
                    hyp_ids = np.array([PHONEME_TO_ID[p] for p in hyp], dtype=np.int32)
                    dec = viterbi_segment_stream(hyp_ids, win_lex["lex_mat"], win_lex["lex_lens"], sub_c, del_c, ins_c, word_penalty=0.25).tolist()
                    accs.append(word_sequence_accuracy(c["word_idxs"], dec))
        e6_rows.append(
            {
                "stress_mode": smode,
                "mean_acc": round(float(np.mean(accs)), 4),
                "mean_beat_strength": round(float(np.mean(beats)), 3),
            }
        )

    # Confirm Kokoro renders fixed stress acoustically across all 6 senders via 5-fold CV classifier
    sender_clf_scores = {}
    for s, (X, y) in stress_features_by_sender.items():
        clf = LogisticRegression(max_iter=500)
        cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED)
        scores = cross_val_score(clf, np.array(X), np.array(y), cv=cv)
        sender_clf_scores[s] = round(float(np.mean(scores)), 3)

    e6_df = pd.DataFrame(e6_rows).sort_values(["mean_acc", "mean_beat_strength"], ascending=[False, False])
    e6_df.to_csv(E6_DIR / "e6_stress_placement.csv", index=False)
    (E6_DIR / "e6_acoustic_render_check.json").write_text(json.dumps(sender_clf_scores, indent=2), encoding="utf-8")
    best_stress = str(e6_df.iloc[0]["stress_mode"])
    print(f"[E6] Done in {time.time()-t_e6:.1f}s! Best fixed stress: {best_stress} | acoustic render CV={sender_clf_scores}")

    # =========================================================================
    # E7: SPEAKING-RATE SWEEP (0.8, 1.0, 1.2, 1.4) ON WINNER & RUNNER-UP
    # =========================================================================
    print(f"\n[E7] Running speaking-rate sweep (0.8, 1.0, 1.2, 1.4)...")
    t_e7 = time.time()
    e7_rows = []
    for gid in [winner_gid, runner_up_gid]:
        lex = lexicons_500[gid]
        carriers = build_carriers_from_lexicon(lex, list(range(60, 110)), stress_mode=best_stress, group_size=5)
        prompt_g = ", ".join(word_to_prompt_ascii(lex["words_syllables"][i]) for i in range(60, 110))
        for spd in [0.8, 1.0, 1.2, 1.4]:
            rendered_spd = []
            for s in SENDERS:
                for c in carriers:
                    torch.manual_seed(SEED)
                    out = KPipeline.infer(model, c["kokoro_ps"], voice_packs[s], speed=spd)
                    a24 = out.audio.detach().cpu().numpy().astype(np.float32)
                    a16 = resample_to_16k(a24)
                    wdur = (len(a24) / float(SR_KOKORO)) / 5.0
                    rendered_spd.append((s, c, a16, wdur))
            for lang in RECEIVER_LANGS:
                sub_c, del_c, ins_c = rx_costs[lang]
                for s, c, a16, wdur in rendered_spd:
                    wav = apply_channel(a16, "room_10db", f"e7_{gid}_{spd}_{s}_{c['carrier_id']}", SEED)
                    _, hyp = transcribe_whisper(wav, size="large-v3-turbo", lang=lang, initial_prompt=prompt_g)
                    hyp_ids = np.array([PHONEME_TO_ID[p] for p in hyp], dtype=np.int32)
                    dec = viterbi_segment_stream(hyp_ids, lex["lex_mat"], lex["lex_lens"], sub_c, del_c, ins_c, word_penalty=0.25).tolist()
                    acc = word_sequence_accuracy(c["word_idxs"], dec)
                    e7_rows.append({"gid": gid, "speed": spd, "sender": s, "receiver": lang, "word_acc": round(acc, 4), "word_dur_s": round(wdur, 4)})
    e7_df = pd.DataFrame(e7_rows)
    e7_df.to_csv(E7_DIR / "e7_speed_raw.csv", index=False)
    e7_sum = (
        e7_df.groupby(["gid", "speed"], as_index=False)
        .agg(mean_acc=("word_acc", "mean"), mean_dur_s=("word_dur_s", "mean"))
    )
    worst_rx_e7 = e7_df.groupby(["gid", "speed", "receiver"])["word_acc"].mean().groupby(["gid", "speed"]).min().reset_index(name="worst_rx_acc")
    e7_sum = e7_sum.merge(worst_rx_e7, on=["gid", "speed"])
    e7_sum["info_rate_bps"] = ((math.log2(500) / e7_sum["mean_dur_s"]) * e7_sum["mean_acc"]).round(3)
    e7_sum["meets_floor"] = e7_sum["worst_rx_acc"] >= locked_floor
    e7_sum.to_csv(E7_DIR / "e7_speed_summary.csv", index=False)
    print(f"[E7] Done in {time.time()-t_e7:.1f}s!\n{e7_sum.to_string(index=False)}")

    # =========================================================================
    # E8: PUNCTUATION PACING AS PHRASING TOOL (ON WINNER)
    # =========================================================================
    print(f"\n[E8] Testing phrasing lengths (2, 3, 4, 6, 8) x delimiters at room_10db & room_5db...")
    t_e8 = time.time()
    e8_rows = []
    delims = {"space": " ", "comma": ", ", "semicolon": "; ", "emdash": " — "}
    for plen in [2, 3, 4, 6, 8]:
        word_idxs = list(range(60, 60 + plen * 4))  # 4 phrases per length
        for dname, dstr in delims.items():
            phrases = []
            for p_i in range(4):
                wids = word_idxs[p_i * plen : (p_i + 1) * plen]
                ps = dstr.join(apply_fixed_stress(win_lex["words_syllables"][w], best_stress) for w in wids) + "."
                phrases.append((p_i, wids, ps))
            for cond in ["room_10db", "room_5db"]:
                for s in SENDERS:
                    for p_i, wids, ps in phrases:
                        torch.manual_seed(SEED)
                        out = KPipeline.infer(model, ps, voice_packs[s], speed=1.0)
                        a24 = out.audio.detach().cpu().numpy().astype(np.float32)
                        a16 = resample_to_16k(a24)
                        dur_s = len(a24) / float(SR_KOKORO)
                        for lang in ["en", "es", "fr", "it", "ja", "zh"]:
                            sub_c, del_c, ins_c = rx_costs[lang]
                            wav = apply_channel(a16, cond, f"e8_{plen}_{dname}_{cond}_{s}_{p_i}", SEED)
                            _, hyp = transcribe_whisper(wav, size="large-v3-turbo", lang=lang, initial_prompt=prompt_win)
                            hyp_ids = np.array([PHONEME_TO_ID[p] for p in hyp], dtype=np.int32)
                            dec = viterbi_segment_stream(hyp_ids, win_lex["lex_mat"], win_lex["lex_lens"], sub_c, del_c, ins_c, word_penalty=0.25).tolist()
                            acc = word_sequence_accuracy(wids, dec)
                            acc_wps = (acc * len(wids)) / max(dur_s, 0.05)
                            e8_rows.append(
                                {
                                    "phrase_len": plen,
                                    "delimiter": dname,
                                    "condition": cond,
                                    "sender": s,
                                    "receiver": lang,
                                    "word_acc": round(acc, 4),
                                    "dur_s": round(dur_s, 4),
                                    "acc_words_per_s": round(acc_wps, 3),
                                }
                            )
    e8_df = pd.DataFrame(e8_rows)
    e8_df.to_csv(E8_DIR / "e8_phrasing_raw.csv", index=False)
    e8_sum = (
        e8_df.groupby(["condition", "phrase_len", "delimiter"], as_index=False)
        .agg(mean_acc=("word_acc", "mean"), mean_acc_wps=("acc_words_per_s", "mean"))
        .sort_values(["condition", "mean_acc_wps"], ascending=[True, False])
        .round(4)
    )
    e8_sum.to_csv(E8_DIR / "e8_phrasing_summary.csv", index=False)
    print(f"[E8] Done in {time.time()-t_e8:.1f}s!")
    print(e8_sum.head(10).to_string(index=False))
    print(f"\nALL E2/E5/E6/E7/E8 COMPLETE in {time.time()-t0:.1f}s!")


if __name__ == "__main__":
    main()
