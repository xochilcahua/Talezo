#!/usr/bin/env python3
"""Layer 1 - Hard Correctness Validator for Talezo v1.0 Post-LoRA Verification.

Checks every utterance against Talezo v1.0 deterministic hard invariants:
  1. Grammar & morphology parse pass rate (`validator.validate_utterance`)
  2. Lexicon kind / valency plausibility (`audit_suite.check_plausibility`)
  3. Lossless morphemic gloss round-trip (`audit_suite.check_roundtrip`)
  4. D63 genderless-by-default compliance (`audit_suite.check_genderless`)
  5. D69 GF(16) checked-hex verification (`<d0> ... : <chk><role>`)
  6. D75 backtick external code literal verification (valid spans stripped before leak checks;
     malformed backtick spans flagged as `code_literal_failures`)
  7. Speaker name mutation detection (e.g. `zori -> zora`, edit distance 1 against declared speakers)
  8. `M_PRED` illegal `pa` argument detection (modifier predicates are intransitive)
  9. English / OOV leak detection (outside valid D75 backtick code literals)

Accepts structured organic dialogue records (`turns`), chat records (`messages`),
single utterance dicts (`utterance`), or plain-text utterance lines (`str`).

Zero third-party dependencies (Python 3 standard library + sibling modules only).
"""
from __future__ import annotations

import argparse
import collections
import json
import re
import sys
from pathlib import Path
from typing import Any, Iterable

VALIDATORS_DIR = Path(__file__).resolve().parent
if str(VALIDATORS_DIR) not in sys.path:
    sys.path.insert(0, str(VALIDATORS_DIR))

import audit_suite  # type: ignore[import-not-found]
import validator  # type: ignore[import-not-found]

_VALID_CODE_TOKEN_RE = re.compile(r"`[A-Za-z0-9._:/-]+`(?:ga|pa|ni|de)")
_INTERJ_WORDS: frozenset[str] = frozenset({"dariko", "nomaki", "pakino", "shinopa"})
_SPECIAL_VALID_WORDS: frozenset[str] = (
    validator.PARTS
    | validator.CLAUSE_END_MARKERS
    | frozenset({validator.RELATIVE_MARKER, "z64"})
    | _INTERJ_WORDS
)


def _levenshtein(a: str, b: str) -> int:
    if a == b:
        return 0
    if not a:
        return len(b)
    if not b:
        return len(a)
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, start=1):
        curr = [i]
        for j, cb in enumerate(b, start=1):
            cost = 0 if ca == cb else 1
            curr.append(min(prev[j] + 1, curr[j - 1] + 1, prev[j - 1] + cost))
        prev = curr
    return prev[-1]


def _looks_like_talezo_line(text: str) -> bool:
    """Heuristic to distinguish lowercase Talezo utterances from English prompts in untagged chat."""
    s = text.strip()
    if not s:
        return False
    if "Context:" in s or "Memory:" in s or "Dialogue so far:" in s:
        return False
    stripped = _VALID_CODE_TOKEN_RE.sub("codega", s)
    if any("A" <= ch <= "Z" for ch in stripped):
        return False
    return True


def load_input_records(input_path: str | Path) -> list[Any]:
    """Load records from JSONL, JSON array, or plain-text utterance file."""
    path = Path(input_path)
    raw_text = path.read_text(encoding="utf-8")
    stripped = raw_text.strip()
    if not stripped:
        return []
    if stripped.startswith("["):
        try:
            data = json.loads(stripped)
            if isinstance(data, list):
                return data
        except json.JSONDecodeError:
            pass

    lines = [line.strip() for line in raw_text.splitlines() if line.strip()]
    if not lines:
        return []

    first_is_json_obj = False
    try:
        parsed_first = json.loads(lines[0])
        if isinstance(parsed_first, dict):
            first_is_json_obj = True
    except json.JSONDecodeError:
        first_is_json_obj = False

    if first_is_json_obj:
        return [json.loads(line) for line in lines]
    return lines


def normalize_records(records: Iterable[Any]) -> list[dict[str, Any]]:
    """Normalize organic JSONL records, chat `messages` records, utterance dicts, or strings.

    Returns a list of normalized dialogue dicts:
      {
        "genre": str,
        "register": str,
        "speakers": list[str],
        "scenario_allows_gender": bool,
        "turns": [{"speaker": str, "text": str, "free_english": str | None, "utterances": list[str]}],
        "raw": Any,
      }
    """
    normalized: list[dict[str, Any]] = []
    for idx, rec in enumerate(records):
        if isinstance(rec, str):
            text = rec.strip()
            if not text:
                continue
            utts = audit_suite.split_turn_text_to_utterances(text)
            normalized.append({
                "genre": "",
                "register": "",
                "speakers": [],
                "scenario_allows_gender": False,
                "turns": [
                    {
                        "speaker": f"speaker_{idx % 2}",
                        "text": text,
                        "free_english": None,
                        "utterances": utts,
                    }
                ],
                "raw": rec,
            })
            continue

        if not isinstance(rec, dict):
            continue

        meta = rec.get("meta") if isinstance(rec.get("meta"), dict) else {}
        genre = str(rec.get("genre") or meta.get("genre") or "").strip()
        register = str(rec.get("register") or meta.get("register") or "").strip()
        allows_gender = bool(rec.get("scenario_allows_gender", False))

        if "turns" in rec and isinstance(rec["turns"], list):
            speakers = [str(s).strip() for s in (rec.get("speakers") or []) if str(s).strip()]
            turns_out: list[dict[str, Any]] = []
            for ti, turn in enumerate(rec["turns"]):
                if not isinstance(turn, dict):
                    continue
                text = str(turn.get("text") or "").strip()
                if not text:
                    continue
                sp = str(turn.get("speaker") or f"speaker_{ti % 2}").strip()
                eng = turn.get("free_english")
                if eng is not None:
                    eng = str(eng)
                utts = audit_suite.split_turn_text_to_utterances(text)
                turns_out.append({
                    "speaker": sp,
                    "text": text,
                    "free_english": eng,
                    "utterances": utts,
                })
            if turns_out:
                normalized.append({
                    "genre": genre,
                    "register": register,
                    "speakers": speakers,
                    "scenario_allows_gender": allows_gender,
                    "turns": turns_out,
                    "raw": rec,
                })
            continue

        if "messages" in rec and isinstance(rec["messages"], list):
            task_kind = str(rec.get("task") or meta.get("kind") or "").strip().lower()
            if task_kind.startswith("drill_"):
                continue

            non_sys = [
                m for m in rec["messages"]
                if isinstance(m, dict) and m.get("role") in ("user", "assistant")
            ]
            if not non_sys:
                continue

            turns_out = []
            is_en_to_tlz = (
                "en_to_talezo" in task_kind
                or task_kind in ("en2con", "en_to_con", "english_to_talezo")
                or task_kind.startswith("en2")
            )
            is_tlz_to_en = (
                "talezo_to_en" in task_kind
                or task_kind in ("con2en", "con2gloss", "talezo2en", "talezo2lang")
                or task_kind.startswith("con2")
                or task_kind.startswith("talezo2")
            )

            if is_en_to_tlz:
                last_user_en: str | None = None
                for m in non_sys:
                    role = str(m.get("role", ""))
                    content = str(m.get("content") or "").strip()
                    if role == "user":
                        last_user_en = content
                    elif role == "assistant" and content:
                        utts = audit_suite.split_turn_text_to_utterances(content)
                        turns_out.append({
                            "speaker": "assistant",
                            "text": content,
                            "free_english": last_user_en,
                            "utterances": utts,
                        })
            elif is_tlz_to_en:
                for mi, m in enumerate(non_sys):
                    if m.get("role") == "user":
                        content = str(m.get("content") or "").strip()
                        if not content:
                            continue
                        next_en = None
                        if mi + 1 < len(non_sys) and non_sys[mi + 1].get("role") == "assistant":
                            next_en = str(non_sys[mi + 1].get("content") or "").strip()
                        utts = audit_suite.split_turn_text_to_utterances(content)
                        turns_out.append({
                            "speaker": "user",
                            "text": content,
                            "free_english": next_en if "en" in task_kind else None,
                            "utterances": utts,
                        })
            else:
                # Dialogue or general chat: include user turns when they are Talezo
                include_user = task_kind == "organic_dialogue"
                if not include_user:
                    user_msgs = [str(m.get("content") or "").strip() for m in non_sys if m.get("role") == "user"]
                    if user_msgs and all(_looks_like_talezo_line(um) for um in user_msgs):
                        include_user = True

                for m in non_sys:
                    role = str(m.get("role", ""))
                    content = str(m.get("content") or "").strip()
                    if not content:
                        continue
                    if role == "assistant" or (role == "user" and include_user):
                        utts = audit_suite.split_turn_text_to_utterances(content)
                        turns_out.append({
                            "speaker": role,
                            "text": content,
                            "free_english": None,
                            "utterances": utts,
                        })

            if turns_out:
                normalized.append({
                    "genre": genre,
                    "register": register,
                    "speakers": [],
                    "scenario_allows_gender": allows_gender,
                    "turns": turns_out,
                    "raw": rec,
                })
            continue

        if "utterance" in rec and isinstance(rec["utterance"], str):
            text = rec["utterance"].strip()
            if text:
                utts = audit_suite.split_turn_text_to_utterances(text)
                eng = rec.get("english")
                normalized.append({
                    "genre": genre,
                    "register": register,
                    "speakers": [],
                    "scenario_allows_gender": allows_gender,
                    "turns": [
                        {
                            "speaker": "speaker_0",
                            "text": text,
                            "free_english": str(eng) if eng is not None else None,
                            "utterances": utts,
                        }
                    ],
                    "raw": rec,
                })

    return normalized


def _is_valid_talezo_surface_token(raw_tok: str, lexicon: dict[str, dict[str, str]]) -> bool:
    """Return True if a single surface token (outside valid D75 backticks) is a known Talezo word."""
    w = raw_tok.strip(",;.:")
    if not w:
        return True
    if any("A" <= ch <= "Z" for ch in w):
        return False
    if w in lexicon or w in _SPECIAL_VALID_WORDS:
        return True
    if len(w) > 2 and w[-2:] in (validator.ROLES | validator.EVIDS):
        stem = w[:-2]
        if stem in lexicon:
            return True
        if w[-2:] in validator.ROLES and validator.is_valid_name(stem, lexicon):
            return True
    return False


def _detect_english_oov_tokens(utt_no_code: str, lexicon: dict[str, dict[str, str]]) -> list[str]:
    """Identify English or OOV tokens in an utterance whose valid D75 code spans were stripped."""
    leaks: list[str] = []
    for raw_tok in utt_no_code.split():
        if "`" in raw_tok or raw_tok == ":":
            continue
        if not _is_valid_talezo_surface_token(raw_tok, lexicon):
            leaks.append(raw_tok)
    return leaks


def _extract_name_roots_fallback(utt_no_code: str, lexicon: dict[str, dict[str, str]]) -> list[str]:
    """Fallback scan for 2-syllable CVCV role-marked names on utterances that failed full parse."""
    names: list[str] = []
    for raw_tok in utt_no_code.split():
        if "`" in raw_tok:
            continue
        w = raw_tok.strip(",;.:")
        if len(w) > 2 and w[-2:] in validator.ROLES:
            stem = w[:-2]
            if stem not in lexicon and validator.is_valid_name(stem, lexicon):
                names.append(stem)
    return names


def evaluate_layer1(
    records: Iterable[Any],
    lexicon: dict[str, dict[str, str]] | None = None,
) -> dict[str, Any]:
    """Evaluate Layer 1 (Hard Correctness) on organic, chat, or plain-text records."""
    lex = validator._resolve_lexicon(lexicon)
    norm_records = normalize_records(records)

    total_utterances = 0
    parse_ok = 0
    plaus_ok = 0
    roundtrip_ok = 0
    gender_ok = 0

    hex_checked_count = 0
    hex_checksum_failures = 0
    code_literal_count = 0
    code_literal_failures = 0
    english_oov_leak_count = 0

    speaker_name_mutations: list[dict[str, Any]] = []
    mpred_illegal_pa_violations: list[dict[str, Any]] = []
    parse_failures: list[dict[str, Any]] = []
    plausibility_failures: list[dict[str, Any]] = []
    roundtrip_failures: list[dict[str, Any]] = []
    genderless_failures: list[dict[str, Any]] = []
    english_oov_leaks: list[dict[str, Any]] = []
    hex_failures: list[dict[str, Any]] = []
    code_failures: list[dict[str, Any]] = []
    failure_reasons: collections.Counter[str] = collections.Counter()

    for rec_idx, rec in enumerate(norm_records):
        allows_gender = bool(rec.get("scenario_allows_gender", False))
        declared_names: set[str] = set()
        for sp in rec.get("speakers", []):
            sp_low = sp.lower()
            if validator.is_valid_name(sp_low, lex):
                declared_names.add(sp_low)
        for turn in rec["turns"]:
            sp_low = str(turn.get("speaker", "")).lower()
            if validator.is_valid_name(sp_low, lex):
                declared_names.add(sp_low)

        for turn_idx, turn in enumerate(rec["turns"]):
            eng = turn.get("free_english")
            for utt in turn["utterances"]:
                total_utterances += 1

                # D75 backtick code literal verification (before uppercase/English leak checks)
                valid_code_matches = _VALID_CODE_TOKEN_RE.findall(utt)
                code_literal_count += len(valid_code_matches)
                utt_no_code = _VALID_CODE_TOKEN_RE.sub("", utt)

                has_malformed_code = "`" in utt_no_code
                if has_malformed_code:
                    code_literal_failures += 1
                    failure_reasons["malformed_code_literal"] += 1
                    if len(code_failures) < 20:
                        code_failures.append({"record": rec_idx, "turn": turn_idx, "utterance": utt})

                # Full grammar parse
                vres = validator.validate_utterance(utt, lex)
                if vres["ok"]:
                    parse_ok += 1
                else:
                    failure_reasons[f"parse:{vres['reason']}"] += 1
                    if len(parse_failures) < 20:
                        parse_failures.append({
                            "record": rec_idx,
                            "turn": turn_idx,
                            "utterance": utt,
                            "reason": vres["reason"],
                        })

                # GF(16) checked-hex verification (check ':' outside valid code literals)
                if ":" in utt_no_code:
                    hex_checked_count += 1
                    if not (vres["ok"] and "hex_checked" in vres["constructions"]):
                        hex_checksum_failures += 1
                        failure_reasons[f"hex:{vres['reason']}"] += 1
                        if len(hex_failures) < 20:
                            hex_failures.append({
                                "record": rec_idx,
                                "turn": turn_idx,
                                "utterance": utt,
                                "reason": vres["reason"],
                            })

                # English / OOV leak detection (valid D75 code spans already stripped)
                if not vres["ok"]:
                    leaks = _detect_english_oov_tokens(utt_no_code, lex)
                    if leaks:
                        english_oov_leak_count += 1
                        failure_reasons["english_oov_leak"] += 1
                        if len(english_oov_leaks) < 20:
                            english_oov_leaks.append({
                                "record": rec_idx,
                                "turn": turn_idx,
                                "utterance": utt,
                                "tokens": leaks,
                            })

                # Plausibility
                pres = audit_suite.check_plausibility(utt, lex)
                if pres["ok"]:
                    plaus_ok += 1
                else:
                    failure_reasons[f"plausibility:{pres['reason']}"] += 1
                    if len(plausibility_failures) < 20:
                        plausibility_failures.append({
                            "record": rec_idx,
                            "turn": turn_idx,
                            "utterance": utt,
                            "reason": pres["reason"],
                        })

                # Lossless round-trip
                rt = audit_suite.check_roundtrip(utt, lex)
                if rt["ok"]:
                    roundtrip_ok += 1
                else:
                    failure_reasons["roundtrip_fail"] += 1
                    if len(roundtrip_failures) < 20:
                        roundtrip_failures.append({
                            "record": rec_idx,
                            "turn": turn_idx,
                            "utterance": utt,
                            "reason": rt["reason"],
                        })

                # D63 genderless compliance
                gres = audit_suite.check_genderless(
                    utt,
                    lex,
                    english_text=eng,
                    scenario_allows_gender=allows_gender,
                )
                if gres["ok"]:
                    gender_ok += 1
                else:
                    failure_reasons[f"genderless:{gres['reason']}"] += 1
                    if len(genderless_failures) < 20:
                        genderless_failures.append({
                            "record": rec_idx,
                            "turn": turn_idx,
                            "utterance": utt,
                            "reason": gres["reason"],
                        })

                # M_PRED illegal `pa` argument check
                if vres["ok"] and not vres["is_veiled"]:
                    for cl in vres["clauses"]:
                        ps = cl.get("pred_span")
                        if ps is None:
                            continue
                        toks = cl.get("tokens", [])
                        eff = cl.get("effective_roles", [])
                        has_mpred = any(
                            toks[pi].get("class") == "M_PRED"
                            for pi in range(ps[0], ps[1] + 1)
                        )
                        if has_mpred and any(role == "pa" for role in eff):
                            pred_roots = [toks[pi]["root"] for pi in range(ps[0], ps[1] + 1)]
                            pa_roots = [
                                tok["root"]
                                for tok, role in zip(toks, eff)
                                if role == "pa"
                            ]
                            mpred_illegal_pa_violations.append({
                                "record": rec_idx,
                                "turn": turn_idx,
                                "utterance": utt,
                                "predicate": pred_roots,
                                "illegal_pa": pa_roots,
                            })
                            failure_reasons["mpred_illegal_pa"] += 1

                # Speaker name mutation check (edit distance 1 against declared speakers)
                if declared_names:
                    if vres["ok"]:
                        seen_names = [
                            tok["root"]
                            for cl in vres["clauses"]
                            for tok in cl.get("tokens", [])
                            if tok.get("class") == "NAME"
                        ]
                    else:
                        seen_names = _extract_name_roots_fallback(utt_no_code, lex)

                    for nm in seen_names:
                        if nm in declared_names:
                            continue
                        close_targets = sorted(d for d in declared_names if _levenshtein(nm, d) == 1)
                        if close_targets:
                            speaker_name_mutations.append({
                                "record": rec_idx,
                                "turn": turn_idx,
                                "utterance": utt,
                                "observed_name": nm,
                                "closest_declared": close_targets,
                            })
                            failure_reasons["speaker_name_mutation"] += 1

    def _pct(num: int, den: int) -> float:
        return round((100.0 * num / den) if den > 0 else 0.0, 4)

    parse_pass_pct = _pct(parse_ok, total_utterances)
    plausibility_pass_pct = _pct(plaus_ok, total_utterances)
    roundtrip_pass_pct = _pct(roundtrip_ok, total_utterances)
    genderless_pass_pct = _pct(gender_ok, total_utterances)
    english_oov_leak_pct = _pct(english_oov_leak_count, total_utterances)

    speaker_name_mutation_count = len(speaker_name_mutations)
    mpred_illegal_pa_count = len(mpred_illegal_pa_violations)

    # Traffic-light verdict
    if (
        total_utterances == 0
        or parse_pass_pct < 98.0
        or plausibility_pass_pct < 98.0
        or roundtrip_pass_pct < 98.0
        or genderless_pass_pct < 99.0
        or hex_checksum_failures > 0
        or code_literal_failures > 0
        or english_oov_leak_pct > 0.5
        or speaker_name_mutation_count > 0
        or mpred_illegal_pa_count > 0
    ):
        status = "FAIL"
    elif (
        parse_pass_pct < 100.0
        or plausibility_pass_pct < 100.0
        or roundtrip_pass_pct < 100.0
        or genderless_pass_pct < 100.0
        or english_oov_leak_count > 0
    ):
        status = "WARN"
    else:
        status = "PASS"

    return {
        "layer": "layer1_grammar",
        "status": status,
        "total_records": len(norm_records),
        "total_utterances": total_utterances,
        "parse_pass_count": parse_ok,
        "parse_pass_pct": parse_pass_pct,
        "plausibility_pass_count": plaus_ok,
        "plausibility_pass_pct": plausibility_pass_pct,
        "roundtrip_pass_count": roundtrip_ok,
        "roundtrip_pass_pct": roundtrip_pass_pct,
        "genderless_pass_count": gender_ok,
        "genderless_pass_pct": genderless_pass_pct,
        "speaker_name_mutation_count": speaker_name_mutation_count,
        "speaker_name_mutations": speaker_name_mutations[:20],
        "mpred_illegal_pa_count": mpred_illegal_pa_count,
        "mpred_illegal_pa_violations": mpred_illegal_pa_violations[:20],
        "hex_checked_count": hex_checked_count,
        "hex_checksum_failures": hex_checksum_failures,
        "code_literal_count": code_literal_count,
        "code_literal_failures": code_literal_failures,
        "english_oov_leak_count": english_oov_leak_count,
        "english_oov_leak_pct": english_oov_leak_pct,
        "failure_reasons": dict(failure_reasons.most_common(15)),
        "parse_failures_sample": parse_failures[:10],
        "plausibility_failures_sample": plausibility_failures[:10],
        "roundtrip_failures_sample": roundtrip_failures[:10],
        "genderless_failures_sample": genderless_failures[:10],
        "english_oov_leaks_sample": english_oov_leaks[:10],
        "hex_failures_sample": hex_failures[:10],
        "code_failures_sample": code_failures[:10],
    }


def _build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Layer 1 - Talezo v1.0 Hard Correctness Validator (outputs JSON to stdout)."
    )
    parser.add_argument("--input", required=True, help="Path to organic JSONL, chat JSONL, or plain-text file.")
    parser.add_argument("--dict", default=None, help="Optional path to Talezo v1.0 dictionary CSV.")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_arg_parser().parse_args(argv)
    lex = validator.load_lexicon(args.dict) if args.dict else validator.load_lexicon()
    records = load_input_records(args.input)
    result = evaluate_layer1(records, lexicon=lex)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0 if result["status"] != "FAIL" else 1


if __name__ == "__main__":
    raise SystemExit(main())
