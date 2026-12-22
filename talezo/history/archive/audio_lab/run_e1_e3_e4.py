"""Run E1 (Unit Channel Matrix), E3 (Vowel-Sequence Admission), and E4 (Junctions & Boundaries)
in strict pre-registered order (PREREG.md).
"""
from collections import Counter, defaultdict
from pathlib import Path
import json
import random
import time
import numpy as np
import pandas as pd
import torch
from huggingface_hub import hf_hub_download
from kokoro import KModel, KPipeline

from audio_channel import apply_channel, resample_to_16k
from decoder import align_sequences
from g2p_mapper import CONSONANTS_20, PHONEMES_25, PHONEME_TO_ID, VOWELS_5
from whisper_runner import RECEIVER_LANGS, Wav2Vec2Control, transcribe_whisper

LAB_DIR = Path(__file__).resolve().parent.parent
RESULTS_DIR = LAB_DIR / "eval_results"
E1_DIR = RESULTS_DIR / "e1"
E3_DIR = RESULTS_DIR / "e3"
E4_DIR = RESULTS_DIR / "e4"

KOKORO_REPO = "hexgrad/Kokoro-82M"
SENDERS = ["af_heart", "am_michael", "ef_dora", "ff_siwis", "if_sara", "jf_alpha"]
SEED = 42


def stress_vowel(syll: str) -> str:
    """Place Kokoro pre-vowel stress ˈ immediately before the first vowel (D10)."""
    for i, ch in enumerate(syll):
        if ch in VOWELS_5:
            return syll[:i] + "ˈ" + syll[i:]
    return syll


def build_e1_units() -> list[dict]:
    """Construct all 530 pre-registered E1 units + hiatus variants."""
    units = []
    # 1. V (5)
    for v in VOWELS_5:
        units.append({"group": "V", "unit": v, "kokoro": f"ˈ{v}", "ref": [v]})

    # 2. CV (100; ŋ in onset tagged as negative control)
    for c in CONSONANTS_20:
        for v in VOWELS_5:
            grp = "CV_ng_neg" if c == "ŋ" else "CV"
            units.append({"group": grp, "unit": c + v, "kokoro": f"{c}ˈ{v}", "ref": [c, v]})

    # 3. CVN (300: 20 onsets x 5 vowels x {m, n, ŋ})
    for c in CONSONANTS_20:
        for v in VOWELS_5:
            for n in ["m", "n", "ŋ"]:
                grp = "CVN_ng_onset_neg" if c == "ŋ" else "CVN"
                units.append({"group": grp, "unit": c + v + n, "kokoro": f"{c}ˈ{v}{n}", "ref": [c, v, n]})

    # 4. VN (15)
    for v in VOWELS_5:
        for n in ["m", "n", "ŋ"]:
            units.append({"group": "VN", "unit": v + n, "kokoro": f"ˈ{v}{n}", "ref": [v, n]})

    # 5. VV (25 ordered pairs — tautosyllabic in p_ frame + hiatus in p_t_ comparison)
    for v1 in VOWELS_5:
        for v2 in VOWELS_5:
            units.append({"group": "VV_diph", "unit": f"p{v1}{v2}", "vv_pair": v1 + v2, "kokoro": f"pˈ{v1}{v2}", "ref": ["p", v1, v2]})
            units.append({"group": "VV_hiatus", "unit": f"p{v1}.{v2}", "vv_pair": v1 + v2, "kokoro": f"p{v1}ˈ{v2}", "ref": ["p", v1, v2]})

    # 6. Glide-contrast controls (25)
    for v1 in ["i", "u"]:
        g = "j" if v1 == "i" else "w"
        for v2 in VOWELS_5:
            units.append({"group": "GLIDE_on", "unit": f"p{g}{v2}", "vv_pair": v1 + v2, "kokoro": f"p{g}ˈ{v2}", "ref": ["p", g, v2]})
            units.append({"group": "GLIDE_off", "unit": f"p{v2}{g}", "vv_pair": v2 + v1, "kokoro": f"pˈ{v2}{g}", "ref": ["p", v2, g]})
    # Extra 5 pure jV/wV
    for v in VOWELS_5:
        units.append({"group": "GLIDE_bare", "unit": f"j{v}", "vv_pair": "i" + v, "kokoro": f"jˈ{v}", "ref": ["j", v]})

    # 7. Extended codas (60: 30 {l,r,s} + 30 stops {p,t,k,b,d,ɡ})
    rng = random.Random(SEED)
    onsets_clean = [c for c in CONSONANTS_20 if c != "ŋ"]
    for coda in ["l", "r", "s"]:
        for _ in range(10):
            c = rng.choice(onsets_clean)
            v = rng.choice(VOWELS_5)
            units.append({"group": "CODA_lrs", "unit": c + v + coda, "coda": coda, "kokoro": f"{c}ˈ{v}{coda}", "ref": [c, v, coda]})
    for coda in ["p", "t", "k", "b", "d", "ɡ"]:
        for _ in range(5):
            c = rng.choice(onsets_clean)
            v = rng.choice(VOWELS_5)
            units.append({"group": "CODA_stop", "unit": c + v + coda, "coda": coda, "kokoro": f"{c}ˈ{v}{coda}", "ref": [c, v, coda]})

    return units


def pack_into_carriers(units: list[dict], group_size: int = 5, seed: int = SEED) -> list[dict]:
    """Pack units into randomized 5-item comma-separated nonce lists, logging position and neighbors."""
    rng = random.Random(seed)
    shuffled = list(units)
    rng.shuffle(shuffled)
    carriers = []
    for cid in range(0, len(shuffled), group_size):
        chunk = shuffled[cid : cid + group_size]
        if len(chunk) < group_size:
            # Pad with neutral items from start to keep 5-item list length uniform
            pad_needed = group_size - len(chunk)
            chunk = chunk + shuffled[:pad_needed]
        ps = ", ".join(u["kokoro"] for u in chunk) + "."
        ref_full = [p for u in chunk for p in u["ref"]]
        carriers.append(
            {
                "carrier_id": len(carriers),
                "kokoro_ps": ps,
                "items": chunk,
                "ref_full": ref_full,
                "has_vv": any(u.get("group", "").startswith(("VV", "GLIDE")) for u in chunk),
            }
        )
    return carriers


def build_e4_junctions() -> list[dict]:
    """Build E4 junction test items: nasal+onset, nasal+vowel, V#V, N#V, identical boundaries."""
    items = []
    # 1. Nasal coda {m, n, ŋ} + 19 onsets + 5 vowels (72 junctions)
    for nas in ["m", "n", "ŋ"]:
        for nxt in [c for c in CONSONANTS_20 if c != "ŋ"] + VOWELS_5:
            if nxt in VOWELS_5:
                ps = f"pˈa{nas}{nxt}"
                ref = ["p", "a", nas, nxt]
                jtype = "N_V"
            else:
                ps = f"pˈa{nas}{nxt}a"
                ref = ["p", "a", nas, nxt, "a"]
                jtype = "N_C"
            items.append({"jtype": jtype, "junction": f"{nas}+{nxt}", "kokoro": ps, "ref": ref})

    # 2. Cross-word V#V hiatus vs N#V resyllabification (10 + 10)
    for v1, v2 in [("a", "i"), ("a", "u"), ("e", "a"), ("i", "o"), ("o", "a"), ("u", "e"), ("a", "a"), ("i", "i"), ("o", "o"), ("u", "u")]:
        items.append({"jtype": "V_hash_V", "junction": f"{v1}#{v2}", "kokoro": f"pˈa{v1} ˈ{v2}ta", "ref": ["p", "a", v1, v2, "t", "a"]})
    for nas in ["m", "n", "ŋ"]:
        for v2 in ["a", "i", "u"]:
            items.append({"jtype": "N_hash_V", "junction": f"{nas}#{v2}", "kokoro": f"pˈa{nas} ˈ{v2}ta", "ref": ["p", "a", nas, v2, "t", "a"]})

    # 3. Identical consonants across boundary (8)
    for c in ["p", "t", "k", "m", "n", "s", "l", "r"]:
        items.append({"jtype": "IDENT_C", "junction": f"{c}#{c}", "kokoro": f"pˈa{c} {c}ˈa", "ref": ["p", "a", c, c, "a"]})
    return items


def learn_confusion_costs(pair_counts_by_rx: dict[str, Counter]) -> dict:
    """Convert receiver confusion counts into smoothed negative log-likelihood edit costs."""
    costs = {}
    for rx, cnt in pair_counts_by_rx.items():
        # Sub matrix 25x25
        sub = np.ones((25, 25), dtype=np.float32)
        del_c = np.ones(25, dtype=np.float32)
        ins_c = np.ones(25, dtype=np.float32)

        ref_totals = Counter()
        ins_counts = Counter()
        total_ins = 0
        total_ref = 0
        for (r, h), c in cnt.items():
            if r == "<INS>":
                if h in PHONEME_TO_ID:
                    ins_counts[h] += c
                    total_ins += c
            elif r in PHONEME_TO_ID:
                ref_totals[r] += c
                total_ref += c

        for i, p_ref in enumerate(PHONEMES_25):
            tot = ref_totals[p_ref] + 26.0 * 0.5  # Laplace smoothing
            for j, p_hyp in enumerate(PHONEMES_25):
                if i == j:
                    sub[i, j] = 0.0
                else:
                    prob = (cnt.get((p_ref, p_hyp), 0) + 0.5) / tot
                    # Higher confusion prob -> lower substitution cost (normalized to [0.25, 1.5])
                    cost = float(np.clip(-np.log(prob) / 4.0, 0.25, 1.5))
                    sub[i, j] = round(cost, 4)
            p_del = (cnt.get((p_ref, "<DEL>"), 0) + 0.5) / tot
            del_c[i] = round(float(np.clip(-np.log(p_del) / 4.0, 0.4, 1.5)), 4)

        for j, p_hyp in enumerate(PHONEMES_25):
            p_ins = (ins_counts[p_hyp] + 0.5) / (max(total_ref, 1) + 25.0 * 0.5)
            ins_c[j] = round(float(np.clip(-np.log(p_ins) / 4.5, 0.35, 1.5)), 4)

        costs[rx] = {
            "sub_cost": sub.tolist(),
            "del_cost": del_c.tolist(),
            "ins_cost": ins_c.tolist(),
        }
    return costs


def main() -> None:
    for d in (E1_DIR, E3_DIR, E4_DIR):
        d.mkdir(parents=True, exist_ok=True)

    print("Loading Kokoro-82M + 6 senders + wav2vec2 control (offline cache)...")
    model = KModel(repo_id=KOKORO_REPO).to("cpu").eval()
    voice_packs = {}
    for v in SENDERS:
        vp = hf_hub_download(repo_id=KOKORO_REPO, filename=f"voices/{v}.pt", local_files_only=True)
        voice_packs[v] = torch.load(vp, weights_only=True, map_location="cpu")
    w2v = Wav2Vec2Control(LAB_DIR / "asr_vocab.json")

    # =========================================================================
    # E1: FULL CHANNEL MATRIX (UNITS)
    # =========================================================================
    t0 = time.time()
    e1_units = build_e1_units()
    carriers = pack_into_carriers(e1_units, group_size=5, seed=SEED)
    print(f"\n[E1] Built {len(e1_units)} units packed into {len(carriers)} 5-item carriers.")

    # Render all carriers x 6 senders (clean 16kHz in memory)
    rendered_e1 = []
    for s in SENDERS:
        for c in carriers:
            torch.manual_seed(SEED)
            out = KPipeline.infer(model, c["kokoro_ps"], voice_packs[s], speed=1.0)
            audio_16k = resample_to_16k(out.audio.detach().cpu().numpy().astype(np.float32))
            rendered_e1.append((s, c, audio_16k))
    print(f"[E1] Rendered {len(rendered_e1)} clips in {time.time()-t0:.1f}s.")

    # Stratified 25% carrier IDs for clean / room_20db / room_5db / tiny SNR & size curves
    # Always include ALL carriers containing VV/GLIDE items!
    strat_ids = {c["carrier_id"] for c in carriers if c["has_vv"] or (c["carrier_id"] % 4 == 0)}

    e1_rows = []
    pair_counts_by_rx: dict[str, Counter] = defaultdict(Counter)

    # 1. Language-neutral wav2vec2 control on all E1 clips (room_10db + clean on strat)
    print("[E1] Running wav2vec2 control...")
    t_w2v = time.time()
    for s, c, a16 in rendered_e1:
        for cond in (["clean", "room_10db"] if c["carrier_id"] in strat_ids else ["room_10db"]):
            wav = apply_channel(a16, cond, f"e1_{s}_{c['carrier_id']}", SEED)
            raw, hyp = w2v.transcribe_to_25(wav)
            al = align_sequences(c["ref_full"], hyp)
            if cond == "room_10db":
                for pair in al["pairs"]:
                    pair_counts_by_rx["wav2vec2"][pair] += 1
            e1_rows.append(
                {
                    "sender": s,
                    "receiver": "wav2vec2",
                    "whisper_size": "wav2vec2",
                    "condition": cond,
                    "carrier_id": c["carrier_id"],
                    "has_vv": c["has_vv"],
                    "per": round(al["per"], 4),
                    "subs": al["subs"],
                    "dels": al["dels"],
                    "ins": al["ins"],
                    "n_ref": al["n_ref"],
                    "epenthesis_rate": round(al["ins"] / max(al["n_ref"], 1), 4),
                    "hyp_p25": "".join(hyp),
                    "ref_p25": "".join(c["ref_full"]),
                }
            )
    print(f"[E1] wav2vec2 control done in {time.time()-t_w2v:.1f}s.")

    # 2. Whisper receivers across all 6 languages
    # Primary: large-v3-turbo at room_10db on 100% of clips; small & tiny & clean/20/5dB on strat_ids
    eval_schedule = [
        ("large-v3-turbo", "room_10db", False),   # 100% of carriers (all 530 units x 6 senders x 6 receivers)
        ("small", "room_10db", True),             # strat (all VV/GLIDE + 25% of others)
        ("large-v3-turbo", "clean", True),        # strat clean baseline
        ("large-v3-turbo", "room_20db", True),    # strat SNR curve
        ("large-v3-turbo", "room_5db", True),     # strat SNR curve
        ("tiny", "room_10db", True),              # strat weak ear
    ]

    vv_records = []  # Detailed per-VV-carrier records for E3

    for wsize, cond, strat_only in eval_schedule:
        t_pass = time.time()
        subset = [(s, c, a16) for (s, c, a16) in rendered_e1 if (not strat_only or c["carrier_id"] in strat_ids)]
        print(f"[E1] Whisper {wsize:14s} | {cond:9s} | {len(subset)} clips x 6 langs...")
        for lang in RECEIVER_LANGS:
            for s, c, a16 in subset:
                wav = apply_channel(a16, cond, f"e1_{s}_{c['carrier_id']}", SEED)
                txt, hyp = transcribe_whisper(wav, size=wsize, lang=lang, initial_prompt=None)
                al = align_sequences(c["ref_full"], hyp)
                if wsize == "large-v3-turbo" and cond == "room_10db":
                    for pair in al["pairs"]:
                        pair_counts_by_rx[lang][pair] += 1
                e1_rows.append(
                    {
                        "sender": s,
                        "receiver": lang,
                        "whisper_size": wsize,
                        "condition": cond,
                        "carrier_id": c["carrier_id"],
                        "has_vv": c["has_vv"],
                        "per": round(al["per"], 4),
                        "subs": al["subs"],
                        "dels": al["dels"],
                        "ins": al["ins"],
                        "n_ref": al["n_ref"],
                        "epenthesis_rate": round(al["ins"] / max(al["n_ref"], 1), 4),
                        "hyp_p25": "".join(hyp),
                        "ref_p25": "".join(c["ref_full"]),
                    }
                )
                if cond == "room_10db" and wsize in ("large-v3-turbo", "small") and c["has_vv"]:
                    vv_records.append(
                        {
                            "sender": s,
                            "receiver": lang,
                            "whisper_size": wsize,
                            "carrier_id": c["carrier_id"],
                            "items": c["items"],
                            "hyp_p25": hyp,
                        }
                    )
        print(f"     done in {time.time()-t_pass:.1f}s")

    e1_df = pd.DataFrame(e1_rows)
    e1_df.to_csv(E1_DIR / "e1_results.csv", index=False)

    costs = learn_confusion_costs(pair_counts_by_rx)
    (E1_DIR / "e1_confusion_costs.json").write_text(json.dumps(costs, indent=2), encoding="utf-8")

    # Save E1 summary table by receiver & condition
    e1_sum = (
        e1_df.groupby(["whisper_size", "condition", "receiver"], as_index=False)
        .agg(mean_per=("per", "mean"), mean_epenthesis=("epenthesis_rate", "mean"))
        .round(4)
    )
    e1_sum.to_csv(E1_DIR / "e1_summary.csv", index=False)
    print("\n=== E1 SUMMARY (room_10db, large-v3-turbo + wav2vec2) ===")
    print(e1_sum[(e1_sum["condition"] == "room_10db") & (e1_sum["whisper_size"].isin(["large-v3-turbo", "wav2vec2"]))].to_string(index=False))

    # =========================================================================
    # E3: VOWEL-SEQUENCE ADMISSION (from E1 VV + GLIDE items)
    # =========================================================================
    print("\n[E3] Evaluating 25 ordered vowel pairs + glide collisions...")
    vv_stats = defaultdict(lambda: {"diph_rx": defaultdict(list), "diph_tx": defaultdict(list), "hiat_rx": defaultdict(list), "glide_coll": []})

    for rec in vv_records:
        hyp_str = "".join(rec["hyp_p25"])
        for it in rec["items"]:
            grp = it["group"]
            if grp == "VV_diph":
                pair = it["vv_pair"]
                hit = 1.0 if pair in hyp_str else 0.0
                # Check if glide-inserted (e.g. ia -> ja, ua -> wa)
                g_alt = pair.replace("i", "j", 1) if pair.startswith("i") else (pair.replace("u", "w", 1) if pair.startswith("u") else "")
                coll = 1.0 if (g_alt and g_alt in hyp_str and pair not in hyp_str) else 0.0
                vv_stats[pair]["diph_rx"][rec["receiver"]].append(hit)
                vv_stats[pair]["diph_tx"][rec["sender"]].append(hit)
                vv_stats[pair]["glide_coll"].append(coll)
            elif grp == "VV_hiatus":
                pair = it["vv_pair"]
                hit = 1.0 if pair in hyp_str else 0.0
                vv_stats[pair]["hiat_rx"][rec["receiver"]].append(hit)

    e3_rows = []
    admitted_vv = []
    for v1 in VOWELS_5:
        for v2 in VOWELS_5:
            pair = v1 + v2
            st = vv_stats[pair]
            rx_means = {k: float(np.mean(v)) for k, v in st["diph_rx"].items()}
            tx_means = {k: float(np.mean(v)) for k, v in st["diph_tx"].items()}
            hiat_means = {k: float(np.mean(v)) for k, v in st["hiat_rx"].items()}
            rx_pass = sum(1 for val in rx_means.values() if val >= 0.5)
            tx_pass = sum(1 for val in tx_means.values() if val >= 0.5)
            coll_rate = float(np.mean(st["glide_coll"])) if st["glide_coll"] else 0.0
            mean_diph = float(np.mean(list(rx_means.values()))) if rx_means else 0.0
            mean_hiat = float(np.mean(list(hiat_means.values()))) if hiat_means else 0.0
            admitted = bool(v1 != v2 and rx_pass >= 4 and tx_pass >= 4 and coll_rate < 0.15)
            if admitted:
                admitted_vv.append(pair)
            e3_rows.append(
                {
                    "pair": pair,
                    "identical": v1 == v2,
                    "diph_mean": round(mean_diph, 3),
                    "hiatus_mean": round(mean_hiat, 3),
                    "rx_pass_of_6": rx_pass,
                    "tx_pass_of_6": tx_pass,
                    "glide_collision": round(coll_rate, 3),
                    "admitted": admitted,
                }
            )
    e3_df = pd.DataFrame(e3_rows).sort_values(["admitted", "diph_mean"], ascending=[False, False])
    e3_df.to_csv(E3_DIR / "e3_vowel_admission.csv", index=False)
    (E3_DIR / "e3_admitted.json").write_text(json.dumps({"admitted_vv": admitted_vv}, indent=2), encoding="utf-8")
    print(f"[E3] Admitted {len(admitted_vv)} vowel sequences: {admitted_vv}")

    # =========================================================================
    # E4: JUNCTIONS & BOUNDARIES
    # =========================================================================
    print("\n[E4] Running junction & boundary evaluation...")
    t_e4 = time.time()
    e4_items = build_e4_junctions()
    e4_carriers = pack_into_carriers(e4_items, group_size=5, seed=SEED + 4)
    e4_rendered = []
    for s in SENDERS:
        for c in e4_carriers:
            torch.manual_seed(SEED)
            out = KPipeline.infer(model, c["kokoro_ps"], voice_packs[s], speed=1.0)
            a16 = resample_to_16k(out.audio.detach().cpu().numpy().astype(np.float32))
            e4_rendered.append((s, c, a16))

    junc_err = defaultdict(lambda: defaultdict(list))  # junction -> receiver -> [err_flag]
    junc_meta = {it["junction"]: it["jtype"] for it in e4_items}

    for lang in RECEIVER_LANGS:
        for s, c, a16 in e4_rendered:
            wav = apply_channel(a16, "room_10db", f"e4_{s}_{c['carrier_id']}", SEED)
            _, hyp = transcribe_whisper(wav, size="large-v3-turbo", lang=lang, initial_prompt=None)
            hyp_str = "".join(hyp)
            for it in c["items"]:
                target_sub = "".join(it["ref"][1:])  # core junction + context
                # Check if the 2-phoneme junction itself survived intact
                j_phones = it["junction"].replace("+", "").replace("#", "")
                ok = 1.0 if j_phones in hyp_str else 0.0
                junc_err[it["junction"]][lang].append(1.0 - ok)

    e4_rows = []
    illegal_junctions = []
    for junc, rx_dict in junc_err.items():
        rx_rates = {k: float(np.mean(v)) for k, v in rx_dict.items()}
        worst_rx = max(rx_rates, key=rx_rates.get)
        worst_err = rx_rates[worst_rx]
        mean_err = float(np.mean(list(rx_rates.values())))
        is_illegal = bool(worst_err > 0.25)
        if is_illegal:
            illegal_junctions.append(junc)
        e4_rows.append(
            {
                "jtype": junc_meta[junc],
                "junction": junc,
                "mean_err": round(mean_err, 3),
                "worst_rx": worst_rx,
                "worst_err": round(worst_err, 3),
                "illegal": is_illegal,
            }
        )
    e4_df = pd.DataFrame(e4_rows).sort_values(["jtype", "worst_err"], ascending=[True, False])
    e4_df.to_csv(E4_DIR / "e4_junctions.csv", index=False)
    (E4_DIR / "e4_illegal_junctions.json").write_text(
        json.dumps({"illegal_junctions": illegal_junctions, "n_illegal": len(illegal_junctions), "n_total": len(e4_rows)}, indent=2),
        encoding="utf-8",
    )
    print(f"[E4] Done in {time.time()-t_e4:.1f}s! Flagged {len(illegal_junctions)}/{len(e4_rows)} junctions as illegal (>25% worst-rx error).")
    print(f"\nE1 + E3 + E4 complete in {time.time()-t0:.1f}s!")


if __name__ == "__main__":
    main()
