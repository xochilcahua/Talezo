#!/usr/bin/env python3
"""Layer 6 - Register Separation & Anti-Translationese Validator for Talezo v1.0.

Detects English-calque translationese and verifies multi-genre register richness:
  1. `native_feature_density`      - Mean Talezo-native constructions per utterance
                                     (non-`ko` evidential, `gideshi`, `dishega`, D67 confidence,
                                     `zuchema`, difrasismo/pair, hex/veiled)
  2. `non_ko_evidential_pct`       - Share of predicates using `ro`/`ki`/`no`/`ri` (not `ko`)
  3. `shi_statement_pct`           - Share of statements (`ka`/`da`/`wa`/`shi`) marked `shi`
  4. `parse_skeleton_entropy_bits` - Shannon entropy over syntactic parse skeletons
  5. `sov_rigidity_pct`            - Share of valid utterances reduced to bare rigid `ga pa V`
  6. `register_separation_score`   - Biber-style mean pairwise feature-vector distance across
                                     genres (when >= 2 genres have >= 5 utterances, else `None`)

Zero third-party dependencies (Python 3 standard library + sibling modules only).
"""
from __future__ import annotations

import argparse
import collections
import json
import math
import sys
from pathlib import Path
from typing import Any, Iterable

VALIDATORS_DIR = Path(__file__).resolve().parent
if str(VALIDATORS_DIR) not in sys.path:
    sys.path.insert(0, str(VALIDATORS_DIR))

import audit_suite  # type: ignore[import-not-found]
import layer1_grammar  # type: ignore[import-not-found]
import validator  # type: ignore[import-not-found]

_HEAD_CLASSES: frozenset[str] = frozenset({"N", "NV", "NAME", "CODE"})
MIN_UTTERANCES_PER_GENRE: int = 5


def _is_bare_sov_utterance(vres: dict[str, Any]) -> bool:
    """Return True iff utterance is a bare unmodified `ga pa V` single clause."""
    if not vres.get("ok") or vres.get("is_compact") or vres.get("is_veiled"):
        return False
    if vres.get("constructions") == ["interjection"]:
        return False
    clauses = vres.get("clauses", [])
    if len(clauses) != 1:
        return False
    cl = clauses[0]
    if cl.get("kind") != "main" or cl.get("marker") or cl.get("negated") or cl.get("confidence"):
        return False
    toks = cl.get("tokens", [])
    if len(toks) != 3 or any(t.get("comma") for t in toks):
        return False
    t0, t1, t2 = toks
    return (
        t0.get("class") in _HEAD_CLASSES
        and t0.get("ending") == "ga"
        and t1.get("class") in _HEAD_CLASSES
        and t1.get("ending") == "pa"
        and t2.get("class") == "V"
    )


def _compute_genre_register_vector(
    utterances: list[str],
    lexicon: dict[str, dict[str, str]],
) -> list[float]:
    """Compute a 15-dimensional normalized Biber-style register feature vector for a genre."""
    n = len(utterances)
    if n == 0:
        return [0.0] * 15
    div = audit_suite.compute_diversity_metrics(utterances, lexicon)
    st = audit_suite.compute_style_stats(utterances, lexicon)

    bare = 0
    q_cnt = 0
    req_cnt = 0
    shi_cnt = 0
    neg_cnt = 0
    lnk_cnt = 0
    quo_cnt = 0

    for u in utterances:
        vres = validator.validate_utterance(u, lexicon)
        if not vres["ok"]:
            continue
        if _is_bare_sov_utterance(vres):
            bare += 1
        fp = vres.get("final_particle", "")
        if fp == "ma":
            q_cnt += 1
        elif fp == "ya":
            req_cnt += 1
        elif fp == "shi":
            shi_cnt += 1
        cs = set(vres.get("constructions", []))
        if "negation" in cs:
            neg_cnt += 1
        if "linked" in cs:
            lnk_cnt += 1
        if "quote" in cs:
            quo_cnt += 1

    return [
        div["non_ko_evidential_pct"] / 100.0,
        div["gideshi_topic_pct"] / 100.0,
        div["dishega_relative_pct"] / 100.0,
        div["confidence_marker_pct"] / 100.0,
        div["zuchema_compact_pct"] / 100.0,
        div["difrasismo_or_pair_pct"] / 100.0,
        div["hex_or_veiled_pct"] / 100.0,
        q_cnt / n,
        req_cnt / n,
        shi_cnt / n,
        neg_cnt / n,
        lnk_cnt / n,
        quo_cnt / n,
        min(st["phrase_len_mean"] / 10.0, 1.0),
        bare / n,
    ]


def evaluate_layer6(
    records: Iterable[Any],
    lexicon: dict[str, dict[str, str]] | None = None,
) -> dict[str, Any]:
    """Evaluate Layer 6 (Register Separation & Anti-Translationese)."""
    lex = validator._resolve_lexicon(lexicon)
    norm_records = layer1_grammar.normalize_records(records)

    utterances: list[str] = []
    by_genre: dict[str, list[str]] = collections.defaultdict(list)

    for rec in norm_records:
        genre = str(rec.get("genre") or "").strip()
        for turn in rec["turns"]:
            for utt in turn["utterances"]:
                utterances.append(utt)
                if genre:
                    by_genre[genre].append(utt)

    total_utterances = len(utterances)
    div = audit_suite.compute_diversity_metrics(utterances, lex)
    st = audit_suite.compute_style_stats(utterances, lex)

    valid_count = 0
    bare_sov_count = 0
    for u in utterances:
        vres = validator.validate_utterance(u, lex)
        if vres["ok"]:
            valid_count += 1
            if _is_bare_sov_utterance(vres):
                bare_sov_count += 1

    sov_rigidity_pct = (100.0 * bare_sov_count / valid_count) if valid_count > 0 else 0.0

    # Biber-style register separation across genres with >= MIN_UTTERANCES_PER_GENRE utterances
    qualifying_genres = sorted(
        g for g, us in by_genre.items() if len(us) >= MIN_UTTERANCES_PER_GENRE
    )
    register_separation_score: float | None = None
    if len(qualifying_genres) >= 2:
        vecs = {g: _compute_genre_register_vector(by_genre[g], lex) for g in qualifying_genres}
        pair_dists: list[float] = []
        for i in range(len(qualifying_genres)):
            for j in range(i + 1, len(qualifying_genres)):
                v1 = vecs[qualifying_genres[i]]
                v2 = vecs[qualifying_genres[j]]
                rms_dist = math.sqrt(sum((a - b) ** 2 for a, b in zip(v1, v2)) / len(v1))
                pair_dists.append(rms_dist)
        register_separation_score = round(sum(pair_dists) / len(pair_dists), 4)

    native_feature_density = float(div["native_feature_density"])
    non_ko_evidential_pct = float(div["non_ko_evidential_pct"])
    shi_statement_pct = float(st["shi_statement_pct"])
    parse_skeleton_entropy_bits = float(div["parse_skeleton_entropy_bits"])

    # Traffic-light verdict (calibrated to organic Talezo v1.0 multi-genre distribution)
    if (
        total_utterances == 0
        or native_feature_density < 0.25
        or non_ko_evidential_pct < 10.0
        or parse_skeleton_entropy_bits < 3.0
        or sov_rigidity_pct > 55.0
        or (register_separation_score is not None and register_separation_score < 0.03)
    ):
        status = "FAIL"
    elif (
        native_feature_density < 0.50
        or non_ko_evidential_pct < 20.0
        or shi_statement_pct < 1.0
        or shi_statement_pct > 20.0
        or parse_skeleton_entropy_bits < 4.5
        or sov_rigidity_pct > 35.0
        or (register_separation_score is not None and register_separation_score < 0.05)
    ):
        status = "WARN"
    else:
        status = "PASS"

    return {
        "layer": "layer6_register_anti_translationese",
        "status": status,
        "total_records": len(norm_records),
        "total_utterances": total_utterances,
        "native_feature_density": round(native_feature_density, 4),
        "non_ko_evidential_pct": round(non_ko_evidential_pct, 4),
        "shi_statement_pct": round(shi_statement_pct, 4),
        "parse_skeleton_entropy_bits": round(parse_skeleton_entropy_bits, 4),
        "unique_parse_skeletons": div["unique_parse_skeletons"],
        "sov_rigidity_pct": round(sov_rigidity_pct, 4),
        "bare_sov_count": bare_sov_count,
        "register_separation_score": register_separation_score,
        "qualifying_genres_count": len(qualifying_genres),
        "qualifying_genres": qualifying_genres,
        "gideshi_topic_pct": div["gideshi_topic_pct"],
        "dishega_relative_pct": div["dishega_relative_pct"],
        "confidence_marker_pct": div["confidence_marker_pct"],
        "zuchema_compact_pct": div["zuchema_compact_pct"],
        "difrasismo_or_pair_pct": div["difrasismo_or_pair_pct"],
        "hex_or_veiled_pct": div["hex_or_veiled_pct"],
    }


def _build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Layer 6 - Talezo v1.0 Register Separation & Anti-Translationese Validator."
    )
    parser.add_argument("--input", required=True, help="Path to organic JSONL, chat JSONL, or plain-text file.")
    parser.add_argument("--dict", default=None, help="Optional path to Talezo v1.0 dictionary CSV.")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_arg_parser().parse_args(argv)
    lex = validator.load_lexicon(args.dict) if args.dict else validator.load_lexicon()
    records = layer1_grammar.load_input_records(args.input)
    result = evaluate_layer6(records, lexicon=lex)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0 if result["status"] != "FAIL" else 1


if __name__ == "__main__":
    raise SystemExit(main())
