#!/usr/bin/env python3
"""Single-Command 6-Layer Deterministic Validator Orchestrator & Blind Sample Exporter.

Runs Stages 1-6 of the Talezo v1.0 Post-LoRA 8-Stage Verification Suite:
  - Layer 1 (`layer1_grammar.py`)                    - Hard Grammar & Autopsy Guards
  - Layer 2 (`layer2_macro_laws.py`)                 - Quantitative Linguistic Laws
  - Layer 3 (`layer3_lexical_richness.py`)           - Lexical Diversity & Repetition
  - Layer 4 (`layer4_stylometry_degeneration.py`)    - Stylometry & Degeneration vs. Gold
  - Layer 5 (`layer5_discourse_coherence.py`)        - Multi-Turn Discourse & Coherence
  - Layer 6 (`layer6_register_anti_translationese.py`) - Register & Anti-Translationese

Supports structured organic JSONL, chat `messages` JSONL, and plain-text `.txt` inputs.
Optionally exports a stratified, strictly anonymized blind sample (`blind_sample.jsonl`
+ `blind_key.json`) for Stages 7 & 8 cross-family Blind LLM Auditing.

Exit codes:
  0 - PASS or WARN
  1 - FAIL

Zero third-party dependencies (Python 3 standard library + sibling modules only).
"""
from __future__ import annotations

import argparse
import collections
import json
import random
import re
import sys
from pathlib import Path
from typing import Any

VALIDATORS_DIR = Path(__file__).resolve().parent
if str(VALIDATORS_DIR) not in sys.path:
    sys.path.insert(0, str(VALIDATORS_DIR))

import layer1_grammar  # type: ignore[import-not-found]
import layer2_macro_laws  # type: ignore[import-not-found]
import layer3_lexical_richness  # type: ignore[import-not-found]
import layer4_stylometry_degeneration  # type: ignore[import-not-found]
import layer5_discourse_coherence  # type: ignore[import-not-found]
import layer6_register_anti_translationese  # type: ignore[import-not-found]
import validator  # type: ignore[import-not-found]

_FORBIDDEN_MODEL_SUBSTRINGS: tuple[str, ...] = (
    "gemini_neon",
    "gemini_carbon",
    "claude_opus_5_5",
    "claude_sonnet_5_5",
    "claude_haiku_5_5",
    "bigpickle",
    "deepseek_v4_1",
    "kimiko_3_1",
    "muse_ember_1_1",
    "iceman",
    "inkling",
    "glm",
    "kimi",
)
_SCRUB_RE = re.compile("|".join(re.escape(m) for m in _FORBIDDEN_MODEL_SUBSTRINGS), re.IGNORECASE)


def _scrub_identifying_text(text: str) -> str:
    if not text:
        return ""
    return _SCRUB_RE.sub("[REDACTED]", text)


def _rank_failure_modes(layers: dict[str, dict[str, Any]]) -> list[str]:
    """Collect and rank up to 5 highest-severity failure/warning diagnostics across all 6 layers."""
    findings: list[tuple[int, str]] = []

    l1 = layers["layer1"]
    if l1["parse_pass_pct"] < 100.0:
        sev = 100 if l1["parse_pass_pct"] < 98.0 else 60
        findings.append((sev, f"Layer 1: grammar parse pass rate {l1['parse_pass_pct']:.2f}% (< 100.0%)"))
    if l1["english_oov_leak_count"] > 0:
        sev = 98 if l1["english_oov_leak_pct"] > 0.5 else 65
        findings.append((
            sev,
            f"Layer 1: English/OOV leaks in {l1['english_oov_leak_count']} utterances ({l1['english_oov_leak_pct']:.2f}%)",
        ))
    if l1["mpred_illegal_pa_count"] > 0:
        findings.append((96, f"Layer 1: {l1['mpred_illegal_pa_count']} M_PRED illegal `pa` argument violations"))
    if l1["speaker_name_mutation_count"] > 0:
        findings.append((95, f"Layer 1: {l1['speaker_name_mutation_count']} speaker name mutations detected"))
    if l1["hex_checksum_failures"] > 0:
        findings.append((94, f"Layer 1: {l1['hex_checksum_failures']} GF(16) checked-hex failures"))
    if l1["code_literal_failures"] > 0:
        findings.append((94, f"Layer 1: {l1['code_literal_failures']} malformed D75 backtick code literals"))
    if l1["genderless_pass_pct"] < 100.0:
        findings.append((93, f"Layer 1: D63 genderless compliance {l1['genderless_pass_pct']:.2f}%"))
    if l1["plausibility_pass_pct"] < 100.0:
        findings.append((92, f"Layer 1: valency/kind plausibility {l1['plausibility_pass_pct']:.2f}%"))
    if l1["roundtrip_pass_pct"] < 100.0:
        findings.append((91, f"Layer 1: lossless gloss round-trip {l1['roundtrip_pass_pct']:.2f}%"))

    l2 = layers["layer2"]
    if l2["status"] != "PASS":
        sev = 82 if l2["status"] == "FAIL" else 52
        findings.append((
            sev,
            f"Layer 2: macro laws anomaly (zipf={l2['zipf_alpha']:.3f}, heaps={l2['heaps_beta']:.3f}, mz_ratio={l2['mz_clustering_ratio']:.3f})",
        ))

    l3 = layers["layer3"]
    if l3["status"] != "PASS":
        sev = 88 if l3["status"] == "FAIL" else 55
        findings.append((
            sev,
            f"Layer 3: lexical collapse/repetition (MTLD={l3['mtld']:.2f}, D2={l3['distinct_2']:.3f}, vocab={l3['vocab_coverage_pct']:.1f}%)",
        ))

    l4 = layers["layer4"]
    if l4["status"] != "PASS":
        sev = 89 if l4["status"] == "FAIL" else 56
        findings.append((
            sev,
            f"Layer 4: stylometric drift/degeneration (cos_delta={l4['cosine_delta']:.3f}, self_bleu4={l4['self_bleu_4']:.3f}, CR={l4['compression_ratio']:.3f})",
        ))

    l5 = layers["layer5"]
    if l5["status"] != "PASS":
        sev = 85 if l5["status"] == "FAIL" else 54
        findings.append((
            sev,
            f"Layer 5: discourse coherence issue (grid={l5['entity_grid_continuity']:.3f}, overlap={l5['adj_turn_overlap_mean']:.3f}, qa={l5['qa_adjacency_rate']:.3f}, echo={l5['pronoun_echo_rate']:.3f})",
        ))

    l6 = layers["layer6"]
    if l6["status"] != "PASS":
        sev = 86 if l6["status"] == "FAIL" else 53
        findings.append((
            sev,
            f"Layer 6: translationese/register issue (native={l6['native_feature_density']:.3f}, non_ko={l6['non_ko_evidential_pct']:.1f}%, sov_rigid={l6['sov_rigidity_pct']:.1f}%)",
        ))

    findings.sort(key=lambda item: (-item[0], item[1]))
    return [msg for _, msg in findings[:5]]


def export_blind_sample(
    records: list[Any],
    export_dir: str | Path,
    *,
    n: int = 60,
    seed: int = 42,
) -> dict[str, Any]:
    """Stratify records across genres, strip all identifying metadata, and write blind sample + key."""
    norm_records = layer1_grammar.normalize_records(records)
    out_dir = Path(export_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    rng = random.Random(seed)
    by_genre: dict[str, list[int]] = collections.defaultdict(list)
    for idx, nrec in enumerate(norm_records):
        g = nrec.get("genre") or "unspecified"
        by_genre[g].append(idx)

    genres = sorted(by_genre.keys())
    for g in genres:
        rng.shuffle(by_genre[g])

    target_n = min(max(0, int(n)), len(norm_records))
    selected_indices: list[int] = []
    cursors = {g: 0 for g in genres}
    while len(selected_indices) < target_n:
        added_any = False
        for g in genres:
            if len(selected_indices) >= target_n:
                break
            c = cursors[g]
            if c < len(by_genre[g]):
                selected_indices.append(by_genre[g][c])
                cursors[g] = c + 1
                added_any = True
        if not added_any:
            break

    rng.shuffle(selected_indices)

    blind_rows: list[dict[str, Any]] = []
    key_samples: dict[str, dict[str, Any]] = {}

    for seq_idx, orig_idx in enumerate(selected_indices, start=1):
        sid = f"S{seq_idx:03d}"
        nrec = norm_records[orig_idx]
        raw = nrec.get("raw") if isinstance(nrec.get("raw"), dict) else {}
        meta = raw.get("meta") if isinstance(raw.get("meta"), dict) else {}

        clean_turns = [
            {
                "speaker": _scrub_identifying_text(str(t.get("speaker", ""))),
                "text": str(t.get("text", "")),
                "free_english": _scrub_identifying_text(str(t["free_english"]))
                if t.get("free_english") is not None
                else "",
            }
            for t in nrec["turns"]
        ]

        blind_item = {
            "sample_id": sid,
            "genre": nrec.get("genre", ""),
            "register": nrec.get("register", ""),
            "topic": _scrub_identifying_text(str(raw.get("topic", ""))),
            "speakers": [_scrub_identifying_text(str(s)) for s in nrec.get("speakers", [])],
            "turns": clean_turns,
        }
        blind_rows.append(blind_item)

        model_id = str(
            raw.get("model_id")
            or raw.get("source")
            or meta.get("model_id")
            or meta.get("source")
            or "unknown"
        )
        key_samples[sid] = {
            "sample_id": sid,
            "original_index": orig_idx,
            "model_id": model_id,
            "prompt_id": str(raw.get("prompt_id") or meta.get("prompt_id") or ""),
            "source": str(raw.get("source") or meta.get("source") or ""),
            "genre": nrec.get("genre", ""),
            "register": nrec.get("register", ""),
        }

    sample_path = out_dir / "blind_sample.jsonl"
    key_path = out_dir / "blind_key.json"

    sample_path.write_text(
        "\n".join(json.dumps(row, ensure_ascii=False) for row in blind_rows) + ("\n" if blind_rows else ""),
        encoding="utf-8",
    )
    key_payload = {
        "schema_version": "talezo_v1_0_blind_key",
        "seed": seed,
        "total_samples": len(blind_rows),
        "samples": key_samples,
    }
    key_path.write_text(json.dumps(key_payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    return {
        "blind_sample_path": str(sample_path),
        "blind_key_path": str(key_path),
        "sample_count": len(blind_rows),
        "genres_represented": sorted({row["genre"] for row in blind_rows if row["genre"]}),
    }


def run_all_layers(
    records: list[Any],
    *,
    baseline: dict[str, Any] | str | Path | None = None,
    lexicon: dict[str, dict[str, str]] | None = None,
    seed: int = 42,
    input_label: str = "",
) -> dict[str, Any]:
    """Run Layers 1-6 and return a structured traffic-light scorecard dict."""
    lex = validator._resolve_lexicon(lexicon)
    l1 = layer1_grammar.evaluate_layer1(records, lexicon=lex)
    l2 = layer2_macro_laws.evaluate_layer2(records, lexicon=lex, seed=seed)
    l3 = layer3_lexical_richness.evaluate_layer3(records, lexicon=lex)
    l4 = layer4_stylometry_degeneration.evaluate_layer4(records, baseline=baseline, lexicon=lex, seed=seed)
    l5 = layer5_discourse_coherence.evaluate_layer5(records, lexicon=lex)
    l6 = layer6_register_anti_translationese.evaluate_layer6(records, lexicon=lex)

    layers = {
        "layer1": l1,
        "layer2": l2,
        "layer3": l3,
        "layer4": l4,
        "layer5": l5,
        "layer6": l6,
    }
    statuses = [v["status"] for v in layers.values()]
    if "FAIL" in statuses:
        overall_verdict = "FAIL"
    elif "WARN" in statuses:
        overall_verdict = "WARN"
    else:
        overall_verdict = "PASS"

    top_failure_modes = _rank_failure_modes(layers)

    return {
        "schema_version": "talezo_v1_0_verification_scorecard",
        "overall_verdict": overall_verdict,
        "input": input_label,
        "seed": seed,
        "total_records": l1["total_records"],
        "total_utterances": l1["total_utterances"],
        "top_failure_modes": top_failure_modes,
        "layers": layers,
    }


def render_scorecard_markdown(report: dict[str, Any]) -> str:
    """Render a human-readable 6-layer Markdown verification scorecard."""
    layers = report["layers"]
    l1 = layers["layer1"]
    l2 = layers["layer2"]
    l3 = layers["layer3"]
    l4 = layers["layer4"]
    l5 = layers["layer5"]
    l6 = layers["layer6"]

    lines = [
        f"# Talezo v1.0 Post-LoRA 6-Layer Verification Scorecard - **{report['overall_verdict']}**",
        "",
        f"- **Input**: `{report.get('input', '')}`",
        f"- **Records / Utterances**: {report['total_records']} records / {report['total_utterances']} utterances",
        f"- **Seed**: {report['seed']}",
        "",
        "## Traffic-Light Summary",
        "",
        "| Stage | Module | Status | Headline Metrics |",
        "|---|---|---|---|",
        (
            f"| Layer 1 | Hard Correctness | **{l1['status']}** | "
            f"parse={l1['parse_pass_pct']:.2f}%, plaus={l1['plausibility_pass_pct']:.2f}%, "
            f"rt={l1['roundtrip_pass_pct']:.2f}%, genderless={l1['genderless_pass_pct']:.2f}%, "
            f"leaks={l1['english_oov_leak_count']}, mut={l1['speaker_name_mutation_count']}, mpred_pa={l1['mpred_illegal_pa_count']} |"
        ),
        (
            f"| Layer 2 | Macro Linguistic Laws | **{l2['status']}** | "
            f"zipf_alpha={l2['zipf_alpha']:.4f}, heaps_beta={l2['heaps_beta']:.4f}, "
            f"menzerath={l2['menzerath_slope']:.4f}, mz_ratio={l2['mz_clustering_ratio']:.4f} |"
        ),
        (
            f"| Layer 3 | Lexical Richness | **{l3['status']}** | "
            f"MTLD={l3['mtld']:.2f}, YuleK={l3['yules_k']:.2f}, D1/D2/D3={l3['distinct_1']:.3f}/{l3['distinct_2']:.3f}/{l3['distinct_3']:.3f}, "
            f"hapax={l3['hapax_ratio']:.3f}, vocab={l3['vocab_coverage_pct']:.2f}% |"
        ),
        (
            f"| Layer 4 | Stylometry & Degeneration | **{l4['status']}** | "
            f"cos_delta={l4['cosine_delta']:.4f}, JSD(ev/pt/cl)={l4['jsd_evidentials']:.4f}/{l4['jsd_particles']:.4f}/{l4['jsd_clause_lengths']:.4f}, "
            f"CR={l4['compression_ratio']:.4f}, NCD={l4['ncd_to_gold']:.4f}, SB4={l4['self_bleu_4']:.4f} |"
        ),
        (
            f"| Layer 5 | Discourse & Coherence | **{l5['status']}** | "
            f"grid_cont={l5['entity_grid_continuity']:.4f}, overlap={l5['adj_turn_overlap_mean']:.4f}, "
            f"qa_adj={l5['qa_adjacency_rate']:.4f}, echo={l5['pronoun_echo_rate']:.4f} ({l5['pronoun_echo_count']}) |"
        ),
        (
            f"| Layer 6 | Register & Anti-Translationese | **{l6['status']}** | "
            f"native={l6['native_feature_density']:.4f}, non_ko={l6['non_ko_evidential_pct']:.2f}%, "
            f"shi={l6['shi_statement_pct']:.2f}%, skel_H={l6['parse_skeleton_entropy_bits']:.2f}b, "
            f"sov_rigid={l6['sov_rigidity_pct']:.2f}%, reg_sep={l6['register_separation_score']} |"
        ),
        "",
        "## Top Failure Modes",
        "",
    ]

    if report["top_failure_modes"]:
        for idx, diag in enumerate(report["top_failure_modes"], start=1):
            lines.append(f"{idx}. {diag}")
    else:
        lines.append("- None - all 6 deterministic layers passed.")

    lines.extend([
        "",
        "## Layer 1 Details - Hard Correctness",
        f"- Parse pass: {l1['parse_pass_count']}/{l1['total_utterances']} ({l1['parse_pass_pct']:.2f}%)",
        f"- Plausibility pass: {l1['plausibility_pass_count']}/{l1['total_utterances']} ({l1['plausibility_pass_pct']:.2f}%)",
        f"- Round-trip pass: {l1['roundtrip_pass_count']}/{l1['total_utterances']} ({l1['roundtrip_pass_pct']:.2f}%)",
        f"- Genderless (D63) pass: {l1['genderless_pass_count']}/{l1['total_utterances']} ({l1['genderless_pass_pct']:.2f}%)",
        f"- Checked-hex (D69): {l1['hex_checked_count']} checked, {l1['hex_checksum_failures']} failures",
        f"- Code literals (D75): {l1['code_literal_count']} valid spans, {l1['code_literal_failures']} failures",
        f"- Speaker name mutations: {l1['speaker_name_mutation_count']} | M_PRED illegal `pa`: {l1['mpred_illegal_pa_count']} | English/OOV leaks: {l1['english_oov_leak_count']}",
        "",
        "## Layer 2 Details - Macro Linguistic Laws",
        f"- Zipf alpha: `{l2['zipf_alpha']:.4f}` | Heaps beta: `{l2['heaps_beta']:.4f}`",
        f"- Menzerath slope: `{l2['menzerath_slope']:.4f}` | Montemurro-Zanette clustering ratio: `{l2['mz_clustering_ratio']:.4f}` (H_obs={l2['mz_observed_entropy_bits']:.4f}b vs H_rand={l2['mz_random_entropy_bits']:.4f}b)",
        "",
        "## Layer 3 Details - Lexical Richness",
        f"- Bidirectional MTLD (@0.720): `{l3['mtld']:.4f}` | Yule's K: `{l3['yules_k']:.4f}`",
        f"- Distinct-1/2/3: `{l3['distinct_1']:.4f}` / `{l3['distinct_2']:.4f}` / `{l3['distinct_3']:.4f}` | Hapax ratio: `{l3['hapax_ratio']:.4f}`",
        f"- Active lexicon coverage: `{l3['vocab_used_count']}/{l3['vocab_total_count']}` (`{l3['vocab_coverage_pct']:.2f}%`)",
        "",
        "## Layer 4 Details - Stylometry & Degeneration vs. Gold Baseline",
        f"- Cosine Delta (34 closed-class markers): `{l4['cosine_delta']:.4f}`",
        f"- JSD (bits) - Evidentials: `{l4['jsd_evidentials']:.4f}` | Particles: `{l4['jsd_particles']:.4f}` | Clause lengths: `{l4['jsd_clause_lengths']:.4f}`",
        f"- zlib Compression Ratio: `{l4['compression_ratio']:.4f}` (gold `{l4['gold_compression_ratio']:.4f}`) | NCD to gold: `{l4['ncd_to_gold']:.4f}` | Self-BLEU-4: `{l4['self_bleu_4']:.4f}`",
        "",
        "## Layer 5 Details - Multi-Turn Discourse & Coherence",
        f"- Barzilay-Lapata Entity Grid Continuity: `{l5['entity_grid_continuity']:.4f}`",
        f"- TAACO Adjacent-Turn Content-Root Jaccard Overlap: `{l5['adj_turn_overlap_mean']:.4f}`",
        f"- `ma` Q&A Adjacency Rate: `{l5['qa_adjacency_rate']:.4f}` ({l5['qa_answered_count']}/{l5['qa_question_count']})",
        f"- Deictic Pronoun-Echo Rate: `{l5['pronoun_echo_rate']:.4f}` ({l5['pronoun_echo_count']}/{l5['pronoun_echo_pairs']})",
        "",
        "## Layer 6 Details - Register Separation & Anti-Translationese",
        f"- Native-feature density: `{l6['native_feature_density']:.4f}` | Non-`ko` evidential share: `{l6['non_ko_evidential_pct']:.2f}%`",
        f"- Conflict `shi` statement share: `{l6['shi_statement_pct']:.2f}%` | Parse skeleton entropy: `{l6['parse_skeleton_entropy_bits']:.4f}` bits",
        f"- Bare SOV rigidity: `{l6['sov_rigidity_pct']:.2f}%` | Register separation score: `{l6['register_separation_score']}` ({l6['qualifying_genres_count']} genres)",
        "",
    ])
    return "\n".join(lines)


def _build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Run all 6 deterministic Talezo v1.0 verification layers and optionally export blind samples."
    )
    parser.add_argument("--input", required=True, help="Path to organic JSONL, chat JSONL, or plain-text file.")
    parser.add_argument(
        "--baseline",
        default=str(layer4_stylometry_degeneration.DEFAULT_BASELINE_PATH),
        help="Path to frozen gold baseline JSON (default: evaluation/gold_baseline_v1_0.json).",
    )
    parser.add_argument("--out-json", default=None, help="Optional path to write full JSON scorecard.")
    parser.add_argument("--out-md", default=None, help="Optional path to write Markdown scorecard.")
    parser.add_argument(
        "--export-blind-dir",
        default=None,
        help="Optional directory to write anonymized stratified blind_sample.jsonl and blind_key.json.",
    )
    parser.add_argument("--blind-n", type=int, default=60, help="Number of blind audit samples to export (default: 60).")
    parser.add_argument("--seed", type=int, default=42, help="Deterministic RNG seed (default: 42).")
    parser.add_argument("--dict", default=None, help="Optional path to Talezo v1.0 dictionary CSV.")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_arg_parser().parse_args(argv)
    lex = validator.load_lexicon(args.dict) if args.dict else validator.load_lexicon()
    records = layer1_grammar.load_input_records(args.input)

    report = run_all_layers(
        records,
        baseline=args.baseline,
        lexicon=lex,
        seed=args.seed,
        input_label=str(args.input),
    )

    if args.export_blind_dir:
        report["blind_export"] = export_blind_sample(
            records,
            args.export_blind_dir,
            n=args.blind_n,
            seed=args.seed,
        )

    if args.out_json:
        out_j = Path(args.out_json)
        out_j.parent.mkdir(parents=True, exist_ok=True)
        out_j.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    md_text = render_scorecard_markdown(report)
    if args.out_md:
        out_m = Path(args.out_md)
        out_m.parent.mkdir(parents=True, exist_ok=True)
        out_m.write_text(md_text, encoding="utf-8")

    if not args.out_json and not args.out_md:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print(
            f"[{report['overall_verdict']}] {report['total_records']} records / "
            f"{report['total_utterances']} utterances | "
            + " ".join(f"L{i}={report['layers'][f'layer{i}']['status']}" for i in range(1, 7))
        )

    return 0 if report["overall_verdict"] != "FAIL" else 1


if __name__ == "__main__":
    raise SystemExit(main())
