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
    LlamaServerClient,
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
        self.assertEqual(cfg["pacing"]["echo_window_turns"], 10)
        self.assertEqual(cfg["pacing"]["stale_window_turns"], 28)
        self.assertTrue(cfg["arbiter"]["always_boost_addressed"])
        self.assertTrue(cfg["memory"]["sanitize_diaries"])
        self.assertEqual(cfg["model"]["temperature"], 0.45)
        self.assertEqual(cfg["model"]["retry_temps"], [0.45, 0.60, 0.75, 0.85])
        self.assertEqual(cfg["model"]["max_attempts"], 4)
        self.assertEqual(cfg["model"]["max_tokens"], 120)
        self.assertTrue(cfg["model"]["talezo_v2_prompt"])
        self.assertEqual(cfg["model"]["min_p"], 0.05)
        self.assertEqual(cfg["model"]["retry_repeat_penalty"], 1.05)
        self.assertTrue(cfg["model"]["bounce_retry_temps"])
        self.assertTrue(cfg["memory"]["pin_fossil_memories"])
        self.assertTrue(cfg["model"]["roster_only_names"])
        self.assertTrue(cfg["model"]["forbid_code_literals"])
        self.assertTrue(cfg["model"]["strict_self_reference"])
        self.assertTrue(cfg["model"]["reject_typo_drift"])
        # notice_absence_s == 0 is valid (cleanly disables absence template)
        config.validate_config(config.make_config(memory__notice_absence_s=0))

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

    def test_non_masking_reject_reasons_and_veiled_start(self) -> None:
        # Combined grammar + third_person_self + veiled must NOT be masked by early return
        bad_combo = "redale; miraga glasheyeri ka."
        reasons = language.reject_reasons(bad_combo, "mira", spoken_mode=True)
        self.assertIn("grammar", reasons)
        self.assertIn("third_person_self", reasons)
        self.assertIn("veiled", reasons)

    def test_normalize_spoken_punctuation_and_spoken_compaction(self) -> None:
        # Trailing punctuation on unknown CV coinage (e.g. comma or semicolon)
        norm = language.normalize_spoken("biletiga demapa tavuloko, ka.")
        self.assertIsNone(norm)  # comma before ka is syntactically invalid, but shouldn't crash
        # Spoken-mode turns (`shi;` and `wochuko`) must survive compaction via _shift_evidential fallback
        shi_turn = "biletiga lufopipa chularoko shi; biletiga nobepa chupozako ka."
        own_mem = language.as_own_memory(shi_turn, "dema")
        self.assertIsNotNone(own_mem)
        self.assertIn("fevese;", own_mem)
        self.assertIn("chularono", own_mem)

        wochu_turn = "biletiga lufopipa gowibapa wochuko ka."
        heard_mem = language.as_heard(wochu_turn, "dema", "mira", "mira")
        self.assertIsNotNone(heard_mem)
        self.assertIn("demaga", heard_mem)
        self.assertIn("biletipa", heard_mem)

    def test_decoupled_echo_and_stale_windows(self) -> None:
        prev = "biletiga demapa gowibapa chularoko fevese; biletiga nobepa chupozako ka."
        near_echo = "biletiga demapa gowibapa chularoko fevese; biletiga nobepa chupozano ka."
        # Outside echo_recent window -> near-echo is allowed even if in long recent (exact-only) window
        reasons = language.reject_reasons(
            near_echo,
            "mira",
            recent=[prev],
            echo_recent=[],
            stale_recent=[],
            names=["mira", "dema", "nobe"],
        )
        self.assertNotIn("echo", reasons)
        # Exact match in recent still rejected
        exact_reasons = language.reject_reasons(
            prev,
            "mira",
            recent=[prev],
            echo_recent=[],
            stale_recent=[],
            names=["mira", "dema", "nobe"],
        )
        self.assertIn("echo", exact_reasons)

    def test_echo_gate_over_80_percent(self) -> None:
        prev = "biletiga demapa gowibapa chularoko fevese; biletiga nobepa chupozako ka."
        near_echo = "biletiga demapa gowibapa chularoko fevese; biletiga nobepa chupozano ka."
        different = "biletiga ruhapa laruyono ka."
        self.assertTrue(language.is_echo(near_echo, prev))
        self.assertIn("echo", language.reject_reasons(near_echo, "mira", recent=[prev], names=["mira", "dema", "nobe"]))
        self.assertFalse(language.is_echo(different, prev))

    def test_roster_only_valid_names(self) -> None:
        roster = {"mira", "dema", "nobe", "ruva", "wihe", "puhi"}
        # Case-suffixed unknown 2-syllable names rejected
        for utt in (
            "biletiga sanopa chularoko ka.",
            "yutiga demapa chularoko ka.",
            "biletiga haruni lohoshako ka.",
            "biletiga fowode chegepoko ka.",
            "hugu, biletiga demapa chularoko ka.",
            "biletiga demapa chularoko yoma.",
        ):
            reasons = language.reject_reasons(utt, "mira", valid_names=roster)
            self.assertIn("unknown_name", reasons, f"Expected unknown_name for {utt!r}")

        # Roster names + lexicon/closed-class words ending in ga/pa/ni/de or particles must NOT false-positive
        for ok_utt in (
            "biletiga demapa chularoko ka.",
            "biletiga nobeni lohoshako da.",
            "biletiga ruvapa chupozako ma.",
            "biletiga wihepa gowibapa dishega demaga chularoko; fusheluko ka.",
            "muhoga biletiga puhipa chularoko wa.",
            "shinopa.",
        ):
            reasons = language.reject_reasons(ok_utt, "mira", valid_names=roster)
            self.assertNotIn("unknown_name", reasons, f"Unexpected unknown_name for {ok_utt!r}")

        # Toggle off (valid_names=None) allows non-roster 2-syllable names
        self.assertEqual(
            language.reject_reasons("biletiga sanopa chularoko ka.", "mira", valid_names=None),
            [],
        )

    def test_forbid_code_literals_in_spoken_mode(self) -> None:
        for utt in (
            "biletiga `PR-88`pa chularoko ka.",
            "biletiga `v1.0`pa chularoko ka.",
            "biletiga `AUDIT-31`pa chularoko ka.",
            "biletiga `TEST-12`pa chularoko ka.",
            "biletiga `ABC12`pa chularoko ka.",
        ):
            reasons = language.reject_reasons(utt, "mira", spoken_mode=True, forbid_code_literals=True)
            self.assertIn("code_literal", reasons)
            self.assertNotIn("no_phonemes", reasons)

        # Toggle off or non-spoken mode skips code_literal check
        alnum_utt = "biletiga `ABC12`pa chularoko ka."
        self.assertEqual(
            language.reject_reasons(alnum_utt, "mira", spoken_mode=True, forbid_code_literals=False),
            [],
        )
        self.assertNotIn(
            "code_literal",
            language.reject_reasons(alnum_utt, "mira", spoken_mode=False, forbid_code_literals=True),
        )

    def test_strict_self_reference_all_cases(self) -> None:
        for utt in (
            "puhiga demapa chularoko ka.",
            "biletiga puhipa lofiweko ka.",
            "biletiga puhini lohoshako ka.",
            "biletiga puhide chegepoko ka.",
        ):
            self.assertIn(
                "third_person_self",
                language.reject_reasons(utt, "puhi", strict_self_reference=True),
                f"Expected third_person_self for {utt!r}",
            )

        # Legacy mode (strict_self_reference=False) only blocks -ga
        self.assertIn(
            "third_person_self",
            language.reject_reasons("puhiga demapa chularoko ka.", "puhi", strict_self_reference=False),
        )
        self.assertEqual(
            language.reject_reasons("biletiga puhipa lofiweko ka.", "puhi", strict_self_reference=False),
            [],
        )

    def test_reject_typo_drift_in_normalize_spoken(self) -> None:
        # 1-edit vowel-slip typos of 3-syllable lexicon roots (6-letter and 7-letter)
        typos = (
            "biletiga hogawepa chularoko ka.",   # hogawa -> hogawe
            "biletiga demapa fuhizeko ka.",      # fuhizo -> fuhize
            "biletiga demapa laruyeno ka.",      # laruyo -> laruye
            "biletiga mekachepa chularoko ka.",  # mekachi -> mekache
        )
        for utt in typos:
            self.assertIsNone(language.normalize_spoken(utt, reject_typo_drift=True), f"Should reject typo: {utt}")
            self.assertIn(
                "grammar",
                language.reject_reasons(utt, "mira", spoken_mode=True, reject_typo_drift=True),
            )
            # Toggle off allows spoken normalization
            self.assertIsNotNone(language.normalize_spoken(utt, reject_typo_drift=False))
            self.assertEqual(
                language.reject_reasons(utt, "mira", spoken_mode=True, reject_typo_drift=False),
                [],
            )

        # Genuine multi-letter coinages (distance >= 2) still pass with reject_typo_drift=True
        for coinage in (
            "biletiga demapa tavuloko ka.",
            "biletiga demapa gowibapa wochuko ka.",
        ):
            self.assertEqual(
                language.reject_reasons(coinage, "mira", spoken_mode=True, reject_typo_drift=True),
                [],
            )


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
        # Default v2 prompt format
        state = self._make_state()
        msgs = memory.build_prompt(state, "mira", t=0.0, listener="dema")
        self.assertEqual(msgs[0]["role"], "system")
        self.assertIn("genre: dialogue, register: relaxed", msgs[0]["content"])
        user_text = msgs[1]["content"]
        self.assertIn("Speaker: mira | Listener: dema", user_text)
        self.assertIn("Context: vozufi biletiga demani sahovude chegepoko ka.", user_text)
        self.assertNotIn("Partner (", user_text)
        self.assertNotIn("miraga", user_text)
        self.assertNotIn("newcomer", user_text.lower())
        self.assertEqual(msgs[2], {"role": "assistant", "content": "mira:"})

        # Legacy v1 prompt format toggle for A/B
        v1_state = self._make_state(config.make_config(seed=11, model__talezo_v2_prompt=False))
        v1_msgs = memory.build_prompt(v1_state, "mira", t=0.0, listener="dema")
        self.assertIn("Address dema directly", v1_msgs[1]["content"])
        self.assertEqual(v1_msgs[2], {"role": "assistant", "content": ""})

    def test_talezo_v2_dialogue_so_far_and_told_separation(self) -> None:
        diaries = {"mira": [{"about": "dema", "text": "biletiga demapa chularono ka."}]}
        state = self._make_state(diaries=diaries)
        state.memory["mira"]["summary"] = [
            {"turn": 0, "own": True, "text": "biletiga demapa gowibapa laruyono ka.", "to_me": False, "with_peer": "dema"},
            {"turn": 1, "own": False, "text": "demaga gowibapa laruyoki ka.", "to_me": True, "with_peer": "dema"},
        ]
        state.apply({
            "type": "turn", "turn": 2, "sculpture": "dema", "t": 10.0, "duration": 2.0,
            "text": "biletiga gowibapa chupozako ka.", "unspoken": None, "cut_off_by": None,
            "target": "mira", "listeners": ["mira", "nobe"],
            "attempts": [{"rejections": []}],
        })
        msgs, injected = memory.build_prompt_with_memories(state, "mira", t=15.0, listener="dema")
        user_text = msgs[1]["content"]
        self.assertIn("Dialogue so far:\ndema: biletiga gowibapa chupozako ka.", user_text)
        self.assertIn("Memory: ", user_text)
        self.assertIn("Told: demaga gowibapa laruyoki ka.", user_text)
        self.assertNotIn("Partner (", user_text)
        self.assertTrue(any(m["source"] == "heard" for m in injected))

    def test_diary_sanitization_and_suppression(self) -> None:
        raw = "miraga lufopipa chularoko shiwa; miraga gowibapa laruyoko ka."
        cleaned = memory.sanitize_diary_entry("mira", "dema", raw)
        self.assertEqual(cleaned, "biletiga demapa chularono fevese; biletiga gowibapa laruyono ka.")
        self.assertTrue(language.is_strict_valid(cleaned))

        # Blank slate must suppress diary injection in v2 prompt
        cfg = config.make_config(seed=13, memory__on_stall="blank_slate")
        state = self._make_state(cfg, diaries={"mira": [{"about": "dema", "text": "biletiga demapa chularono ka."}]})
        msgs, injected = memory.build_prompt_with_memories(state, "mira", t=50.0, resume_mode="new_topic", listener="dema")
        self.assertEqual(injected, [])
        self.assertNotIn("Memory:", msgs[1]["content"])

        # new_topic caps Memory: to at most 3 entries
        many_diaries = {
            "mira": [
                {"about": peer, "text": f"biletiga {peer}pa chularono ka."}
                for peer in ("dema", "nobe", "ruva", "wihe", "puhi")
            ]
        }
        state_km = self._make_state(config.make_config(seed=14, memory__on_stall="keep_memory"), diaries=many_diaries)
        _, injected_nt = memory.build_prompt_with_memories(state_km, "mira", t=50.0, resume_mode="new_topic", listener="dema")
        self.assertLessEqual(len(injected_nt), 3)

    def test_active_listener_clamped_to_thread_start_and_addressee_boost(self) -> None:
        state = self._make_state()
        state.apply({
            "type": "turn", "turn": 0, "sculpture": "dema", "t": 1.0, "duration": 2.0,
            "text": "biletiga mirani lohoshako ka.", "unspoken": None, "cut_off_by": None,
            "target": "mira", "listeners": ["mira", "nobe"],
            "attempts": [{"rejections": []}],
        })
        self.assertEqual(arbiter.active_listener(state, "mira"), "dema")
        state.thread_start = len(state.turns)
        self.assertEqual(arbiter.active_listener(state, "mira"), "")

        # Addressee boost applies 2.0x even when ctx_weight > 0
        state.thread_start = 0
        state.reading = {"heard_count": len(state.turns), "present": list(state.present), "masses": {n: 0.16 for n in state.present}}
        _, _, info_boost = arbiter.next_speaker(state)
        self.assertEqual(info_boost["factors"]["mira"].get("addressed"), 2.0)

        state_no_boost = self._make_state(config.make_config(seed=11, arbiter__always_boost_addressed=False))
        state_no_boost.apply({
            "type": "turn", "turn": 0, "sculpture": "dema", "t": 1.0, "duration": 2.0,
            "text": "biletiga mirani lohoshako ka.", "unspoken": None, "cut_off_by": None,
            "target": "mira", "listeners": ["mira", "nobe"],
            "attempts": [{"rejections": []}],
        })
        state_no_boost.reading = {"heard_count": len(state_no_boost.turns), "present": list(state_no_boost.present), "masses": {n: 0.16 for n in state_no_boost.present}}
        _, _, info_no_boost = arbiter.next_speaker(state_no_boost)
        self.assertNotIn("addressed", info_no_boost["factors"]["mira"])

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

        # When pin_fossil_memories=False, vanished puhi is NOT permanently pinned over fresher turns
        cfg_unpinned = config.make_config(
            seed=12,
            memory__on_stall="keep_memory",
            memory__pin_fossil_memories=False,
            memory__summary_tokens=60,
            memory__recent_turns=4,
            memory__turns_after_compaction=2,
        )
        state_unpinned = self._make_state(cfg_unpinned)
        state_unpinned.apply({
            "type": "turn", "turn": 0, "sculpture": "puhi", "t": 1.0, "duration": 2.0,
            "text": "biletiga lufopipa chularoko ka.", "unspoken": None, "cut_off_by": None,
            "target": "mira", "listeners": ["mira", "dema", "nobe", "ruva", "wihe"],
            "attempts": [{"rejections": []}],
        })
        state_unpinned.apply({"type": "departure", "sculpture": "puhi", "t": 5.0})
        for idx, line in enumerate(dema_lines, start=1):
            state_unpinned.apply({
                "type": "turn", "turn": idx, "sculpture": "dema", "t": 10.0 + idx * 5.0, "duration": 2.0,
                "text": line, "unspoken": None, "cut_off_by": None,
                "target": "mira", "listeners": ["mira", "nobe", "ruva", "wihe"],
                "attempts": [{"rejections": []}],
            })
        comp_unpinned = memory.compact(state_unpinned, "mira")
        peers_unpinned = {rec["with_peer"] for rec in comp_unpinned["summary"]}
        self.assertNotIn("puhi", peers_unpinned)
        self.assertIn("dema", peers_unpinned)

    def test_notice_absence_zero_disables_absence_template(self) -> None:
        cfg = config.make_config(seed=16, memory__notice_absence_s=0)
        config.validate_config(cfg)
        state = self._make_state(cfg)
        state.apply({
            "type": "turn", "turn": 0, "sculpture": "puhi", "t": 10.0, "duration": 2.0,
            "text": "biletiga lufopipa chularoko ka.", "unspoken": None, "cut_off_by": None,
            "target": "nobe", "listeners": ["mira", "dema", "nobe"],
            "attempts": [{"rejections": []}],
        })
        mems, _ = memory.active_memory(state, "mira", t=10000.0)
        self.assertFalse(any(m["source"] == "absence" for m in mems))

    def test_notice_absence_after_1800s(self) -> None:
        state = self._make_state()
        # Even when puhi addressed someone else (target="nobe"), mira heard puhi and notices absence
        state.apply({
            "type": "turn", "turn": 0, "sculpture": "puhi", "t": 10.0, "duration": 2.0,
            "text": "biletiga lufopipa chularoko ka.", "unspoken": None, "cut_off_by": None,
            "target": "nobe", "listeners": ["mira", "dema", "nobe"],
            "attempts": [{"rejections": []}],
        })
        mems_before, _ = memory.active_memory(state, "mira", t=1000.0)
        self.assertFalse(any(m["source"] == "absence" for m in mems_before))

        mems_after, _ = memory.active_memory(state, "mira", t=1820.0)
        absence_entries = [m for m in mems_after if m["source"] == "absence"]
        self.assertEqual(len(absence_entries), 1)
        self.assertEqual(absence_entries[0]["about"], "puhi")
        self.assertTrue(language.is_strict_valid(absence_entries[0]["text"]))

        # Once mira voices the absence, recallable() suppresses it on the next turn
        state.apply({
            "type": "turn", "turn": 1, "sculpture": "mira", "t": 1825.0, "duration": 2.0,
            "text": language.ABSENCE_TEMPLATE.format("puhi"), "unspoken": None, "cut_off_by": None,
            "target": "", "listeners": ["dema", "nobe"],
            "attempts": [{"rejections": []}],
        })
        mems_suppressed, _ = memory.active_memory(state, "mira", t=1840.0)
        self.assertFalse(any(m["source"] == "absence" for m in mems_suppressed))

    def test_compact_with_peer_fallback_on_room_turn(self) -> None:
        cfg = config.make_config(seed=15, memory__recent_turns=4, memory__turns_after_compaction=2)
        state = self._make_state(cfg)
        # mira speaks to the room (target="") with listener="puhi"
        state.apply({
            "type": "turn", "turn": 0, "sculpture": "mira", "t": 1.0, "duration": 2.0,
            "text": "biletiga gowibapa chularoko ka.", "unspoken": None, "cut_off_by": None,
            "target": "", "listener": "puhi", "listeners": ["dema", "nobe", "puhi"],
            "attempts": [{"rejections": []}],
        })
        for idx in range(1, 5):
            state.apply({
                "type": "turn", "turn": idx, "sculpture": "dema", "t": 5.0 * idx, "duration": 2.0,
                "text": "biletiga sahovude chegepoko ka.", "unspoken": None, "cut_off_by": None,
                "target": "mira", "listener": "mira", "listeners": ["mira", "nobe"],
                "attempts": [{"rejections": []}],
            })
        comp = memory.compact(state, "mira")
        own_rec = next(r for r in comp["summary"] if r["own"])
        self.assertEqual(own_rec["with_peer"], "puhi")


class TestSessionRetryCutoffAndAudit(unittest.TestCase):
    def test_split_retry_temperature_ramp(self) -> None:
        # 1. Grammar failures bounce by default (0.45 -> 0.30 -> 0.65 -> 0.80) and apply retry repeat_penalty
        seen_grammar: list[float] = []
        seen_penalties: list[float | None] = []

        def grammar_responder(call: dict) -> str:
            seen_grammar.append(call["temperature"])
            seen_penalties.append((call.get("sampling") or {}).get("repeat_penalty"))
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
            self.assertEqual(seen_grammar, [0.45, 0.30, 0.65, 0.80])
            self.assertEqual(seen_penalties, [None, 1.05, 1.05, 1.05])

        # 1b. Legacy monotonic cool ramp when bounce_retry_temps=False
        seen_mono: list[float] = []

        def mono_responder(call: dict) -> str:
            seen_mono.append(call["temperature"])
            if len(seen_mono) < 4:
                return "biletiga glasheyeri ka."
            return "biletiga demapa chularoko ka."

        cfg_mono = config.make_config(duration_h=0.1, seed=101, pacing__interrupt_prob=0.0, model__bounce_retry_temps=False)
        with tempfile.TemporaryDirectory() as tmp:
            session = Session.open(
                tmp, cfg_mono, {}, MockModel(responder=mono_responder), SilentVoice(), clock=SimulatedClock()
            )
            session.prepare_next()
            session.logbook.close()
            self.assertEqual(seen_mono, [0.45, 0.35, 0.25, 0.20])

        # 2. Echo/repetition failures warm up (0.45 -> 0.60 -> 0.75 -> 0.85)
        seen_echo: list[float] = []

        def echo_responder(call: dict) -> str:
            if not seen_echo:
                seen_echo.append(-1.0)  # Turn 0 passes
                return "biletiga gowibapa chularoko kuvela; biletiga sahovude chegepoko ka."
            seen_echo.append(call["temperature"])
            if len(seen_echo) < 5:
                return "biletiga gowibapa chularoko kuvela; biletiga sahovude chegepoko ka."
            return "biletiga fehufupa laruyoko ka."

        with tempfile.TemporaryDirectory() as tmp:
            session = Session.open(
                tmp, cfg, {}, MockModel(responder=echo_responder), SilentVoice(), clock=SimulatedClock()
            )
            session.prepare_next()  # Turn 0
            ev2 = session.prepare_next()  # Turn 1 retries on echo
            session.logbook.close()
            self.assertIsNotNone(ev2)
            self.assertEqual(seen_echo[1:], [0.45, 0.60, 0.75, 0.85])

    def test_echoed_speaker_prefix_stripped_and_diary_sanitized_on_open(self) -> None:
        cfg = config.make_config(duration_h=0.1, seed=105, pacing__interrupt_prob=0.0)
        diaries = {"mira": [{"about": "dema", "text": "miraga lufopipa chularoko shiwa; miraga gowibapa laruyoko ka."}]}

        def prefix_responder(call: dict) -> str:
            speaker_prefix = call["messages"][-1]["content"]  # e.g. "mira:"
            return f"{speaker_prefix} biletiga demapa chularoko ka."

        with tempfile.TemporaryDirectory() as tmp:
            session = Session.open(
                tmp, cfg, diaries, MockModel(responder=prefix_responder), SilentVoice(), clock=SimulatedClock()
            )
            self.assertEqual(
                session.state.memory["mira"]["diary"][0]["text"],
                "biletiga demapa chularono fevese; biletiga gowibapa laruyono ka.",
            )
            ev = session.prepare_next()
            session.logbook.close()
            self.assertIsNotNone(ev)
            self.assertEqual(ev["type"], "turn")
            self.assertEqual(ev["text"], "biletiga demapa chularoko ka.")

    def test_session_wires_new_language_flags(self) -> None:
        # Verify Session._generate_turn rejects unknown name, code literal, and 1-edit typo by default
        responses = iter([
            "biletiga sanopa chularoko ka.",      # Fix A: unknown_name
            "biletiga `PR-88`pa chularoko ka.",   # Fix B: code_literal
            "biletiga hogawepa chularoko ka.",    # Fix D: typo drift
            "biletiga demapa chularoko ka.",      # Valid!
        ])
        cfg = config.make_config(duration_h=0.1, seed=107, pacing__interrupt_prob=0.0)
        with tempfile.TemporaryDirectory() as tmp:
            session = Session.open(
                tmp, cfg, {}, MockModel(responder=lambda _c: next(responses)), SilentVoice(), clock=SimulatedClock()
            )
            ev = session.prepare_next()
            session.logbook.close()
            self.assertIsNotNone(ev)
            self.assertEqual(ev["type"], "turn")
            self.assertEqual(ev["text"], "biletiga demapa chularoko ka.")
            self.assertIn("unknown_name", ev["attempts"][0]["rejections"])
            self.assertIn("code_literal", ev["attempts"][1]["rejections"])
            self.assertIn("grammar", ev["attempts"][2]["rejections"])

    def test_llama_client_slot_warning_and_case_insensitive_who_speaks(self) -> None:
        import math
        import warnings

        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            client = LlamaServerClient(port=8080, adapters=["a1", "a2", "a3"], slots=3)
            self.assertTrue(any("slots" in str(w.message) for w in caught))

        # Patch _request to verify lowercase + len >= 2 filtering in who_speaks
        client._apply_template = lambda msgs, timeout_s: "prompt"  # type: ignore[method-assign]
        client._request = lambda method, path, body=None, timeout_s=10.0: {  # type: ignore[method-assign]
            "completion_probabilities": [{
                "top_logprobs": [
                    {"token": " Mira", "logprob": math.log(0.6)},
                    {"token": " m", "logprob": math.log(0.3)},  # 1-char token must be ignored
                    {"token": "DE", "logprob": math.log(0.1)},
                ]
            }]
        }
        res = client.who_speaks([], ["mira", "dema"], timeout_s=5.0)
        self.assertAlmostEqual(res["masses"]["mira"], 0.6, places=4)
        self.assertAlmostEqual(res["masses"]["dema"], 0.1, places=4)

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
