#!/usr/bin/env python3
"""Ingest and validate new Wave 2 organic Talezo v1.0 JSONL batches.

Pure Python 3 standard library only. Validates candidate multi-turn organic
JSONL records against the full Talezo v1.0 deterministic gate:
  - Record & turn schema completeness
  - evaluation/validator.py (100% grammar, D69 GF(16) hex, D75 backtick codes)
  - evaluation/audit_suite.py (lossless gloss round-trip, D63 genderless,
    lexicon kind/valency plausibility)
  - evaluation/layer1_grammar.py guards:
      * speaker_name_mutation (edit-distance-1 name drift)
      * mpred_illegal_pa (modifier predicate with illegal pa object)
      * English/OOV leak guard

Passing non-duplicate records are appended to datasets/train_organic_curated.jsonl,
and the script automatically:
  1. Regenerates datasets/train_organic_curated_chat.jsonl
  2. Rebuilds evaluation/gold_baseline_v1_0.json
  3. Updates MANIFEST.json

CLI:
  python3 tooling/ingest_organic_batch.py \\
    --input "incoming/glm_*.jsonl" \\
    --curated datasets/train_organic_curated.jsonl \\
    --chat datasets/train_organic_curated_chat.jsonl \\
    [--dry-run]
"""
from __future__ import annotations

import argparse
import collections
import glob
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

SCRIPTS_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPTS_DIR.parent
VALIDATORS_DIR = REPO_ROOT / "evaluation"

for _p in (str(VALIDATORS_DIR), str(SCRIPTS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import audit_suite  # type: ignore[import-not-found]
import build_gold_baseline  # type: ignore[import-not-found]
import build_release_manifest  # type: ignore[import-not-found]
import layer1_grammar  # type: ignore[import-not-found]
import validator  # type: ignore[import-not-found]

REQUIRED_RECORD_FIELDS: tuple[str, ...] = (
    "model_id",
    "prompt_id",
    "genre",
    "topic",
    "register",
    "speakers",
    "turns",
)
REQUIRED_TURN_FIELDS: tuple[str, ...] = ("speaker", "text", "free_english")


def _record_fingerprint(rec: dict[str, Any]) -> str:
    turns = rec.get("turns") or []
    norm = "\n".join(
        " ".join(str(t.get("text", "")).strip().lower().split())
        for t in turns
        if isinstance(t, dict)
    )
    return hashlib.sha256(norm.encode("utf-8")).hexdigest()


def _expand_inputs(patterns: list[str]) -> list[Path]:
    paths: list[Path] = []
    seen: set[Path] = set()
    for pat in patterns:
        p = Path(pat)
        if p.is_file():
            rp = p.resolve()
            if rp not in seen:
                seen.add(rp)
                paths.append(rp)
        elif p.is_dir():
            for child in sorted(p.glob("*.jsonl")):
                rp = child.resolve()
                if rp not in seen:
                    seen.add(rp)
                    paths.append(rp)
        else:
            for match in sorted(glob.glob(pat)):
                mp = Path(match).resolve()
                if mp.is_file() and mp not in seen:
                    seen.add(mp)
                    paths.append(mp)
    return paths


def validate_organic_record(
    rec: dict[str, Any],
    lexicon: dict[str, dict[str, str]],
) -> tuple[bool, list[str]]:
    """Validate one structured organic record against all Talezo v1.0 intake gates."""
    reasons: list[str] = []

    for field in REQUIRED_RECORD_FIELDS:
        if field not in rec:
            reasons.append(f"missing_field:{field}")
    turns = rec.get("turns")
    if not isinstance(turns, list) or not turns:
        reasons.append("empty_or_invalid_turns")
        return False, reasons
    if not isinstance(rec.get("speakers"), list):
        reasons.append("invalid_speakers_list")

    for t_idx, turn in enumerate(turns):
        if not isinstance(turn, dict):
            reasons.append(f"turn_{t_idx}:not_object")
            continue
        for tf in REQUIRED_TURN_FIELDS:
            if not str(turn.get(tf, "")).strip():
                reasons.append(f"turn_{t_idx}:missing_{tf}")

    if reasons:
        return False, reasons

    # Delegate full Layer 1 grammar, validator.py, audit_suite.py (gloss round-trip,
    # D63 genderless, plausibility), speaker_name_mutation, mpred_illegal_pa,
    # D69 GF(16) hex, D75 backtick codes, and English/OOV leak checks directly to layer1_grammar.
    res = layer1_grammar.evaluate_layer1([rec], lexicon=lexicon)
    if res.get("status") != "PASS":
        if res.get("total_utterances", 0) == 0:
            reasons.append("zero_utterances")
        for k, cnt in (res.get("failure_reasons") or {}).items():
            reasons.append(f"{k}:{cnt}")
        if not reasons:
            reasons.append(f"layer1_status:{res.get('status')}")
        return False, reasons

    return True, []


def build_chat_rows_from_curated(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Regenerate canonical chat-format rows from curated multi-turn organic records."""
    chat_rows: list[dict[str, Any]] = []
    for rec in records:
        genre = str(rec.get("genre", "dialogue"))
        register = str(rec.get("register", "everyday"))
        source = str(rec.get("model_id", "unknown"))
        turns = [t for t in (rec.get("turns") or []) if isinstance(t, dict) and str(t.get("text", "")).strip()]

        # 1. Multi-turn dialogue prediction rows (trailing window of 2 or 4 turns)
        sys_dlg = (
            f"You speak Talezo v1.0. Respond naturally in Talezo v1.0 "
            f"(genre: {genre}, register: {register}). Use lowercase ASCII only."
        )
        for i in range(1, len(turns)):
            if i == 3:
                window = [turns[i - 3], turns[i - 2], turns[i - 1], turns[i]]
                msgs = [
                    {"role": "system", "content": sys_dlg},
                    {"role": "user", "content": str(window[0]["text"]).strip()},
                    {"role": "assistant", "content": str(window[1]["text"]).strip()},
                    {"role": "user", "content": str(window[2]["text"]).strip()},
                    {"role": "assistant", "content": str(window[3]["text"]).strip()},
                ]
            else:
                msgs = [
                    {"role": "system", "content": sys_dlg},
                    {"role": "user", "content": str(turns[i - 1]["text"]).strip()},
                    {"role": "assistant", "content": str(turns[i]["text"]).strip()},
                ]
            chat_rows.append({
                "task": "organic_dialogue",
                "genre": genre,
                "register": register,
                "source": source,
                "messages": msgs,
            })

        # 2. English-to-Talezo organic translation rows
        for t in turns:
            en = str(t.get("free_english", "")).strip()
            tz = str(t.get("text", "")).strip()
            if en and tz:
                chat_rows.append({
                    "task": "organic_en_to_talezo",
                    "genre": genre,
                    "register": register,
                    "source": source,
                    "messages": [
                        {"role": "system", "content": "Translate naturally into Talezo v1.0 (lowercase ASCII)."},
                        {"role": "user", "content": en},
                        {"role": "assistant", "content": tz},
                    ],
                })
    return chat_rows


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as fh:
        for row in rows:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Validate, deduplicate, and ingest Wave 2 organic Talezo v1.0 JSONL batches."
    )
    parser.add_argument(
        "--input",
        nargs="+",
        required=True,
        help="Input JSONL file(s), directory, or glob pattern(s)",
    )
    parser.add_argument(
        "--curated",
        type=Path,
        default=REPO_ROOT / "datasets" / "train_organic_curated.jsonl",
        help="Canonical curated organic JSONL path",
    )
    parser.add_argument(
        "--chat",
        type=Path,
        default=REPO_ROOT / "datasets" / "train_organic_curated_chat.jsonl",
        help="Canonical curated chat-format JSONL path",
    )
    parser.add_argument(
        "--dict",
        type=Path,
        default=validator.DEFAULT_DICT_CSV,
        help="Canonical Talezo v1.0 lexicon CSV path",
    )
    parser.add_argument(
        "--baseline",
        type=Path,
        default=VALIDATORS_DIR / "gold_baseline_v1_0.json",
        help="Gold baseline JSON path to rebuild after ingestion",
    )
    parser.add_argument(
        "--manifest",
        type=Path,
        default=REPO_ROOT / "MANIFEST.json",
        help="Repository MANIFEST.json path to update after ingestion",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate and report counts without writing any files",
    )
    args = parser.parse_args(argv)

    input_files = _expand_inputs(args.input)
    if not input_files:
        print(f"[ERROR] No input JSONL files matched: {args.input}", file=sys.stderr)
        return 1

    lexicon = validator.load_lexicon(args.dict)
    existing = load_jsonl(args.curated)
    seen_fp: set[str] = {_record_fingerprint(r) for r in existing}

    scanned = 0
    accepted: list[dict[str, Any]] = []
    duplicates = 0
    rejected = 0
    rejection_reasons: collections.Counter[str] = collections.Counter()

    for fpath in input_files:
        with fpath.open("r", encoding="utf-8") as fh:
            for line_no, raw in enumerate(fh, start=1):
                raw = raw.strip()
                if not raw:
                    continue
                scanned += 1
                try:
                    rec = json.loads(raw)
                except json.JSONDecodeError:
                    rejected += 1
                    rejection_reasons["json_decode_error"] += 1
                    continue
                if not isinstance(rec, dict):
                    rejected += 1
                    rejection_reasons["not_json_object"] += 1
                    continue

                ok, reasons = validate_organic_record(rec, lexicon)
                if not ok:
                    rejected += 1
                    tag = reasons[0].split(":", 2)[1] if ":" in reasons[0] else reasons[0]
                    rejection_reasons[tag] += 1
                    continue

                fp = _record_fingerprint(rec)
                if fp in seen_fp:
                    duplicates += 1
                    continue

                seen_fp.add(fp)
                accepted.append(rec)

    summary = {
        "input_files": [str(p) for p in input_files],
        "scanned": scanned,
        "accepted_new": len(accepted),
        "duplicates_skipped": duplicates,
        "rejected": rejected,
        "top_rejection_reasons": rejection_reasons.most_common(10),
        "existing_curated_before": len(existing),
        "curated_total_after": len(existing) + len(accepted),
        "dry_run": args.dry_run,
    }

    if args.dry_run:
        print(json.dumps(summary, indent=2, ensure_ascii=False))
        return 0

    if accepted:
        merged = existing + accepted
        write_jsonl(args.curated, merged)
        chat_rows = build_chat_rows_from_curated(merged)
        write_jsonl(args.chat, chat_rows)
        summary["chat_rows_regenerated"] = len(chat_rows)

        # Rebuild frozen gold baseline
        baseline_obj = build_gold_baseline.build_gold_baseline(args.curated, lexicon, seed=42)
        args.baseline.write_text(
            json.dumps(baseline_obj, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        summary["gold_baseline_rebuilt"] = str(args.baseline)

        # Update repository MANIFEST.json
        manifest = build_release_manifest.build_manifest(REPO_ROOT)
        args.manifest.write_text(
            json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        summary["manifest_updated"] = str(args.manifest)

    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
