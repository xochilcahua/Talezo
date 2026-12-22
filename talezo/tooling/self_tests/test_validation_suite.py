#!/usr/bin/env python3
"""Comprehensive Objective Test Suite for Talezo v1.0 Post-LoRA 8-Stage Verification Suite (T-V1).

Zero-dependency (Python 3 stdlib only, unittest-compatible and pytest-compatible).
Tests all 8 stages of the verification suite under `evaluation/`:
  - Stage 1: `layer1_grammar.py` (hard grammar, valency, round-trip, D63, GF(16) hex,
             D75 backtick code literals, speaker_name_mutation, mpred_illegal_pa, English/OOV leak)
  - Stage 2: `layer2_macro_laws.py` (Zipf alpha, Heaps beta, Menzerath slope,
             Montemurro-Zanette positional entropy clustering ratio vs seeded shuffle null)
  - Stage 3: `layer3_lexical_richness.py` (bidirectional MTLD@0.72, Yule's K,
             Distinct-1/2/3, Hapax Legomena ratio, active lexicon coverage %)
  - Stage 4: `layer4_stylometry_degeneration.py` + `build_gold_baseline.py` + `gold_baseline_v1_0.json`
             (Cosine Delta, JSD evidentials/particles/clause_lengths, zlib CR & NCD, Self-BLEU-4)
  - Stage 5: `layer5_discourse_coherence.py` (Barzilay-Lapata Entity Grid, TAACO adjacent-turn
             content-root Jaccard overlap, `ma` Q&A adjacency, deictic pronoun-echo rate)
  - Stage 6: `layer6_register_anti_translationese.py` (native_feature_density, non_ko_evidential_pct,
             shi_statement_pct, parse_skeleton_entropy_bits, sov_rigidity_pct,
             Biber-style register_separation_score)
  - Orchestrator: `run_all_validators.py` (6-layer traffic-light JSON+MD scorecard,
                  Top-5 diagnostics, anonymized stratified blind sample export)
  - Stages 7 & 8: `blind_audit_pass1_rubric.md`, `blind_audit_pass2_reconciliation.md`,
                  and `score_blind_audits.py` (schema/arithmetic integrity, exact Pearson r,
                  Cohen's kappa, Quadratic Weighted kappa, Krippendorff's alpha,
                  contradictions, large disagreements, final gate SHIP/ITERATE/REJECT)
  - Documentation & Purity: `evaluation/README.md` completeness & AST stdlib-only audit.

Run:
    python3 -m unittest tooling/self_tests/test_validation_suite.py -v
    python3 tooling/self_tests/test_validation_suite.py
"""
from __future__ import annotations

import ast
import collections
import importlib
import json
import math
import random
import re
import subprocess
import sys
import tempfile
import unittest
import zlib
from pathlib import Path
from typing import Any

TESTS_DIR = Path(__file__).resolve().parent
REPO_ROOT = TESTS_DIR.parent.parent
VALIDATORS_DIR = REPO_ROOT / "evaluation"
DATA_DIR = REPO_ROOT / "datasets"
CURATED_JSONL = DATA_DIR / "train_organic_curated.jsonl"
CURATED_CHAT_JSONL = DATA_DIR / "train_organic_curated_chat.jsonl"
DICT_CSV = REPO_ROOT / "language" / "talezo_dictionary_v1_0_en.csv"
GOLD_BASELINE_JSON = VALIDATORS_DIR / "gold_baseline_v1_0.json"

if str(VALIDATORS_DIR) not in sys.path:
    sys.path.insert(0, str(VALIDATORS_DIR))

import audit_suite  # type: ignore[import-not-found]
import validator  # type: ignore[import-not-found]

EXPECTED_NEW_PY_FILES: tuple[str, ...] = (
    "layer1_grammar.py",
    "layer2_macro_laws.py",
    "layer3_lexical_richness.py",
    "layer4_stylometry_degeneration.py",
    "layer5_discourse_coherence.py",
    "layer6_register_anti_translationese.py",
    "build_gold_baseline.py",
    "run_all_validators.py",
    "score_blind_audits.py",
)

EXPECTED_NEW_MD_FILES: tuple[str, ...] = (
    "blind_audit_pass1_rubric.md",
    "blind_audit_pass2_reconciliation.md",
    "README.md",
)

EXPECTED_NEW_DATA_FILES: tuple[str, ...] = (
    "gold_baseline_v1_0.json",
)

ALL_EXPECTED_VALIDATOR_FILES: tuple[str, ...] = (
    "validator.py",
    "audit_suite.py",
    *EXPECTED_NEW_PY_FILES,
    *EXPECTED_NEW_MD_FILES,
    *EXPECTED_NEW_DATA_FILES,
)

CRITERION_KEYS: tuple[str, ...] = (
    "organic_naturalness",
    "multi_turn_coherence",
    "epistemic_evidential_honesty",
    "native_concept_difrasismo_mastery",
    "register_fidelity",
    "semantic_pragmatic_alignment",
)

BETA_LEAK_RE = re.compile(r"\bbeta\s*1\.[67]\b", re.IGNORECASE)

KNOWN_MODEL_IDS: tuple[str, ...] = (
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
)


# ---------------------------------------------------------------------------
# Independent Reference Helpers (Non-Circular)
# ---------------------------------------------------------------------------

_CURATED_CACHE: list[dict[str, Any]] | None = None
_LEXICON_CACHE: dict[str, dict[str, str]] | None = None


def load_curated_records() -> list[dict[str, Any]]:
    global _CURATED_CACHE
    if _CURATED_CACHE is None:
        with CURATED_JSONL.open("r", encoding="utf-8") as fh:
            _CURATED_CACHE = [json.loads(line) for line in fh if line.strip()]
    return _CURATED_CACHE


def load_lex() -> dict[str, dict[str, str]]:
    global _LEXICON_CACHE
    if _LEXICON_CACHE is None:
        _LEXICON_CACHE = validator.load_lexicon(DICT_CSV)
    return _LEXICON_CACHE


def import_validator_module(name: str) -> Any:
    if str(VALIDATORS_DIR) not in sys.path:
        sys.path.insert(0, str(VALIDATORS_DIR))
    return importlib.import_module(name)


def run_cli(script_name: str, args: list[str]) -> subprocess.CompletedProcess[str]:
    script_path = VALIDATORS_DIR / script_name
    return subprocess.run(
        [sys.executable, str(script_path), *args],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        timeout=60,
    )


def make_organic_record(
    turns: list[tuple[str, str, str]],
    *,
    speakers: list[str] | None = None,
    genre: str = "dialogue",
    register: str = "everyday",
    topic: str = "test topic",
    model_id: str = "test_model",
    prompt_id: str = "test_prompt",
) -> dict[str, Any]:
    if speakers is None:
        speakers = sorted({sp for sp, _, _ in turns})
    return {
        "model_id": model_id,
        "prompt_id": prompt_id,
        "genre": genre,
        "topic": topic,
        "register": register,
        "speakers": speakers,
        "turns": [
            {"speaker": sp, "text": txt, "free_english": en, "notes": ""}
            for sp, txt, en in turns
        ],
    }


def build_word_salad_records(n_records: int = 120, turns_per_record: int = 5, seed: int = 7) -> list[dict[str, Any]]:
    """Build grammatically-shaped uniform random root-salad dialogues with zero topical clustering."""
    rng = random.Random(seed)
    lex = load_lex()
    nouns = sorted(
        w for w, row in lex.items()
        if row.get("type") == "N"
        and row.get("kind") in ("PART", "INFO", "EVENT", "PLACE")
        and w not in ("bileti", "lufopi", "lebehe", "hefebu", "chivibo")
        and row.get("topic") != "Sex and gender"
    )
    verbs = sorted(
        w for w, row in lex.items()
        if row.get("type") == "V"
        and row.get("topic") != "Sex and gender"
    )
    evids = ["ko", "ro", "ki", "no", "ri"]
    parts = ["ka", "da", "wa"]
    records: list[dict[str, Any]] = []
    for i in range(n_records):
        turns = []
        for t in range(turns_per_record):
            sp = "zori" if t % 2 == 0 else "dema"
            n1 = rng.choice(nouns)
            n2 = rng.choice(nouns)
            n3 = rng.choice(nouns)
            v = rng.choice(verbs)
            ev = rng.choice(evids)
            pt = rng.choice(parts)
            utt = f"{n1}ga {n2}pa {n3}de {v}{ev} {pt}."
            turns.append((sp, utt, "synthetic random salad"))
        records.append(make_organic_record(turns, speakers=["zori", "dema"], genre="dialogue"))
    return records


def build_calque_records(n_records: int = 30) -> list[dict[str, Any]]:
    """Build bare rigid `ga pa V ko ka.` English-calque records with zero native features."""
    base_utts = [
        "biletiga yegolupa nidazako ka.",
        "hilohoga vazishupa romihako ka.",
        "luraluga hogawapa hachaheko ka.",
        "fomushiga churusepa zesuyako ka.",
        "zarifega fenumopa lohoshako ka.",
        "hilohoga hoyokupa chunechoko ka.",
    ]
    records: list[dict[str, Any]] = []
    for i in range(n_records):
        turns = [
            ("dema" if t % 2 == 0 else "zori", base_utts[(i + t) % len(base_utts)], "bare calque")
            for t in range(4)
        ]
        records.append(make_organic_record(turns, speakers=["dema", "zori"], genre="dialogue"))
    return records


def build_collapsed_records(n_records: int = 40) -> list[dict[str, Any]]:
    """Build severely template-collapsed repetitive records (only 2 bare utterances looped)."""
    u1 = "biletiga yegolupa nidazako ka."
    u2 = "hilohoga vazishupa romihako ka."
    records: list[dict[str, Any]] = []
    for _ in range(n_records):
        turns = [
            ("dema", u1, "I hear the sound."),
            ("zori", u2, "The person sends the message."),
            ("dema", u1, "I hear the sound."),
            ("zori", u2, "The person sends the message."),
        ]
        records.append(make_organic_record(turns, speakers=["dema", "zori"], genre="dialogue"))
    return records


def ref_pearson_r(xs: list[float], ys: list[float]) -> float:
    n = len(xs)
    mx = sum(xs) / n
    my = sum(ys) / n
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    dx = math.sqrt(sum((x - mx) ** 2 for x in xs))
    dy = math.sqrt(sum((y - my) ** 2 for y in ys))
    if dx == 0.0 or dy == 0.0:
        return 1.0 if xs == ys else 0.0
    return num / (dx * dy)


def ref_cohens_kappa(a: list[str], b: list[str], labels: tuple[str, ...] = ("KEEP", "REVISE", "DROP")) -> float:
    n = len(a)
    po = sum(1 for x, y in zip(a, b) if x == y) / n
    ca = collections.Counter(a)
    cb = collections.Counter(b)
    pe = sum((ca[lab] / n) * (cb[lab] / n) for lab in labels)
    if abs(1.0 - pe) < 1e-12:
        return 1.0 if abs(1.0 - po) < 1e-12 else 0.0
    return (po - pe) / (1.0 - pe)


def ref_weighted_quadratic_kappa(a: list[int], b: list[int], k_min: int = 1, k_max: int = 5) -> float:
    n = len(a)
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


def ref_krippendorff_alpha_interval(a: list[float], b: list[float]) -> float:
    m = len(a)
    do = sum((x - y) ** 2 for x, y in zip(a, b)) / m
    pooled = list(a) + list(b)
    n = len(pooled)
    mu = sum(pooled) / n
    de = (2.0 / (n - 1)) * sum((v - mu) ** 2 for v in pooled)
    if abs(de) < 1e-12:
        return 1.0 if abs(do) < 1e-12 else 0.0
    return 1.0 - (do / de)


def make_audit_payload(
    auditor_id: str,
    model_family: str,
    pass_number: int,
    items: list[tuple[str, list[int], str]],
) -> dict[str, Any]:
    evals = []
    for sid, score_list, verdict in items:
        assert len(score_list) == len(CRITERION_KEYS)
        scores = dict(zip(CRITERION_KEYS, score_list))
        mean_val = round(sum(score_list) / len(score_list), 2)
        evals.append({
            "sample_id": sid,
            "cot_analysis": f"Objective analysis for {sid}: evidentials, discourse, register checked.",
            "scores": scores,
            "mean_score": mean_val,
            "verdict": verdict,
            "failure_tags": [] if verdict == "KEEP" else ["test_defect"],
        })
    return {
        "auditor_id": auditor_id,
        "model_family": model_family,
        "pass_number": pass_number,
        "evaluations": evals,
    }


# ---------------------------------------------------------------------------
# 1. File Inventory, Stdlib-Only AST Audit, CLI --help, Zero Beta Leaks
# ---------------------------------------------------------------------------

class TestStdlibOnlyAndInventory(unittest.TestCase):
    def test_all_expected_deliverable_files_exist(self) -> None:
        missing = [
            fname for fname in ALL_EXPECTED_VALIDATOR_FILES
            if not (VALIDATORS_DIR / fname).is_file()
        ]
        self.assertEqual(missing, [], f"Missing deliverable files in evaluation/: {missing}")

    def test_zero_third_party_imports_in_all_validator_py_files(self) -> None:
        local_modules = {p.stem for p in VALIDATORS_DIR.glob("*.py")}
        stdlib_names = set(sys.stdlib_module_names) | {"__future__"}
        offenders: dict[str, list[str]] = {}

        for py_path in sorted(VALIDATORS_DIR.glob("*.py")):
            tree = ast.parse(py_path.read_text(encoding="utf-8"), filename=str(py_path))
            bad: list[str] = []
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        top = alias.name.split(".")[0]
                        if top not in stdlib_names and top not in local_modules:
                            bad.append(alias.name)
                elif isinstance(node, ast.ImportFrom):
                    if node.level > 0:
                        continue
                    if node.module:
                        top = node.module.split(".")[0]
                        if top not in stdlib_names and top not in local_modules:
                            bad.append(node.module)
            if bad:
                offenders[py_path.name] = sorted(set(bad))

        self.assertEqual(
            offenders,
            {},
            f"Non-stdlib third-party imports forbidden in evaluation/: {offenders}",
        )

    def test_all_new_cli_scripts_respond_to_help(self) -> None:
        for script_name in EXPECTED_NEW_PY_FILES:
            script_path = VALIDATORS_DIR / script_name
            self.assertTrue(script_path.is_file(), f"Missing script {script_name}")
            proc = run_cli(script_name, ["--help"])
            self.assertEqual(
                proc.returncode,
                0,
                f"{script_name} --help failed (rc={proc.returncode}): {proc.stderr}",
            )
            self.assertIn("usage", proc.stdout.lower(), f"{script_name} --help missing usage text")

    def test_zero_beta_1_6_or_1_7_leaks_in_new_deliverables(self) -> None:
        leaks: dict[str, list[str]] = {}
        for fname in (*EXPECTED_NEW_PY_FILES, *EXPECTED_NEW_MD_FILES):
            fpath = VALIDATORS_DIR / fname
            self.assertTrue(fpath.is_file(), f"Missing file {fname}")
            text = fpath.read_text(encoding="utf-8")
            hits = BETA_LEAK_RE.findall(text)
            if hits:
                leaks[fname] = hits
        self.assertEqual(leaks, {}, f"Found stale Beta 1.6/1.7 references in new files: {leaks}")


# ---------------------------------------------------------------------------
# 2. Layer 1 - Hard Grammar, Valency, Round-Trip, D63, Hex, Code, Autopsy Guards
# ---------------------------------------------------------------------------

class TestLayer1Grammar(unittest.TestCase):
    def test_gold_curated_corpus_passes_layer1_100_pct(self) -> None:
        mod = import_validator_module("layer1_grammar")
        res = mod.evaluate_layer1(load_curated_records(), lexicon=load_lex())

        self.assertIsInstance(res, dict)
        self.assertGreaterEqual(res["total_utterances"], 1400)
        self.assertEqual(res["parse_pass_pct"], 100.0)
        self.assertEqual(res["plausibility_pass_pct"], 100.0)
        self.assertEqual(res["roundtrip_pass_pct"], 100.0)
        self.assertEqual(res["genderless_pass_pct"], 100.0)
        self.assertEqual(res["speaker_name_mutation_count"], 0)
        self.assertEqual(res["mpred_illegal_pa_count"], 0)
        self.assertEqual(res["hex_checksum_failures"], 0)
        self.assertEqual(res["english_oov_leak_count"], 0)
        self.assertEqual(res["status"], "PASS")

    def test_catches_ungrammatical_and_english_leaks_without_false_positive_on_code_literals(self) -> None:
        mod = import_validator_module("layer1_grammar")
        lex = load_lex()

        clean_with_code = [
            make_organic_record([
                ("dema", "biletiga `REDTEAM-14`pa hachaheko ka.", "I read REDTEAM-14."),
                ("zori", "`SPEC-1.0`de gamoboga remanoko da.", "The plan in SPEC-1.0 is clear."),
            ])
        ]
        res_clean = mod.evaluate_layer1(clean_with_code, lexicon=lex)
        self.assertEqual(res_clean["parse_pass_pct"], 100.0)
        self.assertGreaterEqual(res_clean["code_literal_count"], 2)
        self.assertEqual(res_clean["code_literal_failures"], 0)
        self.assertEqual(res_clean["english_oov_leak_count"], 0)

        dirty = [
            make_organic_record([
                ("dema", "hello world biletiga yegolupa nidazako ka.", "Hello world."),
                ("zori", "biletiga zzzzzzpa nidazako ka.", "OOV garbage."),
                ("dema", "biletiga yegolupa nidazako", "Missing final particle and period."),
            ])
        ]
        res_dirty = mod.evaluate_layer1(dirty, lexicon=lex)
        self.assertLess(res_dirty["parse_pass_pct"], 50.0)
        self.assertGreaterEqual(res_dirty["english_oov_leak_count"], 1)
        self.assertGreater(res_dirty["english_oov_leak_pct"], 0.0)
        self.assertEqual(res_dirty["status"], "FAIL")

    def test_catches_speaker_name_mutation(self) -> None:
        mod = import_validator_module("layer1_grammar")
        lex = load_lex()

        clean = [
            make_organic_record(
                [("dema", "zoriga yegolupa nidazako ka.", "Zori hears the sound.")],
                speakers=["zori", "dema"],
            )
        ]
        mutated = [
            make_organic_record(
                [("dema", "zoraga yegolupa nidazako ka.", "Zora hears the sound.")],
                speakers=["zori", "dema"],
            )
        ]
        r_clean = mod.evaluate_layer1(clean, lexicon=lex)
        r_mut = mod.evaluate_layer1(mutated, lexicon=lex)

        self.assertEqual(r_clean["speaker_name_mutation_count"], 0)
        self.assertGreaterEqual(r_mut["speaker_name_mutation_count"], 1)
        self.assertTrue(len(r_mut["speaker_name_mutations"]) >= 1)
        self.assertNotEqual(r_mut["status"], "PASS")

    def test_catches_mpred_illegal_pa(self) -> None:
        mod = import_validator_module("layer1_grammar")
        lex = load_lex()

        clean = [make_organic_record([("dema", "yegoluga yawopeko ka.", "The sound is harmonious.")])]
        illegal = [make_organic_record([("dema", "biletiga yegolupa yawopeko ka.", "Illegal pa on M_PRED.")])]

        r_clean = mod.evaluate_layer1(clean, lexicon=lex)
        r_bad = mod.evaluate_layer1(illegal, lexicon=lex)

        self.assertEqual(r_clean["mpred_illegal_pa_count"], 0)
        self.assertGreaterEqual(r_bad["mpred_illegal_pa_count"], 1)
        self.assertTrue(len(r_bad["mpred_illegal_pa_violations"]) >= 1)
        self.assertNotEqual(r_bad["status"], "PASS")

    def test_catches_broken_gf16_hex_checksum(self) -> None:
        mod = import_validator_module("layer1_grammar")
        lex = load_lex()

        good_hex = ["biletiga zofave chuhuku : shahepapa romihako ka."]
        bad_hex = ["biletiga zofave chuhuku : pevunipa romihako ka."]

        r_good = mod.evaluate_layer1(good_hex, lexicon=lex)
        r_bad = mod.evaluate_layer1(bad_hex, lexicon=lex)

        self.assertEqual(r_good["parse_pass_pct"], 100.0)
        self.assertGreaterEqual(r_good["hex_checked_count"], 1)
        self.assertEqual(r_good["hex_checksum_failures"], 0)

        self.assertEqual(r_bad["parse_pass_pct"], 0.0)
        self.assertGreaterEqual(r_bad["hex_checksum_failures"], 1)
        self.assertEqual(r_bad["status"], "FAIL")

    def test_catches_malformed_backtick_code_literal(self) -> None:
        mod = import_validator_module("layer1_grammar")
        lex = load_lex()

        bad_code = ["biletiga `ERR 404`pa romihako ka."]
        r_bad = mod.evaluate_layer1(bad_code, lexicon=lex)
        self.assertEqual(r_bad["parse_pass_pct"], 0.0)
        self.assertGreaterEqual(r_bad["code_literal_failures"], 1)
        self.assertEqual(r_bad["status"], "FAIL")

    def test_catches_d63_gender_leaks(self) -> None:
        mod = import_validator_module("layer1_grammar")
        lex = load_lex()

        conlang_gender = [
            make_organic_record([("dema", "pugulega hilohoga yegolupa nidazako ka.", "A person hears the sound.")])
        ]
        english_gender = [
            make_organic_record([("dema", "biletiga yegolupa nidazako ka.", "He hears the sound.")])
        ]

        r_cg = mod.evaluate_layer1(conlang_gender, lexicon=lex)
        r_eg = mod.evaluate_layer1(english_gender, lexicon=lex)

        self.assertLess(r_cg["genderless_pass_pct"], 100.0)
        self.assertLess(r_eg["genderless_pass_pct"], 100.0)
        self.assertNotEqual(r_cg["status"], "PASS")
        self.assertNotEqual(r_eg["status"], "PASS")

    def test_supports_chat_messages_plain_text_and_cli(self) -> None:
        mod = import_validator_module("layer1_grammar")
        lex = load_lex()

        chat_records = [
            {
                "messages": [
                    {"role": "system", "content": "Converse naturally in Talezo v1.0."},
                    {"role": "user", "content": "lufopiga yegolupa nidazako ma."},
                    {"role": "assistant", "content": "biletiga yegolupa nidazako da."},
                ],
                "meta": {"kind": "organic_dialogue", "genre": "dialogue"},
            }
        ]
        plain_lines = [
            "biletiga yegolupa nidazako ka.",
            "hilohoga vazishupa romihako ka.",
        ]

        r_chat = mod.evaluate_layer1(chat_records, lexicon=lex)
        r_plain = mod.evaluate_layer1(plain_lines, lexicon=lex)

        self.assertEqual(r_chat["parse_pass_pct"], 100.0)
        self.assertGreaterEqual(r_chat["total_utterances"], 2)
        self.assertEqual(r_plain["parse_pass_pct"], 100.0)
        self.assertEqual(r_plain["total_utterances"], 2)

        with tempfile.TemporaryDirectory() as td:
            txt_path = Path(td) / "sample.txt"
            txt_path.write_text("\n".join(plain_lines) + "\n", encoding="utf-8")
            proc = run_cli("layer1_grammar.py", ["--input", str(txt_path)])
            self.assertEqual(proc.returncode, 0, proc.stderr)
            payload = json.loads(proc.stdout)
            self.assertEqual(payload["parse_pass_pct"], 100.0)


# ---------------------------------------------------------------------------
# 3. Layer 2 - Macro Linguistic Laws & Montemurro-Zanette Positional Entropy
# ---------------------------------------------------------------------------

class TestLayer2MacroLaws(unittest.TestCase):
    def test_gold_curated_corpus_macro_laws(self) -> None:
        mod = import_validator_module("layer2_macro_laws")
        res = mod.evaluate_layer2(load_curated_records(), lexicon=load_lex(), seed=42)

        self.assertIsInstance(res, dict)
        self.assertGreaterEqual(res["zipf_alpha"], 0.35)
        self.assertLessEqual(res["zipf_alpha"], 2.0)
        self.assertGreater(res["heaps_beta"], 0.15)
        self.assertLessEqual(res["heaps_beta"], 1.0)
        self.assertTrue(math.isfinite(res["menzerath_slope"]))
        self.assertGreater(res["mz_clustering_ratio"], 1.02)
        self.assertEqual(res["status"], "PASS")

    def test_layer2_is_deterministic_with_fixed_seed(self) -> None:
        mod = import_validator_module("layer2_macro_laws")
        recs = load_curated_records()
        lex = load_lex()
        r1 = mod.evaluate_layer2(recs, lexicon=lex, seed=42)
        r2 = mod.evaluate_layer2(recs, lexicon=lex, seed=42)
        self.assertEqual(r1, r2)

    def test_distinguishes_real_organic_discourse_from_uniform_word_salad(self) -> None:
        mod = import_validator_module("layer2_macro_laws")
        lex = load_lex()
        real_res = mod.evaluate_layer2(load_curated_records(), lexicon=lex, seed=42)
        salad_res = mod.evaluate_layer2(build_word_salad_records(n_records=150, seed=13), lexicon=lex, seed=42)

        self.assertGreater(
            real_res["mz_clustering_ratio"],
            salad_res["mz_clustering_ratio"] + 0.03,
            f"Expected real mz_clustering_ratio ({real_res['mz_clustering_ratio']}) > "
            f"word-salad ({salad_res['mz_clustering_ratio']})",
        )
        self.assertGreater(
            real_res["zipf_alpha"],
            salad_res["zipf_alpha"] + 0.20,
            f"Expected real zipf_alpha ({real_res['zipf_alpha']}) > uniform salad ({salad_res['zipf_alpha']})",
        )

    def test_shuffling_turns_across_dialogues_drops_mz_clustering_ratio(self) -> None:
        mod = import_validator_module("layer2_macro_laws")
        lex = load_lex()
        real_recs = load_curated_records()

        # Flatten all turns across records and randomly re-assign them to destroy topical clustering
        rng = random.Random(99)
        all_turns = [t for r in real_recs for t in r.get("turns", [])]
        rng.shuffle(all_turns)
        shuffled_recs = []
        idx = 0
        for r in real_recs:
            k = len(r.get("turns", []))
            copy_r = dict(r)
            copy_r["turns"] = all_turns[idx : idx + k]
            idx += k
            shuffled_recs.append(copy_r)

        real_res = mod.evaluate_layer2(real_recs, lexicon=lex, seed=42)
        shuf_res = mod.evaluate_layer2(shuffled_recs, lexicon=lex, seed=42)

        self.assertGreater(
            real_res["mz_clustering_ratio"],
            shuf_res["mz_clustering_ratio"] + 0.02,
            f"Shuffling turns across dialogues should drop mz_clustering_ratio: "
            f"real={real_res['mz_clustering_ratio']} vs shuffled={shuf_res['mz_clustering_ratio']}",
        )

    def test_layer2_cli_outputs_valid_json(self) -> None:
        proc = run_cli("layer2_macro_laws.py", ["--input", str(CURATED_JSONL), "--seed", "42"])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        payload = json.loads(proc.stdout)
        for key in ("zipf_alpha", "heaps_beta", "menzerath_slope", "mz_clustering_ratio", "status"):
            self.assertIn(key, payload)


# ---------------------------------------------------------------------------
# 4. Layer 3 - Length-Independent Lexical Diversity & Repetition
# ---------------------------------------------------------------------------

class TestLayer3LexicalRichness(unittest.TestCase):
    def test_gold_curated_corpus_lexical_richness(self) -> None:
        mod = import_validator_module("layer3_lexical_richness")
        res = mod.evaluate_layer3(load_curated_records(), lexicon=load_lex())

        self.assertGreaterEqual(res["mtld"], 20.0)
        self.assertGreater(res["yules_k"], 0.0)
        self.assertGreater(res["distinct_1"], 0.0)
        self.assertGreaterEqual(res["distinct_2"], 0.40)
        self.assertGreaterEqual(res["distinct_3"], 0.60)
        self.assertGreater(res["hapax_ratio"], 0.05)
        self.assertLessEqual(res["hapax_ratio"], 1.0)
        self.assertGreaterEqual(res["vocab_coverage_pct"], 70.0)
        self.assertEqual(res["status"], "PASS")

    def test_catches_heavy_repetition_degeneration(self) -> None:
        mod = import_validator_module("layer3_lexical_richness")
        lex = load_lex()
        org_res = mod.evaluate_layer3(load_curated_records(), lexicon=lex)
        rep_res = mod.evaluate_layer3(build_collapsed_records(n_records=40), lexicon=lex)

        self.assertLess(rep_res["mtld"], org_res["mtld"] * 0.4)
        self.assertLess(rep_res["distinct_2"], 0.15)
        self.assertLess(rep_res["distinct_3"], 0.15)
        self.assertGreater(rep_res["yules_k"], org_res["yules_k"] * 3.0)
        self.assertEqual(rep_res["hapax_ratio"], 0.0)
        self.assertLess(rep_res["vocab_coverage_pct"], 5.0)
        self.assertEqual(rep_res["status"], "FAIL")

    def test_exact_bounds_and_monotonicity_on_controlled_duplication(self) -> None:
        mod = import_validator_module("layer3_lexical_richness")
        lex = load_lex()
        base = load_curated_records()[:20]
        doubled = base + base  # Every token occurs at least twice -> hapax_ratio == 0.0

        r_base = mod.evaluate_layer3(base, lexicon=lex)
        r_dup = mod.evaluate_layer3(doubled, lexicon=lex)

        for key in ("distinct_1", "distinct_2", "distinct_3", "hapax_ratio"):
            self.assertGreaterEqual(r_base[key], 0.0)
            self.assertLessEqual(r_base[key], 1.0)
        self.assertEqual(r_dup["hapax_ratio"], 0.0)
        self.assertLess(r_dup["distinct_1"], r_base["distinct_1"])
        self.assertLess(r_dup["distinct_2"], r_base["distinct_2"])

    def test_mtld_more_length_stable_than_raw_ttr(self) -> None:
        mod = import_validator_module("layer3_lexical_richness")
        lex = load_lex()
        recs = load_curated_records()
        r_short = mod.evaluate_layer3(recs[:50], lexicon=lex)
        r_full = mod.evaluate_layer3(recs, lexicon=lex)

        mtld_rel_change = abs(r_full["mtld"] - r_short["mtld"]) / max(r_short["mtld"], 1e-6)
        ttr_rel_change = abs(r_full["distinct_1"] - r_short["distinct_1"]) / max(r_short["distinct_1"], 1e-6)
        self.assertLess(
            mtld_rel_change,
            ttr_rel_change,
            f"Expected MTLD rel change ({mtld_rel_change:.3f}) < raw TTR/distinct_1 rel change ({ttr_rel_change:.3f})",
        )

    def test_layer3_cli_runs_on_jsonl_and_txt(self) -> None:
        proc = run_cli("layer3_lexical_richness.py", ["--input", str(CURATED_JSONL)])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        payload = json.loads(proc.stdout)
        for key in ("mtld", "yules_k", "distinct_1", "distinct_2", "distinct_3", "hapax_ratio", "vocab_coverage_pct"):
            self.assertIn(key, payload)


# ---------------------------------------------------------------------------
# 5. Layer 4 - Stylometry, Gold Baseline & Neural Degeneration
# ---------------------------------------------------------------------------

class TestLayer4StylometryDegeneration(unittest.TestCase):
    def test_gold_baseline_artifact_matches_recomputation(self) -> None:
        self.assertTrue(GOLD_BASELINE_JSON.is_file(), "Missing evaluation/gold_baseline_v1_0.json")
        frozen = json.loads(GOLD_BASELINE_JSON.read_text(encoding="utf-8"))
        self.assertIsInstance(frozen, dict)

        builder = import_validator_module("build_gold_baseline")
        rebuilt = builder.build_gold_baseline(CURATED_JSONL, lexicon=load_lex(), seed=42)
        self.assertIsInstance(rebuilt, dict)

        # Verify key distributional structures exist and match frozen artifact deterministically
        for key in ("compression_ratio", "evidential_dist", "particle_dist", "clause_length_dist", "function_marker_profile"):
            self.assertIn(key, frozen, f"gold_baseline_v1_0.json missing key {key}")
            self.assertEqual(
                frozen[key],
                rebuilt[key],
                f"Frozen gold_baseline_v1_0.json['{key}'] diverges from build_gold_baseline()",
            )

    def test_gold_corpus_against_gold_baseline_passes_near_zero_divergence(self) -> None:
        mod = import_validator_module("layer4_stylometry_degeneration")
        baseline = json.loads(GOLD_BASELINE_JSON.read_text(encoding="utf-8"))
        res = mod.evaluate_layer4(load_curated_records(), baseline=baseline, lexicon=load_lex(), seed=42)

        self.assertLess(res["cosine_delta"], 0.05)
        self.assertLess(res["jsd_evidentials"], 0.01)
        self.assertLess(res["jsd_particles"], 0.01)
        self.assertLess(res["jsd_clause_lengths"], 0.01)
        self.assertLess(res["self_bleu_4"], 0.45)
        self.assertAlmostEqual(res["compression_ratio"], baseline["compression_ratio"], delta=0.02)
        self.assertGreaterEqual(res["ncd_to_gold"], 0.0)
        self.assertLess(res["ncd_to_gold"], 0.50)
        self.assertEqual(res["status"], "PASS")

    def test_catches_template_collapsed_text(self) -> None:
        mod = import_validator_module("layer4_stylometry_degeneration")
        baseline = json.loads(GOLD_BASELINE_JSON.read_text(encoding="utf-8"))
        lex = load_lex()

        gold_res = mod.evaluate_layer4(load_curated_records(), baseline=baseline, lexicon=lex, seed=42)
        col_res = mod.evaluate_layer4(build_collapsed_records(n_records=50), baseline=baseline, lexicon=lex, seed=42)

        self.assertLess(col_res["compression_ratio"], 0.15)
        self.assertLess(col_res["compression_ratio"], gold_res["compression_ratio"] * 0.5)
        self.assertGreater(col_res["self_bleu_4"], 0.60)
        self.assertGreater(col_res["jsd_evidentials"], 0.10)
        self.assertGreater(col_res["jsd_particles"], 0.10)
        self.assertGreater(col_res["cosine_delta"], 0.50)
        self.assertGreater(col_res["ncd_to_gold"], gold_res["ncd_to_gold"])
        self.assertEqual(col_res["status"], "FAIL")

    def test_compression_ratio_matches_independent_zlib_behavior(self) -> None:
        mod = import_validator_module("layer4_stylometry_degeneration")
        baseline = json.loads(GOLD_BASELINE_JSON.read_text(encoding="utf-8"))
        lex = load_lex()
        collapsed = build_collapsed_records(n_records=30)

        utts = [t["text"] for r in collapsed for t in r["turns"]]
        raw_bytes = "\n".join(utts).encode("utf-8")
        indep_cr = len(zlib.compress(raw_bytes, level=9)) / len(raw_bytes)

        res = mod.evaluate_layer4(collapsed, baseline=baseline, lexicon=lex, seed=42)
        self.assertAlmostEqual(res["compression_ratio"], indep_cr, delta=0.05)

    def test_layer4_determinism_and_cli(self) -> None:
        mod = import_validator_module("layer4_stylometry_degeneration")
        baseline = json.loads(GOLD_BASELINE_JSON.read_text(encoding="utf-8"))
        recs = load_curated_records()
        lex = load_lex()

        r1 = mod.evaluate_layer4(recs, baseline=baseline, lexicon=lex, seed=42)
        r2 = mod.evaluate_layer4(recs, baseline=baseline, lexicon=lex, seed=42)
        self.assertEqual(r1, r2)

        proc = run_cli(
            "layer4_stylometry_degeneration.py",
            ["--input", str(CURATED_JSONL), "--baseline", str(GOLD_BASELINE_JSON), "--seed", "42"],
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        payload = json.loads(proc.stdout)
        for key in (
            "cosine_delta",
            "jsd_evidentials",
            "jsd_particles",
            "jsd_clause_lengths",
            "compression_ratio",
            "ncd_to_gold",
            "self_bleu_4",
        ):
            self.assertIn(key, payload)


# ---------------------------------------------------------------------------
# 6. Layer 5 - Multi-Turn Discourse & Local Coherence
# ---------------------------------------------------------------------------

class TestLayer5DiscourseCoherence(unittest.TestCase):
    def test_gold_curated_corpus_discourse_coherence(self) -> None:
        mod = import_validator_module("layer5_discourse_coherence")
        res = mod.evaluate_layer5(load_curated_records(), lexicon=load_lex())

        self.assertGreater(res["entity_grid_continuity"], 0.0)
        self.assertLessEqual(res["entity_grid_continuity"], 1.0)
        self.assertIsInstance(res["entity_grid_transitions"], dict)
        self.assertGreater(len(res["entity_grid_transitions"]), 0)
        self.assertAlmostEqual(sum(res["entity_grid_transitions"].values()), 1.0, delta=0.02)

        self.assertGreaterEqual(res["adj_turn_overlap_mean"], 0.08)
        self.assertLessEqual(res["adj_turn_overlap_mean"], 0.55)
        self.assertGreaterEqual(res["qa_adjacency_rate"], 0.80)
        self.assertLessEqual(res["pronoun_echo_rate"], 0.05)
        self.assertEqual(res["status"], "PASS")

    def test_scrambled_turns_drop_entity_grid_continuity_and_overlap(self) -> None:
        mod = import_validator_module("layer5_discourse_coherence")
        lex = load_lex()
        real_recs = [r for r in load_curated_records() if len(r.get("turns", [])) >= 3]

        rng = random.Random(123)
        all_turns = [t for r in real_recs for t in r["turns"]]
        rng.shuffle(all_turns)
        scrambled = []
        idx = 0
        for r in real_recs:
            k = len(r["turns"])
            copy_r = dict(r)
            copy_r["turns"] = all_turns[idx : idx + k]
            idx += k
            scrambled.append(copy_r)

        r_real = mod.evaluate_layer5(real_recs, lexicon=lex)
        r_scram = mod.evaluate_layer5(scrambled, lexicon=lex)

        self.assertLess(
            r_scram["entity_grid_continuity"],
            r_real["entity_grid_continuity"],
            f"Expected scrambled entity_grid_continuity ({r_scram['entity_grid_continuity']}) < "
            f"real ({r_real['entity_grid_continuity']})",
        )
        self.assertLess(
            r_scram["adj_turn_overlap_mean"],
            r_real["adj_turn_overlap_mean"],
            f"Expected scrambled adj_turn_overlap_mean ({r_scram['adj_turn_overlap_mean']}) < "
            f"real ({r_real['adj_turn_overlap_mean']})",
        )

    def test_parroted_turns_spike_adjacent_turn_overlap(self) -> None:
        mod = import_validator_module("layer5_discourse_coherence")
        lex = load_lex()

        parroted = [
            make_organic_record([
                ("dema", "biletiga nusabade kishabipa yegolupa nidazako ka.", "I hear a loud sound in the room."),
                ("zori", "biletiga nusabade kishabipa yegolupa nidazako da.", "I hear a loud sound in the room."),
                ("dema", "biletiga nusabade kishabipa yegolupa nidazako ka.", "I hear a loud sound in the room."),
                ("zori", "biletiga nusabade kishabipa yegolupa nidazako da.", "I hear a loud sound in the room."),
            ])
            for _ in range(10)
        ]
        res = mod.evaluate_layer5(parroted, lexicon=lex)
        self.assertGreater(res["adj_turn_overlap_mean"], 0.70)
        self.assertNotEqual(res["status"], "PASS")

    def test_unanswered_ma_questions_drop_qa_adjacency_rate(self) -> None:
        mod = import_validator_module("layer5_discourse_coherence")
        lex = load_lex()

        unanswered = [
            make_organic_record([
                ("dema", "lufopiga yegolupa nidazako ma.", "Do you hear the sound?"),
                ("zori", "lufopiga vazishupa romihako ma.", "Do you send the message?"),
                ("dema", "lufopiga hogawapa hachaheko ma.", "Do you read the record?"),
                ("zori", "lufopiga fenumopa lohoshako ma.", "Do you speak the word?"),
            ])
            for _ in range(5)
        ]
        res = mod.evaluate_layer5(unanswered, lexicon=lex)
        self.assertLess(res["qa_adjacency_rate"], 0.20)
        self.assertNotEqual(res["status"], "PASS")

    def test_pronoun_echo_detection_vs_proper_deictic_inversion(self) -> None:
        mod = import_validator_module("layer5_discourse_coherence")
        lex = load_lex()

        echoed = [
            make_organic_record([
                ("dema", "lufopiga yegolupa nidazako ma.", "Do you hear the sound?"),
                ("zori", "lufopiga yegolupa nidazako da.", "BAD ECHO: You hear the sound."),
                ("dema", "lufopiga vazishupa hachaheko ma.", "Do you read the message?"),
                ("zori", "lufopiga vazishupa hachaheko da.", "BAD ECHO: You read the message."),
            ])
        ]
        proper = [
            make_organic_record([
                ("dema", "lufopiga yegolupa nidazako ma.", "Do you hear the sound?"),
                ("zori", "biletiga yegolupa nidazako da.", "Yes, I hear the sound."),
                ("dema", "lufopiga vazishupa hachaheko ma.", "Do you read the message?"),
                ("zori", "biletiga vazishupa hachaheko da.", "Yes, I read the message."),
            ])
        ]

        r_echo = mod.evaluate_layer5(echoed, lexicon=lex)
        r_ok = mod.evaluate_layer5(proper, lexicon=lex)

        self.assertGreater(r_echo["pronoun_echo_rate"], 0.50)
        self.assertGreaterEqual(r_echo["pronoun_echo_count"], 2)
        self.assertNotEqual(r_echo["status"], "PASS")

        self.assertEqual(r_ok["pronoun_echo_rate"], 0.0)
        self.assertEqual(r_ok["pronoun_echo_count"], 0)
        self.assertEqual(r_ok["qa_adjacency_rate"], 1.0)

    def test_layer5_supports_chat_messages_and_cli(self) -> None:
        mod = import_validator_module("layer5_discourse_coherence")
        chat = [
            {
                "messages": [
                    {"role": "system", "content": "Converse in Talezo v1.0."},
                    {"role": "user", "content": "lufopiga yegolupa nidazako ma."},
                    {"role": "assistant", "content": "biletiga yegolupa nidazako da."},
                    {"role": "user", "content": "biletiga vazishupa lufopini romihako wa."},
                    {"role": "assistant", "content": "biletiga vazishupa hachaheko da."},
                ],
                "meta": {"kind": "organic_dialogue"},
            }
        ]
        res = mod.evaluate_layer5(chat, lexicon=load_lex())
        self.assertEqual(res["qa_adjacency_rate"], 1.0)
        self.assertEqual(res["pronoun_echo_rate"], 0.0)

        proc = run_cli("layer5_discourse_coherence.py", ["--input", str(CURATED_JSONL)])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        payload = json.loads(proc.stdout)
        for key in (
            "entity_grid_continuity",
            "entity_grid_transitions",
            "adj_turn_overlap_mean",
            "qa_adjacency_rate",
            "pronoun_echo_rate",
        ):
            self.assertIn(key, payload)


# ---------------------------------------------------------------------------
# 7. Layer 6 - Register Separation & Anti-Translationese
# ---------------------------------------------------------------------------

class TestLayer6RegisterAntiTranslationese(unittest.TestCase):
    def test_gold_curated_corpus_passes_layer6_with_register_separation(self) -> None:
        mod = import_validator_module("layer6_register_anti_translationese")
        res = mod.evaluate_layer6(load_curated_records(), lexicon=load_lex())

        self.assertGreaterEqual(res["native_feature_density"], 0.55)
        self.assertGreaterEqual(res["non_ko_evidential_pct"], 20.0)
        self.assertGreater(res["shi_statement_pct"], 1.0)
        self.assertGreaterEqual(res["parse_skeleton_entropy_bits"], 4.5)
        self.assertLess(res["sov_rigidity_pct"], 35.0)
        self.assertIsNotNone(res["register_separation_score"])
        self.assertGreater(res["register_separation_score"], 0.05)
        self.assertEqual(res["status"], "PASS")

    def test_catches_english_calque_bare_sov_all_ko_text(self) -> None:
        mod = import_validator_module("layer6_register_anti_translationese")
        res = mod.evaluate_layer6(build_calque_records(n_records=30), lexicon=load_lex())

        self.assertEqual(res["non_ko_evidential_pct"], 0.0)
        self.assertEqual(res["native_feature_density"], 0.0)
        self.assertGreaterEqual(res["sov_rigidity_pct"], 90.0)
        self.assertEqual(res["status"], "FAIL")

    def test_single_genre_returns_none_register_separation(self) -> None:
        mod = import_validator_module("layer6_register_anti_translationese")
        only_dialogue = [r for r in load_curated_records() if r.get("genre") == "dialogue"]
        res = mod.evaluate_layer6(only_dialogue, lexicon=load_lex())
        self.assertIsNone(res["register_separation_score"])

    def test_flat_multi_genre_collapsed_style_scores_near_zero_register_separation(self) -> None:
        mod = import_validator_module("layer6_register_anti_translationese")
        lex = load_lex()
        base = build_calque_records(n_records=30)
        genres = ("dialogue", "poem", "math_physics")
        flat_multi = []
        for idx, rec in enumerate(base):
            r_copy = dict(rec)
            r_copy["genre"] = genres[idx % len(genres)]
            flat_multi.append(r_copy)

        r_real = mod.evaluate_layer6(load_curated_records(), lexicon=lex)
        r_flat = mod.evaluate_layer6(flat_multi, lexicon=lex)

        self.assertIsNotNone(r_flat["register_separation_score"])
        self.assertLess(r_flat["register_separation_score"], 0.05)
        self.assertGreater(r_real["register_separation_score"], r_flat["register_separation_score"] + 0.05)

    def test_layer6_cli_runs_cleanly(self) -> None:
        proc = run_cli("layer6_register_anti_translationese.py", ["--input", str(CURATED_JSONL)])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        payload = json.loads(proc.stdout)
        for key in (
            "native_feature_density",
            "non_ko_evidential_pct",
            "shi_statement_pct",
            "parse_skeleton_entropy_bits",
            "sov_rigidity_pct",
            "register_separation_score",
        ):
            self.assertIn(key, payload)


# ---------------------------------------------------------------------------
# 8. Orchestrator (`run_all_validators.py`) & Blind Audit Sample Export
# ---------------------------------------------------------------------------

class TestOrchestratorAndBlindExport(unittest.TestCase):
    def test_orchestrator_end_to_end_pass_on_curated_corpus(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            out_json = Path(td) / "scorecard.json"
            out_md = Path(td) / "scorecard.md"
            proc = run_cli(
                "run_all_validators.py",
                [
                    "--input", str(CURATED_JSONL),
                    "--baseline", str(GOLD_BASELINE_JSON),
                    "--out-json", str(out_json),
                    "--out-md", str(out_md),
                    "--seed", "42",
                ],
            )
            self.assertEqual(proc.returncode, 0, f"Orchestrator failed on gold corpus:\n{proc.stdout}\n{proc.stderr}")
            self.assertTrue(out_json.is_file())
            self.assertTrue(out_md.is_file())

            report = json.loads(out_json.read_text(encoding="utf-8"))
            self.assertEqual(report["overall_verdict"], "PASS")
            layers = report["layers"]
            for lk in ("layer1", "layer2", "layer3", "layer4", "layer5", "layer6"):
                self.assertIn(lk, layers)
                self.assertEqual(layers[lk]["status"], "PASS", f"Expected {lk} PASS on gold corpus: {layers[lk]}")
            self.assertIn("top_failure_modes", report)
            self.assertIsInstance(report["top_failure_modes"], list)

            md = out_md.read_text(encoding="utf-8")
            self.assertIn("PASS", md)
            for label in ("Layer 1", "Layer 2", "Layer 3", "Layer 4", "Layer 5", "Layer 6"):
                self.assertIn(label, md)

    def test_orchestrator_end_to_end_fail_on_sabotaged_corpus_with_top5_diagnostics(self) -> None:
        sabotaged = build_collapsed_records(n_records=30)
        # Inject hard grammar, English leak, mpred_illegal_pa, speaker mutation, and pronoun echo defects
        sabotaged.append(
            make_organic_record(
                [
                    ("dema", "hello world zoraga yegolupa nidazako ka.", "English leak + mutation."),
                    ("zori", "biletiga yegolupa yawopeko ka.", "mpred_illegal_pa."),
                    ("dema", "lufopiga yegolupa nidazako ma.", "Question."),
                    ("zori", "lufopiga yegolupa nidazako da.", "Pronoun echo."),
                ],
                speakers=["zori", "dema"],
            )
        )

        with tempfile.TemporaryDirectory() as td:
            in_jsonl = Path(td) / "sabotaged.jsonl"
            out_json = Path(td) / "scorecard.json"
            out_md = Path(td) / "scorecard.md"
            in_jsonl.write_text(
                "\n".join(json.dumps(r, ensure_ascii=False) for r in sabotaged) + "\n",
                encoding="utf-8",
            )
            proc = run_cli(
                "run_all_validators.py",
                [
                    "--input", str(in_jsonl),
                    "--baseline", str(GOLD_BASELINE_JSON),
                    "--out-json", str(out_json),
                    "--out-md", str(out_md),
                    "--seed", "42",
                ],
            )
            self.assertNotEqual(proc.returncode, 0, "Sabotaged corpus should return non-zero exit code")
            self.assertTrue(out_json.is_file())
            report = json.loads(out_json.read_text(encoding="utf-8"))
            self.assertEqual(report["overall_verdict"], "FAIL")

            fail_layers = [k for k, v in report["layers"].items() if v["status"] == "FAIL"]
            self.assertGreaterEqual(len(fail_layers), 3, f"Expected >= 3 failing layers, got {fail_layers}")
            self.assertGreaterEqual(len(report["top_failure_modes"]), 1)
            self.assertLessEqual(len(report["top_failure_modes"]), 5)

            md = out_md.read_text(encoding="utf-8")
            self.assertIn("FAIL", md)

    def test_blind_export_strips_all_source_and_model_metadata_with_matching_key(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            blind_dir = Path(td) / "blind_out"
            out_json = Path(td) / "scorecard.json"
            proc = run_cli(
                "run_all_validators.py",
                [
                    "--input", str(CURATED_JSONL),
                    "--baseline", str(GOLD_BASELINE_JSON),
                    "--out-json", str(out_json),
                    "--export-blind-dir", str(blind_dir),
                    "--blind-n", "24",
                    "--seed", "42",
                ],
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)

            sample_path = blind_dir / "blind_sample.jsonl"
            key_path = blind_dir / "blind_key.json"
            self.assertTrue(sample_path.is_file(), "Missing blind_sample.jsonl")
            self.assertTrue(key_path.is_file(), "Missing blind_key.json")

            raw_sample_text = sample_path.read_text(encoding="utf-8")
            samples = [json.loads(line) for line in raw_sample_text.splitlines() if line.strip()]
            self.assertEqual(len(samples), 24)

            forbidden_keys = {"model_id", "prompt_id", "source", "source_file", "_audit"}
            sample_ids: list[str] = []
            genres_seen: set[str] = set()
            for idx, item in enumerate(samples, start=1):
                sid = item.get("sample_id")
                self.assertEqual(sid, f"S{idx:03d}", f"Expected sequential ID S{idx:03d}, got {sid}")
                sample_ids.append(sid)
                self.assertEqual(
                    forbidden_keys & set(item.keys()),
                    set(),
                    f"Forbidden metadata keys leaked into blind_sample.jsonl: {forbidden_keys & set(item.keys())}",
                )
                if item.get("genre"):
                    genres_seen.add(str(item["genre"]))

            # Zero raw model-ID string leaks anywhere in blind_sample.jsonl
            lowered = raw_sample_text.lower()
            for mid in KNOWN_MODEL_IDS:
                self.assertNotIn(mid, lowered, f"Model ID '{mid}' leaked into blind_sample.jsonl!")

            # Stratification across genres
            self.assertGreaterEqual(len(genres_seen), 5, f"Expected stratified multi-genre blind sample, got {genres_seen}")

            # blind_key.json bijection check
            key_data = json.loads(key_path.read_text(encoding="utf-8"))
            key_map = key_data["samples"] if isinstance(key_data, dict) and "samples" in key_data else key_data
            if isinstance(key_map, list):
                key_ids = [entry["sample_id"] for entry in key_map]
                entries = key_map
            else:
                key_ids = sorted(key_map.keys())
                entries = list(key_map.values())
            self.assertEqual(sorted(key_ids), sorted(sample_ids))
            for entry in entries:
                self.assertIn("model_id", entry)

    def test_orchestrator_accepts_chat_messages_jsonl(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            slice_path = Path(td) / "chat_slice.jsonl"
            out_json = Path(td) / "chat_scorecard.json"
            with CURATED_CHAT_JSONL.open("r", encoding="utf-8") as fh:
                lines = [line for _, line in zip(range(80), fh)]
            slice_path.write_text("".join(lines), encoding="utf-8")

            proc = run_cli(
                "run_all_validators.py",
                [
                    "--input", str(slice_path),
                    "--baseline", str(GOLD_BASELINE_JSON),
                    "--out-json", str(out_json),
                    "--seed", "42",
                ],
            )
            self.assertTrue(out_json.is_file(), f"Orchestrator failed to write JSON on chat input: {proc.stderr}")
            report = json.loads(out_json.read_text(encoding="utf-8"))
            self.assertIn(report["overall_verdict"], ("PASS", "WARN", "FAIL"))
            self.assertEqual(report["layers"]["layer1"]["parse_pass_pct"], 100.0)

    def test_orchestrator_accepts_plain_text_lines(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            txt_path = Path(td) / "plain.txt"
            out_json = Path(td) / "plain_scorecard.json"
            utts = [
                t["text"]
                for r in load_curated_records()[:20]
                for t in r.get("turns", [])
            ]
            txt_path.write_text("\n".join(utts) + "\n", encoding="utf-8")

            proc = run_cli(
                "run_all_validators.py",
                [
                    "--input", str(txt_path),
                    "--baseline", str(GOLD_BASELINE_JSON),
                    "--out-json", str(out_json),
                    "--seed", "42",
                ],
            )
            self.assertTrue(out_json.is_file(), f"Orchestrator failed to write JSON on plain text: {proc.stderr}")
            report = json.loads(out_json.read_text(encoding="utf-8"))
            self.assertEqual(report["layers"]["layer1"]["parse_pass_pct"], 100.0)


# ---------------------------------------------------------------------------
# 9. Stages 7 & 8 - Blind LLM Audit Protocols & Deterministic IAA Scorer
# ---------------------------------------------------------------------------

class TestStages7And8BlindAuditProtocolsAndIAA(unittest.TestCase):
    def test_pass1_blind_audit_protocol_completeness(self) -> None:
        p1_path = VALIDATORS_DIR / "blind_audit_pass1_rubric.md"
        self.assertTrue(p1_path.is_file(), "Missing blind_audit_pass1_rubric.md")
        text = p1_path.read_text(encoding="utf-8")
        low = text.lower()

        # All 6 required criteria
        for phrase in (
            "organic naturalness",
            "multi-turn coherence",
            "evidential",
            "difrasismo",
            "register fidelity",
            "pragmatic alignment",
        ):
            self.assertIn(phrase, low, f"blind_audit_pass1_rubric.md missing criterion '{phrase}'")

        # CoT-first rule, 3 calibrated anchors (1, 3, 5), anti-verbosity, anti-self-bias
        self.assertTrue(
            "chain-of-thought" in low or "chain of thought" in low or "cot_analysis" in low,
            "Missing Chain-of-Thought-first rule in Pass 1 rubric",
        )
        for anchor in ("score 1", "score 3", "score 5"):
            self.assertIn(anchor, low, f"Missing calibrated anchor example '{anchor}' in Pass 1 rubric")
        self.assertIn("verbosity", low, "Missing anti-verbosity rule in Pass 1 rubric")
        self.assertTrue(
            "self-bias" in low or "self bias" in low or "blind" in low,
            "Missing anti-self-bias / blindness rule in Pass 1 rubric",
        )

        # Hard KEEP / REVISE / DROP thresholds & JSON output schema
        for tok in ("KEEP", "REVISE", "DROP", "sample_id", "mean_score", "verdict", "cot_analysis"):
            self.assertIn(tok, text, f"Missing '{tok}' in Pass 1 rubric")
        for ckey in CRITERION_KEYS:
            self.assertIn(ckey, text, f"Missing criterion JSON key '{ckey}' in Pass 1 rubric")

        self.assertEqual(BETA_LEAK_RE.findall(text), [])

    def test_pass2_blind_audit_and_reconciliation_protocol_completeness(self) -> None:
        p2_path = VALIDATORS_DIR / "blind_audit_pass2_reconciliation.md"
        self.assertTrue(p2_path.is_file(), "Missing blind_audit_pass2_reconciliation.md")
        text = p2_path.read_text(encoding="utf-8")
        low = text.lower()

        self.assertTrue(
            "different model family" in low or "independent" in low,
            "Pass 2 protocol must require an independent model family",
        )
        for tok in (
            "score_blind_audits.py",
            "KEEP",
            "REVISE",
            "DROP",
            "SHIP",
            "ITERATE",
            "REJECT",
            "kappa",
            "krippendorff",
        ):
            self.assertIn(tok.lower(), low, f"Pass 2 reconciliation doc missing '{tok}'")
        self.assertTrue(
            "1.0" in text and ("contradiction" in low or "keep vs drop" in low or "keep/drop" in low),
            "Pass 2 doc must specify |diff| >= 1.0 and KEEP vs DROP contradiction handling",
        )
        self.assertEqual(BETA_LEAK_RE.findall(text), [])

    def test_iaa_perfect_agreement_fixture(self) -> None:
        mod = import_validator_module("score_blind_audits")
        items = [
            ("S001", [5, 5, 5, 5, 5, 5], "KEEP"),
            ("S002", [5, 4, 5, 5, 5, 4], "KEEP"),
            ("S003", [4, 4, 5, 4, 4, 5], "KEEP"),
            ("S004", [4, 5, 4, 5, 4, 4], "KEEP"),
            ("S005", [5, 5, 4, 5, 5, 5], "KEEP"),
            ("S006", [4, 4, 4, 4, 5, 5], "KEEP"),
            ("S007", [3, 3, 4, 3, 4, 3], "REVISE"),
            ("S008", [5, 4, 5, 4, 5, 5], "KEEP"),
            ("S009", [4, 5, 5, 4, 5, 4], "KEEP"),
            ("S010", [5, 5, 5, 4, 5, 5], "KEEP"),
        ]
        p1 = make_audit_payload("neon_p1", "gemini", 1, items)
        p2 = make_audit_payload("opus_p2", "claude", 2, items)

        res = mod.reconcile_blind_audits(p1, p2)
        self.assertEqual(res["integrity_errors"], [])
        self.assertAlmostEqual(res["pearson_r"], 1.0, places=4)
        self.assertAlmostEqual(res["cohens_kappa"], 1.0, places=4)
        self.assertAlmostEqual(res["weighted_quadratic_kappa"], 1.0, places=4)
        self.assertAlmostEqual(res["krippendorff_alpha"], 1.0, places=4)
        self.assertAlmostEqual(res["exact_verdict_agreement_pct"], 100.0, places=4)
        self.assertEqual(res["contradictions"], [])
        self.assertEqual(res["large_disagreements"], [])
        self.assertEqual(res["final_gate"], "SHIP")

    def test_iaa_chance_agreement_fixture(self) -> None:
        mod = import_validator_module("score_blind_audits")
        # Construct exact 3x3 orthogonal verdict cross-tab (9 samples: every pair occurs once -> kappa == 0.0)
        # and exact orthogonal score cross-tab -> pearson_r == 0.0, weighted_quadratic_kappa == 0.0
        verdicts = ("KEEP", "REVISE", "DROP")
        score_map = {"KEEP": 5, "REVISE": 3, "DROP": 1}
        p1_items = []
        p2_items = []
        idx = 1
        for v1 in verdicts:
            for v2 in verdicts:
                sid = f"S{idx:03d}"
                p1_items.append((sid, [score_map[v1]] * 6, v1))
                p2_items.append((sid, [score_map[v2]] * 6, v2))
                idx += 1

        p1 = make_audit_payload("neon_p1", "gemini", 1, p1_items)
        p2 = make_audit_payload("opus_p2", "claude", 2, p2_items)

        res = mod.reconcile_blind_audits(p1, p2)
        self.assertEqual(res["integrity_errors"], [])
        self.assertAlmostEqual(res["cohens_kappa"], 0.0, delta=1e-4)
        self.assertAlmostEqual(res["pearson_r"], 0.0, delta=1e-4)
        self.assertAlmostEqual(res["weighted_quadratic_kappa"], 0.0, delta=1e-4)
        self.assertLess(abs(res["krippendorff_alpha"]), 0.10)
        self.assertEqual(len(res["contradictions"]), 2)  # (KEEP, DROP) and (DROP, KEEP)
        self.assertNotEqual(res["final_gate"], "SHIP")

    def test_iaa_exact_formulas_on_nontrivial_partial_agreement(self) -> None:
        mod = import_validator_module("score_blind_audits")
        p1_items = [
            ("S001", [5, 4, 5, 4, 5, 5], "KEEP"),
            ("S002", [4, 4, 4, 3, 4, 4], "KEEP"),
            ("S003", [3, 3, 4, 3, 3, 2], "REVISE"),
            ("S004", [2, 2, 3, 2, 2, 1], "DROP"),
            ("S005", [5, 5, 4, 5, 4, 5], "KEEP"),
            ("S006", [3, 4, 3, 3, 4, 3], "REVISE"),
            ("S007", [1, 2, 2, 1, 2, 2], "DROP"),
            ("S008", [4, 3, 4, 4, 3, 4], "REVISE"),
        ]
        p2_items = [
            ("S001", [5, 5, 4, 4, 5, 5], "KEEP"),
            ("S002", [4, 3, 4, 4, 4, 3], "REVISE"),
            ("S003", [3, 4, 3, 3, 3, 3], "REVISE"),
            ("S004", [2, 1, 2, 2, 2, 2], "DROP"),
            ("S005", [4, 5, 5, 4, 5, 5], "KEEP"),
            ("S006", [4, 4, 3, 4, 4, 4], "KEEP"),
            ("S007", [2, 2, 1, 2, 2, 1], "DROP"),
            ("S008", [3, 3, 4, 3, 4, 4], "REVISE"),
        ]

        p1 = make_audit_payload("neon_p1", "gemini", 1, p1_items)
        p2 = make_audit_payload("opus_p2", "claude", 2, p2_items)
        res = mod.reconcile_blind_audits(p1, p2)

        # Independent textbook calculation
        m1 = [round(sum(sc) / 6, 2) for _, sc, _ in p1_items]
        m2 = [round(sum(sc) / 6, 2) for _, sc, _ in p2_items]
        v1 = [v for _, _, v in p1_items]
        v2 = [v for _, _, v in p2_items]
        flat1 = [x for _, sc, _ in p1_items for x in sc]
        flat2 = [x for _, sc, _ in p2_items for x in sc]

        exp_r = ref_pearson_r(m1, m2)
        exp_k = ref_cohens_kappa(v1, v2)
        exp_qwk = ref_weighted_quadratic_kappa(flat1, flat2)
        exp_alpha = ref_krippendorff_alpha_interval([float(x) for x in flat1], [float(x) for x in flat2])

        self.assertAlmostEqual(res["pearson_r"], exp_r, delta=1e-3)
        self.assertAlmostEqual(res["cohens_kappa"], exp_k, delta=1e-3)
        self.assertAlmostEqual(res["weighted_quadratic_kappa"], exp_qwk, delta=1e-3)
        self.assertAlmostEqual(res["krippendorff_alpha"], exp_alpha, delta=1e-3)
        self.assertAlmostEqual(res["exact_verdict_agreement_pct"], 75.0, delta=1e-3)

    def test_iaa_detects_keep_vs_drop_contradictions_large_diffs_and_rejects(self) -> None:
        mod = import_validator_module("score_blind_audits")
        p1_items = [
            ("S001", [5, 5, 5, 5, 5, 5], "KEEP"),
            ("S002", [1, 1, 2, 1, 2, 1], "DROP"),
            ("S003", [2, 2, 2, 2, 2, 2], "DROP"),
            ("S004", [4, 4, 4, 4, 4, 4], "KEEP"),
        ]
        p2_items = [
            ("S001", [1, 1, 1, 1, 1, 1], "DROP"),   # KEEP vs DROP + |diff| = 4.0
            ("S002", [2, 2, 2, 2, 2, 2], "DROP"),   # agreement DROP
            ("S003", [2, 2, 2, 2, 2, 2], "DROP"),   # agreement DROP
            ("S004", [2, 3, 2, 3, 2, 3], "REVISE"), # |diff| = 1.5
        ]
        p1 = make_audit_payload("neon_p1", "gemini", 1, p1_items)
        p2 = make_audit_payload("opus_p2", "claude", 2, p2_items)

        res = mod.reconcile_blind_audits(p1, p2)
        contra_ids = {c["sample_id"] if isinstance(c, dict) else c for c in res["contradictions"]}
        large_ids = {d["sample_id"] if isinstance(d, dict) else d for d in res["large_disagreements"]}

        self.assertEqual(contra_ids, {"S001"})
        self.assertEqual(large_ids, {"S001", "S004"})
        self.assertEqual(res["final_gate"], "REJECT")

    def test_iaa_schema_and_arithmetic_integrity_catches_bad_inputs(self) -> None:
        mod = import_validator_module("score_blind_audits")
        p1 = make_audit_payload("neon_p1", "gemini", 1, [("S001", [4, 4, 4, 4, 4, 4], "KEEP")])
        p2 = make_audit_payload("opus_p2", "claude", 2, [("S001", [4, 4, 4, 4, 4, 4], "KEEP")])

        # Corrupt mean_score arithmetic and criterion score out of [1, 5]
        p1["evaluations"][0]["mean_score"] = 2.0
        p2["evaluations"][0]["scores"]["organic_naturalness"] = 6
        p2["evaluations"][0]["verdict"] = "MAYBE"

        res = mod.reconcile_blind_audits(p1, p2)
        self.assertGreaterEqual(len(res["integrity_errors"]), 3)
        self.assertEqual(res["final_gate"], "REJECT")

    def test_score_blind_audits_cli_with_key_and_reports(self) -> None:
        items = [
            ("S001", [5, 5, 5, 4, 5, 5], "KEEP"),
            ("S002", [4, 5, 4, 5, 4, 5], "KEEP"),
            ("S003", [5, 4, 5, 5, 5, 4], "KEEP"),
            ("S004", [4, 4, 5, 4, 5, 4], "KEEP"),
            ("S005", [5, 5, 4, 5, 5, 5], "KEEP"),
            ("S006", [3, 4, 3, 3, 4, 3], "REVISE"),
        ]
        p1 = make_audit_payload("neon_p1", "gemini", 1, items)
        p2 = make_audit_payload("opus_p2", "claude", 2, items)
        blind_key = {
            "samples": {
                f"S{i:03d}": {"model_id": "lora_ckpt_a" if i <= 3 else "lora_ckpt_b", "genre": "dialogue" if i % 2 else "poem"}
                for i in range(1, 7)
            }
        }

        with tempfile.TemporaryDirectory() as td:
            p1_path = Path(td) / "pass1.json"
            p2_path = Path(td) / "pass2.json"
            key_path = Path(td) / "blind_key.json"
            out_json = Path(td) / "reconciled.json"
            out_md = Path(td) / "reconciled.md"

            p1_path.write_text(json.dumps(p1, indent=2), encoding="utf-8")
            p2_path.write_text(json.dumps(p2, indent=2), encoding="utf-8")
            key_path.write_text(json.dumps(blind_key, indent=2), encoding="utf-8")

            proc = run_cli(
                "score_blind_audits.py",
                [
                    "--pass1", str(p1_path),
                    "--pass2", str(p2_path),
                    "--key", str(key_path),
                    "--out-json", str(out_json),
                    "--out-md", str(out_md),
                ],
            )
            self.assertEqual(proc.returncode, 0, f"score_blind_audits.py failed: {proc.stdout}\n{proc.stderr}")
            self.assertTrue(out_json.is_file())
            self.assertTrue(out_md.is_file())

            rep = json.loads(out_json.read_text(encoding="utf-8"))
            self.assertEqual(rep["final_gate"], "SHIP")
            self.assertIn("unblinded_summary", rep)
            md = out_md.read_text(encoding="utf-8")
            self.assertIn("SHIP", md)
            self.assertIn("lora_ckpt_a", md)


# ---------------------------------------------------------------------------
# 10. Documentation (`evaluation/README.md`)
# ---------------------------------------------------------------------------

class TestDocumentationReadme(unittest.TestCase):
    def test_readme_documents_all_files_and_all_8_stages(self) -> None:
        readme_path = VALIDATORS_DIR / "README.md"
        self.assertTrue(readme_path.is_file(), "Missing evaluation/README.md")
        text = readme_path.read_text(encoding="utf-8")
        low = text.lower()

        for fname in ALL_EXPECTED_VALIDATOR_FILES:
            if fname == "README.md":
                continue
            self.assertIn(fname, text, f"evaluation/README.md does not document '{fname}'")

        for stage_num in range(1, 9):
            self.assertTrue(
                f"stage {stage_num}" in low or f"layer {stage_num}" in low or (stage_num in (7, 8) and f"pass {stage_num - 6}" in low),
                f"evaluation/README.md missing documentation for Stage {stage_num}",
            )

        for tok in ("PASS", "WARN", "FAIL", "SHIP", "ITERATE", "REJECT", "run_all_validators.py", "score_blind_audits.py"):
            self.assertIn(tok, text, f"evaluation/README.md missing '{tok}'")

    def test_readme_has_zero_beta_leaks(self) -> None:
        readme_path = VALIDATORS_DIR / "README.md"
        self.assertTrue(readme_path.is_file())
        text = readme_path.read_text(encoding="utf-8")
        self.assertEqual(BETA_LEAK_RE.findall(text), [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
