#!/usr/bin/env python3
"""Layer 3 - Length-Independent Lexical Diversity & Repetition for Talezo v1.0.

Measures lexical richness and repetition degeneration:
  1. `mtld`               - Bidirectional Measure of Textual Lexical Diversity
                            (forward + backward average, TTR factor threshold 0.720)
  2. `yules_k`            - Yule's Characteristic K (length-invariant repetition index)
  3. `distinct_1`         - Unique unigram ratio (raw TTR)
  4. `distinct_2`         - Unique bigram ratio
  5. `distinct_3`         - Unique trigram ratio
  6. `hapax_ratio`        - Hapax legomena ratio V_1 / V (unique types occurring once)
  7. `vocab_coverage_pct` - Percentage of the 497-root Talezo v1.0 lexicon actively used

Zero third-party dependencies (Python 3 standard library + sibling modules only).
"""
from __future__ import annotations

import argparse
import collections
import json
import sys
from pathlib import Path
from typing import Any, Iterable

VALIDATORS_DIR = Path(__file__).resolve().parent
if str(VALIDATORS_DIR) not in sys.path:
    sys.path.insert(0, str(VALIDATORS_DIR))

import layer1_grammar  # type: ignore[import-not-found]
import validator  # type: ignore[import-not-found]

MTLD_TTR_THRESHOLD: float = 0.720


def _mtld_one_direction(tokens: list[str], threshold: float = MTLD_TTR_THRESHOLD) -> float:
    n_total = len(tokens)
    if n_total == 0:
        return 0.0
    factors = 0.0
    types: set[str] = set()
    seg_len = 0
    for tok in tokens:
        types.add(tok)
        seg_len += 1
        if (len(types) / seg_len) <= threshold:
            factors += 1.0
            types.clear()
            seg_len = 0
    if seg_len > 0:
        ttr = len(types) / seg_len
        if ttr < 1.0:
            factors += (1.0 - ttr) / (1.0 - threshold)
    if factors <= 0.0:
        return float(n_total)
    return n_total / factors


def compute_bidirectional_mtld(tokens: list[str], threshold: float = MTLD_TTR_THRESHOLD) -> float:
    """Compute bidirectional MTLD (average of forward and backward passes)."""
    if not tokens:
        return 0.0
    fwd = _mtld_one_direction(tokens, threshold=threshold)
    bwd = _mtld_one_direction(list(reversed(tokens)), threshold=threshold)
    return 0.5 * (fwd + bwd)


def compute_yules_k(tokens: list[str]) -> float:
    """Compute Yule's Characteristic K = 10^4 * (sum(r^2 * V_r) - N) / N^2."""
    n = len(tokens)
    if n == 0:
        return 0.0
    counts = collections.Counter(tokens)
    m2 = sum(c * c for c in counts.values())
    return 10000.0 * (m2 - n) / (n * n)


def _extract_surface_tokens(utt: str) -> list[str]:
    toks: list[str] = []
    for raw in utt.split():
        cleaned = raw.rstrip(",;.")
        if cleaned and cleaned != ":":
            toks.append(cleaned)
    return toks


def _extract_lexicon_roots(utt: str, lexicon: dict[str, dict[str, str]]) -> list[str]:
    used: list[str] = []
    vres = validator.validate_utterance(utt, lexicon)
    if vres["ok"] and not vres["is_veiled"]:
        for cl in vres["clauses"]:
            mk = cl.get("marker", "")
            if mk in lexicon:
                used.append(mk)
            for tok in cl.get("tokens", []):
                rt = tok.get("root", "")
                if rt in lexicon:
                    used.append(rt)
        if vres.get("is_compact") or "compact_block" in vres.get("constructions", []):
            if "zuchema" in lexicon:
                used.append("zuchema")
        return used

    suffixes = validator.ROLES | validator.EVIDS
    for raw in utt.split():
        w = raw.strip(",;.:")
        if not w:
            continue
        if w in lexicon:
            used.append(w)
        elif len(w) > 2 and w[-2:] in suffixes and w[:-2] in lexicon:
            used.append(w[:-2])
    return used


def evaluate_layer3(
    records: Iterable[Any],
    lexicon: dict[str, dict[str, str]] | None = None,
) -> dict[str, Any]:
    """Evaluate Layer 3 (Length-Independent Lexical Diversity & Repetition)."""
    lex = validator._resolve_lexicon(lexicon)
    norm_records = layer1_grammar.normalize_records(records)

    surface_tokens: list[str] = []
    lex_roots_used: set[str] = set()
    total_utterances = 0

    for rec in norm_records:
        for turn in rec["turns"]:
            for utt in turn["utterances"]:
                total_utterances += 1
                surface_tokens.extend(_extract_surface_tokens(utt))
                lex_roots_used.update(_extract_lexicon_roots(utt, lex))

    n_tokens = len(surface_tokens)
    counts = collections.Counter(surface_tokens)
    n_types = len(counts)

    mtld = compute_bidirectional_mtld(surface_tokens)
    yules_k = compute_yules_k(surface_tokens)
    distinct_1 = (n_types / n_tokens) if n_tokens > 0 else 0.0

    bigrams = list(zip(surface_tokens, surface_tokens[1:]))
    trigrams = list(zip(surface_tokens, surface_tokens[1:], surface_tokens[2:]))
    distinct_2 = (len(set(bigrams)) / len(bigrams)) if bigrams else 0.0
    distinct_3 = (len(set(trigrams)) / len(trigrams)) if trigrams else 0.0

    hapax_count = sum(1 for c in counts.values() if c == 1)
    hapax_ratio = (hapax_count / n_types) if n_types > 0 else 0.0

    vocab_total = len(lex)
    vocab_coverage_pct = (100.0 * len(lex_roots_used) / vocab_total) if vocab_total > 0 else 0.0

    # Traffic-light verdict
    if (
        n_tokens == 0
        or mtld < 12.0
        or distinct_2 < 0.25
        or distinct_3 < 0.35
        or yules_k > 400.0
        or vocab_coverage_pct < 30.0
    ):
        status = "FAIL"
    elif (
        mtld < 20.0
        or distinct_2 < 0.40
        or distinct_3 < 0.60
        or hapax_ratio < 0.05
        or vocab_coverage_pct < 70.0
    ):
        status = "WARN"
    else:
        status = "PASS"

    return {
        "layer": "layer3_lexical_richness",
        "status": status,
        "total_records": len(norm_records),
        "total_utterances": total_utterances,
        "total_tokens": n_tokens,
        "unique_tokens": n_types,
        "mtld": round(mtld, 4),
        "yules_k": round(yules_k, 4),
        "distinct_1": round(distinct_1, 4),
        "distinct_2": round(distinct_2, 4),
        "distinct_3": round(distinct_3, 4),
        "hapax_count": hapax_count,
        "hapax_ratio": round(hapax_ratio, 4),
        "vocab_used_count": len(lex_roots_used),
        "vocab_total_count": vocab_total,
        "vocab_coverage_pct": round(vocab_coverage_pct, 4),
    }


def _build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Layer 3 - Talezo v1.0 Length-Independent Lexical Diversity & Repetition."
    )
    parser.add_argument("--input", required=True, help="Path to organic JSONL, chat JSONL, or plain-text file.")
    parser.add_argument("--dict", default=None, help="Optional path to Talezo v1.0 dictionary CSV.")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_arg_parser().parse_args(argv)
    lex = validator.load_lexicon(args.dict) if args.dict else validator.load_lexicon()
    records = layer1_grammar.load_input_records(args.input)
    result = evaluate_layer3(records, lexicon=lex)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0 if result["status"] != "FAIL" else 1


if __name__ == "__main__":
    raise SystemExit(main())
