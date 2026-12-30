"""Comprehensive pure-Python stdlib unittest suite for Talking Sculptures core runtime (no GPU required)."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

# Allow running directly via `python3 installation/runtime/test_runtime.py` from any cwd
_REPO_ROOT = Path(__file__).resolve().parent.parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from installation.runtime import (
    DEFAULT_CONFIG,
    ConfigStore,
    HardwareProfiler,
    Logbook,
    MockModel,
    Session,
    SessionState,
    SilentVoice,
    SimulatedClock,
    arbiter,
    archive,
    audit_logbook,
    config,
    language,
    memory,
)


class TestConfig(unittest.TestCase):
    def test_defaults_and_validation(self) -> None:
        cfg = config.make_config()
        config.validate_config(cfg)
        self.assertEqual(cfg["prompt_format"], "talezo")
        self.assertTrue(cfg["spoken_mode"])
        self.assertEqual(cfg["memory"]["on_stall"], "keep_memory")
        self.assertEqual(cfg["memory"]["notice_absence_s"], 1800)
        self.assertEqual(cfg["disappearance"], {"growth": 1.5, "solo_min_m": 15, "solo_mode_m": 25, "solo_max_m": 35})
        self.assertEqual(cfg["pacing"]["lead_time_s"], 45.0)
        self.assertEqual(cfg["pacing"]["pause_s"], 1.2)
        self.assertEqual(cfg["pacing"]["solitude_exponent"], 2.2)
        self.assertEqual(cfg["pacing"]["pause_max_s"], 180.0)
        self.assertEqual(cfg["pacing"]["interrupt_prob"], 0.06)
        self.assertEqual(cfg["pacing"]["no_repeat_turns"], 160)
        self.assertEqual(cfg["model"]["temperature"], 0.45)
        self.assertEqual(cfg["model"]["retry_temps"], [0.45, 0.60, 0.75, 0.85])
        self.assertEqual(cfg["model"]["max_attempts"], 4)
        self.assertEqual(cfg["model"]["max_tokens"], 120)

    def test_config_store_roundtrip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = ConfigStore(tmp)
            cfg = config.make_config(duration_h=2.0, seed=7)
            ver = store.save(cfg)
            loaded = store.read(ver)
            self.assertEqual(loaded["duration_h"], 2.0)
            self.assertEqual(loaded["seed"], 7)


class TestLanguageFixes(unittest.TestCase):
    def test_multi_sentence_turns_pass(self) -> None:
        two_sents = "biletiga demapa chularoko ka. biletiga nobepa chupozako ka."
        parts = language.split_sentences(two_sents)
        self.assertEqual(len(parts), 2)
        self.assertTrue(language.is_strict_valid(two_sents))
        self.assertEqual(language.reject_reasons(two_sents, "mira", spoken_mode=True), [])

        bad_second = "biletiga demapa chularoko ka. biletiga glasheyeri ka."
        self.assertFalse(language.is_strict_valid(bad_second))
        self.assertIn("grammar", language.reject_reasons(bad_second, "mira", spoken_mode=True))

    def test_spoken_mode_accepts_shi_linker_and_wochu_and_legal_cv(self) -> None:
        # 1. `shi;` mid-turn clause linker
        shi_turn = "biletiga demapa chularoko shi; biletiga nobepa chupozako ka."
        self.assertFalse(language.is_strict_valid(shi_turn))
        self.assertEqual(language.reject_reasons(shi_turn, "mira", spoken_mode=True), [])
        self.assertIn("shi;", language.detect_drift(shi_turn))
        self.assertIn("grammar", language.reject_reasons(shi_turn, "mira", spoken_mode=False))

        # 2. Attested `wochu-` coinage (`wochuko` and `wochuki`)
        wochu_ko = "biletiga demapa gowibapa wochuko fevese; biletiga demapa chularoko ka."
        wochu_ki = "biletiga lufopipa gowibapa wochuki fevese; biletiga nobepa chupozako ka."
        for utt, token in ((wochu_ko, "wochuko"), (wochu_ki, "wochuki")):
            self.assertFalse(language.is_strict_valid(utt))
            self.assertEqual(language.reject_reasons(utt, "mira", spoken_mode=True), [])
            self.assertIn(token, language.detect_drift(utt))
            # Phonemes must succeed for spoken drift tokens
            self.assertTrue(len(language.phonemes(utt)) > 0)

        # 3. Phonotactically legal CV verb coinage
        legal_cv = "biletiga demapa tavuloko ka."
        self.assertEqual(language.reject_reasons(legal_cv, "mira", spoken_mode=True), [])
        self.assertIn("tavuloko", language.detect_drift(legal_cv))

    def test_spoken_mode_still_hard_rejects_illegal_clusters_typos_3rd_person_truncated(self) -> None:
        # Illegal consonant cluster `gl` in `glasheyeri`
        illegal_cluster = "biletiga demapa glasheyeri ka."
        self.assertIn("grammar", language.reject_reasons(illegal_cluster, "mira", spoken_mode=True))

        # Dropped-vowel typo `henozpa`
        dropped_vowel = "biletiga henozpa chularoko ka."
        self.assertIn("grammar", language.reject_reasons(dropped_vowel, "mira", spoken_mode=True))

        # 3rd-person self-narration anywhere in the turn (even in sentence 2)
        self_narration = "biletiga demapa chularoko ka. miraga nobepa chupozako ka."
        self.assertIn("third_person_self", language.reject_reasons(self_narration, "mira", spoken_mode=True))

        # Truncated turn (`finish_reason != "stop"`)
        valid_utt = "biletiga demapa chularoko ka."
        self.assertIn("truncated", language.reject_reasons(valid_utt, "mira", finish_reason="length"))

    def test_echo_gate_over_80_percent(self) -> None:
        prev = "biletiga demapa gowibapa chularoko fevese; biletiga nobepa chupozako ka."
        near_echo = "biletiga demapa gowibapa chularoko fevese; biletiga nobepa chupozano ka."
        different = "biletiga ruhapa laruyono ka."
        self.assertTrue(language.is_echo(near_echo, prev))
        self.assertIn("echo", language.reject_reasons(near_echo, "mira", recent=[prev], names=["mira", "dema", "nobe"]))
        self.assertFalse(language.is_echo(different, prev))


class TestMemoryAndTurn0(unittest.TestCase):
    def _make_state(self, cfg: dict | None = None, diaries: dict | None = None) -> SessionState:
        cfg = cfg or config.make_config(seed=11)
        state = SessionState()
        state.apply({
            "type": "start",
            "config": cfg,
            "seed": 11,
            "opening_utc": 0.0,
            "departures": arbiter.schedule_departures(cfg, 11),
            "diaries": diaries or {},
        })
        return state

    def test_turn0_peer_directed_talezo_prompt(self) -> None:
        state = self._make_state()
        msgs = memory.build_prompt(state, "mira", t=0.0, listener="dema")
        self.assertEqual(msgs[0]["role"], "system")
        user_text = msgs[1]["content"]
        self.assertIn("Speaker: mira | Listener: dema", user_text)
        # 1st-person peer-directed Turn 0 context, valid Talezo, no "newcomer" hallucination
        self.assertIn("Context: vozufi biletiga demani sahovude chegepoko ka.", user_text)
        self.assertIn("Address dema directly", user_text)
        self.assertNotIn("miraga", user_text)
        self.assertNotIn("newcomer", user_text.lower())

    def test_load_peer_primers_formats(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "peer_primers.json"
            p.write_text(json.dumps({
                "mira": {"dema": "biletiga demapa chularoko ka."},
                "dema": [{"about": "mira", "text": "biletiga mirapa chupozako ka."}],
            }), encoding="utf-8")
            loaded = memory.load_peer_primers(p)
            self.assertEqual(loaded["mira"][0]["about"], "dema")
            self.assertEqual(loaded["dema"][0]["about"], "mira")

    def test_keep_memory_pins_vanished_sculpture_in_summary(self) -> None:
        # Tight summary budget (120 tokens = 30 words) so non-pinned memories would evict older peers
        cfg = config.make_config(
            seed=12,
            memory__on_stall="keep_memory",
            memory__summary_tokens=120,
            memory__recent_turns=4,
            memory__turns_after_compaction=2,
        )
        state = self._make_state(cfg)
        # Turn 0: puhi speaks to mira, then puhi vanishes!
        state.apply({
            "type": "turn", "turn": 0, "sculpture": "puhi", "t": 1.0, "duration": 2.0,
            "text": "biletiga lufopipa chularoko ka.", "unspoken": None, "cut_off_by": None,
            "target": "mira", "listeners": ["mira", "dema", "nobe", "ruva", "wihe"],
            "attempts": [{"rejections": []}],
        })
        state.apply({"type": "departure", "sculpture": "puhi", "t": 5.0})

        # Now dema speaks 6 different turns to flood the summary budget
        dema_lines = [
            "biletiga demapa gowibapa laruyoko ka.",
            "biletiga sahovude chegepoko ka.",
            "biletiga nobepa chularoko ka.",
            "biletiga ruvapa chupozako ka.",
            "biletiga wihepa fusheluko ka.",
            "biletiga renoyupa laruyoko ka.",
        ]
        for idx, line in enumerate(dema_lines, start=1):
            state.apply({
                "type": "turn", "turn": idx, "sculpture": "dema", "t": 10.0 + idx * 5.0, "duration": 2.0,
                "text": line, "unspoken": None, "cut_off_by": None,
                "target": "mira", "listeners": ["mira", "nobe", "ruva", "wihe"],
                "attempts": [{"rejections": []}],
            })

        comp = memory.compact(state, "mira")
        peers_kept = {rec["with_peer"] for rec in comp["summary"]}
        # Even though puhi departed early and dema flooded turns, puhi's memory is pinned!
        self.assertIn("puhi", peers_kept)
        self.assertIn("dema", peers_kept)

    def test_notice_absence_after_1800s(self) -> None:
        state = self._make_state()
        state.apply({
            "type": "turn", "turn": 0, "sculpture": "puhi", "t": 10.0, "duration": 2.0,
            "text": "biletiga lufopipa chularoko ka.", "unspoken": None, "cut_off_by": None,
            "target": "mira", "listeners": ["mira", "dema"],
            "attempts": [{"rejections": []}],
        })
        mems_before, _ = memory.active_memory(state, "mira", t=1000.0)
        self.assertFalse(any(m["source"] == "absence" for m in mems_before))

        mems_after, _ = memory.active_memory(state, "mira", t=1820.0)
        absence_entries = [m for m in mems_after if m["source"] == "absence"]
        self.assertEqual(len(absence_entries), 1)
        self.assertEqual(absence_entries[0]["about"], "puhi")
        self.assertTrue(language.is_strict_valid(absence_entries[0]["text"]))


class TestSessionRetryCutoffAndAudit(unittest.TestCase):
    def test_split_retry_temperature_ramp(self) -> None:
        # 1. Grammar failures cool down (0.45 -> 0.35 -> 0.25 -> 0.20)
        seen_grammar: list[float] = []

        def grammar_responder(call: dict) -> str:
            seen_grammar.append(call["temperature"])
            if len(seen_grammar) < 4:
                return "biletiga glasheyeri ka."
            return "biletiga demapa chularoko ka."

        cfg = config.make_config(duration_h=0.1, seed=101, pacing__interrupt_prob=0.0)
        with tempfile.TemporaryDirectory() as tmp:
            session = Session.open(
                tmp, cfg, {}, MockModel(responder=grammar_responder), SilentVoice(), clock=SimulatedClock()
            )
            ev = session.prepare_next()
            session.logbook.close()
            self.assertIsNotNone(ev)
            self.assertEqual(ev["type"], "turn")
            self.assertEqual(seen_grammar, [0.45, 0.35, 0.25, 0.20])

        # 2. Echo/repetition failures warm up (0.45 -> 0.60 -> 0.75 -> 0.85)
        seen_echo: list[float] = []

        def echo_responder(call: dict) -> str:
            if not seen_echo:
                seen_echo.append(-1.0)  # Turn 0 passes
                return "biletiga demapa gowibapa chularoko kuvela; biletiga nobepa chupozako ka."
            seen_echo.append(call["temperature"])
            if len(seen_echo) < 5:
                return "biletiga demapa gowibapa chularoko kuvela; biletiga nobepa chupozako ka."
            return "biletiga ruvapa fehufupa laruyoko ka."

        with tempfile.TemporaryDirectory() as tmp:
            session = Session.open(
                tmp, cfg, {}, MockModel(responder=echo_responder), SilentVoice(), clock=SimulatedClock()
            )
            session.prepare_next()  # Turn 0
            ev2 = session.prepare_next()  # Turn 1 retries on echo
            session.logbook.close()
            self.assertIsNotNone(ev2)
            self.assertEqual(seen_echo[1:], [0.45, 0.60, 0.75, 0.85])

    def test_true_cutoff_privacy_and_audit(self) -> None:
        # Force 100% interruption probability and distinct valid 6+ word utterances
        utterances = [
            "biletiga demapa gowibapa chularoko fevese; biletiga nobepa chupozako ka.",
            "biletiga mirapa gowibapa chupozako fevese; biletiga ruvapa chularoko ka.",
            "biletiga ruvapa gowibapa fusheluko fevese; biletiga wihepa laruyoko ka.",
            "biletiga wihepa gowibapa chularoko fevese; biletiga puhipa chupozako ka.",
            "biletiga puhipa gowibapa chupozako fevese; biletiga mirapa chularoko ka.",
            "biletiga nobepa gowibapa laruyoko fevese; biletiga demapa chupozako ka.",
        ]
        cfg = config.make_config(
            duration_h=0.05,
            seed=202,
            pacing__interrupt_prob=1.0,
            pacing__lead_time_s=10.0,
        )
        with tempfile.TemporaryDirectory() as tmp:
            model = MockModel(utterances=utterances)
            session = Session.open(tmp, cfg, {}, model, SilentVoice(), clock=SimulatedClock())
            state, hw_summary = session.run_accelerated(max_turns=8)

            self.assertTrue(any(t.get("cut_off_by") for t in state.turns))
            violations, counts, _ = audit_logbook(Path(tmp) / "logbook.jsonl")
            self.assertEqual(violations, [])
            self.assertGreater(counts.get("turn", 0), 0)
            self.assertGreater(hw_summary["turns_profiled"], 0)
            self.assertIn("rtx_4060ti_16gb_fit", hw_summary)
            self.assertIsInstance(hw_summary["rtx_4060ti_16gb_fit"], bool)

    def test_logbook_tamper_detection(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "logbook.jsonl"
            lb = Logbook(path)
            lb.append("start", config=DEFAULT_CONFIG, seed=1, opening_utc=0.0, departures={}, diaries={})
            lb.append("end", t=10.0)
            lb.close()

            # Tamper with the second line
            lines = path.read_text(encoding="utf-8").splitlines()
            tampered = json.loads(lines[1])
            tampered["t"] = 999.0
            lines[1] = json.dumps(tampered)
            path.write_text("\n".join(lines) + "\n", encoding="utf-8")

            with self.assertRaises(ValueError):
                Logbook(path, read_only=True)


class TestProfilerAndArchive(unittest.TestCase):
    def test_hardware_profiler_summary_and_4060ti_fit(self) -> None:
        prof = HardwareProfiler()
        prof.record_turn(
            turn=0, speaker="mira", prompt_ms=35.0, decode_ms=400.0,
            completion_tokens=40, arbiter_ms=10.0, tts_ms=80.0,
            lead_buffer_s=42.5, vram_override_mb=(7200.0, 8100.0, 8400.0),
        )
        summary = prof.summary()
        self.assertTrue(summary["rtx_4060ti_16gb_fit"])
        self.assertEqual(summary["vram_peak_mb"], 8400.0)
        self.assertEqual(summary["avg_tokens_per_sec"], 100.0)
        self.assertEqual(summary["min_lead_buffer_s"], 42.5)

        prof.record_turn(
            turn=1, speaker="dema", prompt_ms=40.0, decode_ms=500.0,
            completion_tokens=50, arbiter_ms=12.0, tts_ms=90.0,
            lead_buffer_s=39.0, vram_override_mb=(16200.0, 16500.0, 16500.0),
        )
        self.assertFalse(prof.summary()["rtx_4060ti_16gb_fit"])

    def test_context_aware_archive_translator(self) -> None:
        captured_prompts: list[list[dict[str, str]]] = []

        def fake_translator(call: dict) -> str:
            captured_prompts.append(call["messages"])
            return "I like Demo's handle and I keep the record."

        model = MockModel(responder=fake_translator)
        window = [
            {"sculpture": "dema", "text": "biletiga mirapa chularoko ka."},
            {"sculpture": "nobe", "text": "biletiga demapa chupozako ka."},
        ]
        res = archive.translate_turn(
            model,
            "mira",
            "biletiga demapa gowibapa chularoko ka.",
            recent_window=window,
            include_spanish=False,
        )
        # Proper name restored: Demo -> Dema
        self.assertIn("Dema", res["en"])
        # Verify 6-turn rolling context + difrasismo & root glossary were included
        first_prompt_text = captured_prompts[0][1]["content"]
        self.assertIn("gowiba, hogawa", first_prompt_text)
        self.assertIn("dema: biletiga mirapa chularoko ka.", first_prompt_text)
        self.assertIn("- gowiba", first_prompt_text)
        self.assertIn("- chularo", first_prompt_text)


if __name__ == "__main__":
    unittest.main(verbosity=2)
