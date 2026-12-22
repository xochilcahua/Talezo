"""Render the full Kokoro-82M phoneme and prosody audition suite."""
from pathlib import Path
import argparse
import json
import time
import numpy as np
import soundfile as sf
import torch
from huggingface_hub import hf_hub_download
from kokoro import KModel, KPipeline

from phoneme_catalog import ALL_PHONEMES, PROSODY_PROBES

LAB_DIR = Path(__file__).resolve().parent
RESULTS_DIR = LAB_DIR / "results"
AUDIO_DIR = RESULTS_DIR / "audio"
VOICES = ["af_heart", "am_michael", "ef_dora", "ff_siwis", "jf_alpha", "if_sara"]
KOKORO_REPO = "hexgrad/Kokoro-82M"
SAMPLE_RATE = 24000
SEED = 42


def acoustic_metrics(audio: np.ndarray, sr: int = SAMPLE_RATE) -> dict:
    n = len(audio)
    dur = n / float(sr)
    if n == 0:
        return {
            "duration_s": 0.0,
            "rms_db": -120.0,
            "peak": 0.0,
            "clipping_ratio": 0.0,
            "silence_ratio": 1.0,
            "is_empty": True,
        }
    peak = float(np.max(np.abs(audio)))
    rms = float(np.sqrt(np.mean(audio.astype(np.float64) ** 2)))
    rms_db = float(20.0 * np.log10(max(rms, 1e-10)))
    clipping_ratio = float(np.mean(np.abs(audio) >= 0.995))
    # Frame-level energy (20ms frames) for silence ratio
    frame_len = int(0.02 * sr)
    n_frames = max(1, n // frame_len)
    trimmed = audio[: n_frames * frame_len].reshape(n_frames, frame_len)
    frame_rms = np.sqrt(np.mean(trimmed.astype(np.float64) ** 2, axis=1))
    silence_ratio = float(np.mean(frame_rms < 0.01))
    is_empty = bool(dur < 0.15 or rms_db < -40.0 or silence_ratio > 0.92)
    return {
        "duration_s": round(dur, 4),
        "rms_db": round(rms_db, 2),
        "peak": round(peak, 4),
        "clipping_ratio": round(clipping_ratio, 5),
        "silence_ratio": round(silence_ratio, 4),
        "is_empty": is_empty,
    }


def build_jobs() -> list[dict]:
    jobs = []
    for p in ALL_PHONEMES:
        sym = p.symbol
        if p.kind == "consonant":
            frames = [
                ("CV", f"{sym}ˈɑ, {sym}ˈi, {sym}ˈu."),
                ("VCV", f"ɑ{sym}ˈɑ, i{sym}ˈi, u{sym}ˈu."),
                ("VC", f"ˈɑ{sym}, ˈi{sym}, ˈu{sym}."),
            ]
        else:
            frames = [
                ("CV", f"pˈ{sym}, tˈ{sym}, kˈ{sym}."),
                ("VCV", f"mˈ{sym}n, lˈ{sym}n, sˈ{sym}n."),
                ("ISO", f"ˈ{sym}ː, ˈ{sym}ː, ˈ{sym}ː."),
            ]
        for frame_name, text in frames:
            jobs.append(
                {
                    "category": "phoneme",
                    "symbol": sym,
                    "slug": p.slug,
                    "kind": p.kind,
                    "subgroup": p.subgroup,
                    "ipa_desc": p.ipa_desc,
                    "example": p.example,
                    "frame": frame_name,
                    "phonemes": text,
                }
            )
    for pr in PROSODY_PROBES:
        jobs.append(
            {
                "category": "prosody",
                "symbol": pr["id"],
                "slug": f"pros_{pr['id']}",
                "kind": "prosody",
                "subgroup": pr["group"],
                "ipa_desc": pr["desc"],
                "example": "",
                "frame": "PROBE",
                "phonemes": pr["phonemes"],
            }
        )
    return jobs


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--force", action="store_true", help="Re-render existing WAV files")
    args = parser.parse_args()

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    for v in VOICES:
        (AUDIO_DIR / v).mkdir(parents=True, exist_ok=True)

    torch.manual_seed(SEED)
    np.random.seed(SEED)

    print("Loading Kokoro-82M model and 6 voices (local cache)...")
    model = KModel(repo_id=KOKORO_REPO).to("cpu").eval()
    voice_packs = {}
    for v in VOICES:
        vp = hf_hub_download(repo_id=KOKORO_REPO, filename=f"voices/{v}.pt", local_files_only=True)
        voice_packs[v] = torch.load(vp, weights_only=True, map_location="cpu")

    jobs = build_jobs()
    total = len(jobs) * len(VOICES)
    print(f"Rendering {len(jobs)} prompts x {len(VOICES)} voices = {total} WAV files...")

    manifest = []
    t_start = time.time()
    done = 0
    errors = 0

    for v in VOICES:
        pack = voice_packs[v]
        v_dir = AUDIO_DIR / v
        for job in jobs:
            wav_name = f"{job['slug']}_{job['frame']}.wav"
            wav_path = v_dir / wav_name
            rel_path = f"audio/{v}/{wav_name}"
            err_msg = None

            if wav_path.exists() and not args.force:
                audio, sr = sf.read(wav_path, dtype="float32")
            else:
                try:
                    torch.manual_seed(SEED)
                    output = KPipeline.infer(model, job["phonemes"], pack, speed=1.0)
                    audio = output.audio.detach().cpu().numpy().astype(np.float32)
                    sf.write(wav_path, audio, SAMPLE_RATE, subtype="PCM_16")
                except Exception as exc:
                    audio = np.zeros(0, dtype=np.float32)
                    err_msg = str(exc)
                    errors += 1

            metrics = acoustic_metrics(audio, SAMPLE_RATE)
            entry = {
                **job,
                "voice": v,
                "wav_rel": rel_path,
                "error": err_msg,
                **metrics,
            }
            manifest.append(entry)
            done += 1
            if done % 150 == 0 or done == total:
                elapsed = time.time() - t_start
                rate = done / max(elapsed, 0.01)
                eta = (total - done) / max(rate, 0.01)
                print(f"  [{done:4d}/{total}] {100*done/total:5.1f}% | {rate:.1f} clips/s | ETA {eta:.0f}s | errors={errors}")

    manifest_path = RESULTS_DIR / "render_manifest.json"
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(
            {
                "seed": SEED,
                "sample_rate": SAMPLE_RATE,
                "voices": VOICES,
                "total_clips": len(manifest),
                "errors": errors,
                "clips": manifest,
            },
            f,
            ensure_ascii=False,
            indent=2,
        )
    print(f"Done in {time.time() - t_start:.1f}s! Manifest saved to {manifest_path}")


if __name__ == "__main__":
    main()
