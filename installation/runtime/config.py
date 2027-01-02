"""Editable runtime configuration: defaults, validation, presets, and versioned storage."""
from __future__ import annotations

import copy
import hashlib
import json
import os
import random
import re
import time
from pathlib import Path
from typing import Any

from . import language

DEFAULT_CONFIG: dict[str, Any] = {
    "language": "talezo",
    "prompt_format": "talezo",  # "talezo" (Speaker/Listener/Context/Memory) or "room" (chat)
    "spoken_mode": True,        # Path 1 Living Spoken Talezo validator mode
    "seed": None,
    "duration_h": 6.0,
    "sculptures": [
        # initiative and agreeableness summarize each LoRA's HEXACO personality seed.
        {
            "name": "mira",
            "lora": "sculpture_01",
            "lora_strength": 1.0,
            "channel": 1,
            "voice": "ef_dora",
            "speed": 0.93,
            "initiative": 0.53,
            "agreeableness": -0.11,
            "profile": "",
            "remembers": "all",
        },
        {
            "name": "dema",
            "lora": "sculpture_02",
            "lora_strength": 1.0,
            "channel": 2,
            "voice": "em_alex",
            "speed": 1.0,
            "initiative": 0.53,
            "agreeableness": -0.03,
            "profile": "",
            "remembers": "all",
        },
        {
            "name": "nobe",
            "lora": "sculpture_03",
            "lora_strength": 1.0,
            "channel": 3,
            "voice": "em_santa",
            "speed": 0.92,
            "initiative": 0.40,
            "agreeableness": 0.43,
            "profile": "",
            "remembers": "all",
        },
        {
            "name": "ruva",
            "lora": "sculpture_04",
            "lora_strength": 1.0,
            "channel": 4,
            "voice": "af_heart",
            "speed": 1.12,
            "initiative": 0.82,
            "agreeableness": 0.48,
            "profile": "",
            "remembers": "all",
        },
        {
            "name": "wihe",
            "lora": "sculpture_05",
            "lora_strength": 1.0,
            "channel": 5,
            "voice": "bf_emma",
            "speed": 0.86,
            "initiative": 0.82,
            "agreeableness": -0.62,
            "profile": "",
            "remembers": "all",
        },
        {
            "name": "puhi",
            "lora": "sculpture_06",
            "lora_strength": 1.0,
            "channel": 6,
            "voice": "am_michael",
            "speed": 1.09,
            "initiative": 0.29,
            "agreeableness": 0.42,
            "profile": "",
            "remembers": "all",
        },
    ],
    "disappearance": {
        "growth": 1.5,
        "solo_min_m": 15,
        "solo_mode_m": 25,
        "solo_max_m": 35,
    },
    "pacing": {
        "lead_time_s": 45.0,
        "pause_s": 1.2,
        "solitude_exponent": 2.2,
        "dispersion": 0.5,
        "pause_max_s": 180.0,
        "interrupt_prob": 0.06,
        "novelty_threshold": 0.6,
        "no_repeat_turns": 160,
        "echo_window_turns": 10,
        "stale_window_turns": 28,
    },
    "arbiter": {
        "context_weight": 0.5,
        "relation_weight": 0.5,
        "reading_mode": "dialogue",  # "dialogue" (words) or "events" (who spoke to whom)
        "min_confidence": 0.0,
        "always_boost_addressed": True,
    },
    "memory": {
        "recent_turns": 8,
        "turns_after_compaction": 5,
        "summary_tokens": 400,
        "notice_silence_s": 120,
        "notice_absence_s": 1800,  # Gentle absence remembrance after 30 min silence
        # On stall: "keep_memory" pins the best memory of every sculpture (present or gone);
        # "blank_slate" clears visible context and memory for the restart turn.
        "on_stall": "keep_memory",
        "sanitize_diaries": True,
        "pin_fossil_memories": True,
    },
    "model": {
        "base": "Talezo-9B.Q4_K_M.gguf",
        "temperature": 0.45,
        "retry_temps": [0.45, 0.60, 0.75, 0.85],  # Ramp UP on retries instead of dropping to 0.2
        "resume_temp": 0.8,
        "max_attempts": 4,
        "max_tokens": 120,
        "timeout_s": 60,
        "talezo_v2_prompt": True,
        "min_p": 0.05,
        "retry_repeat_penalty": 1.05,
        "bounce_retry_temps": True,
        "roster_only_names": True,
        "forbid_code_literals": True,
        "strict_self_reference": True,
        "reject_typo_drift": True,
    },
}

LIMITS: dict[tuple[str, ...], tuple[float, float]] = {
    ("duration_h",): (0.01, 12.0),
    ("disappearance", "growth"): (0.0, 10.0),
    ("disappearance", "solo_min_m"): (0.0, 60.0),
    ("disappearance", "solo_mode_m"): (0.0, 60.0),
    ("disappearance", "solo_max_m"): (0.0, 60.0),
    ("pacing", "lead_time_s"): (5.0, 1800.0),
    ("pacing", "pause_s"): (0.2, 30.0),
    ("pacing", "solitude_exponent"): (0.0, 4.0),
    ("pacing", "dispersion"): (0.0, 1.5),
    ("pacing", "pause_max_s"): (1.0, 900.0),
    ("pacing", "interrupt_prob"): (0.0, 1.0),
    ("pacing", "novelty_threshold"): (0.0, 1.0),
    ("pacing", "no_repeat_turns"): (1, 1000),
    ("pacing", "echo_window_turns"): (1, 1000),
    ("pacing", "stale_window_turns"): (1, 1000),
    ("arbiter", "context_weight"): (0.0, 1.0),
    ("arbiter", "relation_weight"): (0.0, 1.0),
    ("arbiter", "min_confidence"): (0.0, 1.0),
    ("memory", "recent_turns"): (4, 60),
    ("memory", "turns_after_compaction"): (2, 59),
    ("memory", "summary_tokens"): (0, 2000),
    ("memory", "notice_silence_s"): (1, 3600),
    ("memory", "notice_absence_s"): (0, 36000),
    ("model", "temperature"): (0.0, 1.5),
    ("model", "resume_temp"): (0.0, 1.5),
    ("model", "max_attempts"): (1, 8),
    ("model", "max_tokens"): (16, 400),
    ("model", "timeout_s"): (2, 600),
    ("model", "min_p"): (0.0, 1.0),
    ("model", "retry_repeat_penalty"): (1.0, 2.0),
}

OPTIONS: dict[tuple[str, ...], tuple[Any, ...]] = {
    ("language",): ("talezo",),
    ("prompt_format",): ("talezo", "room"),
    ("spoken_mode",): (True, False),
    ("arbiter", "reading_mode"): ("dialogue", "events"),
    ("arbiter", "always_boost_addressed"): (True, False),
    ("memory", "on_stall"): ("keep_memory", "blank_slate"),
    ("memory", "sanitize_diaries"): (True, False),
    ("memory", "pin_fossil_memories"): (True, False),
    ("model", "talezo_v2_prompt"): (True, False),
    ("model", "bounce_retry_temps"): (True, False),
    ("model", "roster_only_names"): (True, False),
    ("model", "forbid_code_literals"): (True, False),
    ("model", "strict_self_reference"): (True, False),
    ("model", "reject_typo_drift"): (True, False),
}


def config_hash(obj: Any) -> str:
    """Deterministic SHA-256 hex digest of a JSON-serializable object."""
    payload = json.dumps(obj, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def make_config(**overrides: Any) -> dict[str, Any]:
    """Return a deep copy of DEFAULT_CONFIG with dotted/double-underscore overrides applied."""
    cfg = copy.deepcopy(DEFAULT_CONFIG)
    for key, value in overrides.items():
        parts = key.split("__")
        target = cfg
        for parent in parts[:-1]:
            target = target[parent]
        target[parts[-1]] = value
    return cfg


def presets() -> dict[str, dict[str, Any]]:
    """Named starting configurations for exhibitions, rehearsals, and experiments."""
    return {
        "Exhibition: six voices, six hours": make_config(),
        "Rehearsal: six voices, twenty minutes": make_config(duration_h=0.33),
        "Pilot: four voices, one hour": make_config(
            duration_h=1.0,
            sculptures=copy.deepcopy(DEFAULT_CONFIG["sculptures"][:4]),
        ),
        "Experiment: strict v1.0 validator": make_config(spoken_mode=False),
        "Experiment: restless room, more interruptions": make_config(
            duration_h=1.0,
            pacing__interrupt_prob=0.25,
            pacing__pause_s=0.7,
        ),
        "Experiment: rules-only arbiter": make_config(
            duration_h=1.0,
            arbiter__context_weight=0.0,
        ),
        "Experiment: events-based arbiter": make_config(
            arbiter__reading_mode="events",
            arbiter__min_confidence=0.4,
        ),
    }


def new_sculpture(sculptures: list[dict[str, Any]], seed: int = 0) -> dict[str, Any]:
    """Generate a new Talezo-named sculpture deterministically from existing list and seed."""
    existing_names = [s["name"] for s in sculptures]
    rng = random.Random(config_hash([seed, existing_names]))
    consonants = "bcdfghklmnprstvwyz"
    while True:
        name = "".join(
            rng.choice(consonants).replace("c", "ch") + rng.choice("aeiou")
            for _ in range(2)
        )
        if (
            name not in existing_names
            and language.validator.is_valid_name(name, language.LEXICON)
            and name not in language.LEXICON
        ):
            break
    template = DEFAULT_CONFIG["sculptures"][len(sculptures) % 6]
    used_channels = {s["channel"] for s in sculptures}
    lora = template["lora"] if any(s["lora"] for s in sculptures) else ""
    return {
        **copy.deepcopy(template),
        "name": name,
        "lora": lora,
        "channel": next((c for c in range(1, 33) if c not in used_channels), 1),
        "profile": "",
        "speed": round(rng.uniform(0.86, 1.12), 2),
        "initiative": round(rng.uniform(0.2, 0.9), 2),
        "agreeableness": round(rng.uniform(-0.7, 0.7), 2),
    }


def complete_config(config: dict[str, Any]) -> dict[str, Any]:
    """Fill missing keys from DEFAULT_CONFIG so older saved configs remain forward-compatible."""
    completed: dict[str, Any] = {}
    for key, default_val in copy.deepcopy(DEFAULT_CONFIG).items():
        if isinstance(default_val, dict):
            completed[key] = {**default_val, **config.get(key, {})}
        else:
            completed[key] = config.get(key, default_val)
    if "retry_temps" not in config.get("model", {}):
        base_t = completed["model"]["temperature"]
        completed["model"]["retry_temps"] = [
            round(min(1.5, base_t + 0.15 * i), 2)
            for i in range(completed["model"]["max_attempts"])
        ]
    completed["sculptures"] = [
        {"lora_strength": 1.0, "profile": "", "remembers": "all", **fig}
        for fig in completed["sculptures"]
    ]
    return completed


def validate_config(config: dict[str, Any]) -> dict[str, Any]:
    """Validate configuration structure, bounds, and Talezo sculpture names."""
    def require(condition: bool, message: str) -> None:
        if not condition:
            raise ValueError(message)

    require(
        isinstance(config, dict) and set(config) == set(DEFAULT_CONFIG),
        "Configuration has missing or unknown top-level keys",
    )
    for path, (low, high) in LIMITS.items():
        val: Any = config
        for key in path:
            require(isinstance(val, dict) and key in val, f"Missing {'.'.join(path)}")
            val = val[key]
        require(
            type(val) in (int, float) and low <= val <= high,
            f"{'.'.join(path)} must be between {low} and {high}",
        )
    for section in ("disappearance", "pacing", "arbiter", "memory", "model"):
        require(
            set(config[section]) == set(DEFAULT_CONFIG[section]),
            f"Unknown or missing keys in {section}",
        )
    for path, allowed in OPTIONS.items():
        val = config[path[0]] if len(path) == 1 else config[path[0]][path[1]]
        require(val in allowed, f"{'.'.join(path)} must be one of: {allowed}")
    require(
        isinstance(config["model"]["base"], str)
        and bool(re.fullmatch(r"[\w./:-]+", config["model"]["base"])),
        "model.base must be a valid model filename or repo identifier",
    )
    retry_temps = config["model"]["retry_temps"]
    require(
        isinstance(retry_temps, list)
        and len(retry_temps) >= 1
        and all(type(t) in (int, float) and 0.0 <= t <= 1.5 for t in retry_temps),
        "model.retry_temps must be a non-empty list of temperatures in [0.0, 1.5]",
    )
    for section, key in (
        ("model", "max_attempts"),
        ("pacing", "no_repeat_turns"),
        ("pacing", "echo_window_turns"),
        ("pacing", "stale_window_turns"),
    ):
        require(type(config[section][key]) is int, f"{section}.{key} must be an integer")
    require(config["seed"] is None or type(config["seed"]) is int, "seed must be an int or None")
    disp = config["disappearance"]
    require(
        disp["solo_min_m"] <= disp["solo_mode_m"] <= disp["solo_max_m"],
        "disappearance.solo_mode_m must lie between solo_min_m and solo_max_m",
    )
    require(
        config["memory"]["turns_after_compaction"] < config["memory"]["recent_turns"],
        "memory.turns_after_compaction must be less than memory.recent_turns",
    )
    sculptures = config["sculptures"]
    require(
        isinstance(sculptures, list) and 2 <= len(sculptures) <= 32,
        "Between 2 and 32 sculptures are required",
    )
    expected_fig_keys = set(DEFAULT_CONFIG["sculptures"][0])
    for fig in sculptures:
        require(isinstance(fig, dict) and set(fig) == expected_fig_keys, "Incomplete sculpture entry")
        require(
            isinstance(fig["name"], str)
            and language.validator.is_valid_name(fig["name"], language.LEXICON),
            f"'{fig['name']}' is not a valid Talezo name",
        )
        require(type(fig["channel"]) is int and 1 <= fig["channel"] <= 32, "channel must be 1..32")
        require(
            all(type(fig[k]) in (int, float) for k in ("lora_strength", "speed", "initiative", "agreeableness"))
            and 0.0 <= fig["lora_strength"] <= 2.0
            and 0.6 <= fig["speed"] <= 1.4
            and 0.0 <= fig["initiative"] <= 1.0
            and -1.0 <= fig["agreeableness"] <= 1.0,
            f"Voice or temperament parameter out of range for {fig['name']}",
        )
        require(
            all(isinstance(fig[k], str) for k in ("lora", "voice", "profile")) and bool(fig["voice"]),
            f"Missing voice for {fig['name']}",
        )
        require(len(fig["profile"]) <= 2000, f"Profile too long for {fig['name']}")
        require(fig["remembers"] in ("all", "addressed", "none"), "remembers must be all, addressed, or none")
    require(
        len({fig["name"] for fig in sculptures}) == len(sculptures),
        "Two sculptures cannot share the same name",
    )
    return config


class ConfigStore:
    """Content-addressed versioned config store; edits never mutate a running session."""

    def __init__(self, root: str | Path):
        self.folder = Path(root) / "config"
        self.folder.mkdir(parents=True, exist_ok=True)
        self.current_file = self.folder / "current"

    def read(self, version: str | None = None) -> dict[str, Any]:
        version = version or (self.current_file.read_text().strip() if self.current_file.exists() else None)
        if version is None:
            return copy.deepcopy(DEFAULT_CONFIG)
        if version not in self.versions():
            raise ValueError(f"Configuration version does not exist: {version}")
        cfg = json.loads((self.folder / f"{version}.json").read_text(encoding="utf-8"))
        if config_hash(cfg) != version:
            raise ValueError(f"Saved configuration is corrupted: {version}")
        return validate_config(complete_config(cfg))

    def save(self, config: dict[str, Any]) -> str:
        version = config_hash(validate_config(config))
        payload = json.dumps(config, ensure_ascii=False, indent=2)
        for dest, text in ((self.folder / f"{version}.json", payload), (self.current_file, version)):
            tmp = dest.with_name(dest.name + ".tmp")
            tmp.write_text(text, encoding="utf-8")
            os.replace(tmp, dest)
        return version

    def timestamps(self) -> dict[str, str]:
        return {
            path.stem: time.strftime("%Y-%m-%d %H:%M", time.localtime(path.stat().st_mtime))
            for path in self.folder.glob("*.json")
        }

    def versions(self) -> list[str]:
        files = sorted(self.folder.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True)
        return [path.stem for path in files]
