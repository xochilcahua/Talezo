#!/usr/bin/env python3
"""Standalone Acceptance Test Suite for the Talezo v1.0 Upper-Sweet-Spot Data Upgrade.

Python stdlib only (imports sibling evaluation/validator.py and
evaluation/audit_suite.py and reads language/talezo_dictionary_v1_0_en.csv).

Enforces acceptance checks across:
  1. datasets/train_synthetic.jsonl (35,000 records):
     - Exact 35,000 valid JSONL records (`messages` + `meta`), 0 `Beta 1.6`/`Beta 1.7` leaks
     - >= 5,500 multilingual (ES, FR, IT, JA, ZH <-> Talezo) pairs, >= 900 per language,
       with non-ASCII script verification for JA (kana/kanji) and ZH (CJK)
     - Positive validated coverage of all Talezo v1.0 additions:
         * `talezo` (>= 100)
         * `fehufu` (>= 100)
         * `gowiba, hogawa` / `gowiba, loshadi` / `gowiba, pichowi` / `tunopo gowiba` (>= 100)
         * contextual 2-syllable handles incl. adversarial `hugu`/`fuva` (>= 100)
         * inline backtick `` `CODE` `` literals (>= 150)
         * `PHONETIC_ALPHABET_26` spoken spelling (>= 100)
     - 0 pronoun-echo Q&A turns (`bileti` <-> `lufopi` inversion verified)
     - 100.0% pass rate on deterministic 2,000-record sample + all new-feature records
       through validator.py + audit_suite.py (grammar, roundtrip, plausibility,
       genderless, state_to_source)
  2. datasets/train_dpo.jsonl (3,000 preference pairs):
     - Exact 3,000 valid JSONL records (`prompt`, `chosen`, `rejected`, `meta.defect_type`)
     - >= 6 distinct `defect_type` categories, each with >= 150 pairs
     - 0 `chosen == rejected`, 0 `Beta 1.6`/`Beta 1.7` leaks
     - 100.0% of `chosen` on deterministic 600-pair stratified sample pass
       validate_utterance + check_plausibility + check_genderless
     - 100.0% of `rejected` in structural categories (`grammar_valency_error`,
       `speaker_name_mutation`, `hex_checksum_corrupt`, `english_codeswitch`) fail
       their corresponding objective non-circular check
  3. datasets/replay_en.jsonl (4,000 records):
     - Exact 4,000 valid JSONL records (`messages` + `meta`)
     - 0 exact duplicates, 0 `Beta 1.6`/`Beta 1.7` leaks
     - Covers English reasoning/epistemics AND multilingual (ES/FR/IT/JA/ZH)
       general instruction-following (>= 500 non-English)
  4. --self-test mode:
     - Verifies clean synthetic data passes all gates and planted defects fail
       their expected gates.

CLI:
  python3 tooling/self_tests/test_corpus_acceptance.py [--data-dir data] [--dict ...] [--report <path>]
  python3 tooling/self_tests/test_corpus_acceptance.py --self-test [--report <path>]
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
from pathlib import Path
from typing import Any

TESTS_DIR = Path(__file__).resolve().parent
REPO_ROOT = TESTS_DIR.parent.parent
VALIDATORS_DIR = REPO_ROOT / "evaluation"
DEFAULT_DATA_DIR = REPO_ROOT / "datasets"
DEFAULT_DICT_CSV = REPO_ROOT / "language" / "talezo_dictionary_v1_0_en.csv"

if str(VALIDATORS_DIR) not in sys.path:
    sys.path.insert(0, str(VALIDATORS_DIR))

import audit_suite  # type: ignore[import-not-found]
import validator  # type: ignore[import-not-found]

# Expected dataset scales & thresholds
EXPECTED_DICT_ROWS = 497
EXPECTED_SYNTH_COUNT = 35_000
EXPECTED_DPO_COUNT = 3_000
EXPECTED_REPLAY_COUNT = 4_000

MIN_MULTILINGUAL_TOTAL = 5_500
MIN_MULTILINGUAL_PER_LANG = 900
NON_EN_LANGS: tuple[str, ...] = ("ES", "FR", "IT", "JA", "ZH")

MIN_TALEZO_COUNT = 100
MIN_FEHUFU_COUNT = 100
MIN_GOWIBA_COMP_COUNT = 100
MIN_CONTEXTUAL_HANDLE_COUNT = 100
MIN_CODE_LITERAL_COUNT = 150
MIN_PHONETIC_ALPHA_COUNT = 100

SYNTH_SAMPLE_SIZE = 2_000
SYNTH_SAMPLE_SEED = 20261215

DPO_MIN_CATEGORIES = 6
DPO_MIN_PER_CATEGORY = 150
DPO_CHOSEN_SAMPLE_SIZE = 600
DPO_SAMPLE_SEED = 20261215
STRUCTURAL_DPO_CATEGORIES: tuple[str, ...] = (
    "grammar_valency_error",
    "speaker_name_mutation",
    "hex_checksum_corrupt",
    "english_codeswitch",
)

REPLAY_MIN_NON_EN = 500
REPLAY_MIN_EN = 500
REPLAY_MIN_REASONING_EPISTEMIC = 100

# Spec §4.17 contextual 2-syllable CVCV handles
CONTEXTUAL_HANDLES: frozenset[str] = frozenset({
    # Driving / Leading
    "movu", "vafu", "lavo", "fubo",
    # Adversarial / Red-Teaming / Challenging
    "hugu", "fuva", "lofi", "ragu", "bevu",
    # Exploring / Creating
    "gufu", "wicha", "sima", "yake",
    # Relational / Protective / Playful
    "zari", "shotu", "ruya", "reda", "shoso", "fomu",
})
ADVERSARIAL_HANDLES: frozenset[str] = frozenset({"hugu", "fuva"})

# Regex patterns
_BETA_LEAK_RE = re.compile(r"beta[\s_.-]*1[._][67]", re.IGNORECASE)
_JA_KANA_RE = re.compile(r"[\u3040-\u309f\u30a0-\u30ff]")
_JA_SCRIPT_RE = re.compile(r"[\u3040-\u309f\u30a0-\u30ff\u4e00-\u9fff]")
_CJK_RE = re.compile(r"[\u4e00-\u9fff]")
_PHONETIC_META_RE = re.compile(r"(phonetic|spell)", re.IGNORECASE)
_PHONETIC_NL_RE = re.compile(
    r"(?:\b(?:spell|spelled|spelling|phonetic|alphabet|letter|letters|nato|"
    r"deletre\w*|épeler|compitare|letra|lettre|lettera)\b|"
    r"綴|拼写|字母)",
    re.IGNORECASE,
)
_EN_REASONING_RE = re.compile(
    r"\b(epistemic|source|consistent|contradict\w*|memory|hearsay|inference|"
    r"arithmetic|budget|remain\w*|queue|stage\w*|verify|verified|active voice|"
    r"reason\w*|logical|calculate|sum|total)\b",
    re.IGNORECASE,
)
_CODE_BACKTICK_RE = re.compile(r"`[A-Za-z0-9._:/-]+`")
_SPEAKER_PREFIX_RE = re.compile(r"^([A-Za-z0-9_]+)\s*:\s*(.+)$")

# Heuristics for detecting untagged ES/FR/IT text in replay_en.jsonl
_LATIN_LANG_CUES: dict[str, re.Pattern[str]] = {
    "ES": re.compile(
        r"(?:[¿¡ñáéíóúü]|\b(?:el|la|los|las|una|unos|unas|para|con|por|como|"
        r"que|del|al|pero|sobre|entre|respuesta|escribe|explica|traduce)\b)",
        re.IGNORECASE,
    ),
    "FR": re.compile(
        r"(?:[àâçéèêëîïôùûüœ]|\b(?:le|la|les|des|une|dans|pour|avec|sur|est|"
        r"sont|nous|vous|cette|explique|écris|réponds|traduire)\b)",
        re.IGNORECASE,
    ),
    "IT": re.compile(
        r"(?:[àèéìíîòóùú]|\b(?:il|lo|la|gli|le|degli|delle|una|nel|nella|"
        r"per|con|che|sono|questa|spiega|scrivi|rispondi|traduci)\b)",
        re.IGNORECASE,
    ),
}

_COMMON_ENGLISH_STOPWORDS: frozenset[str] = frozenset({
    "the", "and", "that", "this", "with", "from", "have", "what", "when", "where",
    "which", "their", "there", "about", "would", "could", "should", "because",
    "hello", "world", "please", "thank", "thanks", "yes", "no", "not", "are",
    "was", "were", "been", "being", "will", "just", "very", "more", "most", "some",
    "is", "it", "you", "your", "my", "our", "they", "for", "check", "record",
    "message", "speaker", "listener", "task", "file", "error", "data",
})

_LANG_ALIAS: dict[str, str] = {
    "en": "EN", "english": "EN",
    "es": "ES", "spanish": "ES", "español": "ES", "espanol": "ES",
    "fr": "FR", "french": "FR", "français": "FR", "francais": "FR",
    "it": "IT", "italian": "IT", "italiano": "IT",
    "ja": "JA", "jp": "JA", "japanese": "JA", "日本語": "JA",
    "zh": "ZH", "cn": "ZH", "chinese": "ZH", "中文": "ZH",
}


def sha256_file(path: Path) -> str:
    """Return hex SHA-256 digest of a file."""
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _load_jsonl_strict(path: Path) -> tuple[list[dict[str, Any]], list[str], list[str]]:
    """Load a JSONL file strictly; returns (records, raw_lines, parse_errors)."""
    if not path.is_file():
        return [], [], [f"missing_file:{path}"]
    records: list[dict[str, Any]] = []
    raw_lines: list[str] = []
    errors: list[str] = []
    with path.open("r", encoding="utf-8") as handle:
        for lineno, raw in enumerate(handle, start=1):
            stripped = raw.rstrip("\r\n")
            if not stripped.strip():
                errors.append(f"blank_line:{lineno}")
                continue
            raw_lines.append(stripped)
            try:
                obj = json.loads(stripped)
            except json.JSONDecodeError as exc:
                errors.append(f"json_error:line_{lineno}:{exc}")
                continue
            if not isinstance(obj, dict):
                errors.append(f"non_object_json:line_{lineno}")
                continue
            records.append(obj)
    return records, raw_lines, errors


def _validate_messages_schema(messages: Any) -> tuple[bool, str, dict[str, str]]:
    """Validate chat `messages` list and return flattened role->content map."""
    if not isinstance(messages, list) or len(messages) < 2:
        return False, "messages_not_list_or_too_short", {}
    role_map: dict[str, str] = {}
    for idx, msg in enumerate(messages):
        if not isinstance(msg, dict):
            return False, f"message_{idx}_not_dict", {}
        role = msg.get("role")
        content = msg.get("content")
        if not isinstance(role, str) or not role.strip():
            return False, f"message_{idx}_bad_role", {}
        if not isinstance(content, str):
            return False, f"message_{idx}_content_not_str", {}
        role_map[role.strip()] = content
    if not role_map.get("user", "").strip():
        return False, "empty_or_missing_user_message", role_map
    if not role_map.get("assistant", "").strip():
        return False, "empty_or_missing_assistant_message", role_map
    return True, "ok", role_map


def _detect_lang_code(rec: dict[str, Any], nl_text: str) -> str:
    """Detect natural-language code (EN/ES/FR/IT/JA/ZH) from meta, prompt, and script."""
    meta = rec.get("meta") if isinstance(rec.get("meta"), dict) else {}
    kind = str(meta.get("kind", "")).strip().lower()

    for key in ("lang", "language", "nl_lang", "src_lang", "tgt_lang", "source_lang", "target_lang"):
        val = meta.get(key)
        if isinstance(val, str) and val.strip().lower() in _LANG_ALIAS:
            code = _LANG_ALIAS[val.strip().lower()]
            if code != "EN" or kind in ("en2con", "con2en", "replay_en"):
                return code

    # Parse kind patterns like es2con, con2es, replay_ja, ja_translate, etc.
    for code_lower, code_upper in (("es", "ES"), ("fr", "FR"), ("it", "IT"), ("ja", "JA"), ("zh", "ZH")):
        if (
            kind.startswith(f"{code_lower}2")
            or kind.endswith(f"2{code_lower}")
            or kind.endswith(f"_{code_lower}")
            or kind == code_lower
        ):
            return code_upper

    if kind in ("en2con", "con2en"):
        return "EN"

    # Check system prompt hint
    msgs = rec.get("messages")
    if isinstance(msgs, list):
        sys_txt = " ".join(
            str(m.get("content", "")) for m in msgs if isinstance(m, dict) and m.get("role") == "system"
        )
        if re.search(r"\b(Spanish|Español)\b", sys_txt, re.IGNORECASE):
            return "ES"
        if re.search(r"\b(French|Français)\b", sys_txt, re.IGNORECASE):
            return "FR"
        if re.search(r"\b(Italian|Italiano)\b", sys_txt, re.IGNORECASE):
            return "IT"
        if re.search(r"\bJapanese\b|日本語", sys_txt, re.IGNORECASE):
            return "JA"
        if re.search(r"\bChinese\b|中文", sys_txt, re.IGNORECASE):
            return "ZH"

    # Script fallback (for untagged multilingual records)
    if _JA_KANA_RE.search(nl_text):
        return "JA"
    if _CJK_RE.search(nl_text):
        return "ZH"

    # Latin script non-English heuristic only when tagged non-en or strong cues without English markers
    if kind.startswith("replay") and meta.get("lang") is None:
        scores = {lang: len(pat.findall(nl_text)) for lang, pat in _LATIN_LANG_CUES.items()}
        best_lang = max(scores, key=lambda k: scores[k])
        if scores[best_lang] >= 2:
            return best_lang

    return "EN"


def _extract_synth_sides(rec: dict[str, Any]) -> dict[str, Any]:
    """Extract Talezo utterance, NL text, dialogue prompt, and lang from a train_synthetic record."""
    meta = rec.get("meta") if isinstance(rec.get("meta"), dict) else {}
    kind = str(meta.get("kind", "")).strip()
    kind_low = kind.lower()
    msgs = {
        m.get("role", ""): m.get("content", "")
        for m in rec.get("messages", [])
        if isinstance(m, dict)
    }
    user_txt = str(msgs.get("user", "")).strip()
    asst_txt = str(msgs.get("assistant", "")).strip()

    is_from_con = kind_low.startswith("con2")
    is_dialogue = kind_low == "dialogue_turn" or ("Context:" in user_txt and "Memory:" in user_txt)

    if is_from_con:
        conlang_txt = user_txt
        nl_txt = "" if kind_low == "con2gloss" else asst_txt
    elif kind_low == "denoise" or is_dialogue:
        conlang_txt = asst_txt
        nl_txt = ""
    else:
        conlang_txt = asst_txt
        nl_txt = user_txt

    lang = _detect_lang_code(rec, nl_txt) if nl_txt else ""
    return {
        "kind": kind,
        "conlang": conlang_txt,
        "nl": nl_txt,
        "lang": lang,
        "is_dialogue": is_dialogue,
        "prompt": user_txt if is_dialogue else "",
        "scenario_allows_gender": bool(rec.get("scenario_allows_gender", False)),
    }


def _extract_dialogue_turns(user_prompt: str) -> tuple[str, list[tuple[str, str]]]:
    """Return (current_speaker, [(speaker, text), ...]) from a dialogue_turn prompt."""
    cur_speaker = ""
    turns: list[tuple[str, str]] = []
    in_dialogue = False
    for raw_line in user_prompt.splitlines():
        line = raw_line.strip()
        if line.startswith("Speaker:"):
            cur_speaker = line.split("|", 1)[0].split(":", 1)[1].strip()
        elif line == "Dialogue so far:":
            in_dialogue = True
        elif line.startswith("Glossary:"):
            break
        elif in_dialogue and line:
            m = _SPEAKER_PREFIX_RE.match(line)
            if m:
                turns.append((m.group(1).strip(), m.group(2).strip()))
    return cur_speaker, turns


def _non_quote_pronoun_roles(utterance: str, lexicon: dict[str, dict[str, str]]) -> set[tuple[str, str]] | None:
    """Return {(pronoun_root, role_ending)} outside `duhisha;` direct quotes."""
    res = validator.validate_utterance(utterance, lexicon)
    if not res["ok"]:
        return None
    out: set[tuple[str, str]] = set()
    in_quote = False
    for cl in res["clauses"]:
        if in_quote:
            continue
        for tok in cl["tokens"]:
            if tok["root"] in ("bileti", "lufopi") and tok["ending"]:
                out.add((tok["root"], tok["ending"]))
        if cl["marker"] == "duhisha":
            in_quote = True
    return out


def _check_qa_pair_inversion(
    q_utt: str,
    a_utt: str,
    lexicon: dict[str, dict[str, str]],
) -> str | None:
    """Verify bileti <-> lufopi inversion when answering a `ma.` question from another speaker."""
    if not q_utt.endswith(" ma."):
        return None
    if a_utt in validator.INTERJS:
        return None
    q_prons = _non_quote_pronoun_roles(q_utt, lexicon)
    a_prons = _non_quote_pronoun_roles(a_utt, lexicon)
    if not q_prons or a_prons is None:
        return None

    for root, role in sorted(q_prons):
        inv = "lufopi" if root == "bileti" else "bileti"
        if (inv, role) not in a_prons:
            return f"missing_inverted_pronoun:{root}{role}->expected_{inv}{role}"
        if (root, role) in a_prons and (inv, role) not in q_prons:
            return f"pronoun_echo:{root}{role}_repeated_in_answer"
    return None


def _validate_utterance_all_invariants(
    utt: str,
    lexicon: dict[str, dict[str, str]],
    *,
    english_text: str | None = None,
    dialogue_prompt: str = "",
    scenario_allows_gender: bool = False,
) -> tuple[bool, list[str], dict[str, Any] | None]:
    """Run all validators invariants on one Talezo utterance (or multi-sentence turn)."""
    units = audit_suite.split_turn_text_to_utterances(utt)
    if not units:
        return False, ["empty_utterance"], None

    failures: list[str] = []
    last_vres: dict[str, Any] | None = None
    for unit in units:
        vres = validator.validate_utterance(unit, lexicon)
        last_vres = vres
        if not vres["ok"]:
            failures.append(f"grammar:{vres['reason']}")
        rt = audit_suite.check_roundtrip(unit, lexicon)
        if not rt["ok"]:
            failures.append(f"roundtrip:{rt['reason']}")
        pl = audit_suite.check_plausibility(unit, lexicon)
        if not pl["ok"]:
            failures.append(f"plausibility:{pl['reason']}")
        gl = audit_suite.check_genderless(
            unit,
            lexicon,
            english_text=english_text,
            scenario_allows_gender=scenario_allows_gender,
        )
        if not gl["ok"]:
            failures.append(f"genderless:{gl['reason']}")

    if dialogue_prompt:
        state = audit_suite.parse_dialogue_state_from_prompt(dialogue_prompt)
        st = audit_suite.check_state_to_source(state, utt, lexicon)
        if not st["ok"]:
            failures.append(f"state_to_source:{st['reason']}")

    return len(failures) == 0, failures, last_vres


def _detect_v1_features_in_utterance(
    utt: str,
    meta: dict[str, Any],
    nl_text: str,
    lexicon: dict[str, dict[str, str]],
    pa_roots: set[str],
) -> dict[str, Any]:
    """Inspect a valid Talezo utterance for Talezo v1.0 additions."""
    feats: dict[str, Any] = {
        "talezo": False,
        "fehufu": False,
        "gowiba_comp_kind": None,  # hogawa | pichowi | loshadi | tunopo
        "contextual_handles": set(),
        "adversarial_handles": set(),
        "code_literal": False,
        "phonetic_alphabet": False,
    }
    units = audit_suite.split_turn_text_to_utterances(utt)
    toks: list[dict[str, Any]] = []
    for unit in units:
        vres = validator.validate_utterance(unit, lexicon)
        if not vres["ok"]:
            return feats
        for cl in vres["clauses"]:
            toks.extend(cl["tokens"])

    roots = [t["root"] for t in toks]
    rset = set(roots)
    feats["talezo"] = "talezo" in rset
    feats["fehufu"] = "fehufu" in rset
    feats["code_literal"] = any(t["class"] == "CODE" for t in toks)

    for i in range(len(toks) - 1):
        t0, t1 = toks[i], toks[i + 1]
        if t0["root"] == "gowiba" and t0["comma"] and t1["root"] in ("hogawa", "pichowi", "loshadi"):
            feats["gowiba_comp_kind"] = t1["root"]
            break
        if t0["root"] == "tunopo" and t1["root"] == "gowiba":
            feats["gowiba_comp_kind"] = "tunopo"
            break

    for t in toks:
        if t["class"] == "NAME":
            rt = t["root"]
            if rt in CONTEXTUAL_HANDLES:
                feats["contextual_handles"].add(rt)
            if rt in ADVERSARIAL_HANDLES:
                feats["adversarial_handles"].add(rt)

    pa_in_utt = [rt for rt in roots if rt in pa_roots]
    if pa_in_utt:
        meta_str = " ".join(
            str(meta.get(k, "")) for k in ("construction", "feature", "sub_kind", "topic", "mode")
        )
        has_pa_pair = any(
            toks[i]["comma"] and toks[i]["root"] in pa_roots and toks[i + 1]["root"] in pa_roots
            for i in range(len(toks) - 1)
        )
        if _PHONETIC_META_RE.search(meta_str) or (nl_text and _PHONETIC_NL_RE.search(nl_text)) or has_pa_pair:
            feats["phonetic_alphabet"] = True

    return feats


def _levenshtein_is_one(a: str, b: str) -> bool:
    if a == b:
        return False
    la, lb = len(a), len(b)
    if abs(la - lb) > 1:
        return False
    if la == lb:
        return sum(1 for ca, cb in zip(a, b) if ca != cb) == 1
    if la > lb:
        a, b = b, a
        la, lb = lb, la
    i = j = 0
    diff = False
    while i < la and j < lb:
        if a[i] == b[j]:
            i += 1
            j += 1
        elif diff:
            return False
        else:
            diff = True
            j += 1
    return True


def _extract_declared_names(
    prompt: Any,
    chosen: str,
    lexicon: dict[str, dict[str, str]],
) -> set[str]:
    """Collect 2-syllable participant names declared in DPO prompt and chosen response."""
    names: set[str] = set()
    if isinstance(prompt, list):
        for msg in prompt:
            if not isinstance(msg, dict):
                continue
            content = str(msg.get("content", ""))
            for line in content.splitlines():
                s = line.strip()
                if s.startswith("Speaker:"):
                    for seg in s.split("|"):
                        if ":" in seg:
                            cand = seg.split(":", 1)[1].strip().lower()
                            if validator.is_valid_name(cand, lexicon):
                                names.add(cand)
                elif ":" in s and not s.startswith(("Context:", "Memory:", "Told:", "Background:", "Inferred:")):
                    sp = s.split(":", 1)[0].strip().lower()
                    if validator.is_valid_name(sp, lexicon):
                        names.add(sp)
            for w in re.findall(r"[a-z]+", content.lower()):
                if len(w) > 2 and w[-2:] in validator.ROLES and validator.is_valid_name(w[:-2], lexicon):
                    names.add(w[:-2])
    cres = validator.validate_utterance(chosen, lexicon)
    if cres["ok"]:
        for cl in cres["clauses"]:
            for tok in cl["tokens"]:
                if tok["class"] == "NAME":
                    names.add(tok["root"].lower())
    return names


def _check_structural_rejected_failure(
    defect_type: str,
    prompt: Any,
    chosen: str,
    rejected: str,
    lexicon: dict[str, dict[str, str]],
) -> tuple[bool, str]:
    """Objective, non-circular check that a structural DPO `rejected` actually exhibits a defect."""
    rv = validator.validate_utterance(rejected, lexicon)
    rp = audit_suite.check_plausibility(rejected, lexicon)

    if defect_type == "grammar_valency_error":
        if not rv["ok"] or not rp["ok"]:
            return True, f"grammar={rv['ok']}/plaus={rp['ok']}"
        return False, "rejected_passed_both_grammar_and_plausibility"

    if defect_type == "hex_checksum_corrupt":
        if not rv["ok"]:
            return True, f"validator_rejected:{rv['reason']}"
        cv = validator.validate_utterance(chosen, lexicon)
        if cv["ok"] and "hex_checked" in cv["constructions"] and "hex_checked" not in rv["constructions"]:
            return True, "hex_checked_stripped_from_chosen"
        return False, "rejected_passed_hex_checksum_validation"

    if defect_type == "english_codeswitch":
        if not rv["ok"]:
            return True, f"validator_rejected:{rv['reason']}"
        stripped = _CODE_BACKTICK_RE.sub(" ", rejected)
        leaks = [
            w for w in re.findall(r"[A-Za-z]+", stripped)
            if w.lower() in _COMMON_ENGLISH_STOPWORDS and w.lower() not in lexicon
        ]
        if leaks:
            return True, f"english_leak_tokens:{leaks[:3]}"
        return False, "rejected_passed_validator_with_no_english_leak"

    if defect_type == "speaker_name_mutation":
        if not rv["ok"]:
            return True, f"validator_rejected:{rv['reason']}"
        declared = _extract_declared_names(prompt, chosen, lexicon)
        rej_names = {
            tok["root"].lower()
            for cl in rv["clauses"]
            for tok in cl["tokens"]
            if tok["class"] == "NAME"
        }
        if not rej_names:
            # Check if a 2-syllable name in rejected had non-name morphology or dropped
            if declared:
                return True, "declared_name_missing_or_corrupted"
            return False, "no_name_tokens_found"
        for rn in sorted(rej_names):
            if rn not in declared:
                for dn in sorted(declared):
                    if _levenshtein_is_one(rn, dn):
                        return True, f"edit_distance_1_mutation:{dn}->{rn}"
                return True, f"undeclared_mutated_name:{rn}"
        return False, "rejected_kept_only_declared_names"

    return True, "non_structural_category"


# ---------------------------------------------------------------------------
# Suite Runners
# ---------------------------------------------------------------------------

def check_dictionary(dict_path: Path) -> tuple[dict[str, Any], dict[str, dict[str, str]]]:
    """Verify the Talezo v1.0 dictionary CSV (497 rows + required D69/D71/D73/D75 roots)."""
    if not dict_path.is_file():
        return {"name": "dictionary_v1_0", "ok": False, "error": f"missing_file:{dict_path}"}, {}
    lex = validator.load_lexicon(dict_path)
    missing_pa = [v for v in validator.PHONETIC_ALPHABET_26.values() if v not in lex]
    missing_hex = [v for v in validator.HEX_DIGITS_16 if v not in lex]
    ok = (
        len(lex) == EXPECTED_DICT_ROWS
        and "talezo" in lex
        and "fehufu" in lex
        and not missing_pa
        and not missing_hex
    )
    return {
        "name": "dictionary_v1_0",
        "ok": ok,
        "row_count": len(lex),
        "expected_rows": EXPECTED_DICT_ROWS,
        "has_talezo": "talezo" in lex,
        "has_fehufu": "fehufu" in lex,
        "missing_phonetic_26": missing_pa,
        "missing_hex_16": missing_hex,
    }, lex


def check_train_synthetic(
    path: Path,
    lexicon: dict[str, dict[str, str]],
) -> list[dict[str, Any]]:
    """Run all acceptance checks on datasets/train_synthetic.jsonl."""
    checks: list[dict[str, Any]] = []
    recs, raw_lines, parse_errs = _load_jsonl_strict(path)

    schema_errs: list[str] = list(parse_errs[:10])
    beta_hits: list[int] = []
    sides_cache: list[dict[str, Any]] = []

    for idx, (rec, raw) in enumerate(zip(recs, raw_lines)):
        if _BETA_LEAK_RE.search(raw):
            if len(beta_hits) < 10:
                beta_hits.append(idx)
        ok_msg, msg_err, _ = _validate_messages_schema(rec.get("messages"))
        if not ok_msg and len(schema_errs) < 10:
            schema_errs.append(f"rec_{idx}:{msg_err}")
        if not isinstance(rec.get("meta"), dict) and len(schema_errs) < 10:
            schema_errs.append(f"rec_{idx}:meta_not_dict")
        sides_cache.append(_extract_synth_sides(rec))

    count_schema_ok = (
        not parse_errs
        and len(recs) == EXPECTED_SYNTH_COUNT
        and not schema_errs
    )
    checks.append({
        "name": "synth_record_count_and_schema",
        "ok": count_schema_ok,
        "count": len(recs),
        "expected": EXPECTED_SYNTH_COUNT,
        "parse_error_count": len(parse_errs),
        "schema_error_samples": schema_errs[:5],
    })
    checks.append({
        "name": "synth_zero_beta_leak",
        "ok": len(beta_hits) == 0,
        "leak_count": len(beta_hits),
        "sample_indices": beta_hits[:5],
    })

    # Multilingual checks
    ml_counts: collections.Counter[str] = collections.Counter()
    ja_total = 0
    ja_script_ok = 0
    ja_kana_ok = 0
    zh_total = 0
    zh_cjk_ok = 0
    zh_no_kana_ok = 0
    ml_invalid_con: list[str] = []

    for idx, (rec, sides) in enumerate(zip(recs, sides_cache)):
        lang = sides["lang"]
        if lang in NON_EN_LANGS and sides["nl"]:
            ml_counts[lang] += 1
            nl_txt = sides["nl"]
            if lang == "JA":
                ja_total += 1
                if _JA_SCRIPT_RE.search(nl_txt):
                    ja_script_ok += 1
                if _JA_KANA_RE.search(nl_txt):
                    ja_kana_ok += 1
            elif lang == "ZH":
                zh_total += 1
                if _CJK_RE.search(nl_txt):
                    zh_cjk_ok += 1
                if not _JA_KANA_RE.search(nl_txt):
                    zh_no_kana_ok += 1
            # Verify Talezo side of multilingual pair is valid grammar
            units = audit_suite.split_turn_text_to_utterances(sides["conlang"])
            if not units or any(not validator.validate_utterance(u, lexicon)["ok"] for u in units):
                if len(ml_invalid_con) < 10:
                    ml_invalid_con.append(f"rec_{idx}({lang}):{sides['conlang'][:80]}")

    ml_total = sum(ml_counts.values())
    lang_floors_ok = all(ml_counts[lg] >= MIN_MULTILINGUAL_PER_LANG for lg in NON_EN_LANGS)
    ja_ok = ja_total > 0 and ja_script_ok == ja_total and (ja_kana_ok / ja_total) >= 0.95
    zh_ok = zh_total > 0 and zh_cjk_ok == zh_total and zh_no_kana_ok == zh_total
    checks.append({
        "name": "synth_multilingual_pairs",
        "ok": (
            ml_total >= MIN_MULTILINGUAL_TOTAL
            and lang_floors_ok
            and ja_ok
            and zh_ok
            and len(ml_invalid_con) == 0
        ),
        "total_non_en": ml_total,
        "min_total": MIN_MULTILINGUAL_TOTAL,
        "by_lang": {lg: ml_counts[lg] for lg in NON_EN_LANGS},
        "min_per_lang": MIN_MULTILINGUAL_PER_LANG,
        "ja_script_ok": f"{ja_script_ok}/{ja_total}",
        "ja_kana_ok": f"{ja_kana_ok}/{ja_total}",
        "zh_cjk_ok": f"{zh_cjk_ok}/{zh_total}",
        "zh_no_kana_ok": f"{zh_no_kana_ok}/{zh_total}",
        "invalid_conlang_samples": ml_invalid_con[:5],
    })

    # Pronoun-echo Q&A inversion check
    qa_checked = 0
    echo_failures: list[str] = []
    for idx, sides in enumerate(sides_cache):
        if not sides["is_dialogue"]:
            continue
        cur_sp, turns = _extract_dialogue_turns(sides["prompt"])
        if turns:
            q_sp, q_txt = turns[-1]
            if q_txt.endswith(" ma.") and q_sp != cur_sp:
                q_prons = _non_quote_pronoun_roles(q_txt, lexicon)
                if q_prons:
                    qa_checked += 1
                    err = _check_qa_pair_inversion(q_txt, sides["conlang"], lexicon)
                    if err and len(echo_failures) < 10:
                        echo_failures.append(f"rec_{idx}_final:{err}")
        for ti in range(len(turns) - 1):
            q_sp, q_txt = turns[ti]
            a_sp, a_txt = turns[ti + 1]
            if q_txt.endswith(" ma.") and q_sp != a_sp:
                q_prons = _non_quote_pronoun_roles(q_txt, lexicon)
                if q_prons:
                    qa_checked += 1
                    err = _check_qa_pair_inversion(q_txt, a_txt, lexicon)
                    if err and len(echo_failures) < 10:
                        echo_failures.append(f"rec_{idx}_turn_{ti}:{err}")

    checks.append({
        "name": "synth_zero_pronoun_echo",
        "ok": qa_checked > 0 and len(echo_failures) == 0,
        "qa_turns_checked": qa_checked,
        "echo_violation_count": len(echo_failures),
        "failure_samples": echo_failures[:5],
    })

    # v1.0 feature discovery + full validation on deterministic 2,000-record sample + all new-feature records
    pa_roots = set(validator.PHONETIC_ALPHABET_26.values())
    sample_indices: set[int] = set()
    if recs:
        rng = random.Random(SYNTH_SAMPLE_SEED)
        sample_indices = set(rng.sample(range(len(recs)), min(SYNTH_SAMPLE_SIZE, len(recs))))

    feat_counts: collections.Counter[str] = collections.Counter()
    gowiba_subcounts: collections.Counter[str] = collections.Counter()
    adv_handle_counts: collections.Counter[str] = collections.Counter()
    new_feature_indices: set[int] = set()

    sample_checked = 0
    sample_failures: list[str] = []
    new_feat_checked = 0
    new_feat_failures: list[str] = []

    for idx, (rec, sides) in enumerate(zip(recs, sides_cache)):
        meta = rec.get("meta") if isinstance(rec.get("meta"), dict) else {}
        con = sides["conlang"]
        feats = _detect_v1_features_in_utterance(con, meta, sides["nl"], lexicon, pa_roots)
        is_new_feat = (
            feats["talezo"]
            or feats["fehufu"]
            or feats["gowiba_comp_kind"] is not None
            or bool(feats["contextual_handles"])
            or feats["code_literal"]
            or feats["phonetic_alphabet"]
        )
        in_sample = idx in sample_indices
        if not in_sample and not is_new_feat:
            continue

        eng_txt = sides["nl"] if sides["lang"] == "EN" else None
        ok_inv, inv_errs, _ = _validate_utterance_all_invariants(
            con,
            lexicon,
            english_text=eng_txt,
            dialogue_prompt=sides["prompt"] if sides["is_dialogue"] else "",
            scenario_allows_gender=sides["scenario_allows_gender"],
        )

        if in_sample:
            sample_checked += 1
            if not ok_inv and len(sample_failures) < 10:
                sample_failures.append(f"rec_{idx}:{inv_errs}")

        if is_new_feat:
            new_feature_indices.add(idx)
            new_feat_checked += 1
            if not ok_inv:
                if len(new_feat_failures) < 10:
                    new_feat_failures.append(f"rec_{idx}:{inv_errs}")
            else:
                if feats["talezo"]:
                    feat_counts["talezo"] += 1
                if feats["fehufu"]:
                    feat_counts["fehufu"] += 1
                if feats["gowiba_comp_kind"] is not None:
                    feat_counts["gowiba_comp"] += 1
                    gowiba_subcounts[feats["gowiba_comp_kind"]] += 1
                if feats["contextual_handles"]:
                    feat_counts["contextual_handles"] += 1
                    for h in feats["adversarial_handles"]:
                        adv_handle_counts[h] += 1
                if feats["code_literal"]:
                    feat_counts["code_literal"] += 1
                if feats["phonetic_alphabet"]:
                    feat_counts["phonetic_alphabet"] += 1

    v1_cov_ok = (
        feat_counts["talezo"] >= MIN_TALEZO_COUNT
        and feat_counts["fehufu"] >= MIN_FEHUFU_COUNT
        and feat_counts["gowiba_comp"] >= MIN_GOWIBA_COMP_COUNT
        and gowiba_subcounts["hogawa"] > 0
        and gowiba_subcounts["pichowi"] > 0
        and feat_counts["contextual_handles"] >= MIN_CONTEXTUAL_HANDLE_COUNT
        and adv_handle_counts["hugu"] > 0
        and adv_handle_counts["fuva"] > 0
        and feat_counts["code_literal"] >= MIN_CODE_LITERAL_COUNT
        and feat_counts["phonetic_alphabet"] >= MIN_PHONETIC_ALPHA_COUNT
    )
    checks.append({
        "name": "synth_v1_feature_coverage",
        "ok": v1_cov_ok,
        "counts": {
            "talezo": feat_counts["talezo"],
            "fehufu": feat_counts["fehufu"],
            "gowiba_comp": feat_counts["gowiba_comp"],
            "gowiba_breakdown": dict(gowiba_subcounts),
            "contextual_handles": feat_counts["contextual_handles"],
            "adversarial_handles": dict(adv_handle_counts),
            "inline_backtick_code": feat_counts["code_literal"],
            "phonetic_alphabet_26": feat_counts["phonetic_alphabet"],
        },
        "thresholds": {
            "talezo": MIN_TALEZO_COUNT,
            "fehufu": MIN_FEHUFU_COUNT,
            "gowiba_comp": MIN_GOWIBA_COMP_COUNT,
            "contextual_handles": MIN_CONTEXTUAL_HANDLE_COUNT,
            "inline_backtick_code": MIN_CODE_LITERAL_COUNT,
            "phonetic_alphabet_26": MIN_PHONETIC_ALPHA_COUNT,
        },
    })
    checks.append({
        "name": "synth_audit_sample_and_features_100pct",
        "ok": (
            sample_checked == min(SYNTH_SAMPLE_SIZE, len(recs))
            and sample_checked > 0
            and len(sample_failures) == 0
            and new_feat_checked > 0
            and len(new_feat_failures) == 0
        ),
        "sample_checked": sample_checked,
        "sample_failures": len(sample_failures),
        "sample_failure_examples": sample_failures[:5],
        "new_feature_checked": new_feat_checked,
        "new_feature_failures": len(new_feat_failures),
        "new_feature_failure_examples": new_feat_failures[:5],
    })
    return checks


def check_train_dpo(
    path: Path,
    lexicon: dict[str, dict[str, str]],
) -> list[dict[str, Any]]:
    """Run all acceptance checks on datasets/train_dpo.jsonl."""
    checks: list[dict[str, Any]] = []
    recs, raw_lines, parse_errs = _load_jsonl_strict(path)

    schema_errs: list[str] = list(parse_errs[:10])
    eq_indices: list[int] = []
    beta_hits: list[int] = []
    defect_indices: dict[str, list[int]] = collections.defaultdict(list)

    for idx, (rec, raw) in enumerate(zip(recs, raw_lines)):
        if _BETA_LEAK_RE.search(raw) and len(beta_hits) < 10:
            beta_hits.append(idx)

        prompt = rec.get("prompt")
        chosen = rec.get("chosen")
        rejected = rec.get("rejected")
        meta = rec.get("meta")

        ok_prompt = isinstance(prompt, list) and len(prompt) >= 1 and all(
            isinstance(m, dict)
            and isinstance(m.get("role"), str)
            and bool(m["role"].strip())
            and isinstance(m.get("content"), str)
            for m in prompt
        ) and any(m.get("role") == "user" and str(m.get("content", "")).strip() for m in prompt)

        ok_chosen = isinstance(chosen, str) and bool(chosen.strip())
        ok_rejected = isinstance(rejected, str) and bool(rejected.strip())
        ok_meta = isinstance(meta, dict) and isinstance(meta.get("defect_type"), str) and bool(meta["defect_type"].strip())

        if not (ok_prompt and ok_chosen and ok_rejected and ok_meta) and len(schema_errs) < 10:
            schema_errs.append(f"rec_{idx}:bad_dpo_schema")

        if ok_chosen and ok_rejected:
            if chosen == rejected or chosen.strip() == rejected.strip():
                if len(eq_indices) < 10:
                    eq_indices.append(idx)

        if ok_meta:
            defect_indices[meta["defect_type"].strip()].append(idx)

    checks.append({
        "name": "dpo_record_count_and_schema",
        "ok": not parse_errs and len(recs) == EXPECTED_DPO_COUNT and not schema_errs,
        "count": len(recs),
        "expected": EXPECTED_DPO_COUNT,
        "parse_error_count": len(parse_errs),
        "schema_error_samples": schema_errs[:5],
    })

    cat_counts = {k: len(v) for k, v in sorted(defect_indices.items())}
    cats_ok = (
        len(cat_counts) >= DPO_MIN_CATEGORIES
        and all(cnt >= DPO_MIN_PER_CATEGORY for cnt in cat_counts.values())
    )
    checks.append({
        "name": "dpo_defect_categories",
        "ok": cats_ok,
        "distinct_categories": len(cat_counts),
        "min_categories": DPO_MIN_CATEGORIES,
        "min_per_category": DPO_MIN_PER_CATEGORY,
        "category_counts": cat_counts,
    })

    checks.append({
        "name": "dpo_chosen_ne_rejected_and_zero_beta",
        "ok": len(eq_indices) == 0 and len(beta_hits) == 0,
        "chosen_eq_rejected_count": len(eq_indices),
        "beta_leak_count": len(beta_hits),
        "eq_sample_indices": eq_indices[:5],
        "beta_sample_indices": beta_hits[:5],
    })

    # Deterministic 600-pair stratified sample across all categories for `chosen` validation
    chosen_sample_indices: list[int] = []
    if recs and defect_indices:
        rng = random.Random(DPO_SAMPLE_SEED)
        cats = sorted(defect_indices.keys())
        target = min(DPO_CHOSEN_SAMPLE_SIZE, len(recs))
        per_cat_base = max(1, target // len(cats))
        remaining_pool: list[int] = []
        for cat in cats:
            c_idx = defect_indices[cat]
            take = min(per_cat_base, len(c_idx))
            # Include index 0 of each category deterministically + deterministic random remainder
            picked = [c_idx[0]] if take >= 1 else []
            if take > 1:
                picked.extend(rng.sample(c_idx[1:], take - 1))
            chosen_sample_indices.extend(picked)
            picked_set = set(picked)
            remaining_pool.extend(i for i in c_idx if i not in picked_set)
        if len(chosen_sample_indices) < target and remaining_pool:
            need = min(target - len(chosen_sample_indices), len(remaining_pool))
            chosen_sample_indices.extend(rng.sample(remaining_pool, need))
        chosen_sample_indices = chosen_sample_indices[:target]

    chosen_failures: list[str] = []
    for idx in chosen_sample_indices:
        chosen_txt = str(recs[idx].get("chosen", "")).strip()
        units = audit_suite.split_turn_text_to_utterances(chosen_txt)
        if not units:
            chosen_failures.append(f"rec_{idx}:empty_chosen")
            continue
        for unit in units:
            vr = validator.validate_utterance(unit, lexicon)
            pl = audit_suite.check_plausibility(unit, lexicon)
            gl = audit_suite.check_genderless(unit, lexicon)
            if not (vr["ok"] and pl["ok"] and gl["ok"]):
                if len(chosen_failures) < 10:
                    chosen_failures.append(
                        f"rec_{idx}:v={vr['reason']}|p={pl['reason']}|g={gl['reason']}"
                    )
                break

    checks.append({
        "name": "dpo_chosen_100pct_valid_sample",
        "ok": len(chosen_sample_indices) == min(DPO_CHOSEN_SAMPLE_SIZE, len(recs)) and len(chosen_sample_indices) > 0 and len(chosen_failures) == 0,
        "sampled_count": len(chosen_sample_indices),
        "failure_count": len(chosen_failures),
        "failure_samples": chosen_failures[:5],
    })

    # 100.0% of `rejected` in structural categories fail their objective check
    struct_tested: dict[str, int] = {}
    struct_passed_badly: list[str] = []
    for cat in STRUCTURAL_DPO_CATEGORIES:
        idxs = defect_indices.get(cat, [])
        if not idxs:
            continue
        struct_tested[cat] = len(idxs)
        for idx in idxs:
            rec = recs[idx]
            failed_obj, detail = _check_structural_rejected_failure(
                cat,
                rec.get("prompt"),
                str(rec.get("chosen", "")).strip(),
                str(rec.get("rejected", "")).strip(),
                lexicon,
            )
            if not failed_obj and len(struct_passed_badly) < 10:
                struct_passed_badly.append(f"rec_{idx}({cat}):{detail}")

    checks.append({
        "name": "dpo_structural_rejected_fail_100pct",
        "ok": len(struct_tested) > 0 and len(struct_passed_badly) == 0,
        "structural_categories_tested": struct_tested,
        "unexpected_pass_count": len(struct_passed_badly),
        "unexpected_pass_samples": struct_passed_badly[:5],
    })
    return checks


def check_replay_en(path: Path) -> list[dict[str, Any]]:
    """Run all acceptance checks on datasets/replay_en.jsonl."""
    checks: list[dict[str, Any]] = []
    recs, raw_lines, parse_errs = _load_jsonl_strict(path)

    schema_errs: list[str] = list(parse_errs[:10])
    beta_hits: list[int] = []
    seen_msgs: set[tuple[tuple[str, str], ...]] = set()
    seen_ua: set[tuple[str, str]] = set()
    dup_indices: list[int] = []

    lang_counts: collections.Counter[str] = collections.Counter()
    en_reasoning_count = 0
    ja_total = 0
    ja_script_ok = 0
    zh_total = 0
    zh_cjk_ok = 0
    zh_no_kana_ok = 0

    for idx, (rec, raw) in enumerate(zip(recs, raw_lines)):
        if _BETA_LEAK_RE.search(raw) and len(beta_hits) < 10:
            beta_hits.append(idx)

        ok_msg, msg_err, role_map = _validate_messages_schema(rec.get("messages"))
        if not ok_msg and len(schema_errs) < 10:
            schema_errs.append(f"rec_{idx}:{msg_err}")
        if not isinstance(rec.get("meta"), dict) and len(schema_errs) < 10:
            schema_errs.append(f"rec_{idx}:meta_not_dict")

        if ok_msg:
            msg_key = tuple(
                (str(m.get("role", "")), str(m.get("content", "")))
                for m in rec["messages"]
            )
            ua_key = (role_map["user"], role_map["assistant"])
            if msg_key in seen_msgs or ua_key in seen_ua:
                if len(dup_indices) < 10:
                    dup_indices.append(idx)
            seen_msgs.add(msg_key)
            seen_ua.add(ua_key)

            combined = f"{role_map.get('system', '')}\n{role_map['user']}\n{role_map['assistant']}"
            lang = _detect_lang_code(rec, f"{role_map['user']}\n{role_map['assistant']}")
            lang_counts[lang] += 1
            if lang == "EN" and _EN_REASONING_RE.search(combined):
                en_reasoning_count += 1
            elif lang == "JA":
                ja_total += 1
                if _JA_SCRIPT_RE.search(f"{role_map['user']} {role_map['assistant']}"):
                    ja_script_ok += 1
            elif lang == "ZH":
                zh_total += 1
                txt = f"{role_map['user']} {role_map['assistant']}"
                if _CJK_RE.search(txt):
                    zh_cjk_ok += 1
                if not _JA_KANA_RE.search(txt):
                    zh_no_kana_ok += 1

    non_en_total = sum(lang_counts[lg] for lg in NON_EN_LANGS)
    all_5_present = all(lang_counts[lg] > 0 for lg in NON_EN_LANGS)
    ja_ok = ja_total == 0 or ja_script_ok == ja_total
    zh_ok = zh_total == 0 or (zh_cjk_ok == zh_total and zh_no_kana_ok == zh_total)

    checks.append({
        "name": "replay_record_count_and_schema",
        "ok": not parse_errs and len(recs) == EXPECTED_REPLAY_COUNT and not schema_errs,
        "count": len(recs),
        "expected": EXPECTED_REPLAY_COUNT,
        "parse_error_count": len(parse_errs),
        "schema_error_samples": schema_errs[:5],
    })
    checks.append({
        "name": "replay_zero_duplicates_and_zero_beta",
        "ok": len(dup_indices) == 0 and len(beta_hits) == 0,
        "duplicate_count": len(dup_indices),
        "beta_leak_count": len(beta_hits),
        "dup_sample_indices": dup_indices[:5],
        "beta_sample_indices": beta_hits[:5],
    })
    checks.append({
        "name": "replay_english_and_multilingual_coverage",
        "ok": (
            lang_counts["EN"] >= REPLAY_MIN_EN
            and en_reasoning_count >= REPLAY_MIN_REASONING_EPISTEMIC
            and non_en_total >= REPLAY_MIN_NON_EN
            and all_5_present
            and ja_ok
            and zh_ok
        ),
        "en_count": lang_counts["EN"],
        "en_reasoning_epistemic_count": en_reasoning_count,
        "non_en_total": non_en_total,
        "min_non_en": REPLAY_MIN_NON_EN,
        "by_lang": {lg: lang_counts[lg] for lg in ("EN",) + NON_EN_LANGS},
        "ja_script_ok": f"{ja_script_ok}/{ja_total}",
        "zh_cjk_ok": f"{zh_cjk_ok}/{zh_total}",
    })
    return checks


def run_acceptance_suite(data_dir: Path, dict_path: Path) -> dict[str, Any]:
    """Run all Talezo v1.0 data upgrade acceptance checks against `data_dir`."""
    dict_check, lexicon = check_dictionary(dict_path)
    checks: list[dict[str, Any]] = [dict_check]
    if lexicon:
        checks.extend(check_train_synthetic(data_dir / "train_synthetic.jsonl", lexicon))
        checks.extend(check_train_dpo(data_dir / "train_dpo.jsonl", lexicon))
        checks.extend(check_replay_en(data_dir / "replay_en.jsonl"))
    passed = all(c["ok"] for c in checks)
    return {
        "suite": "talezo_v1_0_data_upgrade",
        "data_dir": str(data_dir),
        "dict_path": str(dict_path),
        "passed": passed,
        "checks": checks,
    }


# ---------------------------------------------------------------------------
# Self-Test (Clean Synthetic Baseline + Planted-Defect Mutations)
# ---------------------------------------------------------------------------

def _build_clean_synthetic_lines() -> tuple[list[str], list[str], list[str]]:
    """Build exact-scale synthetic clean lines (35k synth, 3k DPO, 4k replay)."""
    hex_roots = validator.HEX_DIGITS_16
    dec_roots = hex_roots[:10]  # M NUMERAL roots (0..9) for modifier agreement before head nouns
    pa_items = sorted(validator.PHONETIC_ALPHABET_26.items())

    # Helper to make unique valid Talezo utterances via distinct numerals
    def _synth_record(user: str, asst: str, kind: str, **meta_extra: Any) -> str:
        meta: dict[str, Any] = {"kind": kind, **meta_extra}
        return json.dumps({
            "messages": [
                {"role": "system", "content": "Talezo v1.0 synthetic training turn."},
                {"role": "user", "content": user},
                {"role": "assistant", "content": asst},
            ],
            "meta": meta,
        }, ensure_ascii=False)

    synth_lines: list[str] = []

    # 1. Multilingual pairs: 1,150 per language * 5 = 5,750 (>= 5,500, >= 900 each)
    nl_templates: dict[str, str] = {
        "ES": "Aprendemos talezo con código #{i}.",
        "FR": "Nous apprenons le talezo avec le code #{i}.",
        "IT": "Impariamo il talezo con il codice #{i}.",
        "JA": "私たちはタレゾ語を学び、コード番号{i}を確認します。",
        "ZH": "我们学习塔莱佐语并检查编号{i}的记录。",
    }
    for lang in NON_EN_LANGS:
        for i in range(1150):
            h0, h1 = dec_roots[i % 10], dec_roots[(i // 10) % 10]
            utt = f"lebehega {h0}pa {h1}pa talezopa repodiko ka."
            nl = nl_templates[lang].format(i=i)
            if i % 2 == 0:
                synth_lines.append(_synth_record(nl, utt, f"{lang.lower()}2con", lang=lang))
            else:
                synth_lines.append(_synth_record(utt, nl, f"con2{lang.lower()}", lang=lang))

    # 2. `talezo` (150 records)
    for i in range(150):
        h0, h1 = dec_roots[i % 10], dec_roots[(i // 10) % 10]
        utt = f"lebehega {h0}pa {h1}pa talezopa lohoshako ka."
        synth_lines.append(_synth_record(f"We speak Talezo #{i}.", utt, "en2con", construction="talezo"))

    # 3. `fehufu` (150 records)
    for i in range(150):
        h0, h1 = dec_roots[i % 10], dec_roots[(i // 10) % 10]
        utt = f"biletiga lufopipa fehufupa {h0}de {h1}de zusonode laruyoko ka."
        synth_lines.append(_synth_record(f"I keep your fehufu in memory #{i}.", utt, "en2con", construction="fehufu"))

    # 4. `gowiba, hogawa` / `gowiba, pichowi` / `tunopo gowiba` (180 records)
    for i in range(180):
        h0, h1 = dec_roots[i % 10], dec_roots[(i // 10) % 10]
        if i % 3 == 0:
            utt = f"biletiga gowibapa, hogawapa {h0}de {h1}de zusonode laruyoko ka."
        elif i % 3 == 1:
            utt = f"biletiga gowibapa, pichowipa {h0}de {h1}de pozobeko ka."
        else:
            utt = f"biletiga tunopopa gowibapa {h0}de {h1}de pozobeko ka."
        synth_lines.append(_synth_record(f"Persistent handle form #{i}.", utt, "en2con", construction="gowiba_handle"))

    # 5. Contextual 2-syllable handles incl. adversarial `hugu` / `fuva` (150 records)
    handle_cycle = sorted(CONTEXTUAL_HANDLES)
    for i in range(150):
        hname = "hugu" if i < 20 else ("fuva" if i < 40 else handle_cycle[i % len(handle_cycle)])
        h0, h1 = dec_roots[i % 10], dec_roots[(i // 10) % 10]
        utt = f"{hname}ga {h0}pa {h1}pa hogawapa bekoruko ka."
        synth_lines.append(_synth_record(f"Handle {hname} checks record #{i}.", utt, "en2con", construction="contextual_handle"))

    # 6. Inline backtick `CODE` literals (200 records)
    for i in range(200):
        utt = f"biletiga `PR-{i}`pa lufopini romihako ka."
        synth_lines.append(_synth_record(f"I send `PR-{i}` to you.", utt, "en2con", construction="code_literal"))

    # 7. `PHONETIC_ALPHABET_26` spoken spelling (150 records, using INFO-compatible N/NV roots)
    info_pa = [
        (ltr, rt) for ltr, rt in pa_items
        if rt in ("kahafe", "nachiwa", "nimachu", "pigihu", "pohuta")
    ]
    for i in range(150):
        l0, r0 = info_pa[i % len(info_pa)]
        l1, r1 = info_pa[(i + 1) % len(info_pa)]
        h0 = dec_roots[i % 10]
        utt = f"biletiga {r0}pa, {r1}pa {h0}de zusonode lohoshako ka."
        synth_lines.append(_synth_record(f"Spell letters {l0} {l1} #{i}.", utt, "en2con", construction="phonetic_alphabet"))

    # 8. Dialogue Q&A turns with proper `bileti` <-> `lufopi` inversion (200 records)
    for i in range(200):
        h0, h1 = dec_roots[i % 10], dec_roots[(i // 10) % 10]
        a2_fact = f"biletiga {h0}pa {h1}pa hogawapa bekoruko"
        prompt = (
            "Speaker: A2 | Listener: A1\n"
            f"Context: {a2_fact}\nMemory: none\nTold: none\nBackground: none\nInferred: none\n"
            "Dialogue so far:\n"
            f"A1: lufopiga {h0}pa {h1}pa hogawapa bekoruko ma."
        )
        synth_lines.append(_synth_record(prompt, f"{a2_fact} da.", "dialogue_turn", mode="qa_yn"))

    # 9. Pad remaining up to 35,000 with clean unique `en2con` records
    need_synth = EXPECTED_SYNTH_COUNT - len(synth_lines)
    for i in range(need_synth):
        h0 = dec_roots[i % 10]
        h1 = dec_roots[(i // 10) % 10]
        h2 = dec_roots[(i // 100) % 10]
        utt = f"biletiga {h0}pa {h1}pa {h2}pa hogawapa hachaheko ka."
        synth_lines.append(_synth_record(f"I read record {i}.", utt, "en2con", construction="core"))

    # Build 3,000 DPO pairs across 6 categories (500 each)
    dpo_lines: list[str] = []
    dpo_cats = (
        "grammar_valency_error",
        "speaker_name_mutation",
        "hex_checksum_corrupt",
        "english_codeswitch",
        "pronoun_echo",
        "evidential_mismatch",
    )
    for cat in dpo_cats:
        for i in range(500):
            h0, h1 = dec_roots[i % 10], dec_roots[(i // 10) % 10]
            if cat == "speaker_name_mutation":
                prompt = [{"role": "user", "content": f"Speaker: tano | Listener: mira\nContext: tanoga {h0}pa hogawapa hachaheko\nMemory: none\nTold: none\nDialogue so far:\nmira: tanoga {h0}pa hogawapa hachaheko ma."}]
                chosen = f"tanoga {h0}pa hogawapa hachaheko da."
                rejected = f"tamoga {h0}pa hogawapa hachaheko da."  # edit distance 1 from tano
            elif cat == "hex_checksum_corrupt":
                d0, d1 = i % 16, (i // 16) % 16
                chk = validator._GF16.compute([d0, d1])
                bad_chk = (chk + 1) % 16
                prompt = [{"role": "user", "content": f"Encode checked hex {d0:X}{d1:X}."}]
                chosen = f"biletiga {hex_roots[d0]} {hex_roots[d1]} : {hex_roots[chk]}pa bekoruko ka."
                rejected = f"biletiga {hex_roots[d0]} {hex_roots[d1]} : {hex_roots[bad_chk]}pa bekoruko ka."
            elif cat == "english_codeswitch":
                prompt = [{"role": "user", "content": f"Translate: I read record #{i}."}]
                chosen = f"biletiga {h0}pa {h1}pa hogawapa hachaheko ka."
                rejected = f"biletiga please {h0}pa {h1}pa hogawapa hachaheko ka."
            elif cat == "grammar_valency_error":
                prompt = [{"role": "user", "content": f"Translate: I check the record #{i}."}]
                chosen = f"biletiga {h0}pa {h1}pa hogawapa bekoruko ka."
                rejected = f"biletiga {h0}pa {h1}pa hogawapa bekoruko."  # missing final particle
            elif cat == "pronoun_echo":
                prompt = [{"role": "user", "content": f"A1: lufopiga {h0}pa hogawapa hachaheko ma."}]
                chosen = f"biletiga {h0}pa hogawapa hachaheko da."
                rejected = f"lufopiga {h0}pa hogawapa hachaheko da."
            else:  # evidential_mismatch
                prompt = [{"role": "user", "content": f"Context: biletiga {h0}pa hogawapa hachaheko\nMemory: none\nTold: none"}]
                chosen = f"biletiga {h0}pa hogawapa hachaheko ka."
                rejected = f"biletiga {h0}pa hogawapa hachaheko no."

            dpo_lines.append(json.dumps({
                "prompt": prompt,
                "chosen": chosen,
                "rejected": rejected,
                "meta": {"defect_type": cat},
            }, ensure_ascii=False))

    # Build 4,000 replay_en records: 3,250 English reasoning/epistemic + 750 multilingual (150 each)
    replay_lines: list[str] = []
    for i in range(3250):
        replay_lines.append(json.dumps({
            "messages": [
                {"role": "system", "content": "Evaluate epistemic consistency and arithmetic reasoning."},
                {"role": "user", "content": f"Context has {i + 10} records and 3 finish. How many remain?"},
                {"role": "assistant", "content": f"{i + 7} records remain."},
            ],
            "meta": {"kind": "replay_en", "subtask": 1, "idx": i},
        }, ensure_ascii=False))

    replay_ml = {
        "ES": ("Responde brevemente.", "Explica el paso {i} con claridad.", "El paso {i} verifica la fuente."),
        "FR": ("Réponds brièvement.", "Explique l'étape {i} clairement.", "L'étape {i} vérifie la source."),
        "IT": ("Rispondi brevemente.", "Spiega il passo {i} con chiarezza.", "Il passo {i} verifica la fonte."),
        "JA": ("簡潔に答えてください。", "手順{i}を明確に説明してください。", "手順{i}は出典を確認します。"),
        "ZH": ("请简短回答。", "请清楚说明第{i}步。", "第{i}步核对信息来源。"),
    }
    for lang in NON_EN_LANGS:
        sys_p, u_t, a_t = replay_ml[lang]
        for i in range(150):
            replay_lines.append(json.dumps({
                "messages": [
                    {"role": "system", "content": sys_p},
                    {"role": "user", "content": u_t.format(i=i)},
                    {"role": "assistant", "content": a_t.format(i=i)},
                ],
                "meta": {"kind": f"replay_{lang.lower()}", "lang": lang, "idx": i},
            }, ensure_ascii=False))

    return synth_lines, dpo_lines, replay_lines


def _write_lines(path: Path, lines: list[str]) -> None:
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def run_self_test(dict_path: Path) -> dict[str, Any]:
    """Run clean baseline + 12 planted-defect checks to prove test harness validity."""
    synth_base, dpo_base, replay_base = _build_clean_synthetic_lines()
    results: list[dict[str, Any]] = []

    with tempfile.TemporaryDirectory(prefix="talezo_v1_selftest_") as tmp:
        tdir = Path(tmp)
        s_path = tdir / "train_synthetic.jsonl"
        d_path = tdir / "train_dpo.jsonl"
        r_path = tdir / "replay_en.jsonl"

        _write_lines(s_path, synth_base)
        _write_lines(d_path, dpo_base)
        _write_lines(r_path, replay_base)

        # 1. Clean baseline
        clean_rep = run_acceptance_suite(tdir, dict_path)
        failed_clean = [c["name"] for c in clean_rep["checks"] if not c["ok"]]
        results.append({
            "name": "clean_baseline_pass",
            "ok": clean_rep["passed"],
            "failed_checks": failed_clean,
        })

        def _expect_fail(name: str, target_check: str, restore_fn: Any) -> None:
            rep = run_acceptance_suite(tdir, dict_path)
            by_name = {c["name"]: c for c in rep["checks"]}
            caught = (not rep["passed"]) and (target_check in by_name) and (not by_name[target_check]["ok"])
            results.append({
                "name": name,
                "ok": caught,
                "expected_failed_check": target_check,
                "actual_failed": [c["name"] for c in rep["checks"] if not c["ok"]],
            })
            restore_fn()

        # 2. Wrong count in train_synthetic.jsonl
        _write_lines(s_path, synth_base[:-1])
        _expect_fail("defect_wrong_count_synthetic", "synth_record_count_and_schema", lambda: _write_lines(s_path, synth_base))

        # 3. Wrong count in train_dpo.jsonl
        _write_lines(d_path, dpo_base[:-1])
        _expect_fail("defect_wrong_count_dpo", "dpo_record_count_and_schema", lambda: _write_lines(d_path, dpo_base))

        # 4. Wrong count in replay_en.jsonl
        _write_lines(r_path, replay_base[:-1])
        _expect_fail("defect_wrong_count_replay", "replay_record_count_and_schema", lambda: _write_lines(r_path, replay_base))

        # 5. Pronoun echo in dialogue_turn
        s_mut = list(synth_base)
        qa_idx = next(i for i, ln in enumerate(s_mut) if '"mode": "qa_yn"' in ln)
        obj = json.loads(s_mut[qa_idx])
        obj["messages"][2]["content"] = obj["messages"][2]["content"].replace("biletiga", "lufopiga", 1)
        s_mut[qa_idx] = json.dumps(obj, ensure_ascii=False)
        _write_lines(s_path, s_mut)
        _expect_fail("defect_pronoun_echo", "synth_zero_pronoun_echo", lambda: _write_lines(s_path, synth_base))

        # 6. DPO chosen == rejected
        d_mut = list(dpo_base)
        obj = json.loads(d_mut[0])
        obj["rejected"] = obj["chosen"]
        d_mut[0] = json.dumps(obj, ensure_ascii=False)
        _write_lines(d_path, d_mut)
        _expect_fail("defect_chosen_eq_rejected", "dpo_chosen_ne_rejected_and_zero_beta", lambda: _write_lines(d_path, dpo_base))

        # 7. DPO invalid chosen (planted at index 0, guaranteed in deterministic 600-pair sample)
        d_mut = list(dpo_base)
        obj = json.loads(d_mut[0])
        obj["chosen"] = "biletiga badwordpa hachaheko ka."
        d_mut[0] = json.dumps(obj, ensure_ascii=False)
        _write_lines(d_path, d_mut)
        _expect_fail("defect_invalid_chosen", "dpo_chosen_100pct_valid_sample", lambda: _write_lines(d_path, dpo_base))

        # 8. Beta 1.7 leak in train_synthetic.jsonl
        s_mut = list(synth_base)
        obj = json.loads(s_mut[0])
        obj["messages"][1]["content"] += " (Beta 1.7)"
        s_mut[0] = json.dumps(obj, ensure_ascii=False)
        _write_lines(s_path, s_mut)
        _expect_fail("defect_beta17_leak_synth", "synth_zero_beta_leak", lambda: _write_lines(s_path, synth_base))

        # 9. Beta 1.7 leak in train_dpo.jsonl
        d_mut = list(dpo_base)
        obj = json.loads(d_mut[0])
        obj["prompt"][0]["content"] += " Beta 1.7"
        d_mut[0] = json.dumps(obj, ensure_ascii=False)
        _write_lines(d_path, d_mut)
        _expect_fail("defect_beta17_leak_dpo", "dpo_chosen_ne_rejected_and_zero_beta", lambda: _write_lines(d_path, dpo_base))

        # 10. Beta 1.7 leak in replay_en.jsonl
        r_mut = list(replay_base)
        obj = json.loads(r_mut[0])
        obj["messages"][1]["content"] += " Beta 1.7"
        r_mut[0] = json.dumps(obj, ensure_ascii=False)
        _write_lines(r_path, r_mut)
        _expect_fail("defect_beta17_leak_replay", "replay_zero_duplicates_and_zero_beta", lambda: _write_lines(r_path, replay_base))

        # 11. Structural DPO rejected that actually passes objective check
        d_mut = list(dpo_base)
        hex_idx = next(i for i, ln in enumerate(d_mut) if '"hex_checksum_corrupt"' in ln)
        obj = json.loads(d_mut[hex_idx])
        obj["rejected"] = obj["chosen"].replace("hachaheko", "bekoruko")  # distinct but valid checksum!
        d_mut[hex_idx] = json.dumps(obj, ensure_ascii=False)
        _write_lines(d_path, d_mut)
        _expect_fail("defect_structural_rejected_not_failing", "dpo_structural_rejected_fail_100pct", lambda: _write_lines(d_path, dpo_base))

        # 12. Duplicate record in replay_en.jsonl
        r_mut = list(replay_base)
        r_mut[1] = r_mut[0]
        _write_lines(r_path, r_mut)
        _expect_fail("defect_replay_duplicate", "replay_zero_duplicates_and_zero_beta", lambda: _write_lines(r_path, replay_base))

        # 13. JA ASCII-only romaji fake
        s_mut = list(synth_base)
        ja_idx = next(i for i, ln in enumerate(s_mut) if '"lang": "JA"' in ln)
        obj = json.loads(s_mut[ja_idx])
        obj["messages"][1]["content"] = "Watashitachi wa Talezo wo manabimasu."
        s_mut[ja_idx] = json.dumps(obj, ensure_ascii=False)
        _write_lines(s_path, s_mut)
        _expect_fail("defect_ja_ascii_fake", "synth_multilingual_pairs", lambda: _write_lines(s_path, synth_base))

    passed = all(r["ok"] for r in results)
    return {
        "suite": "talezo_v1_0_data_upgrade_self_test",
        "dict_path": str(dict_path),
        "passed": passed,
        "checks": results,
    }


def _write_report(report_path: Path | None, payload: dict[str, Any]) -> None:
    if report_path is None:
        return
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Acceptance test suite for Talezo v1.0 Upper-Sweet-Spot Data Upgrade"
    )
    parser.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR, help="Path to data directory")
    parser.add_argument("--dict", type=Path, default=DEFAULT_DICT_CSV, help="Path to talezo_dictionary_v1_0_en.csv")
    parser.add_argument("--report", type=Path, default=None, help="Optional JSON report output path")
    parser.add_argument("--self-test", action="store_true", help="Run synthetic clean PASS + planted-defect FAIL self-test")
    args = parser.parse_args(argv)

    if args.self_test:
        rep = run_self_test(args.dict)
        _write_report(args.report, rep)
        passed_n = sum(1 for c in rep["checks"] if c["ok"])
        tag = "PASS" if rep["passed"] else "FAIL"
        print(f"[{tag}] Self-test: {passed_n}/{len(rep['checks'])} checks passed")
        for c in rep["checks"]:
            ctag = "PASS" if c["ok"] else "FAIL"
            print(f"  [{ctag}] {c['name']}")
            if not c["ok"]:
                print(f"    detail={c}")
        if args.report is not None:
            print(f"Report: {args.report} (sha256={sha256_file(args.report)})")
        return 0 if rep["passed"] else 1

    rep = run_acceptance_suite(args.data_dir, args.dict)
    _write_report(args.report, rep)
    passed_n = sum(1 for c in rep["checks"] if c["ok"])
    tag = "PASS" if rep["passed"] else "FAIL"
    print(f"[{tag}] Acceptance suite: {passed_n}/{len(rep['checks'])} checks passed")
    for c in rep["checks"]:
        ctag = "PASS" if c["ok"] else "FAIL"
        print(f"  [{ctag}] {c['name']}")
        if not c["ok"]:
            print(f"    detail={c}")
    if args.report is not None:
        print(f"Report: {args.report} (sha256={sha256_file(args.report)})")
    return 0 if rep["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
