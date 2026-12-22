#!/usr/bin/env python3
"""Stage 8 - Deterministic Blind LLM Audit IAA Scorer & Final Gate Reconciler.

Validates schema & arithmetic integrity of Pass 1 and Pass 2 independent blind
auditor JSON outputs, computes exact Inter-Annotator Agreement (IAA) statistics,
flags contradictions and large disagreements, renders reconciliation reports,
and emits the final SHIP / ITERATE / REJECT release gate.

Metrics computed (pure Python 3 standard library):
  - Pearson r (over per-sample `mean_score` pairs)
  - Cohen's kappa (3-way `KEEP` / `REVISE` / `DROP` verdicts)
  - Weighted Quadratic kappa (over pooled 1-5 integer criterion ratings)
  - Krippendorff's alpha (interval metric over pooled 1-5 ratings)
  - Exact verdict agreement %
  - Contradictions (`KEEP` vs `DROP`)
  - Large disagreements (`|pass1_mean - pass2_mean| >= 1.0`)
  - Optional unblinded breakdown by `model_id` and `genre` via `blind_key.json`

Zero third-party dependencies (Python 3 standard library only).
"""
from __future__ import annotations

import argparse
import collections
import json
import math
import sys
from pathlib import Path
from typing import Any

CRITERION_KEYS: tuple[str, ...] = (
    "organic_naturalness",
    "multi_turn_coherence",
    "epistemic_evidential_honesty",
    "native_concept_difrasismo_mastery",
    "register_fidelity",
    "semantic_pragmatic_alignment",
)
VALID_VERDICTS: tuple[str, ...] = ("KEEP", "REVISE", "DROP")

KEEP_MEAN_THRESHOLD: float = 3.80
DROP_MEAN_THRESHOLD: float = 2.50
MEAN_ARITHMETIC_TOLERANCE: float = 0.02
LARGE_DISAGREEMENT_THRESHOLD: float = 1.0


def _expected_verdict(scores: dict[str, int]) -> str:
    vals = [scores[k] for k in CRITERION_KEYS]
    mean_v = sum(vals) / len(vals)
    min_v = min(vals)
    if mean_v < DROP_MEAN_THRESHOLD - 1e-6 or min_v <= 1:
        return "DROP"
    if mean_v >= KEEP_MEAN_THRESHOLD - 1e-6 and min_v >= 3:
        return "KEEP"
    return "REVISE"


def _validate_pass_payload(
    payload: Any,
    label: str,
) -> tuple[dict[str, dict[str, Any]], list[str]]:
    errors: list[str] = []
    by_id: dict[str, dict[str, Any]] = {}

    if not isinstance(payload, dict):
        return by_id, [f"{label}: root payload must be a JSON object"]
    evals = payload.get("evaluations")
    if not isinstance(evals, list) or not evals:
        return by_id, [f"{label}: 'evaluations' must be a non-empty list"]

    for idx, item in enumerate(evals):
        if not isinstance(item, dict):
            errors.append(f"{label}[{idx}]: evaluation item must be an object")
            continue
        sid = item.get("sample_id")
        if not isinstance(sid, str) or not sid.strip():
            errors.append(f"{label}[{idx}]: missing or invalid 'sample_id'")
            continue
        sid = sid.strip()
        if sid in by_id:
            errors.append(f"{label}: duplicate sample_id '{sid}'")
            continue

        cot = item.get("cot_analysis")
        if not isinstance(cot, str) or not cot.strip():
            errors.append(f"{label}({sid}): missing or empty 'cot_analysis' (CoT-first required)")

        scores = item.get("scores")
        scores_valid = True
        clean_scores: dict[str, int] = {}
        if not isinstance(scores, dict):
            errors.append(f"{label}({sid}): 'scores' must be an object")
            scores_valid = False
        else:
            for ckey in CRITERION_KEYS:
                if ckey not in scores:
                    errors.append(f"{label}({sid}): missing criterion score '{ckey}'")
                    scores_valid = False
                    continue
                val = scores[ckey]
                if isinstance(val, bool) or not isinstance(val, int) or not (1 <= val <= 5):
                    errors.append(
                        f"{label}({sid}): criterion '{ckey}' must be an integer in [1, 5], got {val!r}"
                    )
                    scores_valid = False
                else:
                    clean_scores[ckey] = val

        mean_val = item.get("mean_score")
        if isinstance(mean_val, bool) or not isinstance(mean_val, (int, float)):
            errors.append(f"{label}({sid}): 'mean_score' must be numeric, got {mean_val!r}")
            mean_float = 0.0
        else:
            mean_float = float(mean_val)
            if scores_valid:
                exact_mean = sum(clean_scores.values()) / len(CRITERION_KEYS)
                if abs(mean_float - exact_mean) > MEAN_ARITHMETIC_TOLERANCE:
                    errors.append(
                        f"{label}({sid}): mean_score={mean_float:.2f} does not match "
                        f"exact mean {exact_mean:.2f} (tol {MEAN_ARITHMETIC_TOLERANCE})"
                    )

        verdict = item.get("verdict")
        if not isinstance(verdict, str) or verdict not in VALID_VERDICTS:
            errors.append(
                f"{label}({sid}): 'verdict' must be one of {VALID_VERDICTS}, got {verdict!r}"
            )
        elif scores_valid:
            exp_v = _expected_verdict(clean_scores)
            if verdict != exp_v:
                errors.append(
                    f"{label}({sid}): verdict='{verdict}' inconsistent with scores "
                    f"(expected '{exp_v}' from mean={sum(clean_scores.values())/6.0:.2f}, min={min(clean_scores.values())})"
                )

        by_id[sid] = {
            "sample_id": sid,
            "scores": clean_scores if scores_valid else {},
            "scores_valid": scores_valid,
            "mean_score": mean_float,
            "verdict": verdict if isinstance(verdict, str) else "",
            "failure_tags": list(item.get("failure_tags") or []),
        }

    return by_id, errors


def compute_pearson_r(xs: list[float], ys: list[float]) -> float:
    n = len(xs)
    if n == 0:
        return 0.0
    mx = sum(xs) / n
    my = sum(ys) / n
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    dx = math.sqrt(sum((x - mx) ** 2 for x in xs))
    dy = math.sqrt(sum((y - my) ** 2 for y in ys))
    if dx <= 1e-12 or dy <= 1e-12:
        return 1.0 if xs == ys else 0.0
    return max(-1.0, min(1.0, num / (dx * dy)))


def compute_cohens_kappa(
    a: list[str],
    b: list[str],
    labels: tuple[str, ...] = VALID_VERDICTS,
) -> float:
    n = len(a)
    if n == 0:
        return 0.0
    po = sum(1 for x, y in zip(a, b) if x == y) / n
    ca = collections.Counter(a)
    cb = collections.Counter(b)
    pe = sum((ca[lab] / n) * (cb[lab] / n) for lab in labels)
    if abs(1.0 - pe) < 1e-12:
        return 1.0 if abs(1.0 - po) < 1e-12 else 0.0
    return (po - pe) / (1.0 - pe)


def compute_weighted_quadratic_kappa(
    a: list[int],
    b: list[int],
    k_min: int = 1,
    k_max: int = 5,
) -> float:
    n = len(a)
    if n == 0:
        return 0.0
    span = float(k_max - k_min)
    obs = collections.Counter(zip(a, b))
    ca = collections.Counter(a)
    cb = collections.Counter(b)
    num = 0.0
    den = 0.0
    for i in range(k_min, k_max + 1):
        for j in range(k_min, k_max + 1):
            w = ((i - j) / span) ** 2
            o_ij = obs[(i, j)] / n
            e_ij = (ca[i] / n) * (cb[j] / n)
            num += w * o_ij
            den += w * e_ij
    if abs(den) < 1e-12:
        return 1.0 if abs(num) < 1e-12 else 0.0
    return 1.0 - (num / den)


def compute_krippendorff_alpha_interval(a: list[float], b: list[float]) -> float:
    m = len(a)
    if m == 0:
        return 0.0
    do = sum((x - y) ** 2 for x, y in zip(a, b)) / m
    pooled = list(a) + list(b)
    n = len(pooled)
    if n < 2:
        return 1.0 if abs(do) < 1e-12 else 0.0
    mu = sum(pooled) / n
    de = (2.0 / (n - 1)) * sum((v - mu) ** 2 for v in pooled)
    if abs(de) < 1e-12:
        return 1.0 if abs(do) < 1e-12 else 0.0
    return 1.0 - (do / de)


def _extract_key_map(key: Any) -> dict[str, dict[str, Any]]:
    if not isinstance(key, dict):
        return {}
    raw_samples = key.get("samples", key)
    out: dict[str, dict[str, Any]] = {}
    if isinstance(raw_samples, dict):
        for sid, entry in raw_samples.items():
            if isinstance(entry, dict):
                out[str(sid)] = entry
    elif isinstance(raw_samples, list):
        for entry in raw_samples:
            if isinstance(entry, dict) and entry.get("sample_id"):
                out[str(entry["sample_id"])] = entry
    return out


def reconcile_blind_audits(
    pass1: dict[str, Any],
    pass2: dict[str, Any],
    key: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Validate and reconcile Pass 1 and Pass 2 blind audit outputs into IAA metrics & final gate."""
    map1, err1 = _validate_pass_payload(pass1, "pass1")
    map2, err2 = _validate_pass_payload(pass2, "pass2")
    integrity_errors: list[str] = err1 + err2

    ids1 = set(map1.keys())
    ids2 = set(map2.keys())
    missing_in_2 = sorted(ids1 - ids2)
    missing_in_1 = sorted(ids2 - ids1)
    if missing_in_2:
        integrity_errors.append(f"Sample IDs in pass1 missing from pass2: {missing_in_2[:10]}")
    if missing_in_1:
        integrity_errors.append(f"Sample IDs in pass2 missing from pass1: {missing_in_1[:10]}")

    common_ids = sorted(ids1 & ids2)
    m1_list: list[float] = []
    m2_list: list[float] = []
    v1_list: list[str] = []
    v2_list: list[str] = []
    flat1_int: list[int] = []
    flat2_int: list[int] = []

    contradictions: list[dict[str, Any]] = []
    large_disagreements: list[dict[str, Any]] = []
    per_criterion_pairs: dict[str, tuple[list[int], list[int]]] = {
        ck: ([], []) for ck in CRITERION_KEYS
    }

    for sid in common_ids:
        e1 = map1[sid]
        e2 = map2[sid]
        m1 = e1["mean_score"]
        m2 = e2["mean_score"]
        v1 = e1["verdict"]
        v2 = e2["verdict"]

        m1_list.append(m1)
        m2_list.append(m2)
        v1_list.append(v1)
        v2_list.append(v2)

        if e1["scores_valid"] and e2["scores_valid"]:
            for ck in CRITERION_KEYS:
                s1 = e1["scores"][ck]
                s2 = e2["scores"][ck]
                flat1_int.append(s1)
                flat2_int.append(s2)
                per_criterion_pairs[ck][0].append(s1)
                per_criterion_pairs[ck][1].append(s2)

        if {v1, v2} == {"KEEP", "DROP"}:
            contradictions.append({
                "sample_id": sid,
                "pass1_verdict": v1,
                "pass2_verdict": v2,
                "pass1_mean": round(m1, 2),
                "pass2_mean": round(m2, 2),
            })

        diff = abs(m1 - m2)
        if diff >= LARGE_DISAGREEMENT_THRESHOLD - 1e-9:
            large_disagreements.append({
                "sample_id": sid,
                "pass1_mean": round(m1, 2),
                "pass2_mean": round(m2, 2),
                "abs_diff": round(diff, 4),
                "pass1_verdict": v1,
                "pass2_verdict": v2,
            })

    n_common = len(common_ids)
    pearson_r = compute_pearson_r(m1_list, m2_list) if n_common > 0 else 0.0
    cohens_kappa = compute_cohens_kappa(v1_list, v2_list) if n_common > 0 else 0.0
    weighted_qwk = compute_weighted_quadratic_kappa(flat1_int, flat2_int) if flat1_int else 0.0
    kripp_alpha = (
        compute_krippendorff_alpha_interval(
            [float(x) for x in flat1_int],
            [float(x) for x in flat2_int],
        )
        if flat1_int
        else 0.0
    )
    exact_agree_pct = (
        100.0 * sum(1 for x, y in zip(v1_list, v2_list) if x == y) / n_common
        if n_common > 0
        else 0.0
    )

    pooled_verdicts = v1_list + v2_list
    verdict_counts = collections.Counter(pooled_verdicts)
    tot_v = len(pooled_verdicts)
    keep_pct = (100.0 * verdict_counts["KEEP"] / tot_v) if tot_v > 0 else 0.0
    revise_pct = (100.0 * verdict_counts["REVISE"] / tot_v) if tot_v > 0 else 0.0
    drop_pct = (100.0 * verdict_counts["DROP"] / tot_v) if tot_v > 0 else 0.0

    pass1_mean = (sum(m1_list) / n_common) if n_common > 0 else 0.0
    pass2_mean = (sum(m2_list) / n_common) if n_common > 0 else 0.0
    pooled_mean = 0.5 * (pass1_mean + pass2_mean)

    per_criterion_summary: dict[str, dict[str, float]] = {}
    for ck in CRITERION_KEYS:
        xs, ys = per_criterion_pairs[ck]
        if xs:
            per_criterion_summary[ck] = {
                "pass1_mean": round(sum(xs) / len(xs), 4),
                "pass2_mean": round(sum(ys) / len(ys), 4),
                "qwk": round(compute_weighted_quadratic_kappa(xs, ys), 4),
            }
        else:
            per_criterion_summary[ck] = {"pass1_mean": 0.0, "pass2_mean": 0.0, "qwk": 0.0}

    # Final Release Gate (SHIP / ITERATE / REJECT)
    if (
        len(integrity_errors) > 0
        or n_common == 0
        or pooled_mean < 3.00
        or drop_pct > 20.0
        or kripp_alpha < 0.40
        or weighted_qwk < 0.40
        or (len(contradictions) > 0 and (len(contradictions) / n_common) > 0.10)
    ):
        final_gate = "REJECT"
    elif (
        len(contradictions) == 0
        and (len(large_disagreements) / n_common) <= 0.05
        and pearson_r >= 0.70
        and cohens_kappa >= 0.60
        and weighted_qwk >= 0.65
        and kripp_alpha >= 0.65
        and keep_pct >= 75.0
        and drop_pct <= 5.0
        and pooled_mean >= KEEP_MEAN_THRESHOLD
    ):
        final_gate = "SHIP"
    else:
        final_gate = "ITERATE"

    result: dict[str, Any] = {
        "schema_version": "talezo_v1_0_blind_reconciliation",
        "pass1_auditor": str(pass1.get("auditor_id", "")) if isinstance(pass1, dict) else "",
        "pass1_family": str(pass1.get("model_family", "")) if isinstance(pass1, dict) else "",
        "pass2_auditor": str(pass2.get("auditor_id", "")) if isinstance(pass2, dict) else "",
        "pass2_family": str(pass2.get("model_family", "")) if isinstance(pass2, dict) else "",
        "sample_count": n_common,
        "integrity_errors": integrity_errors,
        "pearson_r": round(pearson_r, 4),
        "cohens_kappa": round(cohens_kappa, 4),
        "weighted_quadratic_kappa": round(weighted_qwk, 4),
        "krippendorff_alpha": round(kripp_alpha, 4),
        "exact_verdict_agreement_pct": round(exact_agree_pct, 4),
        "pass1_mean_score": round(pass1_mean, 4),
        "pass2_mean_score": round(pass2_mean, 4),
        "pooled_mean_score": round(pooled_mean, 4),
        "pooled_verdict_pct": {
            "KEEP": round(keep_pct, 4),
            "REVISE": round(revise_pct, 4),
            "DROP": round(drop_pct, 4),
        },
        "per_criterion": per_criterion_summary,
        "contradictions": contradictions,
        "large_disagreements": large_disagreements,
        "final_gate": final_gate,
    }

    if key is not None:
        key_map = _extract_key_map(key)
        by_model: dict[str, dict[str, Any]] = {}
        by_genre: dict[str, dict[str, Any]] = {}

        def _acc(bucket: dict[str, dict[str, Any]], bkey: str, m1: float, m2: float, v1: str, v2: str) -> None:
            rec = bucket.setdefault(bkey, {
                "samples": 0,
                "pass1_sum": 0.0,
                "pass2_sum": 0.0,
                "KEEP": 0,
                "REVISE": 0,
                "DROP": 0,
                "contradictions": 0,
            })
            rec["samples"] += 1
            rec["pass1_sum"] += m1
            rec["pass2_sum"] += m2
            for v in (v1, v2):
                if v in ("KEEP", "REVISE", "DROP"):
                    rec[v] += 1
            if {v1, v2} == {"KEEP", "DROP"}:
                rec["contradictions"] += 1

        for sid in common_ids:
            meta = key_map.get(sid, {})
            mid = str(meta.get("model_id", "unknown"))
            gen = str(meta.get("genre", "unspecified"))
            e1 = map1[sid]
            e2 = map2[sid]
            _acc(by_model, mid, e1["mean_score"], e2["mean_score"], e1["verdict"], e2["verdict"])
            _acc(by_genre, gen, e1["mean_score"], e2["mean_score"], e1["verdict"], e2["verdict"])

        def _finalize(bucket: dict[str, dict[str, Any]]) -> dict[str, dict[str, Any]]:
            out: dict[str, dict[str, Any]] = {}
            for k in sorted(bucket.keys()):
                d = bucket[k]
                n_s = d["samples"]
                out[k] = {
                    "samples": n_s,
                    "pass1_mean": round(d["pass1_sum"] / n_s, 4) if n_s else 0.0,
                    "pass2_mean": round(d["pass2_sum"] / n_s, 4) if n_s else 0.0,
                    "pooled_mean": round(0.5 * (d["pass1_sum"] + d["pass2_sum"]) / n_s, 4) if n_s else 0.0,
                    "verdict_counts": {"KEEP": d["KEEP"], "REVISE": d["REVISE"], "DROP": d["DROP"]},
                    "contradictions": d["contradictions"],
                }
            return out

        result["unblinded_summary"] = {
            "by_model": _finalize(by_model),
            "by_genre": _finalize(by_genre),
        }

    return result


def render_reconciliation_markdown(report: dict[str, Any]) -> str:
    """Render Stage 8 IAA & Reconciliation report in Markdown."""
    lines = [
        f"# Talezo v1.0 Blind LLM Audit Reconciliation - **{report['final_gate']}**",
        "",
        f"- **Pass 1 Auditor**: `{report['pass1_auditor']}` (family: `{report['pass1_family']}`)",
        f"- **Pass 2 Auditor**: `{report['pass2_auditor']}` (family: `{report['pass2_family']}`)",
        f"- **Samples Reconciled**: {report['sample_count']}",
        f"- **Integrity Errors**: {len(report['integrity_errors'])}",
        "",
        "## Inter-Annotator Agreement (IAA) Summary",
        "",
        "| Metric | Value |",
        "|---|---|",
        f"| Pearson r (sample means) | `{report['pearson_r']:.4f}` |",
        f"| Cohen's kappa (3-way verdict) | `{report['cohens_kappa']:.4f}` |",
        f"| Weighted Quadratic kappa (pooled 1-5) | `{report['weighted_quadratic_kappa']:.4f}` |",
        f"| Krippendorff's alpha (interval) | `{report['krippendorff_alpha']:.4f}` |",
        f"| Exact verdict agreement | `{report['exact_verdict_agreement_pct']:.2f}%` |",
        f"| Pooled mean score | `{report['pooled_mean_score']:.4f}` (P1={report['pass1_mean_score']:.4f}, P2={report['pass2_mean_score']:.4f}) |",
        f"| Pooled verdicts | KEEP={report['pooled_verdict_pct']['KEEP']:.1f}%, REVISE={report['pooled_verdict_pct']['REVISE']:.1f}%, DROP={report['pooled_verdict_pct']['DROP']:.1f}% |",
        f"| Contradictions (`KEEP` vs `DROP`) | {len(report['contradictions'])} |",
        f"| Large disagreements (`|diff| >= 1.0`) | {len(report['large_disagreements'])} |",
        f"| **Final Release Gate** | **{report['final_gate']}** |",
        "",
        "## Per-Criterion Agreement",
        "",
        "| Criterion | Pass 1 Mean | Pass 2 Mean | Quadratic Weighted Kappa |",
        "|---|---|---|---|",
    ]
    for ck in CRITERION_KEYS:
        pc = report["per_criterion"][ck]
        lines.append(f"| `{ck}` | {pc['pass1_mean']:.2f} | {pc['pass2_mean']:.2f} | {pc['qwk']:.4f} |")

    if report["contradictions"]:
        lines.extend(["", "## Contradictions (`KEEP` vs `DROP`)", ""])
        for c in report["contradictions"]:
            lines.append(
                f"- `{c['sample_id']}`: Pass 1={c['pass1_verdict']} ({c['pass1_mean']:.2f}) "
                f"vs Pass 2={c['pass2_verdict']} ({c['pass2_mean']:.2f})"
            )

    if report["large_disagreements"]:
        lines.extend(["", "## Large Disagreements (`|diff| >= 1.0`)", ""])
        for d in report["large_disagreements"]:
            lines.append(
                f"- `{d['sample_id']}`: Pass 1={d['pass1_mean']:.2f} vs Pass 2={d['pass2_mean']:.2f} "
                f"(|diff|={d['abs_diff']:.2f})"
            )

    if "unblinded_summary" in report:
        unb = report["unblinded_summary"]
        lines.extend([
            "",
            "## Unblinded Breakdown by Model",
            "",
            "| Model ID | Samples | Pass 1 Mean | Pass 2 Mean | Pooled Mean | KEEP / REVISE / DROP | Contradictions |",
            "|---|---|---|---|---|---|---|",
        ])
        for mid, info in unb["by_model"].items():
            vc = info["verdict_counts"]
            lines.append(
                f"| `{mid}` | {info['samples']} | {info['pass1_mean']:.2f} | {info['pass2_mean']:.2f} | "
                f"{info['pooled_mean']:.2f} | {vc['KEEP']} / {vc['REVISE']} / {vc['DROP']} | {info['contradictions']} |"
            )

        lines.extend([
            "",
            "## Unblinded Breakdown by Genre",
            "",
            "| Genre | Samples | Pooled Mean | KEEP / REVISE / DROP |",
            "|---|---|---|---|",
        ])
        for gen, info in unb["by_genre"].items():
            vc = info["verdict_counts"]
            lines.append(
                f"| `{gen}` | {info['samples']} | {info['pooled_mean']:.2f} | "
                f"{vc['KEEP']} / {vc['REVISE']} / {vc['DROP']} |"
            )

    if report["integrity_errors"]:
        lines.extend(["", "## Integrity Errors", ""])
        for err in report["integrity_errors"]:
            lines.append(f"- {err}")

    lines.append("")
    return "\n".join(lines)


def _build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Stage 8 - Deterministic Blind LLM Audit IAA Scorer & Final Gate Reconciler."
    )
    parser.add_argument("--pass1", required=True, help="Path to Pass 1 blind audit JSON.")
    parser.add_argument("--pass2", required=True, help="Path to Pass 2 blind audit JSON.")
    parser.add_argument("--key", default=None, help="Optional path to blind_key.json for unblinded summary.")
    parser.add_argument("--out-json", default=None, help="Optional path to write reconciled JSON report.")
    parser.add_argument("--out-md", default=None, help="Optional path to write reconciled Markdown report.")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_arg_parser().parse_args(argv)
    p1 = json.loads(Path(args.pass1).read_text(encoding="utf-8"))
    p2 = json.loads(Path(args.pass2).read_text(encoding="utf-8"))
    key_data = json.loads(Path(args.key).read_text(encoding="utf-8")) if args.key else None

    report = reconcile_blind_audits(p1, p2, key=key_data)

    if args.out_json:
        out_j = Path(args.out_json)
        out_j.parent.mkdir(parents=True, exist_ok=True)
        out_j.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    md_text = render_reconciliation_markdown(report)
    if args.out_md:
        out_m = Path(args.out_md)
        out_m.parent.mkdir(parents=True, exist_ok=True)
        out_m.write_text(md_text, encoding="utf-8")

    if not args.out_json and not args.out_md:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print(
            f"[{report['final_gate']}] n={report['sample_count']} | "
            f"r={report['pearson_r']:.3f} | kappa={report['cohens_kappa']:.3f} | "
            f"qwk={report['weighted_quadratic_kappa']:.3f} | alpha={report['krippendorff_alpha']:.3f} | "
            f"contradictions={len(report['contradictions'])}"
        )

    return 0 if report["final_gate"] != "REJECT" else 1


if __name__ == "__main__":
    raise SystemExit(main())
