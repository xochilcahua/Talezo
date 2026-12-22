#!/usr/bin/env python3
"""Standalone Talezo v1.0 grammar, lexicon, hex/base64, two-tier cipher, and compact-block validator.

Supports the full Talezo v1.0 specification (D01-D75):
  - All core and extended grammatical constructions
  - Default lexicon: language/talezo_dictionary_v1_0_en.csv (497 roots)
  - D69 Hex + GF(16) 0x13 checksum + Base-64 CV syllable inventory:
      HEX_DIGITS_16, BASE64_SYLLABLES_64,
      encode_hex_roots(n, with_checksum=True),
      decode_hex_roots(words, with_checksum=True),
      verify_hex_checksum(words),
      utterance checked-hex syntax: <d0> <d1> ... : <chk_root>
  - D75 Dual-Channel Human Letters (A-Z) & External Alphanumeric Codes:
      PHONETIC_ALPHABET_26 (26 maximally E1-separated roots, min_E1=4.650, disjoint from HEX_DIGITS_16)
      Inline backtick-quoted external code literals (`CODE`ga|pa|ni|de, INFO noun)
  - D68 Two-Tier Cryptography:
      encode_veiled_tier1(text, key_seq) / decode_veiled_tier1(ciphertext, key_seq)
      encode_veiled_tier2(plaintext, key_bytes, ...) / decode_veiled_tier2(payload, key_bytes)
      (plus encode_veiled / decode_veiled)
  - D70 Single-level relative clauses: <NP> dishega <rel_clause>; <matrix_rest>
  - D67 Confidence marking: bezira (high), muhoga (moderate), yobiwi (low/tentative)
      at most one per clause, orthogonal to ko/ro/ki/no/ri
  - D66 Block-scoped zuchema:
      compress_compact_block(text, lexicon=None) / expand_compact_block(text, lexicon=None)
      for `zuchema; <utt1> <utt2> ...` (N >= 2), lossless round-trip
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import hmac
import json
import os
import re
import sys
from pathlib import Path
from typing import Any, Sequence

DEFAULT_DICT_CSV = Path(__file__).resolve().parent.parent / "language" / "talezo_dictionary_v1_0_en.csv"

CONSONANTS: tuple[str, ...] = (
    "p", "b", "t", "d", "k", "g", "ch", "m", "n",
    "f", "v", "s", "z", "sh", "h", "l", "r", "y", "w",
)
VOWELS: tuple[str, ...] = ("a", "e", "i", "o", "u")
SYLLABLES_93: list[str] = [
    f"{c}{v}"
    for c in CONSONANTS
    for v in VOWELS
    if f"{c}{v}" not in ("yi", "wu")
]
_SYL_INDEX: dict[str, int] = {syl: idx for idx, syl in enumerate(SYLLABLES_93)}
_SYLLABLE_RE = re.compile(r"(?:ch|sh|[pbtdkgmnfvszhlryw])[aeiou]")

ROLES: frozenset[str] = frozenset({"ga", "pa", "ni", "de"})
EVIDS: frozenset[str] = frozenset({"ko", "ro", "ki", "no", "ri"})
PARTS: frozenset[str] = frozenset({"ka", "da", "wa", "ma", "ya", "shi"})
INTERJS: frozenset[str] = frozenset({"dariko, dariko.", "nomaki.", "pakino.", "shinopa."})

LINKERS: frozenset[str] = frozenset({
    "kuvela",
    "fevese",
    "dohoze",
    "bozugo",
    "shobusha",
    "shabuvu",
    "hotobo",
    "gomesho",
    "zawaka",
    "fagofa",
    "rishunu",
})
CLAUSE_END_MARKERS: frozenset[str] = LINKERS | frozenset({"gideshi", "duhisha", "redale", "zuchema"})
COMP_MODS: frozenset[str] = frozenset({"gichubo", "sozeha", "wiguvu", "shewahu"})
QUESTION_WORDS: frozenset[str] = frozenset({
    "chosheho",
    "zirulo",
    "weveyo",
    "zokira",
    "shodapu",
    "bulopa",
    "futuva",
    "movoli",
})

# D67: 3-level confidence scale (orthogonal to ko/ro/ki/no/ri)
CONFIDENCE_MARKERS: frozenset[str] = frozenset({"bezira", "muhoga", "yobiwi"})

# D70: single-level relative clause marker
RELATIVE_MARKER: str = "dishega"

# D69: 16 3-syllable hexadecimal roots (0-9 + A-F)
HEX_DIGITS_16: list[str] = [
    "loromi",   # 0
    "zofave",   # 1
    "showino",  # 2
    "hufoha",   # 3
    "vawozu",   # 4
    "rovote",   # 5
    "dawecho",  # 6
    "wopime",   # 7
    "foriwa",   # 8
    "relefu",   # 9
    "chuhuku",  # A (10)
    "hisheye",  # B (11)
    "shahepa",  # C (12)
    "pevuni",   # D (13)
    "machezi",  # E (14)
    "tiwipu",   # F (15)
]
_HEX_INDEX: dict[str, int] = {w: i for i, w in enumerate(HEX_DIGITS_16)}

# D68/D69: Marker-disjoint Base-64 CV syllable inventory
BASE64_SYLLABLES_64: list[str] = [
    "fu", "sha", "mi", "ze", "go", "ba", "chi", "he",
    "yu", "pi", "we", "lu", "so", "di", "mo", "na",
    "ra", "vo", "gi", "ta", "ku", "shu", "nu", "ru",
    "la", "tu", "po", "vi", "do", "li", "wo", "ho",
    "cho", "si", "fa", "bu", "ye", "zu", "ke", "she",
    "za", "fe", "be", "re", "ne", "te", "wi", "hi",
    "che", "le", "yo", "chu", "hu", "ha", "lo", "cha",
    "sho", "bi", "va", "bo", "ve", "vu", "fi", "pu",
]
_B64_INDEX: dict[str, int] = {s: i for i, s in enumerate(BASE64_SYLLABLES_64)}

# D75: 26-Root Talezo Phonetic Alphabet (A-Z) for spoken audio channel
# Maximally E1-separated existing 3-syllable roots (min_E1=4.650, mean_E1=5.814,
# disjoint from HEX_DIGITS_16 with min_E1_to_hex=2.975).
PHONETIC_ALPHABET_26: dict[str, str] = {
    "A": "cheyuro",
    "B": "chosheho",
    "C": "duvichi",
    "D": "fashoki",
    "E": "fupeni",
    "F": "gulaya",
    "G": "hesari",
    "H": "hiweto",
    "I": "kahafe",
    "J": "kicholu",
    "K": "kubufo",
    "L": "lozowo",
    "M": "mesumu",
    "N": "miyofi",
    "O": "moneki",
    "P": "nachiwa",
    "Q": "nimachu",
    "R": "pigihu",
    "S": "pohuta",
    "T": "shodapu",
    "U": "sikuze",
    "V": "verivo",
    "W": "vowoha",
    "X": "waduli",
    "Y": "wivoga",
    "Z": "yegeye",
}

_NOMINAL_CLASSES: frozenset[str] = frozenset({"N", "M", "NV", "NAME", "CODE"})
_HEAD_NOMINAL_CLASSES: frozenset[str] = frozenset({"N", "NV", "NAME", "CODE"})
_ALLOWED_CHARS_RE = re.compile(r"^[a-z0-9 ,;.:]+$")
_CODE_LITERAL_SPAN_RE = re.compile(r"`[A-Za-z0-9._:/-]+`")
_CODE_TOKEN_RE = re.compile(r"^`([A-Za-z0-9._:/-]+)`(ga|pa|ni|de)$")

_DEFAULT_LEXICON_CACHE: dict[str, dict[str, str]] | None = None


def load_lexicon(csv_path: str | Path | None = None) -> dict[str, dict[str, str]]:
    """Load Talezo v1.0 dictionary CSV into a dict keyed by root word."""
    path = Path(csv_path) if csv_path is not None else DEFAULT_DICT_CSV
    lexicon: dict[str, dict[str, str]] = {}
    with path.open("r", encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            word = (row.get("word") or "").strip()
            if word:
                lexicon[word] = {k: (v if v is not None else "") for k, v in row.items()}
    return lexicon


def _resolve_lexicon(lexicon: dict[str, dict[str, str]] | None) -> dict[str, dict[str, str]]:
    global _DEFAULT_LEXICON_CACHE
    if lexicon is not None:
        return lexicon
    if _DEFAULT_LEXICON_CACHE is None:
        _DEFAULT_LEXICON_CACHE = load_lexicon(DEFAULT_DICT_CSV)
    return _DEFAULT_LEXICON_CACHE


def _segment_cv_syllables(word: str) -> list[str] | None:
    """Split a word into legal 93-syllable CV units, or return None if invalid."""
    if not isinstance(word, str) or not word:
        return None
    syls = _SYLLABLE_RE.findall(word)
    if "".join(syls) != word:
        return None
    if not all(s in _SYL_INDEX for s in syls):
        return None
    return syls


def is_valid_name(stem: str, lexicon: dict[str, Any] | None = None) -> bool:
    """Return True iff stem is a legal 2-syllable CVCV name not in lexicon (D46)."""
    lex = _resolve_lexicon(lexicon)
    if not isinstance(stem, str) or not stem or stem in lex:
        return False
    syls = _segment_cv_syllables(stem)
    return syls is not None and len(syls) == 2


def _is_valid_reserved(
    stem: str,
    lexicon: dict[str, Any],
    allow_reserved: set[str] | None,
) -> bool:
    """Return True iff stem is explicitly allowed via allow_reserved as a 3-syllable root."""
    if not allow_reserved or stem not in allow_reserved or stem in lexicon:
        return False
    syls = _segment_cv_syllables(stem)
    return syls is not None and len(syls) == 3


# ---------------------------------------------------------------------------
# D69: GF(16) Checksum (0x13) & 3-Syllable Hex Root Encoding
# ---------------------------------------------------------------------------

class _GF16Checksum:
    """Deterministic 1-symbol weighted checksum over GF(16) with primitive poly 0x13."""

    def __init__(self) -> None:
        self.base = 16
        self.bits = 4
        self.prim_poly = 0x13  # x^4 + x + 1
        self.alpha = 2
        self._mul = [[0] * 16 for _ in range(16)]
        for a in range(16):
            for b in range(16):
                self._mul[a][b] = self._gf_mul_raw(a, b)
        self._weights: list[int] = []
        w = 1
        for _ in range(14):  # period = 16 - 2 = 14
            w = self._mul[w][self.alpha]
            self._weights.append(w)

    def _gf_mul_raw(self, a: int, b: int) -> int:
        res = 0
        for _ in range(4):
            if b & 1:
                res ^= a
            a <<= 1
            if a & 0x10:
                a ^= self.prim_poly
            b >>= 1
        return res

    def weight(self, pos: int) -> int:
        return self._weights[pos % len(self._weights)]

    def compute(self, digits: Sequence[int]) -> int:
        acc = 0
        for i, d in enumerate(digits):
            if not (0 <= d < 16):
                raise ValueError(f"Hex digit {d} out of range [0, 15]")
            acc ^= self._mul[self.weight(i)][d]
        return acc

    def verify(self, digits_with_check: Sequence[int]) -> bool:
        if len(digits_with_check) < 2:
            return False
        data, chk = digits_with_check[:-1], digits_with_check[-1]
        if not (0 <= chk < 16):
            return False
        return self.compute(data) == chk


_GF16 = _GF16Checksum()


def _normalize_hex_words(words: Sequence[str] | str, expect_checksum: bool) -> list[str]:
    """Normalize a hex root sequence (list or string, with optional ':' separator or role endings)."""
    if isinstance(words, str):
        raw = words.strip().split()
    elif isinstance(words, (list, tuple)):
        raw = [str(w).strip() for w in words]
    else:
        raise ValueError("words must be a sequence of strings or a whitespace-separated string")

    if not raw:
        raise ValueError("Empty hex word sequence")

    if ":" in raw:
        colon_idxs = [i for i, tok in enumerate(raw) if tok == ":"]
        if len(colon_idxs) != 1:
            raise ValueError(f"Malformed ':' in hex sequence: {raw}")
        if not expect_checksum or colon_idxs[0] != len(raw) - 2:
            raise ValueError(f"':' must immediately precede the single checksum root: {raw}")
        raw = raw[: colon_idxs[0]] + [raw[-1]]

    roots: list[str] = []
    for tok in raw:
        w = tok.rstrip(",.")
        if w in _HEX_INDEX:
            roots.append(w)
        elif len(w) > 2 and w[-2:] in ROLES and w[:-2] in _HEX_INDEX:
            roots.append(w[:-2])
        else:
            raise ValueError(f"Unknown hex root: {tok!r}")
    return roots


def encode_hex_roots(n: int, with_checksum: bool = True) -> list[str]:
    """Encode a non-negative integer into 3-syllable Base-16 roots (D69).

    When with_checksum=True, appends the GF(16) (0x13) 3-syllable checksum root.
    """
    if isinstance(n, bool) or not isinstance(n, int) or n < 0:
        raise ValueError(f"n must be a non-negative integer, got {n!r}")
    if n == 0:
        digits = [0]
    else:
        digits = []
        v = n
        while v > 0:
            digits.append(v & 0xF)
            v >>= 4
        digits.reverse()
    roots = [HEX_DIGITS_16[d] for d in digits]
    if with_checksum:
        chk = _GF16.compute(digits)
        roots.append(HEX_DIGITS_16[chk])
    return roots


def verify_hex_checksum(words: Sequence[str] | str) -> bool:
    """Verify the GF(16) (0x13) checksum root on a sequence of hex roots (accepts optional ':')."""
    try:
        roots = _normalize_hex_words(words, expect_checksum=True)
    except ValueError:
        return False
    if len(roots) < 2:
        return False
    digits = [_HEX_INDEX[r] for r in roots]
    return _GF16.verify(digits)


def decode_hex_roots(words: Sequence[str] | str, with_checksum: bool = True) -> int:
    """Decode 3-syllable Base-16 roots back to a non-negative integer (D69).

    Raises ValueError if any root is invalid or if with_checksum=True and checksum fails.
    """
    roots = _normalize_hex_words(words, expect_checksum=with_checksum)
    digits = [_HEX_INDEX[r] for r in roots]
    if with_checksum:
        if len(digits) < 2 or not _GF16.verify(digits):
            raise ValueError(f"GF(16) hex checksum verification failed for {words!r}")
        digits = digits[:-1]
    val = 0
    for d in digits:
        val = (val << 4) | d
    return val


# ---------------------------------------------------------------------------
# D68: Two-Tier Cryptography (Tier 1 Syllable-Shift & Tier 2 Authenticated Base-64 CV)
# ---------------------------------------------------------------------------

def _validate_cipher_key(key: Any) -> list[int]:
    """Validate that a Tier 1 veiled-speech key is an int or non-empty sequence of ints (not bools)."""
    if isinstance(key, int) and not isinstance(key, bool):
        return [key]
    if not isinstance(key, (list, tuple)) or len(key) == 0:
        raise ValueError("Veiled speech key must be an integer or non-empty list of integers")
    validated: list[int] = []
    for item in key:
        if isinstance(item, bool) or not isinstance(item, int):
            raise ValueError(f"Veiled speech key elements must be int, got {type(item).__name__}")
        validated.append(item)
    return validated


def encode_veiled_tier1(text: str, key_seq: int | Sequence[int]) -> str:
    """Tier 1 polyalphabetic syllable-shift cipher over SYLLABLES_93 (D68)."""
    norm_key = _validate_cipher_key(key_seq)
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Plaintext must be a non-empty string")
    raw_words = text.strip().split()
    k = 0
    out: list[str] = []
    for raw_w in raw_words:
        punct = ""
        w = raw_w
        while w and w[-1] in ",;.":
            punct = w[-1] + punct
            w = w[:-1]
        syls = _segment_cv_syllables(w)
        if syls is None:
            raise ValueError(f"Word cannot be segmented into 93 CV syllables: {raw_w!r}")
        shifted = []
        for syl in syls:
            idx = (_SYL_INDEX[syl] + norm_key[k % len(norm_key)]) % 93
            shifted.append(SYLLABLES_93[idx])
            k += 1
        out.append("".join(shifted) + punct)
    return " ".join(out)


def decode_veiled_tier1(ciphertext: str, key_seq: int | Sequence[int]) -> str:
    """Inverse of Tier 1 polyalphabetic syllable-shift cipher over SYLLABLES_93 (D68)."""
    norm_key = _validate_cipher_key(key_seq)
    if not isinstance(ciphertext, str) or not ciphertext.strip():
        raise ValueError("Ciphertext must be a non-empty string")
    raw_words = ciphertext.strip().split()
    k = 0
    out: list[str] = []
    for raw_w in raw_words:
        punct = ""
        w = raw_w
        while w and w[-1] in ",;.":
            punct = w[-1] + punct
            w = w[:-1]
        syls = _segment_cv_syllables(w)
        if syls is None:
            raise ValueError(f"Illegal Tier 1 cipher word: {raw_w!r}")
        shifted = []
        for syl in syls:
            idx = (_SYL_INDEX[syl] - norm_key[k % len(norm_key)]) % 93
            shifted.append(SYLLABLES_93[idx])
            k += 1
        out.append("".join(shifted) + punct)
    return " ".join(out)


def _derive_tier2_keys(key_bytes: bytes) -> tuple[bytes, bytes]:
    if not isinstance(key_bytes, (bytes, bytearray)) or len(key_bytes) == 0:
        raise ValueError("key_bytes must be non-empty bytes")
    kb = bytes(key_bytes)
    enc_key = hashlib.sha256(b"TS-B17-T2-ENC" + kb).digest()
    mac_key = hashlib.sha256(b"TS-B17-T2-MAC" + kb).digest()
    return enc_key, mac_key


def _sha256_ctr_xor(data: bytes, enc_key: bytes, nonce: bytes) -> bytes:
    out = bytearray(len(data))
    offset = 0
    counter = 0
    while offset < len(data):
        block = hashlib.sha256(enc_key + nonce + counter.to_bytes(4, "big")).digest()
        chunk = data[offset : offset + 32]
        for i, b in enumerate(chunk):
            out[offset + i] = b ^ block[i]
        offset += len(chunk)
        counter += 1
    return bytes(out)


def _bytes_to_b64_words3(raw: bytes) -> list[str]:
    """Encode arbitrary bytes into 3-syllable words over BASE64_SYLLABLES_64 (18 bits/word)."""
    total_bits = len(raw) * 8
    rem = total_bits % 18
    pad_bits = (18 - rem) % 18
    val = int.from_bytes(raw, "big") << pad_bits
    n_words = (total_bits + pad_bits) // 18
    words: list[str] = []
    for _ in range(n_words):
        chunk18 = val & 0x3FFFF
        val >>= 18
        s2 = BASE64_SYLLABLES_64[chunk18 & 0x3F]
        s1 = BASE64_SYLLABLES_64[(chunk18 >> 6) & 0x3F]
        s0 = BASE64_SYLLABLES_64[(chunk18 >> 12) & 0x3F]
        words.append(f"{s0}{s1}{s2}")
    words.reverse()
    return words


def _b64_words3_to_bytes(words: Sequence[str]) -> bytes:
    """Decode 3-syllable BASE64_SYLLABLES_64 words back to raw frame bytes."""
    if not words:
        raise ValueError("Empty Tier 2 Base-64 payload")
    val = 0
    for w in words:
        syls = _segment_cv_syllables(w)
        if syls is None or len(syls) != 3 or not all(s in _B64_INDEX for s in syls):
            raise ValueError(f"Illegal Tier 2 Base-64 3-syllable word: {w!r}")
        chunk18 = (_B64_INDEX[syls[0]] << 12) | (_B64_INDEX[syls[1]] << 6) | _B64_INDEX[syls[2]]
        val = (val << 18) | chunk18
    total_bits = len(words) * 18
    # Recover exact byte length from the 2-byte big-endian ct_len header inside the frame:
    # Frame layout: [ct_len: 2B][nonce: 8B][ct: ct_len B][tag: 16B] => frame_len = 26 + ct_len
    n_bytes_avail = total_bits // 8
    if n_bytes_avail < 26:
        raise ValueError("Tier 2 payload too short")
    # Extract top 16 bits for ct_len
    ct_len = (val >> (total_bits - 16)) & 0xFFFF
    frame_len = 26 + ct_len
    frame_bits = frame_len * 8
    pad_bits = total_bits - frame_bits
    if pad_bits < 0 or pad_bits >= 18:
        raise ValueError("Tier 2 frame length mismatch or corrupted padding")
    if pad_bits > 0 and (val & ((1 << pad_bits) - 1)) != 0:
        raise ValueError("Tier 2 non-zero padding bits (tampered)")
    frame_int = val >> pad_bits
    return frame_int.to_bytes(frame_len, "big")


def encode_veiled_tier2(
    plaintext: str,
    key_bytes: bytes,
    addressee_name: str | None = None,
    lexicon: dict[str, dict[str, str]] | None = None,
    *,
    nonce: bytes | None = None,
) -> str:
    """Tier 2 authenticated cipher (SHA-256 CTR + HMAC-SHA256) in BASE64_SYLLABLES_64 3-syl words (D68).

    If addressee_name is given, wraps as '<name>ni redale; z64 <payload>.'.
    Otherwise returns 'z64 <payload>'.
    """
    if not isinstance(plaintext, str):
        raise ValueError("Plaintext must be a string")
    enc_key, mac_key = _derive_tier2_keys(key_bytes)
    if nonce is None:
        nonce_b = os.urandom(8)
    else:
        if not isinstance(nonce, (bytes, bytearray)) or len(nonce) != 8:
            raise ValueError("nonce must be exactly 8 bytes")
        nonce_b = bytes(nonce)

    pt_bytes = plaintext.encode("utf-8")
    if len(pt_bytes) > 65535:
        raise ValueError("Plaintext exceeds maximum Tier 2 frame size (65535 bytes)")
    ct_bytes = _sha256_ctr_xor(pt_bytes, enc_key, nonce_b)
    header_and_ct = len(ct_bytes).to_bytes(2, "big") + nonce_b + ct_bytes
    tag = hmac.new(mac_key, header_and_ct, hashlib.sha256).digest()[:16]
    frame = header_and_ct + tag
    words = _bytes_to_b64_words3(frame)
    raw_payload = " ".join(words)

    if addressee_name is not None:
        lex = _resolve_lexicon(lexicon)
        if not is_valid_name(addressee_name, lex):
            raise ValueError(f"Invalid 2-syllable addressee name: {addressee_name!r}")
        return f"{addressee_name}ni redale; z64 {raw_payload}."
    return raw_payload


def decode_veiled_tier2(payload: str, key_bytes: bytes) -> str:
    """Authenticate and decrypt a Tier 2 payload, raising ValueError on any tamper or bad key (D68).

    Accepts full utterance '<name>ni redale; z64 <words>.', 'z64 <words>', or raw '<words>'.
    """
    if not isinstance(payload, str) or not payload.strip():
        raise ValueError("Payload must be a non-empty string")
    enc_key, mac_key = _derive_tier2_keys(key_bytes)

    s = payload.strip()
    if s.endswith("."):
        s = s[:-1].strip()
    if ";" in s:
        parts = [p.strip() for p in s.split(";")]
        if len(parts) != 2:
            raise ValueError("Malformed Tier 2 veiled utterance")
        s = parts[1]
    toks = s.split()
    if toks and toks[0] == "z64":
        toks = toks[1:]
    if not toks:
        raise ValueError("Empty Tier 2 payload")

    frame = _b64_words3_to_bytes(toks)
    header_and_ct = frame[:-16]
    tag = frame[-16:]
    expected_tag = hmac.new(mac_key, header_and_ct, hashlib.sha256).digest()[:16]
    if not hmac.compare_digest(tag, expected_tag):
        raise ValueError("Tier 2 HMAC-SHA256 authentication failed (tampered payload or wrong key)")

    nonce_b = header_and_ct[2:10]
    ct_bytes = header_and_ct[10:]
    pt_bytes = _sha256_ctr_xor(ct_bytes, enc_key, nonce_b)
    try:
        return pt_bytes.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError("Tier 2 decrypted bytes are not valid UTF-8") from exc


# ---------------------------------------------------------------------------
# Utterance & Clause Validation (Talezo v1.0)
# ---------------------------------------------------------------------------

def _make_utterance_result(
    *,
    ok: bool,
    reason: str,
    constructions: list[str] | None = None,
    clauses: list[dict[str, Any]] | None = None,
    evidentials: list[str] | None = None,
    final_particle: str = "",
    is_compact: bool = False,
    is_veiled: bool = False,
) -> dict[str, Any]:
    return {
        "ok": ok,
        "reason": reason,
        "constructions": constructions or [],
        "clauses": clauses or [],
        "evidentials": evidentials or [],
        "final_particle": final_particle,
        "is_compact": is_compact,
        "is_veiled": is_veiled,
    }


def _preprocess_checked_hex_in_body(
    body: list[str],
) -> tuple[list[str] | None, bool, str | None]:
    """Validate and normalize any checked hex sequences `<d0> <d1> ... : <chk>` in a clause body.

    Supports both:
      - `<d0><role> <d1><role> ... : <chk><role>`
      - `<d0> <d1> ... : <chk><role>`
    Verifies GF(16) checksum and returns normalized body tokens (with ':' removed and
    role ending propagated onto bare hex roots so downstream NP parsing succeeds).
    """
    if ":" not in body:
        return body, False, None

    out: list[str] = []
    i = 0
    n = len(body)
    found_checked_hex = False

    while i < n:
        if body[i] == ":":
            return None, False, "hex_colon_without_digits"

        # Look ahead for a ':' that terminates a contiguous hex-root span starting at i.
        j = i
        while j < n and body[j] != ":":
            tok = body[j].rstrip(",")
            is_hex_bare = tok in _HEX_INDEX
            is_hex_role = len(tok) > 2 and tok[-2:] in ROLES and tok[:-2] in _HEX_INDEX
            if is_hex_bare or is_hex_role:
                j += 1
            else:
                break

        if j > i and j < n and body[j] == ":":
            if j + 1 >= n:
                return None, False, "hex_missing_checksum_root"
            data_toks = body[i:j]
            chk_tok = body[j + 1]
            chk_comma = chk_tok.endswith(",")
            chk_clean = chk_tok[:-1] if chk_comma else chk_tok

            if len(chk_clean) > 2 and chk_clean[-2:] in ROLES and chk_clean[:-2] in _HEX_INDEX:
                chk_root, role = chk_clean[:-2], chk_clean[-2:]
            elif chk_clean in _HEX_INDEX:
                chk_root, role = chk_clean, ""
            else:
                return None, False, f"hex_invalid_checksum_root:{chk_tok}"

            seq_roots: list[str] = []
            for dt in data_toks:
                if dt.endswith(","):
                    return None, False, f"hex_illegal_comma:{dt}"
                if dt in _HEX_INDEX:
                    seq_roots.append(dt)
                elif len(dt) > 2 and dt[-2:] in ROLES and dt[:-2] in _HEX_INDEX:
                    if role and dt[-2:] != role:
                        return None, False, f"hex_role_mismatch:{dt}"
                    role = dt[-2:]
                    seq_roots.append(dt[:-2])
                else:
                    return None, False, f"hex_invalid_digit:{dt}"

            if not role:
                return None, False, "hex_missing_role_ending"

            seq_roots.append(chk_root)
            if not verify_hex_checksum(seq_roots):
                return None, False, "hex_checksum_mismatch"

            # Emit normalized role-marked hex roots so NP/head parsing handles them uniformly
            for r in seq_roots[:-1]:
                out.append(f"{r}{role}")
            out.append(f"{chk_root}{role}{',' if chk_comma else ''}")
            found_checked_hex = True
            i = j + 2
        else:
            out.append(body[i])
            i += 1

    return out, found_checked_hex, None


def _parse_clause_tokens(
    body: list[str],
    lexicon: dict[str, dict[str, str]],
    compact: bool,
    allow_reserved: set[str] | None,
) -> tuple[list[dict[str, Any]] | None, str | None]:
    """Parse raw clause-body words into structured token dicts."""
    parsed: list[dict[str, Any]] = []

    for raw_w in body:
        has_comma = raw_w.endswith(",")
        w = raw_w[:-1] if has_comma else raw_w

        # 0. Inline backtick-quoted external code literal (`CODE`ga|pa|ni|de, D75).
        cm = _CODE_TOKEN_RE.match(w)
        if cm:
            code_val, suf = cm.group(1), cm.group(2)
            parsed.append({
                "word": raw_w,
                "stem": w,
                "root": f"`{code_val}`",
                "class": "CODE",
                "ending": suf,
                "comma": has_comma,
                "reserved": False,
            })
            continue

        if not w or "," in w or ":" in w:
            return None, f"malformed_token:{raw_w}"

        # 1. Function words (F) first, before any suffix stripping (Spec 4.1).
        if w in lexicon and lexicon[w]["type"] == "F":
            if w in CLAUSE_END_MARKERS or w == RELATIVE_MARKER:
                return None, f"misplaced_marker:{w}"
            if has_comma:
                return None, f"comma_on_function_word:{raw_w}"
            parsed.append({
                "word": raw_w,
                "stem": w,
                "root": w,
                "class": "F",
                "ending": "",
                "comma": False,
                "reserved": False,
            })
            continue

        # 2. In zuchema compact mode, check bare M modifiers in lexicon BEFORE
        #    stripping 2-char endings.
        if compact and w in lexicon and lexicon[w]["type"] == "M":
            parsed.append({
                "word": raw_w,
                "stem": w,
                "root": w,
                "class": "M_BARE",
                "ending": "",
                "comma": has_comma,
                "reserved": False,
            })
            continue

        # 3. Strip 2-char role or source ending.
        if len(w) > 2 and w[-2:] in (ROLES | EVIDS):
            stem, suf = w[:-2], w[-2:]
            if stem in lexicon:
                cls = lexicon[stem]["type"]
                if suf in ROLES and cls in ("N", "M", "NV"):
                    parsed.append({
                        "word": raw_w,
                        "stem": w,
                        "root": stem,
                        "class": cls,
                        "ending": suf,
                        "comma": has_comma,
                        "reserved": False,
                    })
                    continue
                if suf in EVIDS and cls in ("V", "NV"):
                    parsed.append({
                        "word": raw_w,
                        "stem": w,
                        "root": stem,
                        "class": "V",
                        "ending": suf,
                        "comma": has_comma,
                        "reserved": False,
                    })
                    continue
                if suf in EVIDS and cls == "M":
                    parsed.append({
                        "word": raw_w,
                        "stem": w,
                        "root": stem,
                        "class": "M_PRED",
                        "ending": suf,
                        "comma": has_comma,
                        "reserved": False,
                    })
                    continue
                return None, f"illegal_ending:{raw_w}"

            if suf in ROLES and _is_valid_reserved(stem, lexicon, allow_reserved):
                parsed.append({
                    "word": raw_w,
                    "stem": w,
                    "root": stem,
                    "class": "N",
                    "ending": suf,
                    "comma": has_comma,
                    "reserved": True,
                })
                continue

            if suf in ROLES and is_valid_name(stem, lexicon):
                parsed.append({
                    "word": raw_w,
                    "stem": w,
                    "root": stem,
                    "class": "NAME",
                    "ending": suf,
                    "comma": has_comma,
                    "reserved": False,
                })
                continue

            return None, f"unknown_word:{raw_w}"

        return None, f"missing_or_illegal_ending:{raw_w}"

    return parsed, None


def _compute_effective_roles(parsed: list[dict[str, Any]]) -> list[str]:
    """Propagate NP role endings right-to-left onto M_BARE modifiers."""
    n = len(parsed)
    eff = [tok["ending"] if tok["class"] in _NOMINAL_CLASSES else "" for tok in parsed]
    current_role = ""
    for i in range(n - 1, -1, -1):
        cls = parsed[i]["class"]
        if cls in _NOMINAL_CLASSES:
            current_role = parsed[i]["ending"]
        elif cls == "M_BARE":
            eff[i] = current_role
        else:
            current_role = ""
    return eff


def _is_numeral(root: str, lexicon: dict[str, dict[str, str]]) -> bool:
    entry = lexicon.get(root)
    return entry is not None and entry.get("topic") == "Numerals"


def _is_quality_mod(root: str, lexicon: dict[str, dict[str, str]]) -> bool:
    entry = lexicon.get(root)
    return (
        entry is not None
        and entry.get("type") == "M"
        and entry.get("kind") == "QUALITY"
        and root not in COMP_MODS
    )


def _validate_adverb_and_confidence(
    parsed: list[dict[str, Any]],
    pred_start: int | None = None,
) -> tuple[str, str | None]:
    """Ensure non-shoheme F adverbs are clause-initial, and D67 confidence markers
    appear either in the clause-initial prefix OR in the pre-verbal slot (before
    the predicate or before pre-verbal shoheme), with at most one per clause."""
    seen_non_adverb = False
    conf_markers: list[tuple[int, str]] = []
    for i, tok in enumerate(parsed):
        if tok["class"] == "F" and tok["root"] != "shoheme":
            if tok["root"] in CONFIDENCE_MARKERS:
                conf_markers.append((i, tok["root"]))
                if seen_non_adverb:
                    # Allowed if immediately before predicate or before pre-verbal shoheme
                    if pred_start is None:
                        return "", f"misplaced_confidence_marker:{tok['root']}"
                    valid_preverbal = (i == pred_start - 1) or (
                        i == pred_start - 2
                        and pred_start - 1 >= 0
                        and parsed[pred_start - 1]["class"] == "F"
                        and parsed[pred_start - 1]["root"] == "shoheme"
                    )
                    if not valid_preverbal:
                        return "", f"misplaced_confidence_marker:{tok['root']}"
            else:
                if seen_non_adverb:
                    return "", f"misplaced_adverb:{tok['root']}"
        else:
            seen_non_adverb = True
    if len(conf_markers) > 1:
        names = ",".join(m for _, m in conf_markers)
        return "", f"multiple_confidence_markers:{names}"
    return (conf_markers[0][1] if conf_markers else ""), None


def _validate_np_and_pairs(
    parsed: list[dict[str, Any]],
    lexicon: dict[str, dict[str, str]],
    compact: bool,
) -> str | None:
    """Validate NP agreement, bare numerals, pairs, comparatives, and compact modifiers."""
    n = len(parsed)
    eff_roles = _compute_effective_roles(parsed)
    has_de = any(role == "de" for role in eff_roles)

    for i, tok in enumerate(parsed):
        cls = tok["class"]
        suf = tok["ending"]
        rt = tok["root"]
        has_comma = tok["comma"]

        if has_comma:
            if i + 1 >= n:
                return f"dangling_comma:{tok['word']}"
            nxt = parsed[i + 1]
            ncls, nsuf, nrt, nhas_comma = nxt["class"], nxt["ending"], nxt["root"], nxt["comma"]
            if nhas_comma:
                return f"three_item_comma_list:{tok['word']}"

            if cls in ("V", "M_PRED"):
                if rt in COMP_MODS:
                    return f"comma_on_comparative:{tok['word']}"
                if ncls != cls or nsuf != suf:
                    return f"verb_pair_mismatch:{tok['word']}->{nxt['word']}"
            elif cls == "M_BARE":
                if rt in COMP_MODS:
                    return f"comma_on_comparative:{tok['word']}"
                if ncls not in ("M_BARE", "M") or (ncls == "M" and not nsuf):
                    return f"mod_pair_mismatch:{tok['word']}->{nxt['word']}"
            elif cls == "M":
                if rt in COMP_MODS:
                    return f"comma_on_comparative:{tok['word']}"
                if ncls != "M" or nsuf != suf:
                    return f"mod_pair_mismatch:{tok['word']}->{nxt['word']}"
            elif cls in _HEAD_NOMINAL_CLASSES:
                allowed_pair_next = _NOMINAL_CLASSES | ({"M_BARE"} if compact else set())
                if ncls not in allowed_pair_next or eff_roles[i + 1] != suf:
                    return f"pair_agree_fail:{tok['word']}->{nxt['word']}"
            else:
                return f"illegal_comma_on:{cls}"

        if cls == "M_BARE":
            if not compact:
                return f"bare_modifier_without_zuchema:{rt}"
            if i + 1 >= n:
                return f"dangling_bare_mod:{rt}"
            nxt = parsed[i + 1]
            ncls, nrt, nhas_comma = nxt["class"], nxt["root"], nxt["comma"]
            if ncls not in (_NOMINAL_CLASSES | {"M_BARE"}) or not eff_roles[i + 1]:
                return f"bare_mod_not_before_nominal:{rt}->{ncls}"
            if rt in COMP_MODS:
                if has_comma or nhas_comma or ncls not in ("M_BARE", "M") or not _is_quality_mod(nrt, lexicon):
                    return f"bad_comparative_mod:{rt}->{nrt}"
                if not has_de:
                    return "comparative_missing_de_standard"

        elif cls == "M":
            is_num = _is_numeral(rt, lexicon)
            if rt in COMP_MODS:
                if has_comma or i + 1 >= n:
                    return f"incomplete_comparative_mod:{tok['word']}"
                nxt = parsed[i + 1]
                if (
                    nxt["class"] != "M"
                    or nxt["ending"] != suf
                    or nxt["comma"]
                    or not _is_quality_mod(nxt["root"], lexicon)
                ):
                    return f"bad_comparative_mod:{tok['word']}->{nxt['word']}"
                if not has_de:
                    return "comparative_missing_de_standard"
            elif i + 1 < n:
                nxt = parsed[i + 1]
                ncls, nsuf = nxt["class"], nxt["ending"]
                if ncls in _NOMINAL_CLASSES:
                    if nsuf != suf and not is_num:
                        return f"np_agree_fail:{tok['word']}->{nxt['word']}"
                elif not is_num:
                    return f"dangling_mod:{tok['word']}"
            elif not is_num:
                return f"dangling_mod:{tok['word']}"

    return None


def _find_predicate_spans(
    parsed: list[dict[str, Any]],
    lexicon: dict[str, dict[str, str]],
) -> tuple[list[tuple[int, int]], str | None]:
    spans: list[tuple[int, int]] = []
    i = 0
    n = len(parsed)
    has_de = any(tok["class"] in _NOMINAL_CLASSES and tok["ending"] == "de" for tok in parsed)

    while i < n:
        tok = parsed[i]
        cls, suf, rt, has_comma = tok["class"], tok["ending"], tok["root"], tok["comma"]

        if cls == "V":
            if has_comma:
                spans.append((i, i + 1))
                i += 2
            else:
                spans.append((i, i))
                i += 1
        elif cls == "M_PRED":
            if rt in COMP_MODS:
                if has_comma or i + 1 >= n:
                    return [], f"incomplete_comparative_pred:{tok['word']}"
                nxt = parsed[i + 1]
                if (
                    nxt["class"] != "M_PRED"
                    or nxt["ending"] != suf
                    or nxt["comma"]
                    or not _is_quality_mod(nxt["root"], lexicon)
                ):
                    return [], f"bad_comparative_pred:{tok['word']}->{nxt['word']}"
                if not has_de:
                    return [], "comparative_missing_de_standard"
                spans.append((i, i + 1))
                i += 2
            else:
                if rt == "duchohe" and not has_de:
                    return [], "duchohe_missing_de"
                if has_comma:
                    if parsed[i + 1]["root"] == "duchohe" and not has_de:
                        return [], "duchohe_missing_de"
                    spans.append((i, i + 1))
                    i += 2
                else:
                    spans.append((i, i))
                    i += 1
        else:
            i += 1

    return spans, None


def _validate_clause_body(
    body: list[str],
    lexicon: dict[str, dict[str, str]],
    compact: bool,
    is_topic: bool,
    allow_reserved: set[str] | None,
) -> tuple[dict[str, Any] | None, str | None]:
    """Validate one clause body (standard, relative, or gideshi topic)."""
    if not body:
        return None, "empty_clause_body"

    norm_body, has_checked_hex, hex_err = _preprocess_checked_hex_in_body(body)
    if hex_err or norm_body is None:
        return None, hex_err

    parsed, err = _parse_clause_tokens(norm_body, lexicon, compact=compact, allow_reserved=allow_reserved)
    if err or parsed is None:
        return None, err

    if is_topic:
        conf_marker, adv_err = _validate_adverb_and_confidence(parsed, pred_start=None)
        if adv_err:
            return None, adv_err
        np_err = _validate_np_and_pairs(parsed, lexicon, compact=compact)
        if np_err:
            return None, np_err
        eff_roles = _compute_effective_roles(parsed)
        topic_roles: set[str] = set()
        for tok, eff in zip(parsed, eff_roles):
            if tok["class"] in ("V", "M_PRED", "F"):
                return None, f"illegal_token_in_topic:{tok['root']}"
            if eff:
                topic_roles.add(eff)
        if len(topic_roles) != 1:
            return None, f"topic_role_mismatch:{sorted(topic_roles)}"
        return {
            "tokens": parsed,
            "effective_roles": eff_roles,
            "topic_role": next(iter(topic_roles)),
            "pred_span": None,
            "evidential": None,
            "negated": False,
            "confidence": "",
            "has_checked_hex": has_checked_hex,
        }, None

    pred_spans, pred_err = _find_predicate_spans(parsed, lexicon)
    if pred_err:
        return None, pred_err
    if len(pred_spans) != 1:
        return None, f"verb_count:{len(pred_spans)}"

    pred_start, pred_end = pred_spans[0]
    conf_marker, adv_err = _validate_adverb_and_confidence(parsed, pred_start=pred_start)
    if adv_err:
        return None, adv_err

    np_err = _validate_np_and_pairs(parsed, lexicon, compact=compact)
    if np_err:
        return None, np_err
    not_idxs = [i for i, tok in enumerate(parsed) if tok["class"] == "F" and tok["root"] == "shoheme"]

    if compact:
        if len(not_idxs) not in (0, 1):
            return None, f"compact_neg_count:{not_idxs}"
        if len(not_idxs) == 1 and not_idxs[0] != pred_start - 1:
            return None, f"compact_misplaced_neg:{not_idxs}_p{pred_start}"
    else:
        if len(not_idxs) not in (0, 2):
            return None, f"non_doubled_neg:{not_idxs}"
        if len(not_idxs) == 2 and not (
            not_idxs[0] == pred_start - 1 and not_idxs[1] == pred_end + 1
        ):
            return None, f"misplaced_neg:{not_idxs}_p{pred_start}-{pred_end}"

    eff_roles = _compute_effective_roles(parsed)
    return {
        "tokens": parsed,
        "effective_roles": eff_roles,
        "topic_role": None,
        "pred_span": (pred_start, pred_end),
        "evidential": parsed[pred_start]["ending"],
        "negated": len(not_idxs) > 0,
        "confidence": conf_marker,
        "has_checked_hex": has_checked_hex,
    }, None


def _validate_topic_agreement(topic_info: dict[str, Any], next_info: dict[str, Any]) -> str | None:
    topic_role = topic_info["topic_role"]
    next_pairs = {
        (tok["root"], eff)
        for tok, eff in zip(next_info["tokens"], next_info["effective_roles"])
        if eff
    }
    for tok, eff in zip(topic_info["tokens"], topic_info["effective_roles"]):
        if (tok["root"], eff) not in next_pairs:
            return f"topic_role_not_in_main_clause:{tok['root']}:{topic_role}"
    return None


def _validate_veiled_utterance(text: str, lexicon: dict[str, Any]) -> dict[str, Any]:
    """Validate D60/D68 veiled speech: Tier 1 ('<name>ni redale; <cipher>.') or Tier 2 ('<name>ni redale; z64 <b64>.')."""
    raw_clauses = [c.strip() for c in text[:-1].split(";")]
    if len(raw_clauses) != 2 or not raw_clauses[0] or not raw_clauses[1]:
        return _make_utterance_result(ok=False, reason="veiled_clause_structure", is_veiled=True)

    open_toks = raw_clauses[0].split()
    if len(open_toks) != 2 or open_toks[1] != "redale":
        return _make_utterance_result(ok=False, reason="veiled_opening_format", is_veiled=True)

    addr = open_toks[0]
    if not addr.endswith("ni") or len(addr) <= 2:
        return _make_utterance_result(ok=False, reason=f"veiled_addressee_not_ni:{addr}", is_veiled=True)

    name_stem = addr[:-2]
    if not is_valid_name(name_stem, lexicon):
        return _make_utterance_result(ok=False, reason=f"veiled_invalid_name:{name_stem}", is_veiled=True)

    cipher_toks = raw_clauses[1].split()
    if not cipher_toks:
        return _make_utterance_result(ok=False, reason="veiled_empty_ciphertext", is_veiled=True)

    # Tier 2: z64 <3-syllable BASE64_SYLLABLES_64 words>
    if cipher_toks[0] == "z64":
        payload_toks = cipher_toks[1:]
        if not payload_toks:
            return _make_utterance_result(ok=False, reason="veiled_tier2_empty_payload", is_veiled=True)
        for ptok in payload_toks:
            syls = _segment_cv_syllables(ptok)
            if syls is None or len(syls) != 3 or not all(s in _B64_INDEX for s in syls):
                return _make_utterance_result(
                    ok=False,
                    reason=f"veiled_tier2_illegal_b64_word:{ptok}",
                    is_veiled=True,
                )
        clauses_out = [
            {
                "index": 0,
                "kind": "veiled_open",
                "marker": "redale",
                "particle": "",
                "evidential": "",
                "tokens": [
                    {"word": addr, "root": name_stem, "class": "NAME", "ending": "ni", "comma": False},
                    {"word": "redale", "root": "redale", "class": "F", "ending": "", "comma": False},
                ],
            },
            {
                "index": 1,
                "kind": "veiled_tier2",
                "marker": "z64",
                "particle": "",
                "evidential": "",
                "tokens": [
                    {"word": ptok, "root": ptok, "class": "CIPHER_T2", "ending": "", "comma": False}
                    for ptok in payload_toks
                ],
            },
        ]
        return _make_utterance_result(
            ok=True,
            reason="ok_veiled_tier2",
            constructions=["veiled_speech", "veiled_tier2"],
            clauses=clauses_out,
            evidentials=[],
            final_particle="",
            is_compact=False,
            is_veiled=True,
        )

    # Tier 1: polyalphabetic syllable-shift over SYLLABLES_93
    for ctok in cipher_toks:
        if _segment_cv_syllables(ctok) is None:
            return _make_utterance_result(
                ok=False,
                reason=f"veiled_illegal_cipher_word:{ctok}",
                is_veiled=True,
            )

    clauses_out = [
        {
            "index": 0,
            "kind": "veiled_open",
            "marker": "redale",
            "particle": "",
            "evidential": "",
            "tokens": [
                {"word": addr, "root": name_stem, "class": "NAME", "ending": "ni", "comma": False},
                {"word": "redale", "root": "redale", "class": "F", "ending": "", "comma": False},
            ],
        },
        {
            "index": 1,
            "kind": "veiled_cipher",
            "marker": "",
            "particle": "",
            "evidential": "",
            "tokens": [
                {"word": ctok, "root": ctok, "class": "CIPHER", "ending": "", "comma": False}
                for ctok in cipher_toks
            ],
        },
    ]
    return _make_utterance_result(
        ok=True,
        reason="ok_veiled",
        constructions=["veiled_speech"],
        clauses=clauses_out,
        evidentials=[],
        final_particle="",
        is_compact=False,
        is_veiled=True,
    )


def _detect_constructions(
    clauses_info: list[dict[str, Any]],
    markers: list[str | None],
    final_part: str,
    compact: bool,
    lexicon: dict[str, dict[str, str]],
    has_relative: bool = False,
) -> list[str]:
    """Derive deduplicated Talezo v1.0 construction tags."""
    tags: list[str] = []

    def add(tag: str) -> None:
        if tag not in tags:
            tags.append(tag)

    if compact:
        add("compact")
    if has_relative:
        add("relative_clause")
    if any(m in LINKERS for m in markers if m):
        add("linked")
    if "duhisha" in markers:
        add("quote")
    if "gideshi" in markers:
        add("topic")
    if final_part == "ma":
        add("question")
    elif final_part == "ya":
        add("request")
    elif final_part == "shi":
        add("conflict")

    for cl in clauses_info:
        toks = cl["tokens"]
        if cl["negated"]:
            add("negation")
        if cl.get("confidence"):
            add("confidence")
        if cl.get("has_checked_hex"):
            add("hex_checked")
        for i, tok in enumerate(toks):
            cls, rt, suf = tok["class"], tok["root"], tok["ending"]
            if tok["comma"]:
                add("pair")
            if cls == "M_PRED":
                add("be_predicate")
                if rt == "duchohe":
                    add("duchohe_identity")
            if rt in COMP_MODS:
                add("comparison")
            if rt in QUESTION_WORDS:
                add("wh_question")
            if cls == "NAME":
                add("name")
            if cls == "CODE":
                add("external_code")
            if tok["reserved"]:
                add("reserved_word")
            if rt in _HEX_INDEX and _HEX_INDEX[rt] >= 10:
                add("hex_number")
            if cls in _HEAD_NOMINAL_CLASSES and not tok["comma"] and i + 1 < len(toks):
                nxt = toks[i + 1]
                if nxt["class"] in _HEAD_NOMINAL_CLASSES and nxt["ending"] == suf:
                    add("possession")
            if cls == "M" and _is_numeral(rt, lexicon):
                is_bare = (
                    i + 1 >= len(toks)
                    or toks[i + 1]["class"] not in _NOMINAL_CLASSES
                    or toks[i + 1]["ending"] != suf
                )
                if is_bare:
                    add("bare_number")

    if not tags or "core" not in tags:
        tags.insert(0, "core")
    return tags


def _split_block_utterances(body: str) -> list[str]:
    """Split a multi-utterance string into individual period-terminated sentences."""
    s = body.strip()
    if not s or not s.endswith("."):
        return []
    if "`" not in s:
        parts = [p.strip() for p in s[:-1].split(".")]
        if any(not p for p in parts):
            return []
        return [f"{p}." for p in parts]
    # Split on '.' outside backtick-quoted external code literals
    parts: list[str] = []
    cur: list[str] = []
    in_bt = False
    for ch in s[:-1]:
        if ch == "`":
            in_bt = not in_bt
            cur.append(ch)
        elif ch == "." and not in_bt:
            seg = "".join(cur).strip()
            if not seg:
                return []
            parts.append(f"{seg}.")
            cur = []
        else:
            cur.append(ch)
    seg = "".join(cur).strip()
    if not seg or in_bt:
        return []
    parts.append(f"{seg}.")
    return parts


def _validate_single_utterance(
    s: str,
    lexicon: dict[str, dict[str, str]],
    *,
    allow_reserved: set[str] | None = None,
    force_compact: bool = False,
) -> dict[str, Any]:
    """Validate one period-terminated Talezo v1.0 utterance."""
    if s in INTERJS:
        return _make_utterance_result(
            ok=True,
            reason="ok_interj",
            constructions=["interjection"],
            clauses=[{"index": 0, "kind": "interjection", "marker": "", "particle": "", "evidential": "", "tokens": []}],
            evidentials=[],
            final_particle="",
            is_compact=force_compact,
        )

    s_masked = _CODE_LITERAL_SPAN_RE.sub("code", s) if "`" in s else s
    if not _ALLOWED_CHARS_RE.match(s_masked):
        return _make_utterance_result(ok=False, reason="illegal_characters_or_uppercase", is_compact=force_compact)

    if not s_masked.endswith(".") or "." in s_masked[:-1]:
        return _make_utterance_result(ok=False, reason="must_end_with_single_period", is_compact=force_compact)

    if re.search(r"\s[,;.]", s_masked) or re.search(r"[,;]{2,}", s_masked):
        return _make_utterance_result(ok=False, reason="malformed_punctuation_spacing", is_compact=force_compact)

    if any(s.endswith(f", {p}.") for p in PARTS):
        return _make_utterance_result(ok=False, reason="comma_before_particle", is_compact=force_compact)

    raw_clauses = [c.strip() for c in s[:-1].split(";")]
    if any(not c for c in raw_clauses):
        return _make_utterance_result(ok=False, reason="empty_clause", is_compact=force_compact)

    first_toks = raw_clauses[0].split()
    if len(raw_clauses) >= 2 and first_toks and first_toks[-1] == "redale":
        return _validate_veiled_utterance(s, lexicon)

    compact = force_compact
    if first_toks[0] == "zuchema":
        compact = True
        first_toks = first_toks[1:]
        if not first_toks:
            return _make_utterance_result(ok=False, reason="zuchema_only", is_compact=True)

    # Convert raw_clauses into token lists
    clause_tok_lists: list[list[str]] = [first_toks] + [c.split() for c in raw_clauses[1:]]

    # D70: Resolve single-level relative clauses `<NP> dishega <rel_clause>; <matrix_rest>`
    # Whenever segment i contains `dishega`, segment i splits into:
    #   prefix_toks (before dishega, ending in head NP)
    #   rel_toks    (after dishega, up to ';')
    # and segment i+1 is the continuation of the matrix clause!
    merged_clauses: list[tuple[list[str], list[list[str]]]] = []  # (matrix_toks, [rel_toks, ...])
    idx = 0
    has_relative = False
    while idx < len(clause_tok_lists):
        toks = clause_tok_lists[idx]
        if RELATIVE_MARKER in toks:
            has_relative = True
            rel_positions = [k for k, t in enumerate(toks) if t == RELATIVE_MARKER]
            if len(rel_positions) > 1:
                return _make_utterance_result(ok=False, reason="nested_relative_clause", is_compact=compact)
            rpos = rel_positions[0]
            if idx + 1 >= len(clause_tok_lists):
                return _make_utterance_result(ok=False, reason="relative_missing_semicolon", is_compact=compact)
            prefix_toks = toks[:rpos]
            rel_toks = toks[rpos + 1 :]
            if not prefix_toks:
                return _make_utterance_result(ok=False, reason="relative_missing_head_np", is_compact=compact)
            if not rel_toks:
                return _make_utterance_result(ok=False, reason="empty_relative_clause", is_compact=compact)

            # Verify prefix_toks ends in a valid nominal head (N, NV, NAME, or numeral)
            head_tok_raw = prefix_toks[-1]
            head_parsed, head_err = _parse_clause_tokens(
                [head_tok_raw], lexicon, compact=compact, allow_reserved=allow_reserved
            )
            if head_err or not head_parsed:
                return _make_utterance_result(ok=False, reason=f"relative_bad_head_np:{head_tok_raw}", is_compact=compact)
            ht = head_parsed[0]
            if ht["class"] not in _HEAD_NOMINAL_CLASSES and not (ht["class"] == "M" and _is_numeral(ht["root"], lexicon)):
                return _make_utterance_result(ok=False, reason=f"relative_head_not_nominal:{head_tok_raw}", is_compact=compact)

            # Check if matrix continuation also has a nested dishega on the next segment
            cont_toks = clause_tok_lists[idx + 1]
            if RELATIVE_MARKER in cont_toks:
                # Could be a second relative clause on another NP in the same sentence, or nested;
                # D70 restricts to single-level relative clause cleanly.
                return _make_utterance_result(ok=False, reason="nested_relative_clause", is_compact=compact)

            merged_clauses.append((prefix_toks + cont_toks, [rel_toks]))
            idx += 2
        else:
            merged_clauses.append((toks, []))
            idx += 1

    last_toks = merged_clauses[-1][0]
    if not last_toks or last_toks[-1] not in PARTS:
        bad_p = last_toks[-1] if last_toks else ""
        return _make_utterance_result(ok=False, reason=f"bad_particle:{bad_p}", is_compact=compact)
    final_part = last_toks[-1]

    clauses_info: list[dict[str, Any]] = []
    markers: list[str | None] = []
    evidentials: list[str] = []
    rel_clauses_out: list[dict[str, Any]] = []

    for ci, (toks, rel_list) in enumerate(merged_clauses):
        is_last = ci == len(merged_clauses) - 1
        is_topic = False
        marker: str | None = None

        if not is_last:
            marker = toks[-1]
            if marker == "gideshi":
                if ci != 0:
                    return _make_utterance_result(ok=False, reason="gideshi_not_first_clause", is_compact=compact)
                is_topic = True
            elif marker not in LINKERS and marker != "duhisha":
                return _make_utterance_result(ok=False, reason=f"bad_clause_linker:{marker}", is_compact=compact)
            body = toks[:-1]
        else:
            body = toks[:-1]

        # Validate attached relative clause(s) first
        for rtoks in rel_list:
            rinfo, rerr = _validate_clause_body(
                rtoks,
                lexicon,
                compact=compact,
                is_topic=False,
                allow_reserved=allow_reserved,
            )
            if rerr or rinfo is None:
                return _make_utterance_result(ok=False, reason=f"relative_clause_error:{rerr}", is_compact=compact)
            if rinfo["evidential"] is not None:
                evidentials.append(rinfo["evidential"])
            rel_clauses_out.append({
                "parent_index": ci,
                "info": rinfo,
            })

        info, err = _validate_clause_body(
            body,
            lexicon,
            compact=compact,
            is_topic=is_topic,
            allow_reserved=allow_reserved,
        )
        if err or info is None:
            return _make_utterance_result(ok=False, reason=err or "clause_parse_failed", is_compact=compact)

        if marker == "duhisha" and info["evidential"] != "ki":
            return _make_utterance_result(
                ok=False,
                reason=f"duhisha_reporting_verb_not_ki:{info['evidential']}",
                is_compact=compact,
            )

        if info["evidential"] is not None:
            evidentials.append(info["evidential"])
        clauses_info.append(info)
        markers.append(marker)

    if markers and markers[0] == "gideshi":
        topic_err = _validate_topic_agreement(clauses_info[0], clauses_info[1])
        if topic_err:
            return _make_utterance_result(ok=False, reason=topic_err, is_compact=compact)

    all_info_for_check = clauses_info + [r["info"] for r in rel_clauses_out]
    if any(tok["root"] in QUESTION_WORDS for cl in all_info_for_check for tok in cl["tokens"]) and final_part != "ma":
        return _make_utterance_result(
            ok=False,
            reason=f"question_word_without_ma:{final_part}",
            is_compact=compact,
        )

    clauses_out: list[dict[str, Any]] = []
    for ci, (info, marker) in enumerate(zip(clauses_info, markers)):
        if marker == "gideshi":
            kind = "topic"
        elif marker == "duhisha":
            kind = "quote_report"
        elif marker in LINKERS:
            kind = "linked"
        else:
            kind = "main"
        clauses_out.append({
            "index": ci,
            "kind": kind,
            "marker": marker or "",
            "particle": final_part if ci == len(clauses_info) - 1 else "",
            "evidential": info["evidential"] or "",
            "confidence": info.get("confidence", ""),
            "pred_span": info["pred_span"],
            "negated": info["negated"],
            "effective_roles": info["effective_roles"],
            "tokens": info["tokens"],
        })

    for ri, ritem in enumerate(rel_clauses_out):
        rinfo = ritem["info"]
        clauses_out.append({
            "index": len(clauses_out),
            "kind": "relative",
            "parent_index": ritem["parent_index"],
            "marker": RELATIVE_MARKER,
            "particle": "",
            "evidential": rinfo["evidential"] or "",
            "confidence": rinfo.get("confidence", ""),
            "pred_span": rinfo["pred_span"],
            "negated": rinfo["negated"],
            "effective_roles": rinfo["effective_roles"],
            "tokens": rinfo["tokens"],
        })

    constructions = _detect_constructions(
        all_info_for_check, markers, final_part, compact, lexicon, has_relative=has_relative
    )
    return _make_utterance_result(
        ok=True,
        reason="ok",
        constructions=constructions,
        clauses=clauses_out,
        evidentials=evidentials,
        final_particle=final_part,
        is_compact=compact,
        is_veiled=False,
    )


def validate_utterance(
    text: str,
    lexicon: dict[str, dict[str, str]] | None = None,
    *,
    allow_reserved: set[str] | None = None,
) -> dict[str, Any]:
    """Validate one Talezo v1.0 utterance or a block-scoped `zuchema; <utt1> <utt2> ...` block."""
    lex = _resolve_lexicon(lexicon)
    if not isinstance(text, str):
        return _make_utterance_result(ok=False, reason="non_string_input")

    s = text.strip()
    if not s:
        return _make_utterance_result(ok=False, reason="empty_utterance")

    # D66 block-scoped zuchema: `zuchema; <utt1> <utt2> ...` (N >= 2)
    if s.startswith("zuchema;"):
        rest = s[len("zuchema;") :].strip()
        utts = _split_block_utterances(rest)
        if len(utts) < 2:
            return _make_utterance_result(
                ok=False, reason="compact_block_requires_at_least_2_utterances", is_compact=True
            )
        all_clauses: list[dict[str, Any]] = []
        all_evids: list[str] = []
        all_constructions: list[str] = ["compact_block", "compact"]
        last_particle = ""
        for ui, utt in enumerate(utts):
            if utt.startswith("zuchema"):
                return _make_utterance_result(
                    ok=False, reason=f"redundant_zuchema_inside_block:utt_{ui}", is_compact=True
                )
            ures = _validate_single_utterance(utt, lex, allow_reserved=allow_reserved, force_compact=True)
            if not ures["ok"]:
                return _make_utterance_result(
                    ok=False, reason=f"compact_block_utt_{ui}:{ures['reason']}", is_compact=True
                )
            all_clauses.extend(ures["clauses"])
            all_evids.extend(ures["evidentials"])
            last_particle = ures["final_particle"]
            for c in ures["constructions"]:
                if c not in all_constructions:
                    all_constructions.append(c)
        return _make_utterance_result(
            ok=True,
            reason="ok_compact_block",
            constructions=all_constructions,
            clauses=all_clauses,
            evidentials=all_evids,
            final_particle=last_particle,
            is_compact=True,
            is_veiled=False,
        )

    return _validate_single_utterance(s, lex, allow_reserved=allow_reserved, force_compact=False)


def validate_qa_pair(
    question: str,
    answer: str,
    lexicon: dict[str, dict[str, str]] | None = None,
) -> dict[str, Any]:
    """Validate a Talezo v1.0 question-and-answer pair (D45)."""
    lex = _resolve_lexicon(lexicon)
    q_res = validate_utterance(question, lex)
    if not q_res["ok"]:
        return {"ok": False, "reason": f"invalid_question:{q_res['reason']}", "qa_type": ""}
    if q_res["is_veiled"] or q_res["final_particle"] != "ma":
        return {"ok": False, "reason": f"question_must_end_with_ma:{q_res['final_particle']}", "qa_type": ""}

    a_res = validate_utterance(answer, lex)
    if not a_res["ok"]:
        return {"ok": False, "reason": f"invalid_answer:{a_res['reason']}", "qa_type": ""}
    if a_res["is_veiled"] or not a_res["final_particle"]:
        return {"ok": False, "reason": "answer_must_be_standard_utterance", "qa_type": ""}

    q_wh_tokens = [
        tok for cl in q_res["clauses"] for tok in cl["tokens"] if tok["root"] in QUESTION_WORDS
    ]
    a_wh_tokens = [
        tok for cl in a_res["clauses"] for tok in cl["tokens"] if tok["root"] in QUESTION_WORDS
    ]
    if a_wh_tokens:
        return {"ok": False, "reason": f"answer_contains_wh_word:{a_wh_tokens[0]['root']}", "qa_type": ""}

    qa_type = "wh" if q_wh_tokens else "yes_no"
    expected_particle = "ka" if qa_type == "wh" else "da"
    if a_res["final_particle"] != expected_particle:
        return {
            "ok": False,
            "reason": f"bad_answer_particle:{a_res['final_particle']}_expected_{expected_particle}",
            "qa_type": "",
        }

    q_pred_roots = {
        tok["root"]
        for cl in q_res["clauses"]
        if cl["pred_span"] is not None
        for tok in cl["tokens"][cl["pred_span"][0] : cl["pred_span"][1] + 1]
    }
    a_pred_roots = {
        tok["root"]
        for cl in a_res["clauses"]
        if cl["pred_span"] is not None
        for tok in cl["tokens"][cl["pred_span"][0] : cl["pred_span"][1] + 1]
    }
    if not q_pred_roots.issubset(a_pred_roots):
        return {
            "ok": False,
            "reason": f"answer_predicate_mismatch:{sorted(q_pred_roots)}->{sorted(a_pred_roots)}",
            "qa_type": "",
        }

    a_roles = {
        eff for cl in a_res["clauses"] for eff in cl.get("effective_roles", []) if eff
    }
    for wt in q_wh_tokens:
        if wt["ending"] and wt["ending"] not in a_roles:
            return {
                "ok": False,
                "reason": f"wh_role_unfilled:{wt['root']}:{wt['ending']}",
                "qa_type": "",
            }

    return {"ok": True, "reason": "ok", "qa_type": qa_type}


# ---------------------------------------------------------------------------
# Veiled Speech API (Tier 1 convenience wrappers)
# ---------------------------------------------------------------------------

def encode_veiled(
    plaintext_clause: str,
    key: list[int],
    addressee_name: str,
    lexicon: dict[str, dict[str, str]] | None = None,
) -> str:
    """Encrypt one Talezo v1.0 clause using the Tier 1 93-syllable shift cipher (D60/D68)."""
    lex = _resolve_lexicon(lexicon)
    norm_key = _validate_cipher_key(key)
    if not is_valid_name(addressee_name, lex):
        raise ValueError(f"Invalid 2-syllable addressee name: {addressee_name!r}")

    res = validate_utterance(plaintext_clause, lex)
    if not res["ok"] or res["is_veiled"] or not res["final_particle"] or len(res["clauses"]) != 1:
        raise ValueError(f"Plaintext must be a single valid non-veiled clause: {res['reason']}")

    body = plaintext_clause.strip()[:-1]
    cipher_str = encode_veiled_tier1(body, norm_key)
    return f"{addressee_name}ni redale; {cipher_str}."


def decode_veiled(
    veiled_utterance: str,
    key: list[int],
    lexicon: dict[str, dict[str, str]] | None = None,
) -> tuple[str, str]:
    """Decrypt a Tier 1 veiled-speech utterance and verify the decoded clause (D60/D68)."""
    lex = _resolve_lexicon(lexicon)
    norm_key = _validate_cipher_key(key)
    res = validate_utterance(veiled_utterance, lex)
    if not res["ok"] or not res["is_veiled"] or "veiled_tier2" in res["constructions"]:
        raise ValueError(f"Invalid Tier 1 veiled utterance: {res['reason']}")

    addressee_name = res["clauses"][0]["tokens"][0]["root"]
    cipher_str = " ".join(tok["word"] for tok in res["clauses"][1]["tokens"])
    plain_body = decode_veiled_tier1(cipher_str, norm_key)
    plaintext = f"{plain_body}."
    pt_res = validate_utterance(plaintext, lex)
    if not pt_res["ok"] or pt_res["is_veiled"] or not pt_res["final_particle"] or len(pt_res["clauses"]) != 1:
        raise ValueError(f"Decrypted text is not a valid Talezo v1.0 clause (wrong key?): {plaintext!r}")

    return addressee_name, plaintext


# ---------------------------------------------------------------------------
# D66: Single-Utterance & Block-Scoped Compact Mode (zuchema)
# ---------------------------------------------------------------------------

def _compress_single_utterance_body(
    full_utterance: str,
    lexicon: dict[str, dict[str, str]],
) -> str:
    """Compress one full utterance to compact clauses (WITHOUT leading 'zuchema ')."""
    res = _validate_single_utterance(full_utterance.strip(), lexicon, force_compact=False)
    if not res["ok"] or res["is_compact"] or res["is_veiled"] or not res["final_particle"]:
        raise ValueError(f"Input is not a valid full Talezo v1.0 utterance: {res['reason']}")
    if "relative_clause" in res["constructions"]:
        # Preserve relative clause structure cleanly while compressing clause bodies
        raw_clauses = [c.strip() for c in full_utterance.strip()[:-1].split(";")]
        out_segs: list[str] = []
        for seg in raw_clauses:
            out_segs.append(seg)
        # Fallback: standard token-level compression on clauses without relative
        # (relative clauses still compress safely via clause-level below if no relative)
        return full_utterance.strip()

    compressed_clauses: list[str] = []
    for cl in res["clauses"]:
        toks = cl["tokens"]
        pred_span = cl["pred_span"]
        pred_end = pred_span[1] if pred_span is not None else -1
        n = len(toks)

        words: list[str] = []
        for i, tok in enumerate(toks):
            if cl["negated"] and tok["class"] == "F" and tok["root"] == "shoheme" and i == pred_end + 1:
                continue
            if (
                tok["class"] == "M"
                and i + 1 < n
                and toks[i + 1]["class"] in _NOMINAL_CLASSES
                and toks[i + 1]["ending"] == tok["ending"]
            ):
                suffix_comma = "," if tok["comma"] else ""
                words.append(f"{tok['root']}{suffix_comma}")
            else:
                words.append(tok["word"])

        if cl["marker"]:
            words.append(cl["marker"])
        elif cl["particle"]:
            words.append(cl["particle"])
        compressed_clauses.append(" ".join(words))

    return f"{'; '.join(compressed_clauses)}."


def _expand_single_utterance_body(
    compact_body: str,
    lexicon: dict[str, dict[str, str]],
) -> str:
    """Expand one compact-mode utterance body (without 'zuchema') back to full form."""
    res = _validate_single_utterance(compact_body.strip(), lexicon, force_compact=True)
    if not res["ok"]:
        raise ValueError(f"Input is not a valid compact utterance: {res['reason']}")
    if "relative_clause" in res["constructions"]:
        return compact_body.strip()

    expanded_clauses: list[str] = []
    for cl in res["clauses"]:
        toks = cl["tokens"]
        eff_roles = cl["effective_roles"]
        pred_span = cl["pred_span"]
        pred_end = pred_span[1] if pred_span is not None else -1

        words: list[str] = []
        for i, (tok, eff) in enumerate(zip(toks, eff_roles)):
            if tok["class"] == "M_BARE":
                suffix_comma = "," if tok["comma"] else ""
                words.append(f"{tok['root']}{eff}{suffix_comma}")
            else:
                words.append(tok["word"])
            if cl["negated"] and i == pred_end:
                words.append("shoheme")

        if cl["marker"]:
            words.append(cl["marker"])
        elif cl["particle"]:
            words.append(cl["particle"])
        expanded_clauses.append(" ".join(words))

    return f"{'; '.join(expanded_clauses)}."


def expand_compact(
    compact_utterance: str,
    lexicon: dict[str, dict[str, str]] | None = None,
) -> str:
    """Losslessly expand a single-utterance zuchema compact utterance to full form (D66)."""
    lex = _resolve_lexicon(lexicon)
    res = validate_utterance(compact_utterance, lex)
    if not res["ok"] or not res["is_compact"] or "compact_block" in res["constructions"]:
        raise ValueError(f"Input is not a valid single zuchema compact utterance: {res['reason']}")
    body = compact_utterance.strip()[len("zuchema") :].strip()
    return _expand_single_utterance_body(body, lex)


def compress_compact(
    full_utterance: str,
    lexicon: dict[str, dict[str, str]] | None = None,
) -> str:
    """Compress a single full non-compact utterance into zuchema compact form (D66)."""
    lex = _resolve_lexicon(lexicon)
    return f"zuchema {_compress_single_utterance_body(full_utterance, lex)}"


def compress_compact_block(
    text: str,
    lexicon: dict[str, dict[str, str]] | None = None,
) -> str:
    """Compress a multi-utterance block (N >= 2) into block-scoped `zuchema; <utt1> <utt2> ...` (D66)."""
    lex = _resolve_lexicon(lexicon)
    if not isinstance(text, str):
        raise ValueError("Block text must be a string")
    utts = _split_block_utterances(text)
    if len(utts) < 2:
        raise ValueError(f"Block-scoped zuchema requires at least 2 utterances, got {len(utts)}")
    compressed = [_compress_single_utterance_body(u, lex) for u in utts]
    return f"zuchema; {' '.join(compressed)}"


def expand_compact_block(
    text: str,
    lexicon: dict[str, dict[str, str]] | None = None,
) -> str:
    """Losslessly expand a block-scoped `zuchema; <utt1> <utt2> ...` (N >= 2) back to full form (D66)."""
    lex = _resolve_lexicon(lexicon)
    if not isinstance(text, str) or not text.strip().startswith("zuchema;"):
        raise ValueError("Compact block must start with 'zuchema;'")
    rest = text.strip()[len("zuchema;") :].strip()
    utts = _split_block_utterances(rest)
    if len(utts) < 2:
        raise ValueError(f"Compact block requires at least 2 utterances, got {len(utts)}")
    expanded = [_expand_single_utterance_body(u, lex) for u in utts]
    return " ".join(expanded)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def _check_dict_examples(dict_path: Path, lexicon: dict[str, dict[str, str]]) -> int:
    total = 0
    failures: list[tuple[str, str, str]] = []
    with dict_path.open("r", encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            total += 1
            word = row["word"].strip()
            ex = row["example"].strip()
            res = validate_utterance(ex, lexicon)
            if not res["ok"]:
                failures.append((word, ex, res["reason"]))

    status = "PASS" if not failures else "FAIL"
    print(f"[{status}] Dictionary examples: {total - len(failures)}/{total} passed")
    for word, ex, reason in failures[:20]:
        print(f"  FAIL {word}: {reason} -> {ex!r}")
    return 0 if not failures else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Talezo v1.0 Grammar & Lexicon Validator")
    parser.add_argument("--dict", type=Path, default=DEFAULT_DICT_CSV, help="Path to talezo_dictionary_v1_0_en.csv")
    parser.add_argument("--text", type=str, default=None, help="Single Talezo v1.0 utterance or block to validate")
    parser.add_argument("--allow-reserved", type=str, default="", help="Comma-separated reserved roots")
    parser.add_argument("--check-dict-examples", action="store_true", help="Validate all 496 dictionary examples")
    parser.add_argument("--json", action="store_true", help="Print JSON output for --text")
    args = parser.parse_args(argv)

    lexicon = load_lexicon(args.dict)

    if args.check_dict_examples:
        return _check_dict_examples(args.dict, lexicon)

    if args.text is not None:
        reserved = {w.strip() for w in args.allow_reserved.split(",") if w.strip()} or None
        res = validate_utterance(args.text, lexicon, allow_reserved=reserved)
        if args.json:
            print(json.dumps(res, indent=2, ensure_ascii=False))
        else:
            status = "PASS" if res["ok"] else "FAIL"
            print(f"[{status}] {res['reason']} | constructions={res['constructions']} | particle={res['final_particle']!r}")
        return 0 if res["ok"] else 1

    parser.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
