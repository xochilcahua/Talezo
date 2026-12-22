#!/usr/bin/env python3
"""Talezo v1.0 Verification, Style & Structural Diversity Audit Suite.

Self-contained audit suite for Talezo v1.0:
  - Uses language/talezo_dictionary_v1_0_en.csv (497 roots) and sibling validator.py
  - Public APIs:
      STYLE_RULES, parse_to_gloss, gloss_to_text, check_roundtrip,
      parse_dialogue_state_from_prompt, check_state_to_source,
      check_genderless, check_plausibility, compute_style_stats,
      compute_diversity_metrics, export_audit_sample, generate_report_card + CLI
  - Supports both flat data directories (--data-dir ../data, default) and
    individual .jsonl / .zip files (--corpus), including both synthetic chat
    records and structured multi-turn organic records.
"""
from __future__ import annotations

import argparse
import collections
import json
import math
import random
import re
import sys
import zipfile
from pathlib import Path
from typing import Any

CODE_DIR = Path(__file__).resolve().parent
if str(CODE_DIR) not in sys.path:
    sys.path.insert(0, str(CODE_DIR))

import validator  # type: ignore[import-not-found]

STYLE_RULES: dict[str, int | float] = {
    "phrase_len_min": 4,
    "phrase_len_max": 8,
    "phrase_len_in_range_min_pct": 70.0,
    "shi_statement_min_pct": 8.0,
    "shi_statement_max_pct": 16.0,
    "duplicate_rate_max_pct": 0.5,
    "unique_utterance_min_pct": 90.0,
    "pair_rate_min_pct": 3.0,
    "pair_rate_max_pct": 25.0,
    "vocab_active_coverage_min_pct": 70.0,
    "max_single_particle_share_pct": 60.0,
}

ROLE_TO_TAG: dict[str, str] = {"ga": "ACT", "pa": "PT", "ni": "REC", "de": "LOC"}
TAG_TO_ROLE: dict[str, str] = {v: k for k, v in ROLE_TO_TAG.items()}

EVID_TO_TAG: dict[str, str] = {"ko": "CTX", "no": "MEM", "ki": "TLD", "ro": "WGT", "ri": "INF"}
TAG_TO_EVID: dict[str, str] = {v: k for k, v in EVID_TO_TAG.items()}

PART_TO_TAG: dict[str, str] = {"ka": "NEW", "da": "SHR", "wa": "YRS", "ma": "Q", "ya": "REQ", "shi": "CNF"}
TAG_TO_PART: dict[str, str] = {v: k for k, v in PART_TO_TAG.items()}

STATEMENT_PARTICLES: frozenset[str] = frozenset({"ka", "da", "wa", "shi"})

LINKER_TO_TAG: dict[str, str] = {
    "kuvela": "AND",
    "fevese": "BUT",
    "dohoze": "OR",
    "bozugo": "BECAUSE",
    "shobusha": "SO",
    "shabuvu": "THEN",
    "hotobo": "IF",
    "gomesho": "UNLESS",
    "zawaka": "WHILE",
    "fagofa": "ALTHOUGH",
    "rishunu": "UNTIL",
}
TAG_TO_LINKER: dict[str, str] = {v: k for k, v in LINKER_TO_TAG.items()}

INTERJ_TO_TAG: dict[str, str] = {
    "dariko, dariko.": "INTERJ:REPAIR",
    "nomaki.": "INTERJ:ACK",
    "pakino.": "INTERJ:WAIT",
    "shinopa.": "INTERJ:CONTINUE",
}
TAG_TO_INTERJ: dict[str, str] = {v: k for k, v in INTERJ_TO_TAG.items()}

STORE_PRECEDENCE: tuple[tuple[str, str], ...] = (
    ("context", "ko"),
    ("told", "ki"),
    ("memory", "no"),
    ("background", "ro"),
    ("inferred", "ri"),
)

DEFAULT_GENDER_ROOTS: frozenset[str] = frozenset({
    "pugule", "sezoche", "muvipa", "wizoni", "lewochi", "pumoya",
})

GENDERED_ENGLISH_WORDS: frozenset[str] = frozenset({
    "he", "him", "his", "himself",
    "she", "her", "hers", "herself",
    "man", "men", "woman", "women",
    "male", "female", "boy", "boys", "girl", "girls",
    "mr", "mrs", "ms", "sir", "madam",
    "father", "mother", "brother", "sister",
    "son", "daughter", "husband", "wife",
    "king", "queen", "gentleman", "lady", "ladies",
})

_HEAD_NOMINAL_CLASSES: frozenset[str] = frozenset({"N", "NV", "NAME", "CODE"})
_PHONETIC_LETTER_ROOTS: frozenset[str] = frozenset(
    getattr(validator, "PHONETIC_ALPHABET_26", {}).values()
)
_GLOSS_CHARS_RE = re.compile(r"^[A-Za-z0-9_.:,;| `/-]+$")
_EN_WORD_RE = re.compile(r"[a-z]+")


# ---------------------------------------------------------------------------
# 1. Lossless Round-Trip (parse_to_gloss <-> gloss_to_text)
# ---------------------------------------------------------------------------

def _token_to_gloss(tok: dict[str, Any]) -> str:
    cls = tok["class"]
    rt = tok["root"]
    suf = tok["ending"]
    comma = "," if tok.get("comma") else ""

    if cls == "F":
        if rt == "shoheme":
            return "NOT"
        if rt in validator.CONFIDENCE_MARKERS:
            return f"{rt}.CONF"
        return f"{rt}.ADV"
    if cls == "M_BARE":
        return f"{rt}.BARE{comma}"
    if cls == "NAME":
        return f"{rt}.NAME.{ROLE_TO_TAG[suf]}{comma}"
    if cls == "CODE":
        return f"{rt}.CODE.{ROLE_TO_TAG[suf]}{comma}"
    if tok.get("reserved"):
        return f"{rt}.RES.{ROLE_TO_TAG[suf]}{comma}"
    if cls in ("N", "M", "NV"):
        return f"{rt}.{ROLE_TO_TAG[suf]}{comma}"
    if cls in ("V", "M_PRED"):
        return f"{rt}.{EVID_TO_TAG[suf]}{comma}"
    raise ValueError(f"Unsupported token class for glossing: {tok!r}")


def _gloss_raw_token(
    raw_w: str,
    lexicon: dict[str, dict[str, str]],
    *,
    compact: bool,
    allow_reserved: set[str] | None,
) -> str:
    """Gloss a single surface word (handles ':', 'dishega', bare hex roots, and standard words)."""
    if raw_w == ":":
        return "CHK:"
    if raw_w == validator.RELATIVE_MARKER:
        return "REL"
    if raw_w in validator.HEX_DIGITS_16:
        return f"{raw_w}.HEX"
    parsed, err = validator._parse_clause_tokens(
        [raw_w], lexicon, compact=compact, allow_reserved=allow_reserved
    )
    if err or not parsed:
        raise ValueError(f"Cannot gloss token {raw_w!r}: {err}")
    return _token_to_gloss(parsed[0])


def _parse_single_to_gloss(
    s: str,
    lexicon: dict[str, dict[str, str]],
    *,
    allow_reserved: set[str] | None = None,
    force_compact: bool = False,
) -> str:
    res = validator._validate_single_utterance(
        s, lexicon, allow_reserved=allow_reserved, force_compact=force_compact
    )
    if not res["ok"]:
        raise ValueError(f"Invalid utterance ({res['reason']}): {s!r}")

    if res["constructions"] == ["interjection"]:
        if s not in INTERJ_TO_TAG:
            raise ValueError(f"Unknown interjection: {s!r}")
        return INTERJ_TO_TAG[s]

    if res["is_veiled"]:
        addressee = res["clauses"][0]["tokens"][0]["root"]
        if "veiled_tier2" in res["constructions"]:
            cipher_toks = [f"{t['word']}.CIPHER_T2" for t in res["clauses"][1]["tokens"]]
            return f"{addressee}.NAME.REC VEIL; Z64 {' '.join(cipher_toks)}"
        cipher_toks = [f"{t['word']}.CIPHER" for t in res["clauses"][1]["tokens"]]
        return f"{addressee}.NAME.REC VEIL; {' '.join(cipher_toks)}"

    # For utterances with relative clauses or checked hex ':', gloss surface segments directly
    # to guarantee 100% exact lossless surface round-trip.
    if "relative_clause" in res["constructions"] or "hex_checked" in res["constructions"]:
        raw_segs = [c.strip() for c in s[:-1].split(";")]
        compact = res["is_compact"]
        gloss_segs: list[str] = []
        for si, seg in enumerate(raw_segs):
            toks = seg.split()
            prefix_compact = False
            if si == 0 and not force_compact and toks and toks[0] == "zuchema":
                prefix_compact = True
                toks = toks[1:]
            is_last = si == len(raw_segs) - 1
            parts: list[str] = []
            if is_last:
                part_word = toks[-1]
                body = toks[:-1]
                for bt in body:
                    parts.append(_gloss_raw_token(bt, lexicon, compact=compact, allow_reserved=allow_reserved))
                parts.append(PART_TO_TAG[part_word])
            else:
                last_w = toks[-1]
                if last_w == "gideshi":
                    body, tail = toks[:-1], "TOPIC"
                elif last_w == "duhisha":
                    body, tail = toks[:-1], "QUOTE"
                elif last_w in LINKER_TO_TAG:
                    body, tail = toks[:-1], LINKER_TO_TAG[last_w]
                else:
                    body, tail = toks, ""
                for bt in body:
                    parts.append(_gloss_raw_token(bt, lexicon, compact=compact, allow_reserved=allow_reserved))
                if tail:
                    parts.append(tail)
            if prefix_compact:
                parts.insert(0, "COMPACT")
            gloss_segs.append(" ".join(parts))
        return "; ".join(gloss_segs)

    gloss_clauses: list[str] = []
    for ci, cl in enumerate(res["clauses"]):
        parts = [_token_to_gloss(tok) for tok in cl["tokens"]]
        marker = cl["marker"]
        if marker == "gideshi":
            parts.append("TOPIC")
        elif marker == "duhisha":
            parts.append("QUOTE")
        elif marker in LINKER_TO_TAG:
            parts.append(LINKER_TO_TAG[marker])
        elif marker:
            raise ValueError(f"Unknown clause marker: {marker!r}")

        if cl["particle"]:
            if cl["particle"] not in PART_TO_TAG:
                raise ValueError(f"Unknown final particle: {cl['particle']!r}")
            parts.append(PART_TO_TAG[cl["particle"]])

        if ci == 0 and res["is_compact"] and not force_compact:
            parts.insert(0, "COMPACT")
        gloss_clauses.append(" ".join(parts))

    return "; ".join(gloss_clauses)


def parse_to_gloss(
    utterance: str,
    lexicon: dict[str, dict[str, str]] | None = None,
    *,
    allow_reserved: set[str] | None = None,
) -> str:
    """Convert a valid Talezo v1.0 utterance or compact block into an unambiguous morphemic gloss."""
    lex = validator._resolve_lexicon(lexicon)
    if not isinstance(utterance, str):
        raise ValueError("Utterance must be a string")
    s = utterance.strip()
    if not s:
        raise ValueError("Empty utterance")

    if s.startswith("zuchema;"):
        vres = validator.validate_utterance(s, lex, allow_reserved=allow_reserved)
        if not vres["ok"]:
            raise ValueError(f"Invalid compact block ({vres['reason']}): {s!r}")
        rest = s[len("zuchema;") :].strip()
        utts = validator._split_block_utterances(rest)
        sub_glosses = [
            _parse_single_to_gloss(u, lex, allow_reserved=allow_reserved, force_compact=True)
            for u in utts
        ]
        return f"COMPACT_BLOCK; {' | '.join(sub_glosses)}"

    return _parse_single_to_gloss(s, lex, allow_reserved=allow_reserved, force_compact=False)


def _reconstruct_gloss_token(
    gtok: str,
    lexicon: dict[str, dict[str, str]],
    *,
    compact: bool,
    reserved_out: set[str],
) -> str:
    if gtok == "CHK:":
        return ":"
    if gtok == "REL":
        return validator.RELATIVE_MARKER

    has_comma = gtok.endswith(",")
    core = gtok[:-1] if has_comma else gtok
    if not core or "," in core:
        raise ValueError(f"Malformed comma in gloss token: {gtok!r}")

    if core == "NOT":
        if has_comma:
            raise ValueError(f"Illegal comma on NOT token: {gtok!r}")
        return "shoheme"

    suffix_comma = "," if has_comma else ""
    if core.startswith("`"):
        cm = re.match(r"^`([A-Za-z0-9._:/-]+)`\.CODE\.([A-Z]+)$", core)
        if not cm or cm.group(2) not in TAG_TO_ROLE:
            raise ValueError(f"Invalid CODE gloss token: {gtok!r}")
        return f"`{cm.group(1)}`{TAG_TO_ROLE[cm.group(2)]}{suffix_comma}"

    segs = core.split(".")

    if len(segs) == 2:
        root, tag = segs
        if tag == "HEX":
            if root not in validator.HEX_DIGITS_16:
                raise ValueError(f"Invalid HEX gloss token: {gtok!r}")
            return f"{root}{suffix_comma}"
        if tag == "CONF":
            if has_comma or root not in validator.CONFIDENCE_MARKERS:
                raise ValueError(f"Invalid CONF gloss token: {gtok!r}")
            return root
        if tag == "ADV":
            if has_comma:
                raise ValueError(f"Illegal comma on adverb gloss token: {gtok!r}")
            entry = lexicon.get(root)
            if (
                entry is None
                or entry.get("type") != "F"
                or root == "shoheme"
                or root in validator.CLAUSE_END_MARKERS
            ):
                raise ValueError(f"Invalid adverb gloss token: {gtok!r}")
            return root
        if tag == "BARE":
            if not compact:
                raise ValueError(f"BARE modifier gloss outside COMPACT mode: {gtok!r}")
            entry = lexicon.get(root)
            if entry is None or entry.get("type") != "M":
                raise ValueError(f"Invalid BARE modifier gloss token: {gtok!r}")
            return f"{root}{suffix_comma}"
        if tag in TAG_TO_ROLE:
            entry = lexicon.get(root)
            if entry is not None and entry.get("type") in ("N", "M", "NV"):
                return f"{root}{TAG_TO_ROLE[tag]}{suffix_comma}"
            if validator.is_valid_name(root, lexicon):
                return f"{root}{TAG_TO_ROLE[tag]}{suffix_comma}"
            raise ValueError(f"Unknown or non-nominal root in role gloss token: {gtok!r}")
        if tag in TAG_TO_EVID:
            entry = lexicon.get(root)
            if entry is None or entry.get("type") not in ("V", "NV", "M"):
                raise ValueError(f"Unknown or non-predicate root in source gloss token: {gtok!r}")
            return f"{root}{TAG_TO_EVID[tag]}{suffix_comma}"
        raise ValueError(f"Unknown morphemic tag {tag!r} in {gtok!r}")

    if len(segs) == 3:
        root, kind_tag, role_tag = segs
        if role_tag not in TAG_TO_ROLE:
            raise ValueError(f"Invalid role tag in {gtok!r}")
        if kind_tag == "NAME":
            if not validator.is_valid_name(root, lexicon):
                raise ValueError(f"Invalid 2-syllable NAME in gloss token: {gtok!r}")
            return f"{root}{TAG_TO_ROLE[role_tag]}{suffix_comma}"
        if kind_tag == "RES":
            syls = validator._segment_cv_syllables(root)
            if root in lexicon or syls is None or len(syls) != 3:
                raise ValueError(f"Invalid reserved root in gloss token: {gtok!r}")
            reserved_out.add(root)
            return f"{root}{TAG_TO_ROLE[role_tag]}{suffix_comma}"
        raise ValueError(f"Unknown qualifier {kind_tag!r} in {gtok!r}")

    raise ValueError(f"Unrecognized gloss token format: {gtok!r}")


def _reconstruct_single_from_gloss(
    g: str,
    lexicon: dict[str, dict[str, str]],
    *,
    force_compact: bool = False,
) -> str:
    if g in TAG_TO_INTERJ:
        return TAG_TO_INTERJ[g]

    if not _GLOSS_CHARS_RE.match(g):
        raise ValueError(f"Illegal characters in gloss: {g!r}")

    raw_clauses = [c.strip() for c in g.split(";")]
    if any(not c for c in raw_clauses):
        raise ValueError(f"Empty clause in gloss: {g!r}")

    first_toks = raw_clauses[0].split()
    if len(raw_clauses) == 2 and len(first_toks) == 2 and first_toks[1] == "VEIL":
        name_tok = first_toks[0]
        if not name_tok.endswith((".NAME.REC", ".REC")):
            raise ValueError(f"Malformed veiled addressee gloss: {name_tok!r}")
        name_stem = name_tok.split(".", 1)[0]
        cipher_toks = raw_clauses[1].split()
        if not cipher_toks:
            raise ValueError("Empty cipher clause in veiled gloss")
        if cipher_toks[0] == "Z64":
            t2_words: list[str] = []
            for ct in cipher_toks[1:]:
                if not ct.endswith(".CIPHER_T2"):
                    raise ValueError(f"Malformed Tier 2 cipher gloss token: {ct!r}")
                t2_words.append(ct[: -len(".CIPHER_T2")])
            reconstructed = f"{name_stem}ni redale; z64 {' '.join(t2_words)}."
        else:
            cipher_words: list[str] = []
            for ct in cipher_toks:
                if not ct.endswith(".CIPHER"):
                    raise ValueError(f"Malformed cipher gloss token: {ct!r}")
                cipher_words.append(ct[: -len(".CIPHER")])
            reconstructed = f"{name_stem}ni redale; {' '.join(cipher_words)}."
        vres = validator.validate_utterance(reconstructed, lexicon)
        if not vres["ok"]:
            raise ValueError(f"Reconstructed veiled utterance invalid ({vres['reason']}): {reconstructed!r}")
        return reconstructed

    compact = force_compact
    explicit_compact = False
    if first_toks[0] == "COMPACT":
        compact = True
        explicit_compact = True
        first_toks = first_toks[1:]
        if not first_toks:
            raise ValueError("COMPACT marker with no tokens")

    reserved_roots: set[str] = set()
    text_clauses: list[str] = []
    n_clauses = len(raw_clauses)

    for ci, cl in enumerate(raw_clauses):
        toks = first_toks if ci == 0 else cl.split()
        is_last = ci == n_clauses - 1

        if is_last:
            if len(toks) < 2:
                raise ValueError(f"Final gloss clause missing body or particle: {cl!r}")
            part_tag = toks[-1]
            if part_tag not in TAG_TO_PART:
                raise ValueError(f"Invalid or missing final particle tag: {part_tag!r}")
            body_toks = toks[:-1]
            tail_word = TAG_TO_PART[part_tag]
        else:
            if not toks:
                raise ValueError(f"Non-final gloss clause empty: {cl!r}")
            mark_tag = toks[-1]
            if mark_tag == "TOPIC":
                tail_word = "gideshi"
                body_toks = toks[:-1]
            elif mark_tag == "QUOTE":
                tail_word = "duhisha"
                body_toks = toks[:-1]
            elif mark_tag in TAG_TO_LINKER:
                tail_word = TAG_TO_LINKER[mark_tag]
                body_toks = toks[:-1]
            elif "REL" in toks:
                tail_word = ""
                body_toks = toks
            else:
                raise ValueError(f"Invalid clause marker tag: {mark_tag!r}")

        words = [
            _reconstruct_gloss_token(bt, lexicon, compact=compact, reserved_out=reserved_roots)
            for bt in body_toks
        ]
        if tail_word:
            words.append(tail_word)
        text_clauses.append(" ".join(words))

    prefix = "zuchema " if explicit_compact else ""
    reconstructed = f"{prefix}{'; '.join(text_clauses)}."
    vres = validator._validate_single_utterance(
        reconstructed,
        lexicon,
        allow_reserved=reserved_roots or None,
        force_compact=force_compact,
    )
    if not vres["ok"]:
        raise ValueError(f"Reconstructed utterance failed grammar check ({vres['reason']}): {reconstructed!r}")
    return reconstructed


def gloss_to_text(
    gloss: str,
    lexicon: dict[str, dict[str, str]] | None = None,
) -> str:
    """Reconstruct an exact Talezo v1.0 utterance or compact block from a morphemic gloss."""
    lex = validator._resolve_lexicon(lexicon)
    if not isinstance(gloss, str):
        raise ValueError("Gloss must be a string")
    g = gloss.strip()
    if not g:
        raise ValueError("Empty gloss")

    if g.startswith("COMPACT_BLOCK;"):
        rest = g[len("COMPACT_BLOCK;") :].strip()
        sub_glosses = [sg.strip() for sg in rest.split("|")]
        if len(sub_glosses) < 2 or any(not sg for sg in sub_glosses):
            raise ValueError("COMPACT_BLOCK requires at least 2 '|' separated utterance glosses")
        utts = [_reconstruct_single_from_gloss(sg, lex, force_compact=True) for sg in sub_glosses]
        reconstructed = f"zuchema; {' '.join(utts)}"
        vres = validator.validate_utterance(reconstructed, lex)
        if not vres["ok"]:
            raise ValueError(f"Reconstructed compact block invalid ({vres['reason']}): {reconstructed!r}")
        return reconstructed

    return _reconstruct_single_from_gloss(g, lex, force_compact=False)


def check_roundtrip(
    utterance: str,
    lexicon: dict[str, dict[str, str]] | None = None,
    *,
    allow_reserved: set[str] | None = None,
) -> dict[str, Any]:
    lex = validator._resolve_lexicon(lexicon)
    target = utterance.strip() if isinstance(utterance, str) else ""
    gloss = ""
    reconstructed = ""
    try:
        gloss = parse_to_gloss(utterance, lex, allow_reserved=allow_reserved)
        reconstructed = gloss_to_text(gloss, lex)
    except ValueError as exc:
        return {"ok": False, "gloss": gloss, "reconstructed": reconstructed, "reason": str(exc)}

    if reconstructed != target:
        return {
            "ok": False,
            "gloss": gloss,
            "reconstructed": reconstructed,
            "reason": f"roundtrip_mismatch:{reconstructed!r}!={target!r}",
        }
    return {"ok": True, "gloss": gloss, "reconstructed": reconstructed, "reason": "ok"}


# ---------------------------------------------------------------------------
# 2. Dialogue State-to-Source Consistency (D41 & Spec 6.3)
# ---------------------------------------------------------------------------

def _split_store_items(raw_rhs: str) -> list[str]:
    items: list[str] = []
    for chunk in raw_rhs.split("|"):
        s = chunk.strip()
        if s and s.lower() != "none":
            items.append(s)
    return items


def parse_dialogue_state_from_prompt(user_prompt: str) -> dict[str, Any]:
    state: dict[str, Any] = {
        "context": [],
        "told": [],
        "memory": [],
        "background": [],
        "inferred": [],
        "has_explicit_background": False,
        "has_explicit_inferred": False,
    }
    if not isinstance(user_prompt, str):
        return state

    label_map = {
        "Context": "context",
        "Told": "told",
        "Memory": "memory",
        "Background": "background",
        "Inferred": "inferred",
    }
    for line in user_prompt.splitlines():
        stripped = line.strip()
        if stripped.startswith("Dialogue so far:"):
            break
        for prefix, key in label_map.items():
            if stripped.startswith(f"{prefix}:"):
                if key == "background":
                    state["has_explicit_background"] = True
                elif key == "inferred":
                    state["has_explicit_inferred"] = True
                rhs = stripped.split(":", 1)[1]
                state[key].extend(_split_store_items(rhs))
                break
    return state


def _extract_role_heads(
    tokens: list[dict[str, Any]],
    eff_roles: list[str],
    role: str,
) -> tuple[str, ...]:
    heads: list[str] = []
    n = len(tokens)
    for i, (tok, eff) in enumerate(zip(tokens, eff_roles)):
        if eff != role:
            continue
        cls = tok["class"]
        if cls in _HEAD_NOMINAL_CLASSES:
            nxt_same = (
                i + 1 < n
                and eff_roles[i + 1] == role
                and tokens[i + 1]["class"] in _HEAD_NOMINAL_CLASSES
            )
            if tok["comma"] or not nxt_same:
                heads.append(tok["root"])
    return tuple(heads)


def _clause_fact_signature(cl: dict[str, Any]) -> dict[str, Any] | None:
    ps = cl.get("pred_span")
    if ps is None:
        return None
    toks = cl["tokens"]
    eff = cl["effective_roles"]
    doer = _extract_role_heads(toks, eff, "ga")
    pred = tuple(t["root"] for t in toks[ps[0] : ps[1] + 1])
    pa = _extract_role_heads(toks, eff, "pa")
    ni = _extract_role_heads(toks, eff, "ni")
    de = _extract_role_heads(toks, eff, "de")
    return {
        "slot": (doer, pred),
        "pa": pa,
        "ni": ni,
        "de": de,
        "negated": bool(cl.get("negated")),
        "evidential": cl.get("evidential", ""),
    }


def _parse_store_item_facts(item: str, lexicon: dict[str, dict[str, str]]) -> list[dict[str, Any]]:
    s = item.strip().rstrip(".")
    if not s:
        return []
    toks = s.split()
    has_part = bool(toks and toks[-1] in validator.PARTS)
    candidates = [f"{s}."] if has_part else [f"{s} ka.", f"{s} ma."]
    for cand in candidates:
        res = validator.validate_utterance(cand, lexicon)
        if res["ok"]:
            sigs: list[dict[str, Any]] = []
            for cl in res["clauses"]:
                sig = _clause_fact_signature(cl)
                if sig is not None:
                    sigs.append(sig)
            return sigs
    return []


def _facts_match(utt_sig: dict[str, Any], store_sig: dict[str, Any]) -> bool:
    if utt_sig["slot"] != store_sig["slot"]:
        return False
    if utt_sig["negated"] != store_sig["negated"]:
        return False
    if utt_sig["pa"] != store_sig["pa"]:
        return False
    if store_sig["ni"] and utt_sig["ni"] != store_sig["ni"]:
        return False
    if store_sig["de"] and utt_sig["de"] != store_sig["de"]:
        return False
    return True


def _facts_conflict(sig_a: dict[str, Any], sig_b: dict[str, Any]) -> bool:
    if sig_a["slot"] != sig_b["slot"]:
        return False
    if sig_a["negated"] != sig_b["negated"]:
        return True
    if sig_a["pa"] != sig_b["pa"]:
        return True
    if sig_a["de"] and sig_b["de"] and sig_a["de"] != sig_b["de"]:
        return True
    if sig_a["ni"] and sig_b["ni"] and sig_a["ni"] != sig_b["ni"]:
        return True
    return False


def check_state_to_source(
    state: dict[str, Any],
    utterance: str,
    lexicon: dict[str, dict[str, str]] | None = None,
) -> dict[str, Any]:
    lex = validator._resolve_lexicon(lexicon)
    s = utterance.strip() if isinstance(utterance, str) else ""
    vres = validator.validate_utterance(s, lex)
    if not vres["ok"]:
        return {
            "ok": False,
            "expected_source": "",
            "observed_sources": [],
            "expected_conflict": False,
            "observed_conflict": False,
            "reason": f"invalid_utterance:{vres['reason']}",
        }

    if vres["constructions"] == ["interjection"]:
        return {
            "ok": True,
            "expected_source": "",
            "observed_sources": [],
            "expected_conflict": False,
            "observed_conflict": False,
            "reason": "ok_interj",
        }

    if vres["is_veiled"]:
        return {
            "ok": True,
            "expected_source": "",
            "observed_sources": [],
            "expected_conflict": False,
            "observed_conflict": False,
            "reason": "ok_veiled",
        }

    observed_sources = list(vres["evidentials"])
    observed_ev = observed_sources[0] if observed_sources else ""
    observed_conflict = vres["final_particle"] == "shi"

    primary_sig: dict[str, Any] | None = None
    for cl in vres["clauses"]:
        sig = _clause_fact_signature(cl)
        if sig is not None:
            primary_sig = sig
            break

    if primary_sig is None:
        return {
            "ok": False,
            "expected_source": "",
            "observed_sources": observed_sources,
            "expected_conflict": False,
            "observed_conflict": observed_conflict,
            "reason": "no_predicate_clause",
        }

    store_facts: dict[str, list[dict[str, Any]]] = {}
    for store_key, _ in STORE_PRECEDENCE:
        parsed_list: list[dict[str, Any]] = []
        for item in state.get(store_key, []):
            parsed_list.extend(_parse_store_item_facts(item, lex))
        store_facts[store_key] = parsed_list

    primary_slot = primary_sig["slot"]
    ctx_slot_facts = [f for f in store_facts["context"] if f["slot"] == primary_slot]
    mem_slot_facts = [f for f in store_facts["memory"] if f["slot"] == primary_slot]
    is_statement = vres["final_particle"] in STATEMENT_PARTICLES

    expected_conflict = False
    if is_statement and ctx_slot_facts and mem_slot_facts:
        expected_conflict = any(
            _facts_conflict(cf, mf) for cf in ctx_slot_facts for mf in mem_slot_facts
        )

    expected_source = ""
    if expected_conflict:
        expected_source = "ko"
    else:
        for store_key, ev_code in STORE_PRECEDENCE:
            if any(_facts_match(primary_sig, sf) for sf in store_facts[store_key]):
                expected_source = ev_code
                break

        if not expected_source:
            if observed_ev == "ro" and not state.get("has_explicit_background", False):
                expected_source = "ro"
            elif observed_ev == "ri" and not state.get("has_explicit_inferred", False):
                held_n = sum(len(store_facts[k]) for k in ("context", "told", "memory"))
                if held_n >= 2:
                    expected_source = "ri"

    reasons: list[str] = []
    if not expected_source:
        reasons.append(f"fact_not_found_for_source:{observed_ev}")
    elif observed_ev != expected_source:
        reasons.append(f"expected_{expected_source}_got_{observed_ev}")

    if expected_conflict != observed_conflict:
        if expected_conflict:
            reasons.append("missing_shi_on_context_memory_conflict")
        else:
            reasons.append("unexpected_shi_without_context_memory_conflict")

    ok = len(reasons) == 0
    return {
        "ok": ok,
        "expected_source": expected_source,
        "observed_sources": observed_sources,
        "expected_conflict": expected_conflict,
        "observed_conflict": observed_conflict,
        "reason": "ok" if ok else "; ".join(reasons),
    }


# ---------------------------------------------------------------------------
# 3. Genderless-by-Default Compliance (D63)
# ---------------------------------------------------------------------------

def _gender_root_set(lexicon: dict[str, dict[str, str]]) -> set[str]:
    roots = set(DEFAULT_GENDER_ROOTS)
    for w, row in lexicon.items():
        if row.get("topic") == "Sex and gender":
            roots.add(w)
    return roots


def _extract_candidate_roots(utterance: str, lexicon: dict[str, dict[str, str]]) -> list[str]:
    res = validator.validate_utterance(utterance, lexicon)
    if res["ok"]:
        return [
            tok["root"]
            for cl in res["clauses"]
            for tok in cl["tokens"]
            if tok.get("root")
        ]

    roots: list[str] = []
    suffixes = validator.ROLES | validator.EVIDS
    for raw in re.findall(r"[a-z]+", utterance.lower()):
        if raw in lexicon:
            roots.append(raw)
        elif len(raw) > 2 and raw[-2:] in suffixes:
            roots.append(raw[:-2])
        else:
            roots.append(raw)
    return roots


def check_genderless(
    utterance: str,
    lexicon: dict[str, dict[str, str]] | None = None,
    *,
    english_text: str | None = None,
    scenario_allows_gender: bool = False,
) -> dict[str, Any]:
    lex = validator._resolve_lexicon(lexicon)
    if scenario_allows_gender:
        return {
            "ok": True,
            "flagged_conlang": [],
            "flagged_english": [],
            "reason": "ok_scenario_allows_gender",
        }

    gender_roots = _gender_root_set(lex)
    flagged_conlang: list[str] = []
    if isinstance(utterance, str) and utterance.strip():
        for rt in _extract_candidate_roots(utterance, lex):
            if rt in gender_roots and rt not in flagged_conlang:
                flagged_conlang.append(rt)

    flagged_english: list[str] = []
    if isinstance(english_text, str) and english_text.strip():
        for word in _EN_WORD_RE.findall(english_text.lower()):
            if word in GENDERED_ENGLISH_WORDS and word not in flagged_english:
                flagged_english.append(word)

    ok = not flagged_conlang and not flagged_english
    if ok:
        reason = "ok"
    else:
        parts: list[str] = []
        if flagged_conlang:
            parts.append(f"conlang={flagged_conlang}")
        if flagged_english:
            parts.append(f"english={flagged_english}")
        reason = "gendered_terms_found:" + ",".join(parts)

    return {
        "ok": ok,
        "flagged_conlang": flagged_conlang,
        "flagged_english": flagged_english,
        "reason": reason,
    }


# ---------------------------------------------------------------------------
# 4. Talezo v1.0 Lexicon Kind / Valency Plausibility
# ---------------------------------------------------------------------------

def _effective_nominal_kinds(
    tokens: list[dict[str, Any]],
    eff_roles: list[str],
    role: str,
    lexicon: dict[str, dict[str, str]],
) -> list[tuple[str, str]]:
    results: list[tuple[str, str]] = []
    n = len(tokens)
    for i, (tok, eff) in enumerate(zip(tokens, eff_roles)):
        if eff != role:
            continue
        cls = tok["class"]
        rt = tok["root"]
        nxt_head = (
            i + 1 < n
            and eff_roles[i + 1] == role
            and tokens[i + 1]["class"] in _HEAD_NOMINAL_CLASSES
        )
        if cls in _HEAD_NOMINAL_CLASSES:
            if not tok["comma"] and nxt_head:
                continue
            if rt == "chosheho":
                kind = "WILDCARD"
            elif rt == "zirulo":
                kind = "PART"
            elif rt == "weveyo":
                kind = "PLACE"
            elif cls == "NAME":
                kind = "PART"
            elif cls == "CODE":
                kind = "INFO"
            elif rt in lexicon:
                kind = lexicon[rt].get("kind", "")
            else:
                kind = ""
            results.append((rt, kind))
        elif cls in ("M", "M_BARE") and lexicon.get(rt, {}).get("topic") == "Numerals":
            nxt_same_role = (
                i + 1 < n
                and eff_roles[i + 1] == role
                and tokens[i + 1]["class"] in (_HEAD_NOMINAL_CLASSES | {"M", "M_BARE"})
            )
            if tok["comma"] or not nxt_same_role:
                results.append((rt, "ABSTRACT"))
    return results


def check_plausibility(
    utterance: str,
    lexicon: dict[str, dict[str, str]] | None = None,
) -> dict[str, Any]:
    lex = validator._resolve_lexicon(lexicon)
    if not isinstance(utterance, str) or not utterance.strip():
        return {"ok": False, "violations": ["empty_utterance"], "reason": "empty_utterance"}

    vres = validator.validate_utterance(utterance, lex)
    if not vres["ok"]:
        reason = f"invalid_utterance:{vres['reason']}"
        return {"ok": False, "violations": [reason], "reason": reason}

    if vres["constructions"] == ["interjection"]:
        return {"ok": True, "violations": [], "reason": "ok_interj"}
    if vres["is_veiled"]:
        return {"ok": True, "violations": [], "reason": "ok_veiled"}

    violations: list[str] = []
    for cl in vres["clauses"]:
        if cl["kind"] == "topic" or cl["pred_span"] is None:
            continue
        toks = cl["tokens"]
        eff = cl["effective_roles"]
        ps_start, ps_end = cl["pred_span"]

        ga_heads = _effective_nominal_kinds(toks, eff, "ga", lex)
        pa_heads = _effective_nominal_kinds(toks, eff, "pa", lex)

        for pi in range(ps_start, ps_end + 1):
            ptok = toks[pi]
            prow = lex.get(ptok["root"], {})
            ptype = prow.get("type", "")
            doer_str = prow.get("doer", "").strip()
            acted_str = prow.get("acted_on", "").strip()

            if ptok["class"] == "M_PRED" and not doer_str and not acted_str:
                continue

            if ptype in ("V", "NV", "M"):
                if doer_str:
                    allowed_doer = {k.strip() for k in doer_str.split("|") if k.strip()}
                    for rt, kind in ga_heads:
                        if kind != "WILDCARD" and kind not in allowed_doer:
                            violations.append(
                                f"doer_kind_mismatch:{ptok['root']}(allows={doer_str})<-{rt}({kind})"
                            )

                if acted_str:
                    allowed_pa = {k.strip() for k in acted_str.split("|") if k.strip()}
                    for rt, kind in pa_heads:
                        if kind != "WILDCARD" and kind not in allowed_pa:
                            if not (
                                rt in _PHONETIC_LETTER_ROOTS
                                and ("INFO" in allowed_pa or "ABSTRACT" in allowed_pa)
                            ):
                                violations.append(
                                    f"acted_on_kind_mismatch:{ptok['root']}(allows={acted_str})<-{rt}({kind})"
                                )
                elif pa_heads:
                    for rt, kind in pa_heads:
                        violations.append(
                            f"intransitive_with_pa:{ptok['root']}<-{rt}({kind})"
                        )

    ok = len(violations) == 0
    return {
        "ok": ok,
        "violations": violations,
        "reason": "ok" if ok else "; ".join(violations),
    }


# ---------------------------------------------------------------------------
# 5. Measurable Style Rules & Anti-Translationese / Diversity Metrics
# ---------------------------------------------------------------------------

def _split_clause_word_counts(utterance: str) -> list[int]:
    s = utterance.strip()
    if not s:
        return []
    if s.startswith("zuchema;"):
        rest = s[len("zuchema;") :].strip()
        counts: list[int] = []
        for u in validator._split_block_utterances(rest):
            counts.extend(_split_clause_word_counts(u))
        return counts
    if s.endswith("."):
        s = s[:-1]
    counts = []
    for seg in s.split(";"):
        words = seg.strip().split()
        if words:
            counts.append(len(words))
    return counts


def _shannon_entropy_bits(counter: collections.Counter[Any]) -> float:
    total = sum(counter.values())
    if total <= 0:
        return 0.0
    return -sum((c / total) * math.log2(c / total) for c in counter.values() if c > 0)


def _parse_skeleton(res: dict[str, Any]) -> str:
    """Compute a structural syntactic skeleton (independent of lexical content) for diversity entropy."""
    if not res["ok"]:
        return "INVALID"
    if res["constructions"] == ["interjection"]:
        return "INTERJ"
    if res["is_veiled"]:
        return "VEIL_T2" if "veiled_tier2" in res["constructions"] else "VEIL_T1"
    cl_parts: list[str] = []
    for cl in res["clauses"]:
        tok_sig = []
        for t in cl.get("tokens", []):
            cls = t.get("class", "")
            if cls == "F":
                rt = t.get("root", "")
                if rt == "shoheme":
                    tok_sig.append("NOT")
                elif rt in validator.CONFIDENCE_MARKERS:
                    tok_sig.append("CONF")
                else:
                    tok_sig.append("ADV")
            elif cls in ("V", "M_PRED"):
                tok_sig.append(f"{cls}:{t.get('ending', '')}")
            else:
                tok_sig.append(f"{cls}:{t.get('ending', '')}{',' if t.get('comma') else ''}")
        mk = cl.get("marker", "")
        pt = cl.get("particle", "")
        cl_parts.append(f"{cl.get('kind', '')}({' '.join(tok_sig)}){f':{mk}' if mk else ''}{f'/{pt}' if pt else ''}")
    prefix = "BLK:" if "compact_block" in res["constructions"] else ("CMP:" if res["is_compact"] else "")
    return prefix + ";".join(cl_parts)


def compute_diversity_metrics(
    utterances: list[str],
    lexicon: dict[str, dict[str, str]] | None = None,
) -> dict[str, Any]:
    """Compute native-feature density & parse-skeleton entropy."""
    lex = validator._resolve_lexicon(lexicon)
    norm = [u.strip() for u in utterances if isinstance(u, str) and u.strip()]
    total = len(norm)
    if total == 0:
        return {
            "total_utterances": 0,
            "evidential_entropy_bits": 0.0,
            "non_ko_evidential_pct": 0.0,
            "gideshi_topic_pct": 0.0,
            "dishega_relative_pct": 0.0,
            "confidence_marker_pct": 0.0,
            "zuchema_compact_pct": 0.0,
            "difrasismo_or_pair_pct": 0.0,
            "hex_or_veiled_pct": 0.0,
            "native_feature_density": 0.0,
            "unique_parse_skeletons": 0,
            "parse_skeleton_entropy_bits": 0.0,
        }

    ev_counter: collections.Counter[str] = collections.Counter()
    skel_counter: collections.Counter[str] = collections.Counter()
    gideshi_n = 0
    dishega_n = 0
    conf_n = 0
    zuchema_n = 0
    pair_n = 0
    hex_veiled_n = 0
    total_native_features = 0

    val_cache: dict[str, dict[str, Any]] = {}
    for u in norm:
        res = val_cache.get(u)
        if res is None:
            res = validator.validate_utterance(u, lex)
            val_cache[u] = res
        if not res["ok"]:
            continue

        skel_counter[_parse_skeleton(res)] += 1
        constructions = set(res["constructions"])
        feat_count = 0

        for ev in res["evidentials"]:
            ev_counter[ev] += 1
        if any(ev != "ko" for ev in res["evidentials"]):
            feat_count += 1
        if "topic" in constructions:
            gideshi_n += 1
            feat_count += 1
        if "relative_clause" in constructions:
            dishega_n += 1
            feat_count += 1
        if "confidence" in constructions:
            conf_n += 1
            feat_count += 1
        if res["is_compact"] or "compact_block" in constructions:
            zuchema_n += 1
            feat_count += 1
        if "pair" in constructions:
            pair_n += 1
            feat_count += 1
        if res["is_veiled"] or "hex_checked" in constructions or "hex_number" in constructions:
            hex_veiled_n += 1
            feat_count += 1

        total_native_features += feat_count

    tot_ev = sum(ev_counter.values())
    non_ko_ev = sum(c for k, c in ev_counter.items() if k != "ko")

    return {
        "total_utterances": total,
        "evidential_entropy_bits": round(_shannon_entropy_bits(ev_counter), 4),
        "non_ko_evidential_pct": round((100.0 * non_ko_ev / tot_ev) if tot_ev else 0.0, 4),
        "gideshi_topic_pct": round(100.0 * gideshi_n / total, 4),
        "dishega_relative_pct": round(100.0 * dishega_n / total, 4),
        "confidence_marker_pct": round(100.0 * conf_n / total, 4),
        "zuchema_compact_pct": round(100.0 * zuchema_n / total, 4),
        "difrasismo_or_pair_pct": round(100.0 * pair_n / total, 4),
        "hex_or_veiled_pct": round(100.0 * hex_veiled_n / total, 4),
        "native_feature_density": round(total_native_features / total, 4),
        "unique_parse_skeletons": len(skel_counter),
        "parse_skeleton_entropy_bits": round(_shannon_entropy_bits(skel_counter), 4),
    }


def compute_style_stats(
    utterances: list[str],
    lexicon: dict[str, dict[str, str]] | None = None,
) -> dict[str, Any]:
    lex = validator._resolve_lexicon(lexicon)
    norm = [u.strip() for u in utterances if isinstance(u, str)]
    total_utterances = len(norm)
    unique_utterances = len(set(norm))
    unique_utterance_pct = (100.0 * unique_utterances / total_utterances) if total_utterances else 0.0
    duplicate_rate_pct = (100.0 * (total_utterances - unique_utterances) / total_utterances) if total_utterances else 0.0

    clause_lengths: list[int] = []
    for u in norm:
        clause_lengths.extend(_split_clause_word_counts(u))

    clause_count = len(clause_lengths)
    phrase_len_mean = (sum(clause_lengths) / clause_count) if clause_count else 0.0
    in_range_count = sum(
        1
        for length in clause_lengths
        if STYLE_RULES["phrase_len_min"] <= length <= STYLE_RULES["phrase_len_max"]
    )
    phrase_len_in_range_pct = (100.0 * in_range_count / clause_count) if clause_count else 0.0

    val_cache: dict[str, dict[str, Any]] = {}
    particle_counter: collections.Counter[str] = collections.Counter()
    evidential_counter: collections.Counter[str] = collections.Counter()
    vocab_counter: collections.Counter[str] = collections.Counter()

    statement_count = 0
    shi_count = 0
    pair_count = 0

    for u in norm:
        res = val_cache.get(u)
        if res is None:
            res = validator.validate_utterance(u, lex)
            val_cache[u] = res
        if not res["ok"]:
            continue

        fp = res["final_particle"]
        if fp:
            particle_counter[fp] += 1
        if fp in STATEMENT_PARTICLES:
            statement_count += 1
            if fp == "shi":
                shi_count += 1
        if "pair" in res["constructions"]:
            pair_count += 1
        for ev in res["evidentials"]:
            evidential_counter[ev] += 1
        for cl in res["clauses"]:
            mk = cl.get("marker", "")
            if mk in lex:
                vocab_counter[mk] += 1
            for tok in cl["tokens"]:
                rt = tok.get("root", "")
                if rt in lex:
                    vocab_counter[rt] += 1

    shi_statement_pct = (100.0 * shi_count / statement_count) if statement_count else 0.0
    pair_rate_pct = (100.0 * pair_count / total_utterances) if total_utterances else 0.0

    total_particles = sum(particle_counter.values())
    max_single_particle_share_pct = (
        100.0 * max(particle_counter.values()) / total_particles
        if total_particles
        else 0.0
    )

    vocab_active_used = len(vocab_counter)
    vocab_total = len(lex)
    vocab_active_coverage_pct = (100.0 * vocab_active_used / vocab_total) if vocab_total else 0.0
    vocab_entropy_bits = _shannon_entropy_bits(vocab_counter)

    violations: list[str] = []
    if phrase_len_in_range_pct < STYLE_RULES["phrase_len_in_range_min_pct"]:
        violations.append("phrase_len_in_range_min_pct")
    if shi_statement_pct < STYLE_RULES["shi_statement_min_pct"]:
        violations.append("shi_statement_min_pct")
    if shi_statement_pct > STYLE_RULES["shi_statement_max_pct"]:
        violations.append("shi_statement_max_pct")
    if duplicate_rate_pct > STYLE_RULES["duplicate_rate_max_pct"]:
        violations.append("duplicate_rate_max_pct")
    if unique_utterance_pct < STYLE_RULES["unique_utterance_min_pct"]:
        violations.append("unique_utterance_min_pct")
    if pair_rate_pct < STYLE_RULES["pair_rate_min_pct"]:
        violations.append("pair_rate_min_pct")
    if pair_rate_pct > STYLE_RULES["pair_rate_max_pct"]:
        violations.append("pair_rate_max_pct")
    if vocab_active_coverage_pct < STYLE_RULES["vocab_active_coverage_min_pct"]:
        violations.append("vocab_active_coverage_min_pct")
    if max_single_particle_share_pct > STYLE_RULES["max_single_particle_share_pct"]:
        violations.append("max_single_particle_share_pct")

    return {
        "ok": len(violations) == 0,
        "violations": violations,
        "total_utterances": total_utterances,
        "unique_utterances": unique_utterances,
        "duplicate_rate_pct": round(duplicate_rate_pct, 4),
        "unique_utterance_pct": round(unique_utterance_pct, 4),
        "clause_count": clause_count,
        "phrase_len_mean": round(phrase_len_mean, 4),
        "phrase_len_in_range_pct": round(phrase_len_in_range_pct, 4),
        "statement_count": statement_count,
        "shi_statement_pct": round(shi_statement_pct, 4),
        "pair_count": pair_count,
        "pair_rate_pct": round(pair_rate_pct, 4),
        "particle_counts": dict(particle_counter),
        "max_single_particle_share_pct": round(max_single_particle_share_pct, 4),
        "evidential_counts": dict(evidential_counter),
        "vocab_active_used": vocab_active_used,
        "vocab_total": vocab_total,
        "vocab_active_coverage_pct": round(vocab_active_coverage_pct, 4),
        "vocab_entropy_bits": round(vocab_entropy_bits, 4),
    }


# ---------------------------------------------------------------------------
# 6. Corpus Extraction, Audit Sample Export & Report Card
# ---------------------------------------------------------------------------

def split_turn_text_to_utterances(text: str) -> list[str]:
    """Split a turn text into individual Talezo v1.0 validation units.

    Block-scoped compact register (`zuchema; ...`) is kept intact as a single unit.
    Multi-sentence turns are split on period + whitespace boundaries.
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
    parts = [p.strip() for p in re.split(r"\.\s+", s) if p.strip()]
    out: list[str] = []
    for i, part in enumerate(parts):
        if i < len(parts) - 1:
            out.append(part if part.endswith(".") else f"{part}.")
        else:
            out.append(part)
    return out


def _extract_record_items(rec: dict[str, Any]) -> list[dict[str, Any]]:
    """Extract one or more conlang utterance items from a synthetic or structured organic record."""
    if "turns" in rec and isinstance(rec["turns"], list):
        allows_gender = bool(rec.get("scenario_allows_gender", False))
        items: list[dict[str, Any]] = []
        for turn in rec["turns"]:
            if not isinstance(turn, dict):
                continue
            text = turn.get("text", "")
            eng = turn.get("free_english")
            for utt in split_turn_text_to_utterances(text):
                items.append({
                    "is_conlang": True,
                    "is_dialogue": False,
                    "utterance": utt,
                    "english": eng,
                    "prompt": "",
                    "kind": str(rec.get("genre", "organic_turn")),
                    "scenario_allows_gender": allows_gender,
                })
        return items

    return [_extract_record_fields(rec)]


def _extract_record_fields(rec: dict[str, Any]) -> dict[str, Any]:
    if "utterance" in rec and isinstance(rec["utterance"], str):
        return {
            "is_conlang": True,
            "is_dialogue": bool(rec.get("state") or rec.get("prompt")),
            "utterance": rec["utterance"].strip(),
            "english": rec.get("english"),
            "prompt": rec.get("prompt", ""),
            "kind": rec.get("meta", {}).get("kind", "utterance"),
            "scenario_allows_gender": bool(rec.get("scenario_allows_gender", False)),
        }

    meta = rec.get("meta") or {}
    kind = str(meta.get("kind", ""))
    msgs = {m.get("role", ""): m.get("content", "") for m in rec.get("messages", [])}
    user_txt = msgs.get("user", "")
    asst_txt = msgs.get("assistant", "")

    if kind.startswith("drill_"):
        return {
            "is_conlang": False,
            "is_dialogue": False,
            "utterance": "",
            "english": None,
            "prompt": "",
            "kind": kind,
            "scenario_allows_gender": False,
        }

    if kind in ("con2en", "con2gloss", "talezo2lang") or kind.startswith("talezo2") or kind.startswith("con2"):
        return {
            "is_conlang": True,
            "is_dialogue": False,
            "utterance": asst_txt if not user_txt else user_txt.strip(),
            "english": asst_txt if kind == "con2en" else None,
            "prompt": "",
            "kind": kind,
            "scenario_allows_gender": False,
        }

    is_dialogue = kind == "dialogue_turn" or ("Context:" in user_txt and "Memory:" in user_txt)
    english = user_txt if kind == "en2con" else None
    return {
        "is_conlang": True,
        "is_dialogue": is_dialogue,
        "utterance": asst_txt.strip(),
        "english": english,
        "prompt": user_txt if is_dialogue else "",
        "kind": kind,
        "scenario_allows_gender": False,
    }


def _iter_corpus_records(
    corpus_source: str | Path,
    sample_limit: int | None = None,
) -> list[dict[str, Any]]:
    src = Path(corpus_source)
    records: list[dict[str, Any]] = []

    def _consume_lines(line_iter: Any) -> None:
        for raw in line_iter:
            line = raw.decode("utf-8") if isinstance(raw, bytes) else raw
            s = line.strip()
            if not s:
                continue
            records.append(json.loads(s))
            if sample_limit is not None and len(records) >= sample_limit:
                break

    if src.is_dir():
        target = src / "train_synthetic.jsonl"
        if not target.exists():
            target = src / "train.jsonl"
        with target.open("r", encoding="utf-8") as handle:
            _consume_lines(handle)
    elif src.suffix == ".zip":
        with zipfile.ZipFile(src, "r") as zf:
            name = "train_synthetic.jsonl" if "train_synthetic.jsonl" in zf.namelist() else "train.jsonl"
            with zf.open(name, "r") as handle:
                _consume_lines(handle)
    else:
        with src.open("r", encoding="utf-8") as handle:
            _consume_lines(handle)

    return records


def export_audit_sample(
    records: list[dict[str, Any]],
    out_path: str | Path,
    *,
    lexicon: dict[str, dict[str, str]] | None = None,
    n: int = 50,
    seed: int = 42,
) -> list[dict[str, Any]]:
    lex = validator._resolve_lexicon(lexicon)
    parsed_pool = [item for r in records for item in _extract_record_items(r)]
    conlang_pool = [p for p in parsed_pool if p["is_conlang"] and p["utterance"]]
    pool = conlang_pool if conlang_pool else parsed_pool

    rng = random.Random(seed)
    sample_size = min(n, len(pool))
    chosen = rng.sample(pool, sample_size) if sample_size > 0 else []

    out_rows: list[dict[str, Any]] = []
    for item in chosen:
        utt = item["utterance"]
        eng = item["english"]
        vres = validator.validate_utterance(utt, lex)
        rt = check_roundtrip(utt, lex)
        plaus = check_plausibility(utt, lex)
        gender = check_genderless(
            utt,
            lex,
            english_text=eng,
            scenario_allows_gender=bool(item.get("scenario_allows_gender", False)),
        )
        out_rows.append({
            "utterance": utt,
            "english": eng if eng is not None else "",
            "gloss": rt["gloss"],
            "validation": {
                "ok": vres["ok"],
                "reason": vres["reason"],
                "constructions": vres["constructions"],
            },
            "plausibility": plaus,
            "gender": gender,
            "naturalness_1_5": None,
            "fidelity_1_5": None,
            "notes": "",
        })

    dest = Path(out_path)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with dest.open("w", encoding="utf-8") as handle:
        for row in out_rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")

    return out_rows


def _render_report_markdown(report: dict[str, Any]) -> str:
    inv = report["invariants"]
    st = report["style"]
    div = report["diversity"]
    status = "PASS" if report["passed"] else "FAIL"
    lines = [
        f"# Talezo v1.0 Corpus Audit Report Card - {status}",
        "",
        f"- **Corpus source**: `{report['corpus_source']}`",
        f"- **Total records**: {report['total_records']}",
        f"- **Conlang utterances**: {report['conlang_records']}",
        f"- **Dialogue turn records**: {report['dialogue_records']}",
        "",
        "## Structural Invariants (100.0% required)",
        "",
        "| Invariant | Pass % | Count |",
        "|---|---|---|",
        f"| Grammar valid (`validator`) | {inv['grammar_valid_pct']:.2f}% | {inv['grammar_valid_count']}/{report['conlang_records']} |",
        f"| Round-trip (`parse_to_gloss` <-> `gloss_to_text`) | {inv['roundtrip_pct']:.2f}% | {inv['roundtrip_ok_count']}/{report['conlang_records']} |",
        f"| State-to-source (D41 / `shi`) | {inv['state_to_source_pct']:.2f}% | {inv['state_to_source_ok_count']}/{report['dialogue_records']} |",
        f"| Genderless-by-default (D63) | {inv['genderless_pct']:.2f}% | {inv['genderless_ok_count']}/{report['conlang_records']} |",
        f"| Lexicon plausibility | {inv['plausibility_pct']:.2f}% | {inv['plausibility_ok_count']}/{report['conlang_records']} |",
        "",
        "## Style Metrics (`STYLE_RULES_v1.0`)",
        "",
        f"- **Style Passed**: `{st['ok']}` (violations: `{st['violations']}`)",
        f"- **Unique utterances**: {st['unique_utterances']}/{st['total_utterances']} ({st['unique_utterance_pct']:.2f}%, min {STYLE_RULES['unique_utterance_min_pct']}%)",
        f"- **Duplicate rate**: {st['duplicate_rate_pct']:.2f}% (max {STYLE_RULES['duplicate_rate_max_pct']}%)",
        f"- **Clause length**: mean {st['phrase_len_mean']:.2f} words; in [4, 8] = {st['phrase_len_in_range_pct']:.2f}% (min {STYLE_RULES['phrase_len_in_range_min_pct']}%)",
        f"- **Conflict `shi` rate (statements)**: {st['shi_statement_pct']:.2f}% (target {STYLE_RULES['shi_statement_min_pct']}-{STYLE_RULES['shi_statement_max_pct']}%)",
        f"- **Pair rate**: {st['pair_rate_pct']:.2f}% (target {STYLE_RULES['pair_rate_min_pct']}-{STYLE_RULES['pair_rate_max_pct']}%)",
        f"- **Max single particle share**: {st['max_single_particle_share_pct']:.2f}% (max {STYLE_RULES['max_single_particle_share_pct']}%)",
        f"- **Active vocabulary coverage**: {st['vocab_active_used']}/{st['vocab_total']} ({st['vocab_active_coverage_pct']:.2f}%, min {STYLE_RULES['vocab_active_coverage_min_pct']}%)",
        f"- **Vocabulary Shannon entropy**: {st['vocab_entropy_bits']:.4f} bits",
        f"- **Particle counts**: `{json.dumps(st['particle_counts'])}`",
        f"- **Evidential counts**: `{json.dumps(st['evidential_counts'])}`",
        "",
        "## Structural Diversity Metrics",
        "",
        f"- **Native-feature density (mean native features / utt)**: `{div['native_feature_density']:.4f}`",
        f"- **Evidential Shannon entropy**: `{div['evidential_entropy_bits']:.4f}` bits (non-`ko` share: `{div['non_ko_evidential_pct']:.2f}%`)",
        f"- **Topic fronting (`gideshi`) rate**: `{div['gideshi_topic_pct']:.2f}%`",
        f"- **Relative clause (`dishega`) rate**: `{div['dishega_relative_pct']:.2f}%`",
        f"- **Confidence marker (`bezira`/`muhoga`/`yobiwi`) rate**: `{div['confidence_marker_pct']:.2f}%`",
        f"- **Compact register (`zuchema` / `zuchema;`) rate**: `{div['zuchema_compact_pct']:.2f}%`",
        f"- **Difrasismo / pair rate**: `{div['difrasismo_or_pair_pct']:.2f}%`",
        f"- **Hex / veiled speech rate**: `{div['hex_or_veiled_pct']:.2f}%`",
        f"- **Unique parse skeletons**: `{div['unique_parse_skeletons']}` (Shannon entropy: `{div['parse_skeleton_entropy_bits']:.4f}` bits)",
        "",
    ]
    return "\n".join(lines)


def generate_report_card(
    corpus_source: str | Path,
    lexicon: dict[str, dict[str, str]] | None = None,
    *,
    sample_limit: int | None = None,
    out_json: str | Path | None = None,
    out_md: str | Path | None = None,
    audit_sample_out: str | Path | None = None,
    require_style: bool = True,
) -> dict[str, Any]:
    lex = validator._resolve_lexicon(lexicon)
    records = _iter_corpus_records(corpus_source, sample_limit=sample_limit)
    total_records = len(records)

    conlang_utterances: list[str] = []
    dialogue_records = 0
    valid_records = 0

    grammar_ok = 0
    roundtrip_ok = 0
    state_ok = 0
    gender_ok = 0
    plaus_ok = 0

    failure_samples: dict[str, list[dict[str, Any]]] = {
        "grammar": [],
        "roundtrip": [],
        "state_to_source": [],
        "genderless": [],
        "plausibility": [],
    }

    def _add_failure(bucket: str, entry: dict[str, Any]) -> None:
        if len(failure_samples[bucket]) < 5:
            failure_samples[bucket].append(entry)

    for rec in records:
        items = _extract_record_items(rec)
        rec_all_ok = True
        for fields in items:
            if not fields["is_conlang"]:
                continue

            utt = fields["utterance"]
            conlang_utterances.append(utt)

            vres = validator.validate_utterance(utt, lex)
            if vres["ok"]:
                grammar_ok += 1
            else:
                rec_all_ok = False
                _add_failure("grammar", {"utterance": utt, "reason": vres["reason"]})

            rt = check_roundtrip(utt, lex)
            if rt["ok"]:
                roundtrip_ok += 1
            else:
                rec_all_ok = False
                _add_failure("roundtrip", {"utterance": utt, "reason": rt["reason"]})

            gres = check_genderless(
                utt,
                lex,
                english_text=fields["english"],
                scenario_allows_gender=bool(fields.get("scenario_allows_gender", False)),
            )
            if gres["ok"]:
                gender_ok += 1
            else:
                rec_all_ok = False
                _add_failure("genderless", {"utterance": utt, "reason": gres["reason"]})

            pres = check_plausibility(utt, lex)
            if pres["ok"]:
                plaus_ok += 1
            else:
                rec_all_ok = False
                _add_failure("plausibility", {"utterance": utt, "reason": pres["reason"]})

            if fields["is_dialogue"]:
                dialogue_records += 1
                state = parse_dialogue_state_from_prompt(fields["prompt"])
                sres = check_state_to_source(state, utt, lex)
                if sres["ok"]:
                    state_ok += 1
                else:
                    rec_all_ok = False
                    _add_failure("state_to_source", {"utterance": utt, "reason": sres["reason"]})

        if rec_all_ok:
            valid_records += 1

    conlang_records = len(conlang_utterances)

    def _pct(ok_n: int, tot_n: int, *, zero_default: float = 0.0) -> float:
        return round((100.0 * ok_n / tot_n), 4) if tot_n > 0 else zero_default

    invariants: dict[str, Any] = {
        "grammar_valid_pct": _pct(grammar_ok, conlang_records),
        "roundtrip_pct": _pct(roundtrip_ok, conlang_records),
        "state_to_source_pct": _pct(state_ok, dialogue_records, zero_default=100.0),
        "genderless_pct": _pct(gender_ok, conlang_records),
        "plausibility_pct": _pct(plaus_ok, conlang_records),
        "grammar_valid_count": grammar_ok,
        "roundtrip_ok_count": roundtrip_ok,
        "state_to_source_ok_count": state_ok,
        "genderless_ok_count": gender_ok,
        "plausibility_ok_count": plaus_ok,
        "valid_records_count": valid_records,
        "failure_samples": failure_samples,
    }

    style = compute_style_stats(conlang_utterances, lex)
    diversity = compute_diversity_metrics(conlang_utterances, lex)
    invariants_ok = (
        conlang_records > 0
        and invariants["grammar_valid_pct"] == 100.0
        and invariants["roundtrip_pct"] == 100.0
        and invariants["state_to_source_pct"] == 100.0
        and invariants["genderless_pct"] == 100.0
        and invariants["plausibility_pct"] == 100.0
    )
    passed = invariants_ok and (bool(style["ok"]) if require_style else True)

    report: dict[str, Any] = {
        "corpus_source": str(corpus_source),
        "total_records": total_records,
        "valid_records": valid_records,
        "conlang_records": conlang_records,
        "dialogue_records": dialogue_records,
        "invariants": invariants,
        "style": style,
        "diversity": diversity,
        "passed": passed,
    }

    if out_json is not None:
        jp = Path(out_json)
        jp.parent.mkdir(parents=True, exist_ok=True)
        jp.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    if out_md is not None:
        mp = Path(out_md)
        mp.parent.mkdir(parents=True, exist_ok=True)
        mp.write_text(_render_report_markdown(report), encoding="utf-8")

    if audit_sample_out is not None:
        export_audit_sample(records, audit_sample_out, lexicon=lex, n=50, seed=42)

    return report


def _print_summary(report: dict[str, Any]) -> None:
    status = "PASS" if report["passed"] else "FAIL"
    inv = report["invariants"]
    st = report["style"]
    div = report["diversity"]
    print(
        f"[{status}] {report['corpus_source']} | records={report['valid_records']}/{report['total_records']} "
        f"(utterances={report['conlang_records']}, dialogue={report['dialogue_records']}) | "
        f"grammar={inv['grammar_valid_pct']:.1f}% roundtrip={inv['roundtrip_pct']:.1f}% "
        f"state={inv['state_to_source_pct']:.1f}% genderless={inv['genderless_pct']:.1f}% "
        f"plaus={inv['plausibility_pct']:.1f}% | style_ok={st['ok']} violations={st['violations']} | "
        f"native_density={div['native_feature_density']:.3f} skel_H={div['parse_skeleton_entropy_bits']:.2f}b"
    )


DEFAULT_DATA_DIR = CODE_DIR.parent / "datasets"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Talezo v1.0 Corpus Audit Suite")
    parser.add_argument("--corpus", type=Path, default=None, help="Path to a single .jsonl, .zip, or corpus directory")
    parser.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR, help="Path to flat data directory (default: ../data)")
    parser.add_argument("--out-json", type=Path, default=None, help="Optional JSON report card output path")
    parser.add_argument("--out-md", type=Path, default=None, help="Optional Markdown report card output path")
    parser.add_argument("--audit-sample", type=Path, default=None, help="Optional 50-row audit sample JSONL path")
    parser.add_argument("--limit", type=int, default=None, help="Optional maximum number of records to read")
    parser.add_argument("--dict", type=Path, default=validator.DEFAULT_DICT_CSV, help="Path to talezo_dictionary_v1_0_en.csv")
    parser.add_argument("--invariants-only", action="store_true", help="Check structural invariants without enforcing full-corpus STYLE_RULES thresholds")
    args = parser.parse_args(argv)

    lexicon = validator.load_lexicon(args.dict)

    if args.corpus is not None:
        report = generate_report_card(
            args.corpus,
            lexicon,
            sample_limit=args.limit,
            out_json=args.out_json,
            out_md=args.out_md,
            audit_sample_out=args.audit_sample,
            require_style=not args.invariants_only,
        )
        _print_summary(report)
        return 0 if report["passed"] else 1

    data_dir = args.data_dir
    if not data_dir.is_dir():
        print(f"[FAIL] Data directory not found: {data_dir}", file=sys.stderr)
        return 1

    all_ok = True
    synth_path = data_dir / "train_synthetic.jsonl"
    if synth_path.exists():
        rep_synth = generate_report_card(
            synth_path,
            lexicon,
            sample_limit=args.limit,
            out_json=args.out_json,
            out_md=args.out_md,
            audit_sample_out=args.audit_sample,
            require_style=not args.invariants_only,
        )
        _print_summary(rep_synth)
        all_ok = all_ok and rep_synth["passed"]
    else:
        print(f"[FAIL] Missing {synth_path}", file=sys.stderr)
        all_ok = False

    organic_path = data_dir / "train_organic_curated.jsonl"
    if organic_path.exists():
        rep_org = generate_report_card(
            organic_path,
            lexicon,
            sample_limit=args.limit,
            require_style=False,
        )
        _print_summary(rep_org)
        all_ok = all_ok and rep_org["passed"]

    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
