#!/usr/bin/env python3
"""Build and freeze the deterministic Talezo v1.0 Gold Baseline fingerprint.

Computes the empirical reference profile of `datasets/train_organic_curated.jsonl`
(merged Wave 1 + Wave 2 curated multi-turn dialogues) and writes it deterministically
to `evaluation/gold_baseline_v1_0.json` for Layer 4 stylometry & NCD comparisons
plus 6-layer reference targets.

Zero third-party dependencies (Python 3 standard library + sibling modules only).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

VALIDATORS_DIR = Path(__file__).resolve().parent
REPO_ROOT = VALIDATORS_DIR.parent
DEFAULT_CURATED_PATH: Path = REPO_ROOT / "datasets" / "train_organic_curated.jsonl"
DEFAULT_OUTPUT_PATH: Path = VALIDATORS_DIR / "gold_baseline_v1_0.json"

if str(VALIDATORS_DIR) not in sys.path:
    sys.path.insert(0, str(VALIDATORS_DIR))

import layer1_grammar  # type: ignore[import-not-found]
import layer2_macro_laws  # type: ignore[import-not-found]
import layer3_lexical_richness  # type: ignore[import-not-found]
import layer4_stylometry_degeneration  # type: ignore[import-not-found]
import layer5_discourse_coherence  # type: ignore[import-not-found]
import layer6_register_anti_translationese  # type: ignore[import-not-found]
import validator  # type: ignore[import-not-found]


def build_gold_baseline(
    corpus_path: str | Path = DEFAULT_CURATED_PATH,
    lexicon: dict[str, dict[str, str]] | None = None,
    seed: int = 42,
) -> dict[str, Any]:
    """Deterministically compute the Talezo v1.0 gold baseline fingerprint."""
    lex = validator._resolve_lexicon(lexicon)
    src_path = Path(corpus_path)
    records = layer1_grammar.load_input_records(src_path)
    norm_records = layer1_grammar.normalize_records(records)
    utterances = [
        utt
        for rec in norm_records
        for turn in rec["turns"]
        for utt in turn["utterances"]
    ]

    fp = layer4_stylometry_degeneration.extract_stylometric_fingerprint(utterances, lex)
    compression_ratio = round(layer4_stylometry_degeneration.compute_compression_ratio(utterances), 6)
    ref_sample = layer4_stylometry_degeneration.build_reference_sample_text(
        utterances,
        max_bytes=layer4_stylometry_degeneration.NCD_SAMPLE_MAX_BYTES,
        seed=seed,
    )
    self_bleu_4 = round(
        layer4_stylometry_degeneration.compute_self_bleu_4(utterances, seed=seed, max_utterances=200),
        4,
    )

    # Layer summary baselines for reference reporting
    l1 = layer1_grammar.evaluate_layer1(records, lexicon=lex)
    l2 = layer2_macro_laws.evaluate_layer2(records, lexicon=lex, seed=seed)
    l3 = layer3_lexical_richness.evaluate_layer3(records, lexicon=lex)
    l5 = layer5_discourse_coherence.evaluate_layer5(records, lexicon=lex)
    l6 = layer6_register_anti_translationese.evaluate_layer6(records, lexicon=lex)

    return {
        "schema_version": "talezo_v1_0_gold_baseline",
        "source_corpus": src_path.name,
        "seed": seed,
        "record_count": len(norm_records),
        "utterance_count": len(utterances),
        "lexicon_size": len(lex),
        "compression_ratio": compression_ratio,
        "self_bleu_4": self_bleu_4,
        "evidential_dist": fp["evidential_dist"],
        "particle_dist": fp["particle_dist"],
        "clause_length_dist": fp["clause_length_dist"],
        "function_marker_profile": fp["function_marker_profile"],
        "reference_text_sample": ref_sample,
        "layer_baselines": {
            "layer1": {
                "parse_pass_pct": l1["parse_pass_pct"],
                "plausibility_pass_pct": l1["plausibility_pass_pct"],
                "roundtrip_pass_pct": l1["roundtrip_pass_pct"],
                "genderless_pass_pct": l1["genderless_pass_pct"],
            },
            "layer2": {
                "zipf_alpha": l2["zipf_alpha"],
                "heaps_beta": l2["heaps_beta"],
                "menzerath_slope": l2["menzerath_slope"],
                "mz_clustering_ratio": l2["mz_clustering_ratio"],
            },
            "layer3": {
                "mtld": l3["mtld"],
                "yules_k": l3["yules_k"],
                "distinct_1": l3["distinct_1"],
                "distinct_2": l3["distinct_2"],
                "distinct_3": l3["distinct_3"],
                "hapax_ratio": l3["hapax_ratio"],
                "vocab_coverage_pct": l3["vocab_coverage_pct"],
            },
            "layer5": {
                "entity_grid_continuity": l5["entity_grid_continuity"],
                "adj_turn_overlap_mean": l5["adj_turn_overlap_mean"],
                "qa_adjacency_rate": l5["qa_adjacency_rate"],
                "pronoun_echo_rate": l5["pronoun_echo_rate"],
            },
            "layer6": {
                "native_feature_density": l6["native_feature_density"],
                "non_ko_evidential_pct": l6["non_ko_evidential_pct"],
                "shi_statement_pct": l6["shi_statement_pct"],
                "parse_skeleton_entropy_bits": l6["parse_skeleton_entropy_bits"],
                "sov_rigidity_pct": l6["sov_rigidity_pct"],
                "register_separation_score": l6["register_separation_score"],
            },
        },
    }


def _build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Compute and freeze the Talezo v1.0 Gold Baseline JSON fingerprint."
    )
    parser.add_argument(
        "--input",
        default=str(DEFAULT_CURATED_PATH),
        help="Path to gold curated JSONL corpus (default: datasets/train_organic_curated.jsonl).",
    )
    parser.add_argument(
        "--output",
        default=str(DEFAULT_OUTPUT_PATH),
        help="Destination path for frozen baseline JSON (default: evaluation/gold_baseline_v1_0.json).",
    )
    parser.add_argument("--seed", type=int, default=42, help="Deterministic RNG seed (default: 42).")
    parser.add_argument("--dict", default=None, help="Optional path to Talezo v1.0 dictionary CSV.")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_arg_parser().parse_args(argv)
    lex = validator.load_lexicon(args.dict) if args.dict else validator.load_lexicon()
    baseline = build_gold_baseline(args.input, lexicon=lex, seed=args.seed)
    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(baseline, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote gold baseline ({baseline['record_count']} records, {baseline['utterance_count']} utterances) -> {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
