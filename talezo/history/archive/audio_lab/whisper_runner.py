"""Unified ASR runner for mlx-whisper (3 sizes, 6 forced languages, primed/unprimed) + wav2vec2 control."""
from pathlib import Path
import json
import os
import time
import numpy as np
import torch
import mlx_whisper
from transformers import AutoFeatureExtractor, Wav2Vec2ForCTC

from g2p_mapper import ipa_to_25, transcript_to_25

# Optional low-power controls via environment variables:
#   EVAL_CPU_THREADS=4   -> cap PyTorch CPU threads (default: 4)
#   EVAL_THROTTLE_MS=100 -> sleep N ms after each Whisper GPU call to cap average wattage
_CPU_THREADS = int(os.environ.get("EVAL_CPU_THREADS", "4"))
if _CPU_THREADS > 0:
    torch.set_num_threads(_CPU_THREADS)
_THROTTLE_S = float(os.environ.get("EVAL_THROTTLE_MS", "0")) / 1000.0

WHISPER_REPOS = {
    "tiny": "mlx-community/whisper-tiny",
    "small": "mlx-community/whisper-small-mlx",
    "large-v3-turbo": "mlx-community/whisper-large-v3-turbo",
}

RECEIVER_LANGS = ["en", "es", "fr", "it", "ja", "zh"]
ASR_REPO = "facebook/wav2vec2-lv-60-espeak-cv-ft"


class Wav2Vec2Control:
    """Language-neutral phoneme recognizer control."""

    def __init__(self, asr_vocab_path: Path):
        self.fe = AutoFeatureExtractor.from_pretrained(ASR_REPO, local_files_only=True)
        self.model = Wav2Vec2ForCTC.from_pretrained(ASR_REPO, local_files_only=True).to("cpu").eval()
        with open(asr_vocab_path, "r", encoding="utf-8") as f:
            vocab = json.load(f)
        self.id_to_token = {v: k for k, v in vocab.items()}
        self.pad_id = self.model.config.pad_token_id

    def transcribe_to_25(self, audio_16k: np.ndarray) -> tuple[str, list[str]]:
        if len(audio_16k) == 0:
            return "", []
        inputs = self.fe(audio_16k, sampling_rate=16000, return_tensors="pt")
        with torch.no_grad():
            logits = self.model(inputs.input_values).logits
        ids = torch.argmax(logits, dim=-1)[0].tolist()
        raw = []
        prev = None
        for idx in ids:
            if idx != prev and idx != self.pad_id:
                tok = self.id_to_token.get(idx, "")
                if tok and tok not in ("<pad>", "<s>", "</s>", "<unk>", "|"):
                    raw.append(tok)
            prev = idx
        raw_str = " ".join(raw)
        return raw_str, ipa_to_25(raw_str)


def transcribe_whisper(
    audio_16k: np.ndarray,
    size: str,
    lang: str,
    initial_prompt: str | None = None,
) -> tuple[str, list[str]]:
    """Run mlx-whisper forced to `lang` and map transcript via receiver G2P into 25-phoneme space."""
    repo = WHISPER_REPOS[size]
    kwargs = {
        "path_or_hf_repo": repo,
        "language": lang,
        "task": "transcribe",
        "temperature": 0.0,
        "condition_on_previous_text": False,
        "verbose": None,
    }
    if initial_prompt:
        kwargs["initial_prompt"] = initial_prompt
    res = mlx_whisper.transcribe(audio_16k, **kwargs)
    if _THROTTLE_S > 0:
        time.sleep(_THROTTLE_S)
    text = (res.get("text") or "").strip()
    return text, transcript_to_25(text, lang)
