"""Session runner: producer/consumer lead-time buffer, crash recovery, profiler hooks, and accelerated mode."""
from __future__ import annotations

import random
import threading
import time
from pathlib import Path
from typing import Any

from . import arbiter, language, memory
from .config import config_hash, validate_config
from .logbook import Logbook, SessionState
from .model_client import NoResponseError, UnavailableError
from .profiler import HardwareProfiler

SAFETY_MARGIN_S = 2.0  # Minimum gap between finishing turn preparation and scheduled playback


class RealClock:
    simulated = False
    now = staticmethod(time.time)

    def sleep(self, seconds: float, stop_event: threading.Event) -> None:
        stop_event.wait(seconds)


class SimulatedClock:
    """Fast-forward clock for accelerated 6-hour simulations and deterministic tests."""

    simulated = True

    def __init__(self, start: float = 0.0):
        self.t = float(start)

    def now(self) -> float:
        return self.t

    def sleep(self, seconds: float, stop_event: threading.Event) -> None:
        self.t += max(0.0, seconds)


class Session:
    """Manages one Daily Run from opening through progressive disappearance to closing."""

    def __init__(
        self,
        session_dir: str | Path,
        model: Any,
        voice: Any,
        clock: Any = None,
        profiler: HardwareProfiler | None = None,
    ):
        self.session_dir = Path(session_dir)
        self.model = model
        self.voice = voice
        self.clock = clock or RealClock()
        self.profiler = profiler or HardwareProfiler()
        self.logbook = Logbook(self.session_dir / "logbook.jsonl")
        self.state = SessionState(self.logbook.events)
        self.stop_event = threading.Event()
        self._last_arbiter_ms: float = 0.0

    @classmethod
    def open(
        cls,
        session_dir: str | Path,
        config: dict[str, Any],
        diaries: dict[str, list[dict[str, str]]],
        model: Any,
        voice: Any,
        *,
        clock: Any = None,
        opening_utc: float | None = None,
        departures: dict[str, float] | None = None,
        provenance: str | None = None,
        profiler: HardwareProfiler | None = None,
    ) -> "Session":
        """Start a fresh Daily Run with personal diaries only (no cross-day episodic carryover)."""
        validate_config(config)
        session = cls(session_dir, model, voice, clock=clock, profiler=profiler)
        if session.logbook.events:
            raise ValueError("This session has already started; open it directly to resume")
        valid_names = {fig["name"] for fig in config["sculptures"]}
        spoken_mode = bool(config.get("spoken_mode", True))
        if config.get("memory", {}).get("sanitize_diaries", True):
            diaries = memory.sanitize_diaries(diaries)
        for name, entries in diaries.items():
            if name not in valid_names:
                raise ValueError(f"Unknown sculpture in diaries: {name}")
            for entry in entries:
                txt = entry.get("text", "").strip()
                if not txt:
                    raise ValueError(f"Empty diary entry for {name}")
                if not spoken_mode and not language.is_strict_valid(txt):
                    raise ValueError(f"Invalid Talezo diary entry for {name}: {txt!r}")
        seed = config["seed"] if config["seed"] is not None else random.SystemRandom().randrange(2**31)
        now = session.clock.now()
        sched = arbiter.schedule_departures(config, seed) if departures is None else departures
        session._record(
            "start",
            config=config,
            config_sha256=config_hash(config),
            seed=seed,
            diaries=diaries,
            provenance=provenance,
            departures=sched,
            model=model.identity(),
            opening_utc=opening_utc if opening_utc is not None else now + config["pacing"]["lead_time_s"],
            clock="simulated" if session.clock.simulated else "real",
        )
        return session

    def _record(self, event_type: str, **data: Any) -> dict[str, Any]:
        return self.state.apply(self.logbook.append(event_type, **data))

    def elapsed_s(self) -> float:
        """Seconds elapsed since gallery opening (negative during initial lead-time pre-buffering)."""
        return self.clock.now() - self.state.opening_utc

    def reconcile(self) -> None:
        """Close any half-completed request left behind by a power loss or crash."""
        pending = self.state.pending_request
        if pending:
            self._record(
                "failure",
                turn=pending["turn"],
                sculpture=pending["sculpture"],
                t=pending["t"],
                duration=0.0,
                reason="interrupted_by_crash",
            )

    def _read_room(self) -> None:
        state = self.state
        prompt = arbiter.reading_prompt(state)
        t0 = time.perf_counter()
        try:
            reading = self.model.who_speaks(prompt, state.present, state.config["model"]["timeout_s"])
        except (UnavailableError, NoResponseError) as err:
            reading = {"masses": None, "detail": str(err)}
        self._last_arbiter_ms = (time.perf_counter() - t0) * 1000.0
        self._record(
            "arbitration",
            turn=state.turn_index,
            heard_count=len(state.turns),
            present=list(state.present),
            prompt_sha256=config_hash(prompt),
            **reading,
        )

    def prepare_next(self) -> dict[str, Any] | None:
        """Generate or advance the next event in the session. Returns the event or None if finished."""
        state = self.state
        if state.finished:
            return None
        t = round(max(state.frontier_s + arbiter.pause_duration(state), self.elapsed_s() + SAFETY_MARGIN_S, 0.0), 3)
        upcoming = [
            (moment, name)
            for name, moment in state.departures.items()
            if name in state.present
        ] + [(state.duration_s, "")]
        next_moment, departing_name = min(upcoming)
        if next_moment <= t:
            if departing_name:
                return self._record("departure", sculpture=departing_name, t=next_moment)
            return self._record("end", t=state.duration_s)

        self._last_arbiter_ms = 0.0
        if arbiter.needs_reading(state):
            self._read_room()

        speaker, stays_silent, decision = arbiter.next_speaker(state)
        compact_target = arbiter.who_to_compact(state, speaker)
        if compact_target:
            return self._record("compaction", sculpture=compact_target, **memory.compact(state, compact_target))
        if stays_silent:
            return self._record(
                "silence",
                turn=state.turn_index,
                sculpture=speaker,
                t=t,
                duration=0.0,
                arbiter=decision,
            )
        return self._generate_turn(speaker, t, decision)

    def _retry_temperature(
        self,
        attempt_idx: int,
        resume_mode: str | None,
        prev_rejections: list[str] | None = None,
    ) -> float:
        """Smart split retry temperature: ramp UP on repetition/echo/stale, cool DOWN on grammar failures."""
        model_cfg = self.state.config["model"]
        ramp = model_cfg.get("retry_temps") or [model_cfg["temperature"]]
        if attempt_idx == 0:
            temp = float(ramp[0])
            if resume_mode == "new_topic":
                temp = max(temp, float(model_cfg.get("resume_temp", temp)))
            return round(min(1.5, temp), 2)
        prev = set(prev_rejections or ())
        cool_only = bool(prev) and prev <= {"grammar", "truncated", "too_long"}
        if cool_only:
            bounce = bool(model_cfg.get("bounce_retry_temps", True))
            cool_ramp = [0.45, 0.30, 0.65, 0.80] if bounce else [0.45, 0.35, 0.25, 0.20]
            return float(cool_ramp[min(attempt_idx, len(cool_ramp) - 1)])
        temp = float(ramp[min(attempt_idx, len(ramp) - 1)])
        return round(min(1.5, temp), 2)

    def _generate_turn(self, speaker: str, t: float, decision: dict[str, Any]) -> dict[str, Any]:
        state = self.state
        fig = next(f for f in state.config["sculptures"] if f["name"] == speaker)
        model_cfg = state.config["model"]
        spoken_mode = bool(state.config.get("spoken_mode", True))
        is_talezo_fmt = state.config["prompt_format"] == "talezo"

        resume_mode = arbiter.check_stall(state, t)
        listener = "" if resume_mode else arbiter.active_listener(state, speaker)
        if is_talezo_fmt and not listener:
            listener = arbiter.default_listener(state, speaker)

        prompt, injected_memories = memory.build_prompt_with_memories(state, speaker, t, resume_mode, listener)
        mem_sources = [
            {k: v for k, v in rec.items() if k != "text"}
            for rec in injected_memories
        ]
        base_fields = {"turn": state.turn_index, "sculpture": speaker, "t": t}
        seed = arbiter.seeded_rng(state, "model", state.turn_index).randrange(2**31)

        pacing_cfg = state.config["pacing"]
        no_repeat = pacing_cfg["no_repeat_turns"]
        echo_window = pacing_cfg.get("echo_window_turns", no_repeat)
        stale_window = pacing_cfg.get("stale_window_turns", no_repeat)
        own_recent = [tr["text"] for tr in state.turns if tr["sculpture"] == speaker][-12:]
        recent_texts = {turn["text"] for turn in state.turns[-no_repeat:]} | set(own_recent)
        echo_texts = {turn["text"] for turn in state.turns[-echo_window:]} | set(own_recent)
        stale_texts = {turn["text"] for turn in state.turns[-stale_window:]} | set(own_recent)

        self._record(
            "request",
            **base_fields,
            listener=listener,
            prompt=prompt,
            prompt_sha256=config_hash(prompt),
            seed=seed,
            arbiter=decision,
            resume_mode=resume_mode,
            memories=mem_sources,
        )

        min_p = float(model_cfg.get("min_p", language.TALEZO_SAMPLING["min_p"]))
        retry_repeat_penalty = float(model_cfg.get("retry_repeat_penalty", 1.05))
        roster_only = bool(model_cfg.get("roster_only_names", True))
        forbid_code_literals = bool(model_cfg.get("forbid_code_literals", True))
        strict_self_reference = bool(model_cfg.get("strict_self_reference", True))
        reject_typo_drift = bool(model_cfg.get("reject_typo_drift", True))
        valid_names = set(state.memory) if roster_only else None
        base_sampling = {**language.TALEZO_SAMPLING, "min_p": min_p} if is_talezo_fmt else {"min_p": min_p}
        attempts: list[dict[str, Any]] = []
        rejections: list[str] = ["no_attempt"]
        total_prompt_ms = 0.0
        total_decode_ms = 0.0
        last_completion_tokens = 0

        try:
            for attempt_idx in range(model_cfg["max_attempts"]):
                prev_rej = attempts[-1]["rejections"] if attempts else None
                temp = self._retry_temperature(attempt_idx, resume_mode, prev_rej)
                attempt_sampling = dict(base_sampling)
                if attempt_idx >= 1 and retry_repeat_penalty > 1.0:
                    attempt_sampling["repeat_penalty"] = retry_repeat_penalty
                t_call0 = time.perf_counter()
                raw = self.model.generate(
                    prompt,
                    fig["lora"],
                    temp,
                    seed + attempt_idx,
                    model_cfg["max_tokens"],
                    model_cfg["timeout_s"],
                    fig["lora_strength"],
                    attempt_sampling,
                )
                call_ms = (time.perf_counter() - t_call0) * 1000.0
                timings = raw.get("timings") or {}
                total_prompt_ms += float(timings.get("prompt_ms", 0.0))
                total_decode_ms += float(timings.get("predicted_ms", call_ms))
                usage = raw.get("usage") or {}
                last_completion_tokens = int(usage.get("completion_tokens") or max(1, len(raw["text"].split()) * 4))

                cleaned = raw["text"].strip()
                if cleaned.lower().startswith(f"{speaker.lower()}:"):
                    cleaned = cleaned[len(speaker) + 1:].lstrip()
                cleaned = cleaned.removeprefix("...").lstrip()
                raw["text"] = cleaned
                finish_reason = raw.get("finish_reason", "stop")
                rejections = language.reject_reasons(
                    cleaned,
                    speaker,
                    recent=recent_texts,
                    names=list(state.memory),
                    spoken_mode=spoken_mode,
                    finish_reason=finish_reason,
                    echo_recent=echo_texts,
                    stale_recent=stale_texts,
                    valid_names=valid_names,
                    forbid_code_literals=forbid_code_literals,
                    strict_self_reference=strict_self_reference,
                    reject_typo_drift=reject_typo_drift,
                )
                drift = (
                    language.detect_drift(cleaned, reject_typo_drift=reject_typo_drift)
                    if "grammar" not in rejections
                    else []
                )
                plausible = ("grammar" not in rejections) and language.is_plausible(cleaned)
                attempts.append({
                    **raw,
                    "temperature": temp,
                    "rejections": rejections,
                    "plausible": plausible,
                    "drift": drift,
                })
                if not rejections:
                    break
        except UnavailableError as err:
            return self._record(
                "failure", **base_fields, duration=0.0, reason="model_unavailable", detail=str(err), attempts=attempts
            )
        except NoResponseError as err:
            return self._record(
                "failure", **base_fields, duration=0.0, reason="uncertain_response", detail=str(err), attempts=attempts
            )

        if rejections:
            return self._record(
                "failure", **base_fields, duration=0.0, reason="no_valid_turn", attempts=attempts
            )

        text = attempts[-1]["text"]

        def _read_interrupt(req_prompt: list[dict[str, str]], names: list[str]) -> dict[str, float] | None:
            try:
                return self.model.who_speaks(req_prompt, names, model_cfg["timeout_s"])["masses"]
            except (UnavailableError, NoResponseError):
                return None

        cut_result = arbiter.cut_off(state, speaker, text, _read_interrupt)
        spoken_words, cut_off_by = cut_result or (None, None)

        t_tts0 = time.perf_counter()
        audio_info = self.voice.speak(
            self.session_dir / "voices" / f"{state.turn_index:06d}.wav",
            fig,
            text,
            spoken_words,
        )
        tts_ms = (time.perf_counter() - t_tts0) * 1000.0
        duration = float(audio_info.pop("duration"))

        spoken_text = text if spoken_words is None else " ".join(text.split()[:spoken_words])
        unspoken_tail = None if spoken_words is None else (" ".join(text.split()[spoken_words:]) or None)
        target = language.addressee(spoken_text, listener, set(state.memory) - {speaker})

        t = round(max(t, self.elapsed_s() + 0.2), 3)
        if t >= min(state.departures.get(speaker, state.duration_s), state.duration_s):
            return self._record(
                "failure", **base_fields, duration=0.0, reason="already_departed", attempts=attempts
            )

        lead_buffer_s = t - self.elapsed_s()
        self.profiler.record_turn(
            turn=state.turn_index,
            speaker=speaker,
            prompt_ms=total_prompt_ms,
            decode_ms=total_decode_ms,
            completion_tokens=last_completion_tokens,
            arbiter_ms=self._last_arbiter_ms,
            tts_ms=tts_ms,
            lead_buffer_s=lead_buffer_s,
        )

        return self._record(
            "turn",
            **{**base_fields, "t": t},
            duration=duration,
            text=spoken_text,
            unspoken=unspoken_tail,
            cut_off_by=cut_off_by,
            arbiter=decision,
            resume_mode=resume_mode,
            listener=listener,
            target=target,
            delivered=target in state.present,
            listeners=[n for n in state.present if n != speaker],
            audio=audio_info if audio_info.get("file") else None,
            drift=attempts[-1]["drift"],
            attempts=attempts,
        )

    def generate_loop(self, max_turns: int | None = None) -> None:
        """Producer loop: keeps turns pre-buffered `lead_time_s` ahead of playback."""
        self.reconcile()
        backoff_s = 1.0
        while not self.stop_event.is_set() and not self.state.finished:
            lead_s = self.state.config["pacing"]["lead_time_s"]
            surplus = self.state.frontier_s - self.elapsed_s() - lead_s
            if surplus > 0:
                self.clock.sleep(min(max(surplus, 0.05), 5.0), self.stop_event)
                continue
            if max_turns is not None and self.state.turn_index >= max_turns:
                return
            event = self.prepare_next()
            if event and event["type"] == "failure" and event["reason"] in ("model_unavailable", "uncertain_response"):
                self.clock.sleep(backoff_s, self.stop_event)
                backoff_s = min(30.0, backoff_s * 2.0)
            else:
                backoff_s = 1.0

    def playback_loop(self, output: Any) -> None:
        """Consumer loop: plays each buffered turn once at its scheduled wall-clock timestamp."""
        already_played = {ev["turn"] for ev in self.logbook.events if ev["type"] == "played"}
        channels = {f["name"]: f["channel"] for f in self.state.config["sculptures"]}
        idx = 0
        while not self.stop_event.is_set():
            if idx >= len(self.state.turns):
                if self.state.finished:
                    return
                self.stop_event.wait(0.05)
                continue
            turn = self.state.turns[idx]
            remaining = turn["t"] - self.elapsed_s()
            if turn["turn"] in already_played:
                idx += 1
            elif remaining < -3.0:
                self.logbook.append("skipped", turn=turn["turn"], delay_s=round(-remaining, 3))
                idx += 1
            elif remaining > 0.02:
                self.stop_event.wait(min(remaining, 0.5))
            else:
                self.logbook.append("played", turn=turn["turn"], delay_s=round(-remaining, 3))
                if turn.get("audio") and turn["audio"].get("file"):
                    output.play(self.session_dir / "voices" / turn["audio"]["file"], channels[turn["sculpture"]])
                idx += 1

    def run(self, output: Any) -> None:
        """Run producer and consumer threads concurrently until session end."""
        errors: list[Exception] = []

        def _player() -> None:
            try:
                self.playback_loop(output)
            except Exception as err:
                errors.append(err)
                self.stop_event.set()

        player_thread = threading.Thread(target=_player, name="playback")
        player_thread.start()
        try:
            self.generate_loop()
            if self.state.finished:
                player_thread.join()
        finally:
            self.stop_event.set()
            player_thread.join()
            output.close()
            self.logbook.close()
        if errors:
            raise errors[0]

    def run_accelerated(self, max_turns: int | None = None) -> tuple[SessionState, dict[str, Any]]:
        """Fast simulation mode (for Colab 6-hour runs and tests): no wall-clock sleeps or audio playback."""
        if not self.clock.simulated:
            raise RuntimeError("run_accelerated() requires a SimulatedClock")
        try:
            self.generate_loop(max_turns=max_turns)
        finally:
            self.logbook.close()
        return self.state, self.profiler.summary()
