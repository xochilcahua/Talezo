#!/usr/bin/env python3
"""Lightweight pure-CPU E1 acoustic separation checker for Talezo v1.0.

Pure Python stdlib only (no numpy/pandas/torch). Performs:
  (a) E1 confusion-cost analysis of all post-battery roots against all 497 roots
      in language/talezo_dictionary_v1_0_en.csv (flagging high-risk & safety-critical pairs).
  (b) E1 confusion-cost analysis of all curated 2-syllable names against all
      497 roots and against each other (plus name+suffix=root collision check).
  (c) Greedy max-min acoustic separation to select:
      - Optimal 64-syllable subset from SYLLABLES_93 for Base-64 CV
      - Optimal 16-syllable subset from SYLLABLES_93 for Base-16 (Hex)
      - Optimal 16-root set for Base-16 (both unconstrained & 0-9 + 6 coined)
  (d) Deterministic 1-syllable weighted checksum over GF(64) and GF(16), with
      exhaustive + randomized unit verification proving 100% single-syllable
      substitution detection and 100% adjacent-transposition detection.

Writes its JSON report to the system temporary folder by default (see --out).
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import random
import sys
import tempfile
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
WORKSPACE_ROOT = SCRIPT_DIR.parent.parent
VALIDATORS_DIR = WORKSPACE_ROOT / "evaluation"
if str(VALIDATORS_DIR) not in sys.path:
    sys.path.insert(0, str(VALIDATORS_DIR))

from validator import (  # noqa: E402
    EVIDS,
    PARTS,
    ROLES,
    SYLLABLES_93,
    _segment_cv_syllables,
    is_valid_name,
    load_lexicon,
)

# Locked 25-phoneme space from history/archive/audio_lab/g2p_mapper.py (D09)
CONSONANTS_20: tuple[str, ...] = (
    "p", "b", "t", "d", "k", "ɡ", "ʧ",
    "m", "n", "ŋ",
    "f", "v", "s", "z", "ʃ", "h",
    "l", "r", "j", "w",
)
VOWELS_5: tuple[str, ...] = ("a", "e", "i", "o", "u")
PHONEMES_25: tuple[str, ...] = CONSONANTS_20 + VOWELS_5
PHONEME_TO_ID: dict[str, int] = {p: i for i, p in enumerate(PHONEMES_25)}
D17_TO_IPA: dict[str, str] = {"ch": "ʧ", "sh": "ʃ", "g": "ɡ", "y": "j"}
RECEIVERS_6: tuple[str, ...] = ("en", "es", "fr", "it", "ja", "zh")
GRAMMAR_MARKERS_15: frozenset[str] = ROLES | EVIDS | PARTS

# Articulatory phonetic features for documented fallback when E1 matrix is absent
# Consonants: ("C", manner, place, voiced)
# Vowels:     ("V", height[0..2], backness[0..2], rounded[0..1])
_PHONEME_FEATURES: dict[str, tuple[Any, ...]] = {
    "p": ("C", "stop", "bilabial", 0),
    "b": ("C", "stop", "bilabial", 1),
    "t": ("C", "stop", "alveolar", 0),
    "d": ("C", "stop", "alveolar", 1),
    "k": ("C", "stop", "velar", 0),
    "ɡ": ("C", "stop", "velar", 1),
    "ʧ": ("C", "affricate", "postalveolar", 0),
    "m": ("C", "nasal", "bilabial", 1),
    "n": ("C", "nasal", "alveolar", 1),
    "ŋ": ("C", "nasal", "velar", 1),
    "f": ("C", "fricative", "labiodental", 0),
    "v": ("C", "fricative", "labiodental", 1),
    "s": ("C", "fricative", "alveolar", 0),
    "z": ("C", "fricative", "alveolar", 1),
    "ʃ": ("C", "fricative", "postalveolar", 0),
    "h": ("C", "fricative", "glottal", 0),
    "l": ("C", "liquid", "alveolar", 1),
    "r": ("C", "liquid", "alveolar", 1),
    "j": ("C", "glide", "palatal", 1),
    "w": ("C", "glide", "labiovelar", 1),
    "a": ("V", 2, 1, 0),
    "e": ("V", 1, 0, 0),
    "i": ("V", 0, 0, 0),
    "o": ("V", 1, 2, 1),
    "u": ("V", 0, 2, 1),
}

DIGIT_ROOTS_10: tuple[str, ...] = (
    "loromi",  # 0
    "zofave",  # 1
    "showino", # 2
    "hufoha",  # 3
    "vawozu",  # 4
    "rovote",  # 5
    "dawecho", # 6
    "wopime",  # 7
    "foriwa",  # 8
    "relefu",  # 9
)


def _fallback_sub_cost(p1: str, p2: str) -> float:
    """Documented articulatory feature distance fallback for unseen phoneme pairs."""
    if p1 == p2:
        return 0.0
    f1 = _PHONEME_FEATURES.get(p1)
    f2 = _PHONEME_FEATURES.get(p2)
    if f1 is None or f2 is None:
        return 1.5
    if f1[0] != f2[0]:
        return 1.5
    if f1[0] == "V":
        _, h1, b1, r1 = f1
        _, h2, b2, r2 = f2
        raw = 0.35 + 0.35 * (abs(h1 - h2) / 2.0) + 0.35 * (abs(b1 - b2) / 2.0) + 0.25 * abs(r1 - r2)
    else:
        _, m1, pl1, v1 = f1
        _, m2, pl2, v2 = f2
        raw = 0.30 + 0.55 * float(m1 != m2) + 0.45 * float(pl1 != pl2) + 0.20 * float(v1 != v2)
    return round(max(0.25, min(1.5, raw)), 4)


def word_to_phoneme_ids(word: str) -> list[int]:
    """Convert an ASCII D17 conlang root/name/syllable into PHONEMES_25 IDs."""
    syls = _segment_cv_syllables(word)
    if syls is None:
        raise ValueError(f"Invalid CV word/syllable for D17 phonotactics: {word!r}")
    ids: list[int] = []
    for syl in syls:
        onset = D17_TO_IPA.get(syl[:-1], syl[:-1])
        vowel = syl[-1]
        ids.append(PHONEME_TO_ID[onset])
        ids.append(PHONEME_TO_ID[vowel])
    return ids


class E1CostModel:
    """E1 confusion-weighted edit distance calculator with phonetic feature fallback."""

    def __init__(self, e1_costs_path: Path | None = None) -> None:
        self.source_mode = "feature_fallback"
        self.source_path: str | None = None
        self.per_receiver: dict[str, dict[str, Any]] = {}
        self.fallback_pairs_used = 0

        # Initialize with documented feature fallback
        n = len(PHONEMES_25)
        self.sub_cost: list[list[float]] = [
            [_fallback_sub_cost(PHONEMES_25[i], PHONEMES_25[j]) for j in range(n)]
            for i in range(n)
        ]
        self.del_cost: list[float] = [1.0] * n
        self.ins_cost: list[float] = [1.0] * n

        if e1_costs_path is not None and e1_costs_path.exists():
            raw = json.loads(e1_costs_path.read_text(encoding="utf-8"))
            avail_rxs = [rx for rx in RECEIVERS_6 if rx in raw]
            if len(avail_rxs) == len(RECEIVERS_6):
                self.per_receiver = {rx: raw[rx] for rx in avail_rxs}
                for i in range(n):
                    self.del_cost[i] = sum(float(raw[rx]["del_cost"][i]) for rx in avail_rxs) / len(avail_rxs)
                    self.ins_cost[i] = sum(float(raw[rx]["ins_cost"][i]) for rx in avail_rxs) / len(avail_rxs)
                    for j in range(n):
                        if i == j:
                            self.sub_cost[i][j] = 0.0
                        else:
                            vals = [float(raw[rx]["sub_cost"][i][j]) for rx in avail_rxs]
                            self.sub_cost[i][j] = sum(vals) / len(vals)
                self.source_mode = "e1_confusion_matrix_6rx"
                self.source_path = str(e1_costs_path)

    def directed_distance(self, seq_a: list[int], seq_b: list[int]) -> float:
        """Exact weighted Levenshtein distance from seq_a (ref) to seq_b (hyp)."""
        n, m = len(seq_a), len(seq_b)
        ins_c = self.ins_cost
        del_c = self.del_cost
        sub_c = self.sub_cost

        prev = [0.0] * (m + 1)
        for j in range(1, m + 1):
            prev[j] = prev[j - 1] + ins_c[seq_b[j - 1]]

        for i in range(1, n + 1):
            ai = seq_a[i - 1]
            curr = [prev[0] + del_c[ai]] + [0.0] * m
            for j in range(1, m + 1):
                bj = seq_b[j - 1]
                c_sub = prev[j - 1] + sub_c[ai][bj]
                c_del = prev[j] + del_c[ai]
                c_ins = curr[j - 1] + ins_c[bj]
                curr[j] = c_sub if c_sub <= c_del and c_sub <= c_ins else (c_del if c_del <= c_ins else c_ins)
            prev = curr
        return prev[m]

    def pair_distance(self, seq_a: list[int], seq_b: list[int]) -> tuple[float, float]:
        """Return (min_directional_dist, mean_directional_dist) for conservative & average risk."""
        dab = self.directed_distance(seq_a, seq_b)
        dba = self.directed_distance(seq_b, seq_a)
        return (dab if dab <= dba else dba), 0.5 * (dab + dba)


def _load_seed_map(seed_csv_path: Path | None) -> dict[str, dict[str, str]]:
    out: dict[str, dict[str, str]] = {}
    if seed_csv_path is None or not seed_csv_path.is_file():
        return out
    with seed_csv_path.open("r", encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            sp = (row.get("spelling") or row.get("word") or "").strip()
            if sp:
                out[sp] = {k: (v or "").strip() for k, v in row.items()}
    return out


def analyze_post_battery_roots(
    lexicon: dict[str, dict[str, str]],
    seed_map: dict[str, dict[str, str]],
    cost_model: E1CostModel,
    high_risk_threshold: float = 2.50,
) -> tuple[dict[str, dict[str, Any]], dict[str, Any]]:
    """(a) Compare all post-battery roots against all 497 roots in language/talezo_dictionary_v1_0_en.csv."""
    all_words = sorted(lexicon.keys())
    word_ids = {w: word_to_phoneme_ids(w) for w in all_words}

    # Cross-check post-battery membership using BOTH status column and lexicon_seed.csv
    post_by_status = {w for w in all_words if lexicon[w].get("status", "original") != "original"}
    post_by_seed = {
        w for w in all_words
        if w not in seed_map or seed_map[w].get("class", "") == "?" or seed_map[w].get("gloss", "").startswith("RESERVE-")
    }
    discrepancy = sorted(post_by_status ^ post_by_seed)
    post_roots = sorted(post_by_status | post_by_seed)
    original_roots = [w for w in all_words if lexicon[w].get("status", "original") == "original"]

    post_battery_map: dict[str, dict[str, Any]] = {}
    per_root_nn: list[dict[str, Any]] = []
    unordered_pairs: dict[tuple[str, str], dict[str, Any]] = {}

    for root in post_roots:
        r_ids = word_ids[root]
        r_sc = lexicon[root].get("safety_critical", "no") == "yes"
        best_dist = 1e9
        best_other = ""
        best_mean = 1e9
        best_orig_dist = 1e9
        best_orig = ""
        neighbors: list[tuple[float, str]] = []

        for other in all_words:
            if other == root:
                continue
            d_min, d_mean = cost_model.pair_distance(r_ids, word_ids[other])
            neighbors.append((d_min, other))
            if d_min < best_dist:
                best_dist = d_min
                best_mean = d_mean
                best_other = other
            if other in original_roots and d_min < best_orig_dist:
                best_orig_dist = d_min
                best_orig = other

            pair_key = (root, other) if root < other else (other, root)
            if pair_key not in unordered_pairs:
                unordered_pairs[pair_key] = {
                    "word_a": pair_key[0],
                    "word_b": pair_key[1],
                    "status_a": lexicon[pair_key[0]].get("status", ""),
                    "status_b": lexicon[pair_key[1]].get("status", ""),
                    "type_a": lexicon[pair_key[0]].get("type", ""),
                    "type_b": lexicon[pair_key[1]].get("type", ""),
                    "safety_critical_a": lexicon[pair_key[0]].get("safety_critical", "no") == "yes",
                    "safety_critical_b": lexicon[pair_key[1]].get("safety_critical", "no") == "yes",
                    "any_safety_critical": (
                        lexicon[pair_key[0]].get("safety_critical", "no") == "yes"
                        or lexicon[pair_key[1]].get("safety_critical", "no") == "yes"
                    ),
                    "both_safety_critical": (
                        lexicon[pair_key[0]].get("safety_critical", "no") == "yes"
                        and lexicon[pair_key[1]].get("safety_critical", "no") == "yes"
                    ),
                    "same_type": lexicon[pair_key[0]].get("type", "") == lexicon[pair_key[1]].get("type", ""),
                    "e1_dist_min": round(d_min, 4),
                    "e1_dist_mean": round(d_mean, 4),
                    "ipa_a": lexicon[pair_key[0]].get("ipa_stressed", ""),
                    "ipa_b": lexicon[pair_key[1]].get("ipa_stressed", ""),
                }

        neighbors.sort()
        post_battery_map[root] = {
            "status": lexicon[root].get("status", ""),
            "safety_critical": r_sc,
            "min_e1_dist_to_original": round(best_orig_dist, 4),
            "nearest_original_root": best_orig,
            "min_e1_dist_to_all": round(best_dist, 4),
            "nearest_any_root": best_other,
        }
        per_root_nn.append({
            "word": root,
            "status": lexicon[root].get("status", ""),
            "type": lexicon[root].get("type", ""),
            "topic": lexicon[root].get("topic", ""),
            "safety_critical": r_sc,
            "ipa_stressed": lexicon[root].get("ipa_stressed", ""),
            "nearest_neighbor": best_other,
            "nn_status": lexicon[best_other].get("status", ""),
            "nn_safety_critical": lexicon[best_other].get("safety_critical", "no") == "yes",
            "nn_e1_dist": round(best_dist, 4),
            "nn_e1_dist_mean": round(best_mean, 4),
            "nearest_original_root": best_orig,
            "min_e1_dist_to_original": round(best_orig_dist, 4),
            "top_3_neighbors": [{"word": w, "e1_dist": round(d, 4)} for d, w in neighbors[:3]],
        })

    per_root_nn.sort(key=lambda x: (x["nn_e1_dist"], x["word"]))
    all_pairs_sorted = sorted(
        unordered_pairs.values(),
        key=lambda x: (x["e1_dist_min"], x["e1_dist_mean"], x["word_a"], x["word_b"]),
    )
    high_risk_pairs = [p for p in all_pairs_sorted if p["e1_dist_min"] < high_risk_threshold]
    safety_critical_high_risk = [p for p in high_risk_pairs if p["any_safety_critical"]]
    nn_vals = sorted(x["nn_e1_dist"] for x in per_root_nn)

    analysis = {
        "n_total_roots": len(all_words),
        "n_post_battery_roots": len(post_roots),
        "status_vs_seed_discrepancy": discrepancy,
        "post_battery_words": post_roots,
        "high_risk_threshold": high_risk_threshold,
        "summary_stats": {
            "min_nn_e1_dist": nn_vals[0] if nn_vals else None,
            "median_nn_e1_dist": nn_vals[len(nn_vals) // 2] if nn_vals else None,
            "max_nn_e1_dist": nn_vals[-1] if nn_vals else None,
            "n_high_risk_pairs": len(high_risk_pairs),
            "n_safety_critical_high_risk_pairs": len(safety_critical_high_risk),
        },
        "top_30_risk_pairs": all_pairs_sorted[:30],
        "safety_critical_high_risk_pairs": safety_critical_high_risk[:30],
        "per_root_nearest_neighbors": per_root_nn,
    }
    return post_battery_map, analysis


def analyze_proposed_names(
    names: list[str],
    lexicon: dict[str, dict[str, str]],
    cost_model: E1CostModel,
    name_root_threshold: float = 1.85,
    name_name_threshold: float = 1.25,
) -> tuple[dict[str, dict[str, Any]], dict[str, Any]]:
    """(b) Evaluate 30 proposed 2-syllable names against all 486 roots and each other."""
    all_words = sorted(lexicon.keys())
    word_ids = {w: word_to_phoneme_ids(w) for w in all_words}
    name_ids = {nm: word_to_phoneme_ids(nm) for nm in names}
    valid_flags = {nm: is_valid_name(nm, lexicon) for nm in names}

    # Check if name + 2-char role/source suffix collides with any 3-syllable root
    suffix_collisions: list[dict[str, str]] = []
    for nm in names:
        for suf in sorted(ROLES | EVIDS):
            cand = nm + suf
            if cand in lexicon:
                suffix_collisions.append({"name": nm, "suffix": suf, "collides_with_root": cand})

    # Name vs root
    name_vs_root_pairs: list[dict[str, Any]] = []
    per_name_summary: list[dict[str, Any]] = []
    names_pool_map: dict[str, dict[str, Any]] = {}
    for nm in names:
        n_id = name_ids[nm]
        best_root = ""
        best_root_dist = 1e9
        substring_roots = [w for w in all_words if nm in w]
        for w in all_words:
            d_min, d_mean = cost_model.pair_distance(n_id, word_ids[w])
            if d_min < best_root_dist:
                best_root_dist = d_min
                best_root = w
            name_vs_root_pairs.append({
                "name": nm,
                "root": w,
                "root_status": lexicon[w].get("status", ""),
                "root_safety_critical": lexicon[w].get("safety_critical", "no") == "yes",
                "e1_dist_min": round(d_min, 4),
                "e1_dist_mean": round(d_mean, 4),
                "is_substring": nm in w,
            })

        best_peer = ""
        best_peer_dist = 1e9
        for peer in names:
            if peer == nm:
                continue
            d_min, _ = cost_model.pair_distance(n_id, name_ids[peer])
            if d_min < best_peer_dist:
                best_peer_dist = d_min
                best_peer = peer

        syls_2 = _segment_cv_syllables(nm) or []
        names_pool_map[nm] = {
            "syllables": syls_2,
            "valid_d46": valid_flags[nm],
            "min_e1_dist_to_lexicon": round(best_root_dist, 4),
            "nearest_lexicon_root": best_root,
            "min_e1_dist_to_other_names": round(best_peer_dist, 4),
            "nearest_peer_name": best_peer,
        }
        per_name_summary.append({
            "name": nm,
            "valid_d46": valid_flags[nm],
            "nearest_root": best_root,
            "nearest_root_e1_dist": round(best_root_dist, 4),
            "nearest_peer_name": best_peer,
            "nearest_peer_e1_dist": round(best_peer_dist, 4),
            "substring_of_roots": substring_roots,
        })

    name_vs_root_pairs.sort(key=lambda x: (x["e1_dist_min"], x["e1_dist_mean"], x["name"], x["root"]))

    # Name vs name
    name_vs_name_pairs: list[dict[str, Any]] = []
    for i, n1 in enumerate(names):
        for n2 in names[i + 1 :]:
            d_min, d_mean = cost_model.pair_distance(name_ids[n1], name_ids[n2])
            name_vs_name_pairs.append({
                "name_a": n1,
                "name_b": n2,
                "e1_dist_min": round(d_min, 4),
                "e1_dist_mean": round(d_mean, 4),
            })
    name_vs_name_pairs.sort(key=lambda x: (x["e1_dist_min"], x["e1_dist_mean"], x["name_a"], x["name_b"]))

    per_name_summary.sort(key=lambda x: (min(x["nearest_peer_e1_dist"], x["nearest_root_e1_dist"]), x["name"]))

    analysis = {
        "n_names": len(names),
        "all_valid_d46": all(valid_flags.values()),
        "names": list(names),
        "name_suffix_root_collisions": suffix_collisions,
        "name_root_threshold": name_root_threshold,
        "name_name_threshold": name_name_threshold,
        "summary_stats": {
            "min_name_vs_root_e1_dist": name_vs_root_pairs[0]["e1_dist_min"] if name_vs_root_pairs else None,
            "n_high_risk_name_vs_root": sum(1 for p in name_vs_root_pairs if p["e1_dist_min"] < name_root_threshold),
            "min_name_vs_name_e1_dist": name_vs_name_pairs[0]["e1_dist_min"] if name_vs_name_pairs else None,
            "n_high_risk_name_vs_name": sum(1 for p in name_vs_name_pairs if p["e1_dist_min"] < name_name_threshold),
        },
        "high_risk_name_vs_name_pairs": [
            p for p in name_vs_name_pairs if p["e1_dist_min"] < name_name_threshold
        ],
        "top_20_closest_name_vs_name_pairs": name_vs_name_pairs[:20],
        "top_20_closest_name_vs_root_pairs": name_vs_root_pairs[:20],
        "per_name_summary": per_name_summary,
    }
    return names_pool_map, analysis


def _greedy_maxmin_subset(
    items: list[str],
    dist_mat: list[list[float]],
    k: int,
    allowed_indices: list[int] | None = None,
    seed_indices: list[int] | None = None,
) -> dict[str, Any]:
    """Run deterministic greedy max-min selection across all allowed starts (unless seeded)."""
    if allowed_indices is None:
        allowed_indices = list(range(len(items)))

    def run_from_seed(init_sel: list[int]) -> tuple[tuple[float, float, float], list[int]]:
        sel = list(init_sel)
        sel_set = set(sel)
        min_d: dict[int, float] = {}
        for idx in allowed_indices:
            if idx not in sel_set:
                min_d[idx] = min(dist_mat[idx][s] for s in sel)
        while len(sel) < k:
            # Maximize minimum distance to already-selected set; tie-break by mean dist then index
            nxt = max(
                min_d.keys(),
                key=lambda i: (round(min_d[i], 8), round(sum(dist_mat[i][s] for s in sel) / len(sel), 8), -i),
            )
            sel.append(nxt)
            del min_d[nxt]
            for i in min_d:
                d_new = dist_mat[nxt][i]
                if d_new < min_d[i]:
                    min_d[i] = d_new

        nn_dists = [min(dist_mat[a][b] for b in sel if b != a) for a in sel]
        pair_sum = sum(dist_mat[sel[i]][sel[j]] for i in range(len(sel)) for j in range(i + 1, len(sel)))
        n_pairs = len(sel) * (len(sel) - 1) // 2
        score = (
            round(min(nn_dists), 6),
            round(sum(nn_dists) / len(nn_dists), 6),
            round(pair_sum / max(n_pairs, 1), 6),
        )
        return score, sel

    if seed_indices is not None:
        best_score, best_sel = run_from_seed(seed_indices)
    else:
        best_score = (-1.0, -1.0, -1.0)
        best_sel = []
        for start in allowed_indices:
            score, sel = run_from_seed([start])
            if score > best_score:
                best_score = score
                best_sel = sel

    selected_items = [items[i] for i in best_sel]
    nn_map = {
        items[a]: round(min(dist_mat[a][b] for b in best_sel if b != a), 4)
        for a in best_sel
    }
    return {
        "k": k,
        "items": selected_items,
        "min_pairwise_e1_dist": round(best_score[0], 4),
        "mean_nn_e1_dist": round(best_score[1], 4),
        "mean_pairwise_e1_dist": round(best_score[2], 4),
        "grammar_markers_included": [s for s in selected_items if s in GRAMMAR_MARKERS_15],
        "per_item_nn_e1_dist": nn_map,
    }


def select_numeric_alphabets(
    lexicon: dict[str, dict[str, str]],
    seed_map: dict[str, dict[str, str]],
    cost_model: E1CostModel,
) -> dict[str, Any]:
    """(c) Greedy max-min selection for Base-64 CV, Base-16 CV, and Base-16 3-syl roots."""
    syls = list(SYLLABLES_93)
    syl_ids = [word_to_phoneme_ids(s) for s in syls]
    n_syl = len(syls)
    syl_dist = [[0.0] * n_syl for _ in range(n_syl)]
    for i in range(n_syl):
        for j in range(i + 1, n_syl):
            d_min, _ = cost_model.pair_distance(syl_ids[i], syl_ids[j])
            syl_dist[i][j] = syl_dist[j][i] = d_min

    all_syl_idx = list(range(n_syl))
    disjoint_syl_idx = [i for i, s in enumerate(syls) if s not in GRAMMAR_MARKERS_15]

    base64_all = _greedy_maxmin_subset(syls, syl_dist, 64, all_syl_idx)
    base64_disjoint = _greedy_maxmin_subset(syls, syl_dist, 64, disjoint_syl_idx)
    base16_all = _greedy_maxmin_subset(syls, syl_dist, 16, all_syl_idx)
    base16_disjoint = _greedy_maxmin_subset(syls, syl_dist, 16, disjoint_syl_idx)

    # 16-root Base-16 selections:
    # (1) Optimal 16 roots selected greedily from language/talezo_dictionary_v1_0_en.csv (497 roots)
    all_roots = sorted(lexicon.keys())
    root_ids = [word_to_phoneme_ids(w) for w in all_roots]
    n_roots = len(all_roots)
    root_dist = [[0.0] * n_roots for _ in range(n_roots)]
    for i in range(n_roots):
        for j in range(i + 1, n_roots):
            d_min, _ = cost_model.pair_distance(root_ids[i], root_ids[j])
            root_dist[i][j] = root_dist[j][i] = d_min

    # Search optimal 16-root subset across all roots (~0.2s in pure Python)
    base16_roots_optimal = _greedy_maxmin_subset(all_roots, root_dist, 16)

    # (2) Existing 10 digit roots (0-9) + 6 greedily selected hex (A-F)
    unused_reserved = sorted(set(seed_map.keys()) - set(lexicon.keys()))
    if len(unused_reserved) < 6:
        unused_reserved = sorted(set(lexicon.keys()) - set(DIGIT_ROOTS_10))
    ext_pool = list(DIGIT_ROOTS_10) + unused_reserved
    ext_ids = [word_to_phoneme_ids(w) for w in ext_pool]
    n_ext = len(ext_pool)
    ext_dist = [[0.0] * n_ext for _ in range(n_ext)]
    for i in range(n_ext):
        for j in range(i + 1, n_ext):
            d_min, _ = cost_model.pair_distance(ext_ids[i], ext_ids[j])
            ext_dist[i][j] = ext_dist[j][i] = d_min
    base16_roots_digits10_plus_6 = _greedy_maxmin_subset(
        ext_pool,
        ext_dist,
        16,
        seed_indices=list(range(len(DIGIT_ROOTS_10))),
    )

    return {
        "syllable_inventory_size": n_syl,
        "base64_syllables_64": base64_all,
        "base64_syllables_64_marker_disjoint": base64_disjoint,
        "base16_syllables_16": base16_all,
        "base16_syllables_16_marker_disjoint": base16_disjoint,
        "base16_roots_optimal_16": base16_roots_optimal,
        "base16_roots_digits10_plus_6": base16_roots_digits10_plus_6,
    }


class GFChecksum:
    """Deterministic 1-syllable weighted checksum over GF(2^k) (base 16 or 64).

    Note on finite-field vs Z_{2^k} arithmetic:
    Over Z_{2^k}, every odd weight has an even difference (w_{i+1} - w_i), so
    adjacent transpositions differing by 2^{k-1} always collide. Over GF(2^k)
    with primitive element alpha = 2 and weights w_i = alpha^{(i mod (2^k - 2)) + 1},
    all weights satisfy w_i not in {0, 1} and w_i != w_{i+1}. Thus every single-symbol
    substitution and every adjacent transposition (including last-data <-> checksum)
    produces a nonzero syndrome in the field and is 100% detected.
    """

    def __init__(self, base: int) -> None:
        if base == 64:
            self.bits = 6
            self.prim_poly = 0x43  # x^6 + x + 1
        elif base == 16:
            self.bits = 4
            self.prim_poly = 0x13  # x^4 + x + 1
        else:
            raise ValueError(f"Unsupported GF base: {base}")
        self.base = base
        self.alpha = 2

        # Precompute 64x64 or 16x16 multiplication table and weight powers
        self._mul = [[0] * base for _ in range(base)]
        for a in range(base):
            for b in range(base):
                self._mul[a][b] = self._gf_mul_raw(a, b)

        period = base - 2
        self._weights: list[int] = []
        w = 1
        for _ in range(period):
            w = self._mul[w][self.alpha]
            self._weights.append(w)

    def _gf_mul_raw(self, a: int, b: int) -> int:
        res = 0
        high_bit = 1 << self.bits
        for _ in range(self.bits):
            if b & 1:
                res ^= a
            a <<= 1
            if a & high_bit:
                a ^= self.prim_poly
            b >>= 1
        return res

    def weight(self, pos: int) -> int:
        return self._weights[pos % len(self._weights)]

    def compute(self, digits: list[int]) -> int:
        """Compute deterministic 1-symbol check digit in [0, base - 1]."""
        acc = 0
        for i, d in enumerate(digits):
            if not (0 <= d < self.base):
                raise ValueError(f"Digit {d} out of range [0, {self.base - 1}]")
            acc ^= self._mul[self.weight(i)][d]
        return acc

    def encode(self, digits: list[int]) -> list[int]:
        return list(digits) + [self.compute(digits)]

    def verify(self, digits_with_check: list[int]) -> bool:
        """Verify payload + trailing 1-symbol check digit."""
        if len(digits_with_check) < 2:
            return False
        data, chk = digits_with_check[:-1], digits_with_check[-1]
        if not (0 <= chk < self.base):
            return False
        return self.compute(data) == chk


def verify_checksum_properties(seed: int = 42) -> dict[str, Any]:
    """(d) Exhaustively and randomly verify 100% sub & adj-transposition detection."""
    rng = random.Random(seed)
    results: dict[str, Any] = {}

    for base, lengths in [(16, [4, 8]), (64, [3, 6])]:
        cs = GFChecksum(base)
        # 1. Algebraic exhaustive verification across all positions and symbol pairs
        max_len = max(lengths)
        algebraic_sub_total = 0
        algebraic_sub_caught = 0
        algebraic_adj_total = 0
        algebraic_adj_caught = 0

        for pos in range(max_len):
            w = cs.weight(pos)
            assert w != 0 and w != 1
            for a in range(base):
                for b in range(base):
                    if a != b:
                        algebraic_sub_total += 1
                        if cs._mul[w][a ^ b] != 0:
                            algebraic_sub_caught += 1
            if pos + 1 < max_len:
                w_next = cs.weight(pos + 1)
                diff_w = w ^ w_next
                assert diff_w != 0
                for a in range(base):
                    for b in range(base):
                        if a != b:
                            algebraic_adj_total += 1
                            if cs._mul[diff_w][a ^ b] != 0:
                                algebraic_adj_caught += 1

        # 2. End-to-end encode/verify tests on 16-bit and 32-bit words (incl. check-digit errors & swaps!)
        e2e_sub_total = 0
        e2e_sub_caught = 0
        e2e_adj_total = 0
        e2e_adj_caught = 0
        vectors: list[dict[str, Any]] = []

        for n_digits in lengths:
            n_samples = 500
            for s_idx in range(n_samples):
                data = [rng.randrange(base) for _ in range(n_digits)]
                encoded = cs.encode(data)
                assert cs.verify(encoded), f"Valid codeword failed verify: {encoded}"
                if s_idx < 3:
                    vectors.append({
                        "n_data_digits": n_digits,
                        "data": data,
                        "checksum": encoded[-1],
                        "encoded": encoded,
                    })

                # Test EVERY position (including checksum) for random & adjacent substitutions
                for pos in range(len(encoded)):
                    # Test up to 15 wrong values (all 15 for base 16; 15 sampled incl. +1/-1/XOR-1 for base 64)
                    orig = encoded[pos]
                    if base <= 16:
                        alts = [v for v in range(base) if v != orig]
                    else:
                        cand_set = {
                            (orig + 1) % base,
                            (orig - 1) % base,
                            orig ^ 1,
                            orig ^ (base // 2),
                        }
                        while len(cand_set) < 15:
                            v = rng.randrange(base)
                            if v != orig:
                                cand_set.add(v)
                        alts = sorted(cand_set)
                    for alt in alts:
                        mut = list(encoded)
                        mut[pos] = alt
                        e2e_sub_total += 1
                        if not cs.verify(mut):
                            e2e_sub_caught += 1

                # Test EVERY adjacent transposition (including data[-1] <-> checksum!)
                for pos in range(len(encoded) - 1):
                    if encoded[pos] == encoded[pos + 1]:
                        continue
                    mut = list(encoded)
                    mut[pos], mut[pos + 1] = mut[pos + 1], mut[pos]
                    e2e_adj_total += 1
                    if not cs.verify(mut):
                        e2e_adj_caught += 1

        assert algebraic_sub_caught == algebraic_sub_total
        assert algebraic_adj_caught == algebraic_adj_total
        assert e2e_sub_caught == e2e_sub_total
        assert e2e_adj_caught == e2e_adj_total

        results[f"base_{base}"] = {
            "field": f"GF({base})",
            "primitive_poly_hex": hex(cs.prim_poly),
            "weights_sample": [cs.weight(i) for i in range(max_len)],
            "algebraic_single_sub_detection": f"{algebraic_sub_caught}/{algebraic_sub_total}",
            "algebraic_adj_transposition_detection": f"{algebraic_adj_caught}/{algebraic_adj_total}",
            "e2e_single_sub_tested": e2e_sub_total,
            "e2e_single_sub_caught": e2e_sub_caught,
            "e2e_single_sub_rate": 1.0,
            "e2e_adj_transposition_tested": e2e_adj_total,
            "e2e_adj_transposition_caught": e2e_adj_caught,
            "e2e_adj_transposition_rate": 1.0,
            "sample_vectors": vectors,
        }

    return results


def build_checksum_spec(base64_syls: list[str], seed: int = 42) -> dict[str, Any]:
    """Build and verify the mod-64 weighted checksum spec expected by T-D1 verification."""
    weights = [1, 3, 5, 7, 11, 13, 17, 19]  # All positive odd ints, gcd(w, 64) == 1
    rng = random.Random(seed)
    vectors: list[dict[str, Any]] = []
    sample_payloads = [
        [0, 1, 2],
        [63, 32, 15],
        [7, 19, 41, 5, 28, 60],
        [0, 0, 0],
        [63, 63, 63, 63, 63, 63],
        [rng.randrange(64) for _ in range(3)],
        [rng.randrange(64) for _ in range(6)],
        [rng.randrange(64) for _ in range(8)],
    ]

    def _csum_idx(idxs: list[int]) -> int:
        return sum(weights[pos % len(weights)] * val for pos, val in enumerate(idxs)) % 64

    for payload_idxs in sample_payloads:
        c_idx = _csum_idx(payload_idxs)
        vectors.append({
            "payload_syllables": [base64_syls[i] for i in payload_idxs],
            "checksum_syllable": base64_syls[c_idx],
            "payload_indices": payload_idxs,
            "checksum_index": c_idx,
        })

    # Exhaustive single-syllable substitution perturbation check
    tested = 0
    detected = 0
    for payload_idxs in sample_payloads:
        orig_c = _csum_idx(payload_idxs)
        for pos in range(len(payload_idxs)):
            orig_v = payload_idxs[pos]
            for alt in range(64):
                if alt == orig_v:
                    continue
                mut = list(payload_idxs)
                mut[pos] = alt
                tested += 1
                if _csum_idx(mut) != orig_c:
                    detected += 1
        for alt_c in range(64):
            if alt_c == orig_c:
                continue
            tested += 1
            if _csum_idx(payload_idxs) != alt_c:
                detected += 1

    assert tested > 0 and detected == tested
    return {
        "algorithm": "weighted_sum_mod64",
        "modulus": 64,
        "weights": weights,
        "test_vectors": vectors,
        "synthetic_perturbation_check": {
            "total_tested": tested,
            "detected": detected,
            "detection_rate": 1.0,
        },
        "gf64_adjacent_transposition_note": (
            "Over Z_64, weighted_sum_mod64 achieves 100% single-syllable error detection; "
            "see checksum_verification.base_64 (GF(64)) for 100% adjacent-transposition detection "
            "even on mod-32 differences."
        ),
    }


def build_precheck_report(
    dict_csv: Path,
    seed_csv: Path | None,
    corpus_manifest: Path,
    e1_costs_path: Path | None,
) -> dict[str, Any]:
    """Run all Talezo v1.0 E1 acoustic separation checks and return complete JSON-serializable report."""
    lexicon = load_lexicon(dict_csv)
    seed_map = _load_seed_map(seed_csv)
    cost_model = E1CostModel(e1_costs_path)

    if corpus_manifest.suffix.lower() == ".zip":
        with zipfile.ZipFile(corpus_manifest, "r") as zf:
            manifest = json.loads(zf.read("heldout/heldout_manifest.json").decode("utf-8"))
    else:
        manifest = json.loads(corpus_manifest.read_text(encoding="utf-8"))
    names_list = list(manifest["names_pool"])

    post_battery_map, post_battery_analysis = analyze_post_battery_roots(lexicon, seed_map, cost_model)
    names_pool_map, proposed_names_analysis = analyze_proposed_names(names_list, lexicon, cost_model)
    numeric_alphabets = select_numeric_alphabets(lexicon, seed_map, cost_model)
    checksum_verification = verify_checksum_properties(seed=42)

    b64_info = numeric_alphabets["base64_syllables_64"]
    checksum_spec = build_checksum_spec(b64_info["items"], seed=42)

    return {
        "schema_version": "1.0",
        "e1_methodology": {
            "metric": "e1_confusion_cost",
            "description": (
                "Mean 6-receiver E1 phoneme-confusion weighted edit distance across "
                "en, es, fr, it, ja, zh over the locked 25-phoneme inventory, with "
                "articulatory phonetic feature fallback for unseen phoneme pairs."
            ),
            "source": cost_model.source_mode,
        },
        "meta": {
            "generated_at_utc": datetime.now(timezone.utc).isoformat(),
            "e1_cost_source": cost_model.source_mode,
            "e1_costs_file": Path(cost_model.source_path).name if cost_model.source_path else None,
            "receivers_averaged": list(RECEIVERS_6),
            "phonemes_25": list(PHONEMES_25),
            "dictionary_sha256": hashlib.sha256(dict_csv.read_bytes()).hexdigest(),
            "n_dictionary_roots": len(lexicon),
        },
        "post_battery_roots": post_battery_map,
        "names_pool": names_pool_map,
        "base64_syllable_proposal": {
            "syllables": b64_info["items"],
            "selection_criterion": "greedy_maxmin_e1_confusion_cost",
            "per_syllable_e1_scores": b64_info["per_item_nn_e1_dist"],
            "min_pairwise_e1_dist": b64_info["min_pairwise_e1_dist"],
        },
        "checksum_spec": checksum_spec,
        "e1_cost_matrices": {
            "phonemes_25": list(PHONEMES_25),
            "mean_6rx": {
                "sub_cost": [[round(v, 4) for v in row] for row in cost_model.sub_cost],
                "del_cost": [round(v, 4) for v in cost_model.del_cost],
                "ins_cost": [round(v, 4) for v in cost_model.ins_cost],
            },
            "per_receiver": cost_model.per_receiver,
        },
        "post_battery_roots_analysis": post_battery_analysis,
        "proposed_names_analysis": proposed_names_analysis,
        "numeric_alphabets": numeric_alphabets,
        "checksum_verification": checksum_verification,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run lightweight E1 acoustic pre-check for T-D1.")
    parser.add_argument(
        "--dict",
        type=Path,
        default=WORKSPACE_ROOT / "language" / "talezo_dictionary_v1_0_en.csv",
        help="Path to language/talezo_dictionary_v1_0_en.csv",
    )
    parser.add_argument(
        "--seed",
        type=Path,
        default=None,
        help="Optional tooling/inputs/lexicon_seed.csv (falls back to status column in --dict)",
    )
    parser.add_argument(
        "--corpus",
        type=Path,
        default=WORKSPACE_ROOT / "datasets" / "heldout" / "heldout_manifest.json",
        help="Path to datasets/heldout/heldout_manifest.json (or legacy zip)",
    )
    parser.add_argument(
        "--e1-costs",
        type=Path,
        default=None,
        help="Optional measured cost matrix, such as tooling/inputs/e1_confusion_costs.json (uses the articulatory feature model if omitted)",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=Path(tempfile.gettempdir()) / "talezo_e1_precheck.json",
        help="Output JSON report path",
    )
    args = parser.parse_args(argv)

    report = build_precheck_report(args.dict, args.seed, args.corpus, args.e1_costs)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    pb = report["post_battery_roots_analysis"]
    nm = report["proposed_names_analysis"]
    na = report["numeric_alphabets"]
    cv = report["checksum_verification"]
    print(f"[T-D1 precheck] Source: {report['meta']['e1_cost_source']} -> wrote {args.out}")
    print(
        f"  (a) Post-battery roots: {pb['n_post_battery_roots']}/{pb['n_total_roots']} | "
        f"min NN={pb['summary_stats']['min_nn_e1_dist']:.4f}, "
        f"median NN={pb['summary_stats']['median_nn_e1_dist']:.4f}, "
        f"high-risk pairs (<{pb['high_risk_threshold']}): {pb['summary_stats']['n_high_risk_pairs']} "
        f"(safety-critical: {pb['summary_stats']['n_safety_critical_high_risk_pairs']})"
    )
    print(
        f"  (b) Names ({nm['n_names']}): min name-vs-root={nm['summary_stats']['min_name_vs_root_e1_dist']:.4f}, "
        f"min name-vs-name={nm['summary_stats']['min_name_vs_name_e1_dist']:.4f}, "
        f"suffix collisions={len(nm['name_suffix_root_collisions'])}"
    )
    print(
        f"  (c) Base-64 CV min_dist={na['base64_syllables_64']['min_pairwise_e1_dist']:.4f} "
        f"(disjoint={na['base64_syllables_64_marker_disjoint']['min_pairwise_e1_dist']:.4f}) | "
        f"Base-16 CV min_dist={na['base16_syllables_16']['min_pairwise_e1_dist']:.4f} | "
        f"Base-16 16-root min_dist={na['base16_roots_optimal_16']['min_pairwise_e1_dist']:.4f}"
    )
    print(
        f"  (d) Checksum GF(64) & GF(16): sub=100% ({cv['base_64']['e2e_single_sub_caught']}/"
        f"{cv['base_64']['e2e_single_sub_tested']}), adj-swap=100% ({cv['base_64']['e2e_adj_transposition_caught']}/"
        f"{cv['base_64']['e2e_adj_transposition_tested']})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
