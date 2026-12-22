#!/usr/bin/env python3
"""Talezo v1.0 Organic Corpus Intake, Deterministic Gate & Offender Autopsy (T-C3a/T-C3c).

Python stdlib only (imports local evaluation/validator.py and evaluation/audit_suite.py).

Capabilities:
  1. Scans raw multi-model JSONL files in --raw-dir (default: tooling/inputs/organic_raw/*.jsonl).
  2. Validates record schema, every utterance via validator_v1_7.validate_utterance,
     lossless gloss round-trip, Talezo v1.0 lexicon valency plausibility, and D63
     genderless-by-default compliance.
  3. Computes anti-translationese & structural diversity metrics (native-feature density,
     evidential entropy, parse-skeleton entropy, style stats, and per-model red flags).
  4. Generates an Offender Autopsy Report (--out-autopsy <md>) grouping failures by exact
     error code and distinct-model count, explicitly flagging:
       - SPEC_FRICTION_CANDIDATE (>= 3 distinct models, non-English-leak)
       - MULTI_MODEL_WATCH (2 distinct models)
       - MODEL_HALLUCINATION (1 model or English leak / uppercase / bad schema)
  5. Writes 100%-passing records to --out-clean <jsonl> and a blind, model-anonymized
     stratified sample to --out-audit-sample <jsonl> for the Two-Pass Pragmatic Audit
     (Pass 1: Gemini Pro, Pass 2: Claude Opus 5.5).
  6. Supports --self-test to prove end-to-end correctness on synthetic multi-model data.
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import random
import re
import sys
import tempfile
import zipfile
from pathlib import Path
from typing import Any

SCRIPTS_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPTS_DIR.parent
VALIDATORS_DIR = REPO_ROOT / "evaluation"
if str(VALIDATORS_DIR) not in sys.path:
    sys.path.insert(0, str(VALIDATORS_DIR))

import audit_suite as audit_suite_v1_7  # type: ignore[import-not-found]
import validator as validator_v1_7  # type: ignore[import-not-found]

DEFAULT_MANIFEST_JSON = REPO_ROOT / "datasets" / "heldout" / "heldout_manifest.json"

FALLBACK_NAMES_POOL: frozenset[str] = frozenset({
    "tano", "mira", "kelo", "sava", "zori", "lida", "veka", "nubo", "hira", "felo",
    "yoma", "bavu", "chira", "dola", "fani", "hale", "leko", "mavo", "rafo", "seto",
    "vomi", "zalu", "shona", "muche", "puhi", "wihe", "wochu", "techi", "kucha", "yuti",
})

REQUIRED_RECORD_FIELDS: tuple[str, ...] = (
    "model_id",
    "prompt_id",
    "genre",
    "topic",
    "register",
    "speakers",
    "turns",
)
REQUIRED_TURN_FIELDS: tuple[str, ...] = (
    "speaker",
    "text",
    "free_english",
    "notes",
)

COMMON_ENGLISH_LEAK_WORDS: frozenset[str] = frozenset({
    "the", "and", "that", "this", "with", "from", "have", "what", "when", "where",
    "which", "their", "there", "about", "would", "could", "should", "because",
    "hello", "world", "please", "thank", "thanks", "yes", "not", "are", "was",
    "were", "been", "being", "will", "just", "very", "more", "most", "some",
    "record", "message", "speaker", "listener", "task", "room", "sound", "silence",
})

_ALPHA_WORD_RE = re.compile(r"[A-Za-z]+")


def load_canonical_names_pool(manifest_path: Path | None = None) -> frozenset[str]:
    """Load the canonical Talezo v1.0 2-syllable names_pool from datasets/heldout/heldout_manifest.json."""
    mpath = manifest_path if manifest_path is not None else DEFAULT_MANIFEST_JSON
    try:
        if mpath.exists():
            manifest = json.loads(mpath.read_text(encoding="utf-8"))
            pool = manifest.get("names_pool")
            if isinstance(pool, list) and pool:
                return frozenset(str(n).strip().lower() for n in pool if str(n).strip())
    except (OSError, KeyError, json.JSONDecodeError):
        pass
    return FALLBACK_NAMES_POOL


def _edit_distance_is_one(a: str, b: str) -> bool:
    """Return True iff the Levenshtein edit distance between a and b is exactly 1."""
    if a == b:
        return False
    la, lb = len(a), len(b)
    if abs(la - lb) > 1:
        return False
    if la == lb:
        diffs = 0
        for ca, cb in zip(a, b):
            if ca != cb:
                diffs += 1
                if diffs > 1:
                    return False
        return diffs == 1
    # Ensure a is the shorter string
    if la > lb:
        a, b = b, a
        la, lb = lb, la
    i = j = 0
    found_diff = False
    while i < la and j < lb:
        if a[i] == b[j]:
            i += 1
            j += 1
        else:
            if found_diff:
                return False
            found_diff = True
            j += 1
    return True


def check_speaker_name_mutation(
    vres: dict[str, Any],
    speakers: list[str],
    names_pool: frozenset[str] | None = None,
    *,
    turn_speaker: str | None = None,
) -> list[str]:
    """Flag 2-syllable NAME tokens at edit-distance 1 from a declared speaker.

    A token is exempt if it is itself in `speakers` or in the canonical Talezo v1.0 `names_pool`.
    """
    pool = names_pool if names_pool is not None else load_canonical_names_pool()
    speaker_set = {s.strip().lower() for s in speakers if isinstance(s, str) and s.strip()}
    if not speaker_set:
        return []

    violations: list[str] = []
    seen: set[str] = set()

    def _check_candidate(cand: str) -> None:
        c = cand.strip().lower()
        if not c or c in speaker_set or c in pool:
            return
        for sp in sorted(speaker_set):
            if _edit_distance_is_one(c, sp):
                msg = f"speaker_name_mutation:{sp}->{c}"
                if msg not in seen:
                    seen.add(msg)
                    violations.append(msg)
                break

    if isinstance(turn_speaker, str) and turn_speaker.strip():
        _check_candidate(turn_speaker)

    for cl in vres.get("clauses", []):
        for tok in cl.get("tokens", []):
            if tok.get("class") == "NAME":
                root = str(tok.get("root", "")).strip().lower()
                if root:
                    _check_candidate(root)
    return violations


def check_mpred_illegal_pa(vres: dict[str, Any]) -> list[str]:
    """Flag any clause whose predicate is an M_PRED (modifier predicate) taking a `pa` object."""
    violations: list[str] = []
    seen: set[str] = set()
    for cl in vres.get("clauses", []):
        toks = cl.get("tokens", [])
        roles = cl.get("effective_roles", [])
        pred_span = cl.get("pred_span")
        if not pred_span or pred_span[0] is None or pred_span[1] is None:
            continue
        start, end = pred_span
        pred_toks = toks[start : end + 1]
        mpred_roots = [str(t.get("root", "")) for t in pred_toks if t.get("class") == "M_PRED"]
        if mpred_roots and "pa" in roles:
            pa_words = [
                str(toks[i].get("word", ""))
                for i, r in enumerate(roles)
                if r == "pa" and i < len(toks)
            ]
            msg = f"mpred_illegal_pa:{','.join(mpred_roots)}+pa({','.join(pa_words)})"
            if msg not in seen:
                seen.add(msg)
                violations.append(msg)
    return violations


def split_turn_text_to_utterances(text: str) -> list[str]:
    """Split a turn's text into individual Talezo v1.0 validation units.

    - A block-scoped compact register (`zuchema; ...`) is kept intact as a single unit
      so `validator_v1_7.validate_utterance` validates the entire block.
    - Otherwise, if a turn contains multiple period-terminated sentences separated by
      whitespace, splits them into individual period-terminated utterances.
    - Returns `[s]` even if malformed (e.g., missing period) so the validator reports
      the exact error code.
    """
    if not isinstance(text, str):
        return []
    s = " ".join(text.strip().split())
    if not s:
        return []
    if s.startswith("zuchema;"):
        return [s]
    if "." not in s[:-1]:
        return [s]
    # Split on '. ' boundaries for multi-sentence paragraphs
    parts = [p.strip() for p in re.split(r"\.\s+", s) if p.strip()]
    out: list[str] = []
    for i, part in enumerate(parts):
        if i < len(parts) - 1:
            out.append(part if part.endswith(".") else f"{part}.")
        else:
            out.append(part)
    return out


def normalize_error_code(reason: str) -> str:
    """Extract the stable validator/audit error code prefix before ':'."""
    if not reason:
        return "unknown_error"
    # Handle compact_block_utt_0:<inner_reason>
    if reason.startswith("compact_block_utt_") and ":" in reason:
        inner = reason.split(":", 1)[1]
        return f"compact_block:{normalize_error_code(inner)}"
    if reason.startswith("relative_clause_error:") and ":" in reason:
        inner = reason.split(":", 1)[1]
        return f"relative_clause:{normalize_error_code(inner)}"
    return reason.split(":", 1)[0].strip()


def detect_english_leak(text: str, lexicon: dict[str, dict[str, str]]) -> list[str]:
    """Return likely English leak tokens found inside a conlang utterance."""
    if not isinstance(text, str) or not text.strip():
        return []
    leaks: list[str] = []
    for tok in _ALPHA_WORD_RE.findall(text):
        low = tok.lower()
        if low in COMMON_ENGLISH_LEAK_WORDS and low not in lexicon:
            if low not in leaks:
                leaks.append(low)
        elif any(c.isupper() for c in tok):
            if tok not in leaks:
                leaks.append(tok)
    return leaks


def classify_error_bucket(
    error_code: str,
    distinct_models: int,
    english_leak_ratio: float,
) -> str:
    """Classify an error code into SPEC_FRICTION_CANDIDATE, MULTI_MODEL_WATCH, or MODEL_HALLUCINATION."""
    if error_code.startswith(("schema_", "json_parse_error")):
        return "MODEL_HALLUCINATION"
    if error_code == "illegal_characters_or_uppercase" or english_leak_ratio >= 0.5:
        return "MODEL_HALLUCINATION"
    if distinct_models >= 3:
        return "SPEC_FRICTION_CANDIDATE"
    if distinct_models == 2:
        return "MULTI_MODEL_WATCH"
    return "MODEL_HALLUCINATION"


def validate_record_schema(rec: Any) -> list[str]:
    """Validate required top-level and turn-level schema fields."""
    errors: list[str] = []
    if not isinstance(rec, dict):
        return ["schema_record_not_object"]
    for field in REQUIRED_RECORD_FIELDS:
        if field not in rec:
            errors.append(f"schema_missing_field:{field}")
    if "speakers" in rec and (
        not isinstance(rec["speakers"], list)
        or not rec["speakers"]
        or not all(isinstance(s, str) and s.strip() for s in rec["speakers"])
    ):
        errors.append("schema_invalid_speakers")
    if "turns" in rec:
        if not isinstance(rec["turns"], list) or not rec["turns"]:
            errors.append("schema_invalid_turns")
        else:
            for ti, turn in enumerate(rec["turns"]):
                if not isinstance(turn, dict):
                    errors.append(f"schema_turn_not_object:turn_{ti}")
                    continue
                for tf in REQUIRED_TURN_FIELDS:
                    if tf not in turn or not isinstance(turn[tf], str):
                        errors.append(f"schema_missing_turn_field:{tf}")
    return errors


def _compute_model_red_flags(
    utts: list[str],
    div: dict[str, Any],
    style: dict[str, Any],
    english_leak_utts: int,
) -> list[str]:
    flags: list[str] = []
    n = len(utts)
    if english_leak_utts > 0:
        flags.append(f"english_leak({english_leak_utts}_utts)")
    if n >= 5:
        if div["non_ko_evidential_pct"] < 15.0:
            flags.append(f"ko_monoculture(non_ko={div['non_ko_evidential_pct']:.1f}%)")
        if div["parse_skeleton_entropy_bits"] < 1.5:
            flags.append(f"skeleton_collapse(H={div['parse_skeleton_entropy_bits']:.2f})")
        if div["native_feature_density"] < 0.35:
            flags.append(f"low_native_density({div['native_feature_density']:.2f})")
        if style["max_single_particle_share_pct"] > 75.0:
            flags.append(f"particle_monoculture(max={style['max_single_particle_share_pct']:.1f}%)")
    return flags


def run_intake_and_autopsy(
    raw_dir: Path,
    lexicon: dict[str, dict[str, str]] | None = None,
    *,
    out_autopsy: Path | None = None,
    out_clean: Path | None = None,
    out_audit_sample: Path | None = None,
    out_json: Path | None = None,
    audit_sample_n: int = 50,
    seed: int = 42,
    allowed_models: set[str] | frozenset[str] | None = None,
    names_pool: frozenset[str] | None = None,
) -> dict[str, Any]:
    """Scan raw_dir/*.jsonl, gate all utterances, produce autopsy report, clean set, and blind sample."""
    lex = validator_v1_7._resolve_lexicon(lexicon)
    canonical_names = names_pool if names_pool is not None else load_canonical_names_pool()
    files = sorted(raw_dir.glob("*.jsonl")) if raw_dir.exists() else []

    total_records = 0
    clean_records: list[dict[str, Any]] = []
    total_turns = 0
    total_utterances = 0
    passing_utterances = 0

    # Error tracking: error_code -> stats
    error_counts: collections.Counter[str] = collections.Counter()
    error_models: dict[str, set[str]] = collections.defaultdict(set)
    error_leak_hits: collections.Counter[str] = collections.Counter()
    error_examples: dict[str, list[dict[str, Any]]] = collections.defaultdict(list)

    # Per-model tracking
    model_stats: dict[str, dict[str, Any]] = collections.defaultdict(
        lambda: {
            "records_total": 0,
            "records_clean": 0,
            "turns_total": 0,
            "utts_total": 0,
            "utts_pass": 0,
            "valid_utts": [],
            "english_leak_utts": 0,
            "genres": collections.Counter(),
        }
    )

    all_valid_utts: list[str] = []

    def _record_error(
        code: str,
        model_id: str,
        reason: str,
        utt: str,
        source_file: str,
        is_english_leak: bool = False,
    ) -> None:
        error_counts[code] += 1
        error_models[code].add(model_id)
        if is_english_leak:
            error_leak_hits[code] += 1
        if len(error_examples[code]) < 3:
            error_examples[code].append({
                "model_id": model_id,
                "file": source_file,
                "reason": reason,
                "utterance": utt[:200],
            })

    for fpath in files:
        fallback_model = fpath.stem.split("_", 1)[0] or "unknown_model"
        with fpath.open("r", encoding="utf-8") as handle:
            for line_no, raw_line in enumerate(handle, start=1):
                line = raw_line.strip()
                if not line:
                    continue
                total_records += 1
                try:
                    rec = json.loads(line)
                except json.JSONDecodeError as exc:
                    _record_error(
                        "json_parse_error",
                        fallback_model,
                        f"json_parse_error:line_{line_no}:{exc.msg}",
                        line[:120],
                        fpath.name,
                    )
                    model_stats[fallback_model]["records_total"] += 1
                    continue

                model_id = str(rec.get("model_id") or fallback_model).strip() if isinstance(rec, dict) else fallback_model
                if allowed_models is not None and model_id not in allowed_models:
                    total_records -= 1
                    continue
                ms = model_stats[model_id]
                ms["records_total"] += 1

                schema_errs = validate_record_schema(rec)
                if schema_errs:
                    for serr in schema_errs:
                        _record_error(normalize_error_code(serr), model_id, serr, "", fpath.name)
                    continue

                genre = str(rec.get("genre", "unknown")).strip()
                ms["genres"][genre] += 1
                allows_gender = bool(rec.get("scenario_allows_gender", False))

                rec_all_ok = True
                rec_constructions: set[str] = set()
                rec_evidentials: list[str] = []
                rec_utt_count = 0

                for turn in rec["turns"]:
                    total_turns += 1
                    ms["turns_total"] += 1
                    raw_text = turn["text"]
                    free_en = turn["free_english"]
                    utts = split_turn_text_to_utterances(raw_text)
                    if not utts:
                        rec_all_ok = False
                        total_utterances += 1
                        ms["utts_total"] += 1
                        _record_error("empty_utterance", model_id, "empty_utterance", raw_text, fpath.name)
                        continue

                    for utt in utts:
                        total_utterances += 1
                        ms["utts_total"] += 1
                        rec_utt_count += 1

                        leaks = detect_english_leak(utt, lex)
                        has_leak = bool(leaks)
                        if has_leak:
                            ms["english_leak_utts"] += 1

                        vres = validator_v1_7.validate_utterance(utt, lex)
                        utt_ok = True

                        if not vres["ok"]:
                            utt_ok = False
                            code = normalize_error_code(vres["reason"])
                            _record_error(
                                code,
                                model_id,
                                vres["reason"],
                                utt,
                                fpath.name,
                                is_english_leak=has_leak,
                            )
                        else:
                            # Round-trip check
                            rt = audit_suite_v1_7.check_roundtrip(utt, lex)
                            if not rt["ok"]:
                                utt_ok = False
                                _record_error(
                                    "roundtrip_fail",
                                    model_id,
                                    rt["reason"],
                                    utt,
                                    fpath.name,
                                )

                            # Valency plausibility check
                            pl = audit_suite_v1_7.check_plausibility(utt, lex)
                            if not pl["ok"]:
                                utt_ok = False
                                for viol in pl["violations"]:
                                    vcode = f"plausibility:{normalize_error_code(viol)}"
                                    _record_error(vcode, model_id, viol, utt, fpath.name)

                            # T-E1 Guard 1: Speaker-name mutation check
                            name_viols = check_speaker_name_mutation(
                                vres,
                                rec["speakers"],
                                canonical_names,
                                turn_speaker=turn.get("speaker"),
                            )
                            if name_viols:
                                utt_ok = False
                                for nviol in name_viols:
                                    _record_error("speaker_name_mutation", model_id, nviol, utt, fpath.name)

                            # T-E1 Guard 2: M_PRED illegal-pa object check
                            mpred_viols = check_mpred_illegal_pa(vres)
                            if mpred_viols:
                                utt_ok = False
                                for mviol in mpred_viols:
                                    _record_error("mpred_illegal_pa", model_id, mviol, utt, fpath.name)

                        # Genderless-by-default check (runs even if grammar failed, on both conlang & English)
                        gl = audit_suite_v1_7.check_genderless(
                            utt,
                            lex,
                            english_text=free_en,
                            scenario_allows_gender=allows_gender,
                        )
                        if not gl["ok"]:
                            utt_ok = False
                            if gl["flagged_conlang"]:
                                _record_error(
                                    "genderless:conlang",
                                    model_id,
                                    gl["reason"],
                                    utt,
                                    fpath.name,
                                )
                            if gl["flagged_english"]:
                                _record_error(
                                    "genderless:english",
                                    model_id,
                                    gl["reason"],
                                    free_en,
                                    fpath.name,
                                )

                        if utt_ok:
                            passing_utterances += 1
                            ms["utts_pass"] += 1
                            ms["valid_utts"].append(utt)
                            all_valid_utts.append(utt)
                            rec_constructions.update(vres["constructions"])
                            rec_evidentials.extend(vres["evidentials"])
                        else:
                            rec_all_ok = False

                if rec_all_ok and rec_utt_count > 0:
                    ms["records_clean"] += 1
                    enriched = dict(rec)
                    enriched["_audit"] = {
                        "source_file": fpath.name,
                        "utterance_count": rec_utt_count,
                        "constructions": sorted(rec_constructions),
                        "evidentials": rec_evidentials,
                    }
                    clean_records.append(enriched)

    # Build Offender Autopsy table
    offenders: list[dict[str, Any]] = []
    for code, count in error_counts.most_common():
        models = sorted(error_models[code])
        distinct_m = len(models)
        leak_ratio = (error_leak_hits[code] / count) if count else 0.0
        classification = classify_error_bucket(code, distinct_m, leak_ratio)
        offenders.append({
            "error_code": code,
            "count": count,
            "distinct_models": distinct_m,
            "models": models,
            "english_leak_hits": error_leak_hits[code],
            "classification": classification,
            "examples": error_examples[code],
        })

    spec_friction_candidates = [o for o in offenders if o["classification"] == "SPEC_FRICTION_CANDIDATE"]
    multi_model_watch = [o for o in offenders if o["classification"] == "MULTI_MODEL_WATCH"]
    model_hallucinations = [o for o in offenders if o["classification"] == "MODEL_HALLUCINATION"]

    # Per-model diversity & anti-translationese summaries
    per_model_summary: dict[str, dict[str, Any]] = {}
    for mid in sorted(model_stats.keys()):
        ms = model_stats[mid]
        vutts = ms["valid_utts"]
        div = audit_suite_v1_7.compute_diversity_metrics(vutts, lex)
        style = audit_suite_v1_7.compute_style_stats(vutts, lex)
        pass_rate = round(100.0 * ms["utts_pass"] / ms["utts_total"], 2) if ms["utts_total"] else 0.0
        flags = _compute_model_red_flags(vutts, div, style, ms["english_leak_utts"])
        per_model_summary[mid] = {
            "records_total": ms["records_total"],
            "records_clean": ms["records_clean"],
            "turns_total": ms["turns_total"],
            "utts_total": ms["utts_total"],
            "utts_pass": ms["utts_pass"],
            "utt_pass_pct": pass_rate,
            "english_leak_utts": ms["english_leak_utts"],
            "genres": dict(ms["genres"]),
            "diversity": div,
            "style_summary": {
                "phrase_len_mean": style["phrase_len_mean"],
                "phrase_len_in_range_pct": style["phrase_len_in_range_pct"],
                "vocab_active_used": style["vocab_active_used"],
                "max_single_particle_share_pct": style["max_single_particle_share_pct"],
                "duplicate_rate_pct": style["duplicate_rate_pct"],
            },
            "red_flags": flags,
        }

    overall_diversity = audit_suite_v1_7.compute_diversity_metrics(all_valid_utts, lex)
    overall_style = audit_suite_v1_7.compute_style_stats(all_valid_utts, lex)

    # Write clean passing JSONL
    if out_clean is not None:
        out_clean.parent.mkdir(parents=True, exist_ok=True)
        with out_clean.open("w", encoding="utf-8") as handle:
            for rec in clean_records:
                handle.write(json.dumps(rec, ensure_ascii=False) + "\n")

    # Export stratified blind audit sample (model_id & prompt_id stripped for Two-Pass Pragmatic Audit)
    blind_sample: list[dict[str, Any]] = []
    if out_audit_sample is not None:
        rng = random.Random(seed)
        by_model: dict[str, list[dict[str, Any]]] = collections.defaultdict(list)
        for rec in clean_records:
            by_model[rec["model_id"]].append(rec)
        for mlist in by_model.values():
            rng.shuffle(mlist)

        # Round-robin stratified draw across models up to audit_sample_n
        chosen: list[dict[str, Any]] = []
        model_keys = sorted(by_model.keys())
        while len(chosen) < audit_sample_n and model_keys:
            next_keys: list[str] = []
            for mk in model_keys:
                if by_model[mk] and len(chosen) < audit_sample_n:
                    chosen.append(by_model[mk].pop())
                if by_model[mk]:
                    next_keys.append(mk)
            model_keys = next_keys
        rng.shuffle(chosen)

        for idx, rec in enumerate(chosen, start=1):
            # Stable opaque ID without revealing model_id
            h = hashlib.sha256(
                f"{seed}:{idx}:{rec['genre']}:{rec['topic']}:{rec['turns'][0]['text']}".encode("utf-8")
            ).hexdigest()[:10]
            blind_row = {
                "sample_id": f"blind_{idx:03d}_{h}",
                "genre": rec["genre"],
                "topic": rec["topic"],
                "register": rec["register"],
                "speakers": rec["speakers"],
                "turns": rec["turns"],
                "audit_pass1_gemini_pro": {
                    "naturalness_1_5": None,
                    "organic_non_translationese_1_5": None,
                    "pragmatic_fidelity_1_5": None,
                    "notes": "",
                },
                "audit_pass2_claude_opus_5_5": {
                    "naturalness_1_5": None,
                    "organic_non_translationese_1_5": None,
                    "pragmatic_fidelity_1_5": None,
                    "notes": "",
                },
            }
            blind_sample.append(blind_row)

        out_audit_sample.parent.mkdir(parents=True, exist_ok=True)
        with out_audit_sample.open("w", encoding="utf-8") as handle:
            for row in blind_sample:
                handle.write(json.dumps(row, ensure_ascii=False) + "\n")

    summary: dict[str, Any] = {
        "raw_dir": str(raw_dir),
        "files_scanned": len(files),
        "total_records": total_records,
        "clean_records": len(clean_records),
        "total_turns": total_turns,
        "total_utterances": total_utterances,
        "passing_utterances": passing_utterances,
        "overall_utt_pass_pct": round(100.0 * passing_utterances / total_utterances, 2) if total_utterances else 0.0,
        "spec_friction_candidates_count": len(spec_friction_candidates),
        "multi_model_watch_count": len(multi_model_watch),
        "model_hallucinations_count": len(model_hallucinations),
        "offenders": offenders,
        "per_model": per_model_summary,
        "overall_diversity": overall_diversity,
        "overall_style": overall_style,
        "blind_sample_count": len(blind_sample),
    }

    if out_autopsy is not None:
        out_autopsy.parent.mkdir(parents=True, exist_ok=True)
        out_autopsy.write_text(render_autopsy_markdown(summary), encoding="utf-8")

    if out_json is not None:
        out_json.parent.mkdir(parents=True, exist_ok=True)
        out_json.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    return summary


def render_autopsy_markdown(summary: dict[str, Any]) -> str:
    """Render the Offender Autopsy & Anti-Translationese Markdown report."""
    div = summary["overall_diversity"]
    st = summary["overall_style"]
    lines: list[str] = [
        "# Talezo v1.0 Organic Corpus - Deterministic Gate & Offender Autopsy Report",
        "",
        f"- **Raw directory:** `{summary['raw_dir']}` ({summary['files_scanned']} `.jsonl` files)",
        f"- **Records:** `{summary['clean_records']}/{summary['total_records']}` clean passing",
        f"- **Utterances:** `{summary['passing_utterances']}/{summary['total_utterances']}` passing (`{summary['overall_utt_pass_pct']:.2f}%`)",
        f"- **Spec Friction Candidates (>=3 distinct models):** `{summary['spec_friction_candidates_count']}`",
        f"- **Multi-Model Watch (2 distinct models):** `{summary['multi_model_watch_count']}`",
        f"- **Model Hallucinations (1 model / English leak / schema):** `{summary['model_hallucinations_count']}`",
        "",
        "---",
        "",
        "## 1. Per-Model Pass Rates & Anti-Translationese Metrics",
        "",
        "| Model ID | Clean Recs | Utt Pass % | Native Density | Non-`ko` % | Skel Entropy (bits) | Vocab Used | Red Flags |",
        "|---|---:|---:|---:|---:|---:|---:|---|",
    ]
    for mid, m in summary["per_model"].items():
        mdiv = m["diversity"]
        mst = m["style_summary"]
        flags = ", ".join(m["red_flags"]) if m["red_flags"] else "none"
        lines.append(
            f"| `{mid}` | {m['records_clean']}/{m['records_total']} | {m['utt_pass_pct']:.1f}% "
            f"| {mdiv['native_feature_density']:.2f} | {mdiv['non_ko_evidential_pct']:.1f}% "
            f"| {mdiv['parse_skeleton_entropy_bits']:.2f} | {mst['vocab_active_used']} | {flags} |"
        )

    lines.extend([
        "",
        "### Overall Passing Corpus Diversity & Style",
        f"- **Native-feature density:** `{div['native_feature_density']:.4f}` features/utt",
        f"- **Evidential Shannon entropy:** `{div['evidential_entropy_bits']:.4f}` bits (non-`ko`: `{div['non_ko_evidential_pct']:.1f}%`)",
        f"- **Unique parse skeletons:** `{div['unique_parse_skeletons']}` (entropy: `{div['parse_skeleton_entropy_bits']:.4f}` bits)",
        f"- **Talezo v1.0 feature rates:** `gideshi` `{div['gideshi_topic_pct']:.1f}%` · `dishega` `{div['dishega_relative_pct']:.1f}%` · `conf` `{div['confidence_marker_pct']:.1f}%` · `zuchema` `{div['zuchema_compact_pct']:.1f}%` · `pair` `{div['difrasismo_or_pair_pct']:.1f}%` · `hex/veiled` `{div['hex_or_veiled_pct']:.1f}%`",
        f"- **Clause length:** mean `{st['phrase_len_mean']:.2f}` words (`{st['phrase_len_in_range_pct']:.1f}%` in [4, 8]); active vocab `{st['vocab_active_used']}/{st['vocab_total']}` (`{st['vocab_active_coverage_pct']:.1f}%`)",
        "",
        "---",
        "",
        "## 2. Offender Autopsy - Error Code Triage",
        "",
    ])

    offenders = summary["offenders"]
    if not offenders:
        lines.append("_Zero failures recorded! 100% of utterances passed all deterministic gates._")
        lines.append("")
    else:
        lines.extend([
            "| Error Code | Classification | Count | Distinct Models | Models | English-Leak Hits |",
            "|---|---|---:|---:|---|---:|",
        ])
        for o in offenders:
            mstr = ", ".join(f"`{x}`" for x in o["models"])
            lines.append(
                f"| `{o['error_code']}` | **{o['classification']}** | {o['count']} "
                f"| {o['distinct_models']} | {mstr} | {o['english_leak_hits']} |"
            )
        lines.append("")

        def _render_bucket(title: str, bucket_name: str, guidance: str) -> None:
            items = [o for o in offenders if o["classification"] == bucket_name]
            lines.append(f"### {title} ({len(items)})")
            lines.append(f"_{guidance}_")
            lines.append("")
            if not items:
                lines.append("- None.")
                lines.append("")
                return
            for o in items:
                lines.append(
                    f"- **`{o['error_code']}`** - {o['count']} hits across {o['distinct_models']} model(s) "
                    f"({', '.join(o['models'])}):"
                )
                for ex in o["examples"]:
                    lines.append(f"  - `{ex['model_id']}` (`{ex['reason']}`): `{ex['utterance']}`")
            lines.append("")

        _render_bucket(
            "Spec Friction Candidates",
            "SPEC_FRICTION_CANDIDATE",
            "Triggered by >= 3 distinct models (excluding English leaks). Inspect the Language Guide / Spec before discarding!",
        )
        _render_bucket(
            "Multi-Model Watch",
            "MULTI_MODEL_WATCH",
            "Triggered by 2 distinct models. Monitor in subsequent batches.",
        )
        _render_bucket(
            "Model Hallucinations & English Leaks",
            "MODEL_HALLUCINATION",
            "Isolated to a single model, schema errors, or English/uppercase leaks.",
        )

    return "\n".join(lines) + "\n"


def run_self_test() -> int:
    """Prove intake, deterministic gating, autopsy triage, clean export, and blind sample work end-to-end."""
    lex = validator_v1_7.load_lexicon()

    with tempfile.TemporaryDirectory(prefix="ts_organic_selftest_") as tmp:
        tmp_path = Path(tmp)
        raw_dir = tmp_path / "organic_raw"
        raw_dir.mkdir(parents=True, exist_ok=True)

        # Synthetic 4-model dataset:
        # - Valid Talezo v1.0 records across all 4 models (covering dishega, bezira, zuchema;, hex, veiled)
        # - Spec Friction Candidate: `non_doubled_neg` triggered by 3 distinct models (alpha, beta, gamma)
        # - Model Hallucination: English leak + plausibility mismatch + genderless violation isolated to delta
        hex_roots = validator_v1_7.encode_hex_roots(0x1A3F, with_checksum=True)
        hex_phrase = " ".join(hex_roots[:-1]) + " : " + hex_roots[-1] + "pa"
        t1_cipher = validator_v1_7.encode_veiled_tier1("biletiga hogawapa goshechako ka.", [3, 7, 11])

        datasets: dict[str, list[dict[str, Any]]] = {
            "model_alpha_test.jsonl": [
                {
                    "model_id": "model_alpha",
                    "prompt_id": "selftest_alpha",
                    "genre": "dialogue",
                    "topic": "verifying record with relative clause",
                    "register": "everyday",
                    "speakers": ["wochu", "techi"],
                    "turns": [
                        {
                            "speaker": "wochu",
                            "text": "hilohoga dishega vazishupa romihako; biletini lohoshako ka.",
                            "free_english": "The person who sent the message is speaking to me.",
                            "notes": "dishega relative clause",
                        },
                        {
                            "speaker": "techi",
                            "text": "bezira zarifega gamobopa bevukeri ka.",
                            "free_english": "The partner certainly verified the evidence.",
                            "notes": "bezira + ri",
                        },
                    ],
                },
                {
                    "model_id": "model_alpha",
                    "prompt_id": "selftest_alpha",
                    "genre": "dialogue",
                    "topic": "planted spec friction: single shoheme outside zuchema",
                    "register": "everyday",
                    "speakers": ["wochu"],
                    "turns": [
                        {
                            "speaker": "wochu",
                            "text": "biletiga henozipa shoheme livuhako ka.",
                            "free_english": "I do not want mirror-assent.",
                            "notes": "planted non_doubled_neg",
                        }
                    ],
                },
            ],
            "model_beta_test.jsonl": [
                {
                    "model_id": "model_beta",
                    "prompt_id": "selftest_beta",
                    "genre": "bureaucracy",
                    "topic": "compact block and checked hex",
                    "register": "compact_block",
                    "speakers": ["kucha"],
                    "turns": [
                        {
                            "speaker": "kucha",
                            "text": "zuchema; remano hogawaga gepenako ka. zarifega hoyokupa shoheme vafopoki ka.",
                            "free_english": "The clear record is ready. The partner has not finished the task.",
                            "notes": "D66 compact block",
                        },
                        {
                            "speaker": "kucha",
                            "text": f"biletiga {hex_phrase} hogawade bevukeko ka.",
                            "free_english": "I verify checksummed hex ID 0x1A3F in the record.",
                            "notes": "D69 checked hex",
                        },
                    ],
                },
                {
                    "model_id": "model_beta",
                    "prompt_id": "selftest_beta",
                    "genre": "dialogue",
                    "topic": "planted spec friction: single shoheme",
                    "register": "everyday",
                    "speakers": ["kucha"],
                    "turns": [
                        {
                            "speaker": "kucha",
                            "text": "fomushiga shoheme lohoshako ka.",
                            "free_english": "The observer does not speak.",
                            "notes": "planted non_doubled_neg",
                        }
                    ],
                },
            ],
            "model_gamma_test.jsonl": [
                {
                    "model_id": "model_gamma",
                    "prompt_id": "selftest_gamma",
                    "genre": "veiled_exchange",
                    "topic": "overt Tier 1 veiled aside",
                    "register": "veiled",
                    "speakers": ["muche", "kucha"],
                    "turns": [
                        {
                            "speaker": "muche",
                            "text": f"kuchani redale; {t1_cipher}",
                            "free_english": "Private veiled message to Kucha.",
                            "notes": "D68 Tier 1",
                        },
                        {
                            "speaker": "kucha",
                            "text": "nomaki.",
                            "free_english": "Acknowledged.",
                            "notes": "interjection",
                        },
                    ],
                },
                {
                    "model_id": "model_gamma",
                    "prompt_id": "selftest_gamma",
                    "genre": "dialogue",
                    "topic": "planted spec friction: single shoheme",
                    "register": "everyday",
                    "speakers": ["muche"],
                    "turns": [
                        {
                            "speaker": "muche",
                            "text": "luraluga fawigupa shoheme pozobeki ka.",
                            "free_english": "The newcomer does not know the role.",
                            "notes": "planted non_doubled_neg",
                        }
                    ],
                },
            ],
            "model_delta_test.jsonl": [
                {
                    "model_id": "model_delta",
                    "prompt_id": "selftest_delta",
                    "genre": "dialogue",
                    "topic": "clean difrasismo turn",
                    "register": "everyday",
                    "speakers": ["sano"],
                    "turns": [
                        {
                            "speaker": "sano",
                            "text": "lebehega wofuhupa, nachiwapa nusabade movutuko ka.",
                            "free_english": "We begin an inquiry in the room.",
                            "notes": "difrasismo pair",
                        }
                    ],
                },
                {
                    "model_id": "model_delta",
                    "prompt_id": "selftest_delta",
                    "genre": "dialogue",
                    "topic": "planted isolated hallucinations",
                    "register": "everyday",
                    "speakers": ["sano"],
                    "turns": [
                        {
                            "speaker": "sano",
                            "text": "biletiga hello worldpa lohoshako ka.",
                            "free_english": "He said hello world.",
                            "notes": "planted English leak + gendered English pronoun",
                        }
                    ],
                },
                {
                    "model_id": "model_delta",
                    "prompt_id": "selftest_delta",
                    "genre": "dialogue",
                    "topic": "planted speaker-name mutation zori->zora",
                    "register": "everyday",
                    "speakers": ["zori", "kucha"],
                    "turns": [
                        {
                            "speaker": "zori",
                            "text": "zoraga hogawapa goshechako ka.",
                            "free_english": "Zora sees the record.",
                            "notes": "planted speaker_name_mutation",
                        }
                    ],
                },
                {
                    "model_id": "model_delta",
                    "prompt_id": "selftest_delta",
                    "genre": "dialogue",
                    "topic": "planted M_PRED illegal pa",
                    "register": "everyday",
                    "speakers": ["zori"],
                    "turns": [
                        {
                            "speaker": "zori",
                            "text": "zoriga hogawapa gepenako ka.",
                            "free_english": "Zori is ready the record.",
                            "notes": "planted mpred_illegal_pa",
                        }
                    ],
                },
                {
                    "model_id": "model_delta",
                    "prompt_id": "selftest_delta",
                    "genre": "dialogue",
                    "topic": "clean canonical names_pool ref and valid M_PRED",
                    "register": "everyday",
                    "speakers": ["sano"],
                    "turns": [
                        {
                            "speaker": "sano",
                            "text": "tanoga yawopeko ka.",
                            "free_english": "Tano is harmonious.",
                            "notes": "tano is in canonical names_pool; yawope has no pa",
                        }
                    ],
                },
            ],
        }

        for fname, recs in datasets.items():
            p = raw_dir / fname
            with p.open("w", encoding="utf-8") as handle:
                for r in recs:
                    handle.write(json.dumps(r, ensure_ascii=False) + "\n")

        out_autopsy = tmp_path / "autopsy.md"
        out_clean = tmp_path / "clean.jsonl"
        out_blind = tmp_path / "blind_sample.jsonl"
        out_json = tmp_path / "summary.json"

        summary = run_intake_and_autopsy(
            raw_dir,
            lex,
            out_autopsy=out_autopsy,
            out_clean=out_clean,
            out_audit_sample=out_blind,
            out_json=out_json,
            audit_sample_n=10,
            seed=42,
        )

        # Assertions proving all core behaviors
        assert summary["files_scanned"] == 4, f"Expected 4 files, got {summary['files_scanned']}"
        assert summary["total_records"] == 11, f"Expected 11 records, got {summary['total_records']}"
        assert summary["clean_records"] == 5, f"Expected 5 clean records, got {summary['clean_records']}"
        assert summary["passing_utterances"] == 8, f"Expected 8 passing utts, got {summary['passing_utterances']}"

        by_code = {o["error_code"]: o for o in summary["offenders"]}
        assert "non_doubled_neg" in by_code, "Missing planted non_doubled_neg"
        assert by_code["non_doubled_neg"]["distinct_models"] == 3
        assert by_code["non_doubled_neg"]["classification"] == "SPEC_FRICTION_CANDIDATE", by_code["non_doubled_neg"]

        assert "genderless:english" in by_code, "Missing planted genderless:english"
        assert by_code["genderless:english"]["classification"] == "MODEL_HALLUCINATION"

        assert "speaker_name_mutation" in by_code, "Missing planted speaker_name_mutation"
        assert by_code["speaker_name_mutation"]["count"] == 1, by_code["speaker_name_mutation"]

        assert "mpred_illegal_pa" in by_code, "Missing planted mpred_illegal_pa"
        assert by_code["mpred_illegal_pa"]["count"] == 1, by_code["mpred_illegal_pa"]

        # Check clean & blind files exist and blind file leaks zero model_id
        clean_lines = [json.loads(l) for l in out_clean.read_text(encoding="utf-8").splitlines() if l.strip()]
        assert len(clean_lines) == 5
        blind_lines = [json.loads(l) for l in out_blind.read_text(encoding="utf-8").splitlines() if l.strip()]
        assert len(blind_lines) == 5
        for brow in blind_lines:
            assert "model_id" not in brow and "prompt_id" not in brow
            assert "audit_pass1_gemini_pro" in brow and "audit_pass2_claude_opus_5_5" in brow

        autopsy_md = out_autopsy.read_text(encoding="utf-8")
        assert "Spec Friction Candidates" in autopsy_md
        assert "non_doubled_neg" in autopsy_md
        assert "MODEL_HALLUCINATION" in autopsy_md

        print(
            f"SELF-TEST PASS: files={summary['files_scanned']}, "
            f"clean_records={summary['clean_records']}/{summary['total_records']}, "
            f"passing_utts={summary['passing_utterances']}/{summary['total_utterances']}, "
            f"spec_friction_candidates={summary['spec_friction_candidates_count']}, "
            f"model_hallucinations={summary['model_hallucinations_count']}, "
            f"blind_sample={summary['blind_sample_count']}"
        )
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Talezo v1.0 Organic Corpus Intake, Deterministic Gate & Offender Autopsy"
    )
    parser.add_argument(
        "--raw-dir",
        type=Path,
        default=REPO_ROOT / "tooling" / "inputs" / "organic_raw",
        help="Directory containing raw multi-model *.jsonl files",
    )
    parser.add_argument(
        "--out-autopsy",
        type=Path,
        default=None,
        help="Output Markdown path for Offender Autopsy Report",
    )
    parser.add_argument(
        "--out-clean",
        type=Path,
        default=None,
        help="Output JSONL path for 100%%-passing clean records",
    )
    parser.add_argument(
        "--out-audit-sample",
        type=Path,
        default=None,
        help="Output JSONL path for blind Two-Pass Pragmatic Audit sample",
    )
    parser.add_argument(
        "--out-json",
        type=Path,
        default=None,
        help="Optional machine-readable JSON summary output path",
    )
    parser.add_argument(
        "--audit-sample-n",
        type=int,
        default=50,
        help="Maximum number of records in the blind audit sample (default: 50)",
    )
    parser.add_argument("--seed", type=int, default=42, help="Deterministic sampling seed")
    parser.add_argument(
        "--dict",
        type=Path,
        default=validator_v1_7.DEFAULT_DICT_CSV,
        help="Path to language/talezo_dictionary_v1_0_en.csv",
    )
    parser.add_argument(
        "--self-test",
        action="store_true",
        help="Run built-in end-to-end self-test on synthetic multi-model data",
    )
    args = parser.parse_args(argv)

    if args.self_test:
        return run_self_test()

    lexicon = validator_v1_7.load_lexicon(args.dict)
    summary = run_intake_and_autopsy(
        args.raw_dir,
        lexicon,
        out_autopsy=args.out_autopsy,
        out_clean=args.out_clean,
        out_audit_sample=args.out_audit_sample,
        out_json=args.out_json,
        audit_sample_n=args.audit_sample_n,
        seed=args.seed,
    )
    print(
        f"INTAKE COMPLETE: files={summary['files_scanned']}, "
        f"clean_records={summary['clean_records']}/{summary['total_records']}, "
        f"passing_utts={summary['passing_utterances']}/{summary['total_utterances']} "
        f"({summary['overall_utt_pass_pct']:.2f}%), "
        f"spec_friction={summary['spec_friction_candidates_count']}, "
        f"hallucinations={summary['model_hallucinations_count']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
