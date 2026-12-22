#!/usr/bin/env python3
"""Layer 4 - Stylometry & Neural Degeneration vs. Gold Baseline for Talezo v1.0.

Measures distributional stylometric fidelity and neural collapse relative to
the frozen gold curated corpus fingerprint (`gold_baseline_v1_0.json`):
  1. `cosine_delta`       - Relative-frequency Cosine Delta over Talezo's 34 closed-class
                            markers (5 evidentials, 6 particles, 4 role endings, 11 linkers,
                            3 confidence adverbs, `dishega`, `gideshi`, `duhisha`, `zuchema`,
                            `shoheme`)
  2. `jsd_evidentials`    - Symmetric Jensen-Shannon Divergence (bits) on `ko/ro/ki/no/ri`
  3. `jsd_particles`      - Symmetric Jensen-Shannon Divergence (bits) on `ka/da/wa/ma/ya/shi`
  4. `jsd_clause_lengths` - Symmetric Jensen-Shannon Divergence (bits) on clause word-counts
  5. `compression_ratio`  - `len(zlib.compress(text_bytes, 9)) / len(text_bytes)`
  6. `ncd_to_gold`        - Normalized Compression Distance via `zlib` to gold sample
  7. `self_bleu_4`        - Deterministic 4-gram Self-BLEU (subsampled to <=200 utterances)

Zero third-party dependencies (Python 3 standard library + sibling modules only).
"""
from __future__ import annotations

import argparse
import collections
import json
import math
import random
import sys
import zlib
from pathlib import Path
from typing import Any, Iterable

VALIDATORS_DIR = Path(__file__).resolve().parent
if str(VALIDATORS_DIR) not in sys.path:
    sys.path.insert(0, str(VALIDATORS_DIR))

import audit_suite  # type: ignore[import-not-found]
import layer1_grammar  # type: ignore[import-not-found]
import validator  # type: ignore[import-not-found]

DEFAULT_BASELINE_PATH: Path = VALIDATORS_DIR / "gold_baseline_v1_0.json"

CLOSED_CLASS_MARKERS: tuple[str, ...] = tuple(
    [f"ev:{e}" for e in sorted(validator.EVIDS)]
    + [f"pt:{p}" for p in sorted(validator.PARTS)]
    + [f"rl:{r}" for r in sorted(validator.ROLES)]
    + [f"lk:{lk}" for lk in sorted(validator.LINKERS)]
    + [f"cf:{cf}" for cf in sorted(validator.CONFIDENCE_MARKERS)]
    + [f"mk:{mk}" for mk in ("dishega", "gideshi", "duhisha", "zuchema", "shoheme")]
)

EVID_KEYS: tuple[str, ...] = tuple(sorted(validator.EVIDS))
PART_KEYS: tuple[str, ...] = tuple(sorted(validator.PARTS))
CLAUSE_LEN_BUCKETS: tuple[str, ...] = (
    "1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11", "12+"
)
NCD_SAMPLE_MAX_BYTES: int = 12000


def _clause_len_bucket(n_words: int) -> str:
    if n_words <= 1:
        return "1"
    if n_words >= 12:
        return "12+"
    return str(n_words)


def _normalize_distribution(
    counts: collections.Counter[str] | dict[str, int],
    keys: Iterable[str],
) -> dict[str, float]:
    key_list = list(keys)
    total = sum(counts.get(k, 0) for k in key_list)
    if total <= 0:
        return {k: 0.0 for k in key_list}
    return {k: round(counts.get(k, 0) / total, 6) for k in key_list}


def compute_jsd_bits(p: dict[str, float], q: dict[str, float]) -> float:
    """Compute symmetric Jensen-Shannon Divergence in bits (range [0.0, 1.0])."""
    keys = set(p.keys()) | set(q.keys())
    if not keys:
        return 0.0
    sum_p = sum(max(0.0, float(p.get(k, 0.0))) for k in keys)
    sum_q = sum(max(0.0, float(q.get(k, 0.0))) for k in keys)
    if sum_p <= 0.0 or sum_q <= 0.0:
        return 1.0 if (sum_p > 0.0 or sum_q > 0.0) else 0.0

    jsd = 0.0
    for k in keys:
        pk = max(0.0, float(p.get(k, 0.0))) / sum_p
        qk = max(0.0, float(q.get(k, 0.0))) / sum_q
        mk = 0.5 * (pk + qk)
        if pk > 0.0 and mk > 0.0:
            jsd += 0.5 * pk * math.log2(pk / mk)
        if qk > 0.0 and mk > 0.0:
            jsd += 0.5 * qk * math.log2(qk / mk)
    return max(0.0, min(1.0, jsd))


def extract_stylometric_fingerprint(
    utterances: list[str],
    lexicon: dict[str, dict[str, str]],
) -> dict[str, Any]:
    """Compute closed-class marker relative frequencies and distributional histograms."""
    marker_counts: collections.Counter[str] = collections.Counter()
    evid_counts: collections.Counter[str] = collections.Counter()
    part_counts: collections.Counter[str] = collections.Counter()
    clause_len_counts: collections.Counter[str] = collections.Counter()
    total_tokens = 0

    val_cache: dict[str, dict[str, Any]] = {}
    for u in utterances:
        for clen in audit_suite._split_clause_word_counts(u):
            clause_len_counts[_clause_len_bucket(clen)] += 1

        vres = val_cache.get(u)
        if vres is None:
            vres = validator.validate_utterance(u, lexicon)
            val_cache[u] = vres

        if vres["ok"] and not vres["is_veiled"]:
            if vres.get("is_compact") or "compact_block" in vres.get("constructions", []):
                marker_counts["mk:zuchema"] += 1
            fp = vres.get("final_particle", "")
            if fp in validator.PARTS:
                part_counts[fp] += 1
                marker_counts[f"pt:{fp}"] += 1
            for ev in vres.get("evidentials", []):
                if ev in validator.EVIDS:
                    evid_counts[ev] += 1
                    marker_counts[f"ev:{ev}"] += 1
            for cl in vres.get("clauses", []):
                mk = cl.get("marker", "")
                if mk in validator.LINKERS:
                    marker_counts[f"lk:{mk}"] += 1
                elif mk in ("dishega", "gideshi", "duhisha"):
                    marker_counts[f"mk:{mk}"] += 1
                for tok in cl.get("tokens", []):
                    total_tokens += 1
                    ending = tok.get("ending", "")
                    if ending in validator.ROLES:
                        marker_counts[f"rl:{ending}"] += 1
                    rt = tok.get("root", "")
                    if rt in validator.CONFIDENCE_MARKERS:
                        marker_counts[f"cf:{rt}"] += 1
                    elif rt == "shoheme":
                        marker_counts["mk:shoheme"] += 1
        else:
            # Fallback surface scan for unparsed utterances
            raw_toks = [w.strip(",;.") for w in u.split() if w.strip(",;.")]
            total_tokens += len(raw_toks)
            if raw_toks and raw_toks[-1] in validator.PARTS:
                part_counts[raw_toks[-1]] += 1
                marker_counts[f"pt:{raw_toks[-1]}"] += 1
            for w in raw_toks:
                if w in validator.LINKERS:
                    marker_counts[f"lk:{w}"] += 1
                elif w in validator.CONFIDENCE_MARKERS:
                    marker_counts[f"cf:{w}"] += 1
                elif w in ("dishega", "gideshi", "duhisha", "zuchema", "shoheme"):
                    marker_counts[f"mk:{w}"] += 1
                elif len(w) > 2 and w[-2:] in validator.ROLES:
                    marker_counts[f"rl:{w[-2:]}"] += 1
                elif len(w) > 2 and w[-2:] in validator.EVIDS:
                    evid_counts[w[-2:]] += 1
                    marker_counts[f"ev:{w[-2:]}"] += 1

    denom = max(total_tokens, 1)
    rel_freqs = {m: round(marker_counts[m] / denom, 6) for m in CLOSED_CLASS_MARKERS}

    return {
        "evidential_dist": _normalize_distribution(evid_counts, EVID_KEYS),
        "particle_dist": _normalize_distribution(part_counts, PART_KEYS),
        "clause_length_dist": _normalize_distribution(clause_len_counts, CLAUSE_LEN_BUCKETS),
        "function_marker_profile": {
            "markers": list(CLOSED_CLASS_MARKERS),
            "rel_freqs": rel_freqs,
        },
        "total_tokens": total_tokens,
    }


def compute_cosine_delta(
    cand_rel_freqs: dict[str, float],
    gold_rel_freqs: dict[str, float],
) -> float:
    """Compute baseline-normalized relative-frequency Cosine Delta over closed-class markers.

    Each active baseline marker m is normalized by its gold relative frequency f_gold(m),
    placing all 34 Talezo closed-class markers on a common scale where an exact baseline
    match maps to the all-ones vector (Cosine Delta = 0.0) and collapsed profiles missing
    minor markers diverge strongly (> 0.50).
    """
    active = [m for m in CLOSED_CLASS_MARKERS if float(gold_rel_freqs.get(m, 0.0)) > 0.0]
    if not active:
        return 0.0
    vc = [float(cand_rel_freqs.get(m, 0.0)) / float(gold_rel_freqs[m]) for m in active]
    vg = [1.0 for _ in active]
    dot = sum(a * b for a, b in zip(vc, vg))
    nc = math.sqrt(sum(a * a for a in vc))
    ng = math.sqrt(sum(b * b for b in vg))
    if nc <= 1e-12 or ng <= 1e-12:
        return 1.0
    cos_sim = max(-1.0, min(1.0, dot / (nc * ng)))
    return max(0.0, 1.0 - cos_sim)


def compute_compression_ratio(utterances: list[str]) -> float:
    """Compute zlib level-9 compression ratio over UTF-8 newline-joined utterances."""
    raw = "\n".join(utterances).encode("utf-8")
    if not raw:
        return 0.0
    return len(zlib.compress(raw, level=9)) / len(raw)


def build_reference_sample_text(
    utterances: list[str],
    max_bytes: int = NCD_SAMPLE_MAX_BYTES,
    seed: int = 42,
) -> str:
    """Build a deterministic byte-bounded text sample that fits within zlib's 32 KiB window."""
    if not utterances:
        return ""
    joined = "\n".join(utterances)
    if len(joined.encode("utf-8")) <= max_bytes:
        return joined

    rng = random.Random(seed)
    indices = list(range(len(utterances)))
    rng.shuffle(indices)

    selected: list[str] = []
    byte_count = 0
    for idx in indices:
        piece = utterances[idx]
        piece_bytes = len(piece.encode("utf-8")) + 1
        if byte_count + piece_bytes > max_bytes and selected:
            break
        selected.append(piece)
        byte_count += piece_bytes
    return "\n".join(selected)


def compute_ncd(text_x: str, text_y: str) -> float:
    """Compute Normalized Compression Distance via zlib level 9."""
    bx = text_x.encode("utf-8")
    by = text_y.encode("utf-8")
    if not bx or not by:
        return 1.0
    cx = len(zlib.compress(bx, level=9))
    cy = len(zlib.compress(by, level=9))
    cxy = len(zlib.compress(bx + b"\n" + by, level=9))
    denom = max(cx, cy)
    if denom <= 0:
        return 0.0
    return max(0.0, (cxy - min(cx, cy)) / denom)


def compute_self_bleu_4(
    utterances: list[str],
    seed: int = 42,
    max_utterances: int = 200,
) -> float:
    """Compute deterministic leave-one-out smoothed 4-gram Self-BLEU."""
    tok_lists: list[list[str]] = []
    for u in utterances:
        toks = [w.rstrip(",;.") for w in u.split() if w.rstrip(",;.") and w != ":"]
        if toks:
            tok_lists.append(toks)

    n = len(tok_lists)
    if n < 2:
        return 0.0

    if n > max_utterances:
        rng = random.Random(seed)
        chosen = sorted(rng.sample(range(n), max_utterances))
        tok_lists = [tok_lists[i] for i in chosen]
        n = len(tok_lists)

    # Precompute top-2 reference counts for every k-gram (k=1..4) across all hypotheses
    hyp_ngrams: list[list[collections.Counter[tuple[str, ...]]]] = []
    top2: list[dict[tuple[str, ...], list[int]]] = [{}, {}, {}, {}]
    len_counts: collections.Counter[int] = collections.Counter()

    for toks in tok_lists:
        len_counts[len(toks)] += 1
        per_order: list[collections.Counter[tuple[str, ...]]] = []
        for k in range(1, 5):
            cnt: collections.Counter[tuple[str, ...]] = collections.Counter(
                tuple(toks[i : i + k]) for i in range(len(toks) - k + 1)
            )
            per_order.append(cnt)
            tmap = top2[k - 1]
            for ng, c in cnt.items():
                pair = tmap.get(ng)
                if pair is None:
                    tmap[ng] = [c, 0]
                elif c >= pair[0]:
                    pair[1] = pair[0]
                    pair[0] = c
                elif c > pair[1]:
                    pair[1] = c
        hyp_ngrams.append(per_order)

    total_bleu = 0.0
    for idx, toks in enumerate(tok_lists):
        hyp_len = len(toks)
        # Find closest reference length excluding self
        best_ref_len = hyp_len
        best_diff: int | None = None
        for rlen, rcnt in len_counts.items():
            avail = rcnt - (1 if rlen == hyp_len else 0)
            if avail <= 0:
                continue
            diff = abs(rlen - hyp_len)
            if best_diff is None or diff < best_diff or (diff == best_diff and rlen < best_ref_len):
                best_diff = diff
                best_ref_len = rlen

        if hyp_len > best_ref_len or hyp_len == 0:
            bp = 1.0
        else:
            bp = math.exp(1.0 - (best_ref_len / hyp_len))

        max_k = min(4, hyp_len)
        log_prec_sum = 0.0
        for k in range(1, max_k + 1):
            cnt = hyp_ngrams[idx][k - 1]
            total_k = sum(cnt.values())
            if total_k <= 0:
                continue
            tmap = top2[k - 1]
            clipped = 0
            for ng, c in cnt.items():
                m1, m2 = tmap[ng]
                max_ref = m2 if c == m1 else m1
                clipped += min(c, max_ref)
            if clipped > 0:
                prec = clipped / total_k
            else:
                prec = 0.1 / total_k
            log_prec_sum += math.log(prec)

        bleu = bp * math.exp(log_prec_sum / max_k) if max_k > 0 else 0.0
        total_bleu += bleu

    return total_bleu / n


def load_baseline(baseline_path: str | Path | None = None) -> dict[str, Any]:
    path = Path(baseline_path) if baseline_path is not None else DEFAULT_BASELINE_PATH
    return json.loads(path.read_text(encoding="utf-8"))


def evaluate_layer4(
    records: Iterable[Any],
    baseline: dict[str, Any] | str | Path | None = None,
    lexicon: dict[str, dict[str, str]] | None = None,
    seed: int = 42,
) -> dict[str, Any]:
    """Evaluate Layer 4 (Stylometry & Neural Degeneration) against a gold baseline."""
    lex = validator._resolve_lexicon(lexicon)
    if baseline is None:
        base = load_baseline(DEFAULT_BASELINE_PATH)
    elif isinstance(baseline, (str, Path)):
        base = load_baseline(baseline)
    else:
        base = baseline

    norm_records = layer1_grammar.normalize_records(records)
    utterances = [
        utt
        for rec in norm_records
        for turn in rec["turns"]
        for utt in turn["utterances"]
    ]

    fp = extract_stylometric_fingerprint(utterances, lex)
    gold_marker_prof = base.get("function_marker_profile", {})
    gold_rel_freqs = (
        gold_marker_prof.get("rel_freqs", gold_marker_prof)
        if isinstance(gold_marker_prof, dict)
        else {}
    )

    cosine_delta = compute_cosine_delta(fp["function_marker_profile"]["rel_freqs"], gold_rel_freqs)
    jsd_evidentials = compute_jsd_bits(fp["evidential_dist"], base.get("evidential_dist", {}))
    jsd_particles = compute_jsd_bits(fp["particle_dist"], base.get("particle_dist", {}))
    jsd_clause_lengths = compute_jsd_bits(fp["clause_length_dist"], base.get("clause_length_dist", {}))
    compression_ratio = compute_compression_ratio(utterances)

    cand_sample = build_reference_sample_text(utterances, max_bytes=NCD_SAMPLE_MAX_BYTES, seed=seed)
    gold_sample = str(base.get("reference_text_sample", ""))
    ncd_to_gold = compute_ncd(cand_sample, gold_sample) if gold_sample else 1.0

    self_bleu_4 = compute_self_bleu_4(utterances, seed=seed, max_utterances=200)

    gold_cr = float(base.get("compression_ratio", 0.20))

    # Traffic-light verdict
    if (
        len(utterances) == 0
        or cosine_delta > 0.45
        or jsd_evidentials > 0.15
        or jsd_particles > 0.15
        or jsd_clause_lengths > 0.20
        or self_bleu_4 > 0.60
        or compression_ratio < max(0.10, gold_cr * 0.55)
        or ncd_to_gold > 0.85
    ):
        status = "FAIL"
    elif (
        cosine_delta > 0.25
        or jsd_evidentials > 0.08
        or jsd_particles > 0.08
        or jsd_clause_lengths > 0.12
        or self_bleu_4 > 0.45
        or compression_ratio < gold_cr * 0.75
        or ncd_to_gold > 0.65
    ):
        status = "WARN"
    else:
        status = "PASS"

    return {
        "layer": "layer4_stylometry_degeneration",
        "status": status,
        "seed": seed,
        "total_records": len(norm_records),
        "total_utterances": len(utterances),
        "cosine_delta": round(cosine_delta, 4),
        "jsd_evidentials": round(jsd_evidentials, 4),
        "jsd_particles": round(jsd_particles, 4),
        "jsd_clause_lengths": round(jsd_clause_lengths, 4),
        "compression_ratio": round(compression_ratio, 4),
        "gold_compression_ratio": round(gold_cr, 4),
        "ncd_to_gold": round(ncd_to_gold, 4),
        "self_bleu_4": round(self_bleu_4, 4),
        "evidential_dist": fp["evidential_dist"],
        "particle_dist": fp["particle_dist"],
        "clause_length_dist": fp["clause_length_dist"],
    }


def _build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Layer 4 - Talezo v1.0 Stylometry & Neural Degeneration vs. Gold Baseline."
    )
    parser.add_argument("--input", required=True, help="Path to organic JSONL, chat JSONL, or plain-text file.")
    parser.add_argument(
        "--baseline",
        default=str(DEFAULT_BASELINE_PATH),
        help="Path to gold baseline JSON (default: evaluation/gold_baseline_v1_0.json).",
    )
    parser.add_argument("--seed", type=int, default=42, help="Deterministic RNG seed (default: 42).")
    parser.add_argument("--dict", default=None, help="Optional path to Talezo v1.0 dictionary CSV.")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_arg_parser().parse_args(argv)
    lex = validator.load_lexicon(args.dict) if args.dict else validator.load_lexicon()
    records = layer1_grammar.load_input_records(args.input)
    result = evaluate_layer4(records, baseline=args.baseline, lexicon=lex, seed=args.seed)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0 if result["status"] != "FAIL" else 1


if __name__ == "__main__":
    raise SystemExit(main())
