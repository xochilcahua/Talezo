#!/usr/bin/env python3
"""Layer 2 - Quantitative Linguistic Laws & Information Theory for Talezo v1.0.

Measures corpus-level macro-linguistic properties that separate coherent natural
discourse from uniform word-salad or collapsed templates:
  1. `zipf_alpha`          - Log-log OLS slope of root rank-frequency distribution
  2. `heaps_beta`          - Deterministic subsampled vocabulary growth exponent V(N) ~ N^beta
  3. `menzerath_slope`     - OLS slope of mean clause length (words) vs. turn clause count
  4. `mz_clustering_ratio` - Montemurro-Zanette positional entropy clustering ratio
                             H_rand / H_obs over content roots against a deterministic
                             seeded random-shuffle null control

Zero third-party dependencies (Python 3 standard library + sibling modules only).
"""
from __future__ import annotations

import argparse
import collections
import json
import math
import random
import sys
from pathlib import Path
from typing import Any, Iterable

VALIDATORS_DIR = Path(__file__).resolve().parent
if str(VALIDATORS_DIR) not in sys.path:
    sys.path.insert(0, str(VALIDATORS_DIR))

import audit_suite  # type: ignore[import-not-found]
import layer1_grammar  # type: ignore[import-not-found]
import validator  # type: ignore[import-not-found]

_CONTENT_TYPES: frozenset[str] = frozenset({"N", "V", "NV", "M"})
_PRONOUN_STOP_ROOTS: frozenset[str] = frozenset({"bileti", "lufopi", "lebehe", "hefebu", "chivibo"})


def _ols_slope(xs: list[float], ys: list[float]) -> float:
    n = len(xs)
    if n < 2:
        return 0.0
    mx = sum(xs) / n
    my = sum(ys) / n
    den = sum((x - mx) ** 2 for x in xs)
    if den <= 1e-12:
        return 0.0
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    return num / den


def _extract_utterance_roots(
    utt: str,
    lexicon: dict[str, dict[str, str]],
) -> tuple[list[str], list[str]]:
    """Extract (all_roots, content_roots) from a single utterance."""
    all_roots: list[str] = []
    content_roots: list[str] = []
    vres = validator.validate_utterance(utt, lexicon)
    if vres["ok"] and not vres["is_veiled"]:
        for cl in vres["clauses"]:
            mk = cl.get("marker", "")
            if mk and mk in lexicon:
                all_roots.append(mk)
            for tok in cl.get("tokens", []):
                rt = tok.get("root", "")
                if not rt:
                    continue
                if rt in lexicon:
                    all_roots.append(rt)
                    if lexicon[rt].get("type") in _CONTENT_TYPES and rt not in _PRONOUN_STOP_ROOTS:
                        content_roots.append(rt)
                elif tok.get("class") in ("NAME", "CODE"):
                    all_roots.append(rt)
                    content_roots.append(rt)
        return all_roots, content_roots

    # Fallback for unparsed utterances: strip punctuation and suffixes
    suffixes = validator.ROLES | validator.EVIDS
    for raw in utt.split():
        w = raw.strip(",;.:")
        if not w:
            continue
        if w in lexicon:
            all_roots.append(w)
            if lexicon[w].get("type") in _CONTENT_TYPES and w not in _PRONOUN_STOP_ROOTS:
                content_roots.append(w)
        elif len(w) > 2 and w[-2:] in suffixes and w[:-2] in lexicon:
            rt = w[:-2]
            all_roots.append(rt)
            if lexicon[rt].get("type") in _CONTENT_TYPES and rt not in _PRONOUN_STOP_ROOTS:
                content_roots.append(rt)
        else:
            all_roots.append(w)
    return all_roots, content_roots


def _compute_zipf_alpha(all_roots: list[str]) -> tuple[float, int]:
    counts = collections.Counter(all_roots)
    if len(counts) < 2:
        return 0.0, len(counts)
    freqs = sorted(counts.values(), reverse=True)
    xs = [math.log(rank) for rank in range(1, len(freqs) + 1)]
    ys = [math.log(freq) for freq in freqs]
    return max(0.0, -_ols_slope(xs, ys)), len(counts)


def _compute_heaps_beta(record_root_lists: list[list[str]], seed: int) -> float:
    total_tokens = sum(len(r) for r in record_root_lists)
    if total_tokens < 4:
        return 0.0

    rng = random.Random(seed)
    n_trials = 3 if len(record_root_lists) > 1 else 1
    betas: list[float] = []

    for trial in range(n_trials):
        order = list(range(len(record_root_lists)))
        if trial > 0:
            rng.shuffle(order)
        stream = [tok for idx in order for tok in record_root_lists[idx]]
        n = len(stream)
        if n < 4:
            continue

        # Build ~25 deterministic log-spaced sample points across [max(4, n//40), n]
        n_points = min(25, n)
        lo = max(4, n // 40)
        if lo >= n:
            lo = max(2, n // 2)
        checkpoints: list[int] = sorted(
            {
                max(1, min(n, int(round(lo * ((n / lo) ** (k / max(n_points - 1, 1)))))))
                for k in range(n_points)
            }
        )
        if len(checkpoints) < 2:
            checkpoints = sorted({max(1, n // 2), n})

        seen: set[str] = set()
        xs: list[float] = []
        ys: list[float] = []
        cp_idx = 0
        for pos, tok in enumerate(stream, start=1):
            seen.add(tok)
            if cp_idx < len(checkpoints) and pos == checkpoints[cp_idx]:
                xs.append(math.log(pos))
                ys.append(math.log(max(len(seen), 1)))
                cp_idx += 1

        if len(xs) >= 2:
            betas.append(_ols_slope(xs, ys))

    if not betas:
        return 0.0
    return max(0.0, min(1.0, sum(betas) / len(betas)))


def _compute_menzerath_slope(norm_records: list[dict[str, Any]]) -> tuple[float, int]:
    xs: list[float] = []
    ys: list[float] = []
    for rec in norm_records:
        for turn in rec["turns"]:
            clause_lens: list[int] = []
            for utt in turn["utterances"]:
                clause_lens.extend(audit_suite._split_clause_word_counts(utt))
            if clause_lens:
                xs.append(float(len(clause_lens)))
                ys.append(sum(clause_lens) / len(clause_lens))
    if len(xs) < 2:
        return 0.0, len(xs)
    return _ols_slope(xs, ys), len(xs)


def _mean_positional_entropy(segments: list[list[str]], qualifying: set[str]) -> float:
    pos_counts: dict[str, collections.Counter[int]] = {w: collections.Counter() for w in qualifying}
    for seg_idx, seg in enumerate(segments):
        for w in seg:
            if w in qualifying:
                pos_counts[w][seg_idx] += 1

    entropies: list[float] = []
    for w in qualifying:
        counts = pos_counts[w]
        tot = sum(counts.values())
        if tot <= 0:
            continue
        h = -sum((c / tot) * math.log2(c / tot) for c in counts.values() if c > 0)
        entropies.append(h)
    return (sum(entropies) / len(entropies)) if entropies else 0.0


def _compute_mz_clustering(
    record_content_lists: list[list[str]],
    seed: int,
) -> tuple[float, float, float, int]:
    # Use record-level segments when >= 4 multi-token records exist; otherwise fixed sequential chunks.
    if len(record_content_lists) >= 4:
        segments = record_content_lists
    else:
        flat_all = [w for seg in record_content_lists for w in seg]
        if len(flat_all) < 8:
            return 1.0, 0.0, 0.0, 0
        chunk_sz = max(4, len(flat_all) // 8)
        segments = [flat_all[i : i + chunk_sz] for i in range(0, len(flat_all), chunk_sz)]

    counts = collections.Counter(w for seg in segments for w in seg)
    qualifying = {w for w, c in counts.items() if c >= 5}
    if len(qualifying) < 10:
        qualifying = {w for w, c in counts.items() if c >= 3}
    if len(qualifying) < 5:
        qualifying = {w for w, c in counts.items() if c >= 2}
    if not qualifying:
        return 1.0, 0.0, 0.0, 0

    h_obs = _mean_positional_entropy(segments, qualifying)
    if h_obs <= 1e-12:
        return 1.0, 0.0, 0.0, len(qualifying)

    rng = random.Random(seed)
    flat = [w for seg in segments for w in seg]
    lengths = [len(seg) for seg in segments]

    h_rands: list[float] = []
    for _ in range(3):
        shuffled = list(flat)
        rng.shuffle(shuffled)
        rand_segs: list[list[str]] = []
        cursor = 0
        for seg_len in lengths:
            rand_segs.append(shuffled[cursor : cursor + seg_len])
            cursor += seg_len
        h_rands.append(_mean_positional_entropy(rand_segs, qualifying))

    h_rand = sum(h_rands) / len(h_rands)
    ratio = h_rand / h_obs if h_obs > 0 else 1.0
    return ratio, h_obs, h_rand, len(qualifying)


def evaluate_layer2(
    records: Iterable[Any],
    lexicon: dict[str, dict[str, str]] | None = None,
    seed: int = 42,
) -> dict[str, Any]:
    """Evaluate Layer 2 (Macro Linguistic Laws & Montemurro-Zanette Entropy)."""
    lex = validator._resolve_lexicon(lexicon)
    norm_records = layer1_grammar.normalize_records(records)

    record_all_roots: list[list[str]] = []
    record_content_roots: list[list[str]] = []
    all_roots: list[str] = []

    for rec in norm_records:
        rec_all: list[str] = []
        rec_content: list[str] = []
        for turn in rec["turns"]:
            for utt in turn["utterances"]:
                ar, cr = _extract_utterance_roots(utt, lex)
                rec_all.extend(ar)
                rec_content.extend(cr)
        if rec_all:
            record_all_roots.append(rec_all)
            all_roots.extend(rec_all)
        if rec_content:
            record_content_roots.append(rec_content)

    zipf_alpha, unique_roots = _compute_zipf_alpha(all_roots)
    heaps_beta = _compute_heaps_beta(record_all_roots, seed=seed)
    menzerath_slope, turn_count = _compute_menzerath_slope(norm_records)
    mz_ratio, mz_h_obs, mz_h_rand, mz_vocab = _compute_mz_clustering(record_content_roots, seed=seed)

    # Traffic-light verdict
    if (
        len(all_roots) == 0
        or zipf_alpha < 0.35
        or zipf_alpha > 2.20
        or heaps_beta < 0.10
        or mz_ratio < 1.01
    ):
        status = "FAIL"
    elif (
        zipf_alpha < 0.50
        or zipf_alpha > 1.90
        or heaps_beta < 0.15
        or mz_ratio < 1.04
    ):
        status = "WARN"
    else:
        status = "PASS"

    return {
        "layer": "layer2_macro_laws",
        "status": status,
        "seed": seed,
        "total_records": len(norm_records),
        "total_turns": turn_count,
        "total_root_tokens": len(all_roots),
        "unique_roots": unique_roots,
        "zipf_alpha": round(zipf_alpha, 4),
        "heaps_beta": round(heaps_beta, 4),
        "menzerath_slope": round(menzerath_slope, 4),
        "mz_clustering_ratio": round(mz_ratio, 4),
        "mz_observed_entropy_bits": round(mz_h_obs, 4),
        "mz_random_entropy_bits": round(mz_h_rand, 4),
        "mz_qualifying_roots": mz_vocab,
    }


def _build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Layer 2 - Talezo v1.0 Quantitative Linguistic Laws & Information Theory."
    )
    parser.add_argument("--input", required=True, help="Path to organic JSONL, chat JSONL, or plain-text file.")
    parser.add_argument("--seed", type=int, default=42, help="Deterministic RNG seed (default: 42).")
    parser.add_argument("--dict", default=None, help="Optional path to Talezo v1.0 dictionary CSV.")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_arg_parser().parse_args(argv)
    lex = validator.load_lexicon(args.dict) if args.dict else validator.load_lexicon()
    records = layer1_grammar.load_input_records(args.input)
    result = evaluate_layer2(records, lexicon=lex, seed=args.seed)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0 if result["status"] != "FAIL" else 1


if __name__ == "__main__":
    raise SystemExit(main())
