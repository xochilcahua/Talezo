"""Verify Kokoro-82M (direct phoneme mode) and wav2vec2 phoneme recognizer."""
from pathlib import Path
import json
import shutil
import time
import numpy as np
import torch
from scipy.signal import resample_poly
from huggingface_hub import hf_hub_download
from kokoro import KModel, KPipeline
from transformers import AutoFeatureExtractor, Wav2Vec2ForCTC

LAB_DIR = Path(__file__).resolve().parent
VOICES = ["af_heart", "am_michael", "ef_dora", "ff_siwis", "jf_alpha", "if_sara"]
KOKORO_REPO = "hexgrad/Kokoro-82M"
ASR_REPO = "facebook/wav2vec2-lv-60-espeak-cv-ft"


def decode_ctc_greedy(ids: list[int], id_to_token: dict[int, str], pad_id: int = 0) -> list[str]:
    out = []
    prev = None
    for idx in ids:
        if idx != prev and idx != pad_id:
            tok = id_to_token.get(idx, "")
            if tok and tok not in ("<pad>", "<s>", "</s>", "<unk>", "|"):
                out.append(tok)
        prev = idx
    return out


def main() -> None:
    torch.manual_seed(42)
    np.random.seed(42)

    print("1. Downloading Kokoro-82M config, weights, and 6 voices...")
    t0 = time.time()
    cfg_path = hf_hub_download(repo_id=KOKORO_REPO, filename="config.json")
    shutil.copy2(cfg_path, LAB_DIR / "kokoro_config.json")
    with open(cfg_path, "r", encoding="utf-8") as f:
        cfg = json.load(f)
    print(f"   Saved kokoro_config.json (active vocab={len(cfg['vocab'])}, max_pos={cfg['plbert']['max_position_embeddings']})")

    model = KModel(repo_id=KOKORO_REPO).to("cpu").eval()
    voice_packs = {}
    for v in VOICES:
        vp = hf_hub_download(repo_id=KOKORO_REPO, filename=f"voices/{v}.pt")
        voice_packs[v] = torch.load(vp, weights_only=True, map_location="cpu")
        print(f"   Loaded voice {v}: shape={tuple(voice_packs[v].shape)}")
    print(f"   Kokoro ready in {time.time() - t0:.1f}s")

    print("2. Downloading wav2vec2 phoneme recognizer...")
    t1 = time.time()
    feat_extractor = AutoFeatureExtractor.from_pretrained(ASR_REPO)
    asr_model = Wav2Vec2ForCTC.from_pretrained(ASR_REPO).to("cpu").eval()
    vocab_path = hf_hub_download(repo_id=ASR_REPO, filename="vocab.json")
    shutil.copy2(vocab_path, LAB_DIR / "asr_vocab.json")
    with open(vocab_path, "r", encoding="utf-8") as f:
        asr_vocab = json.load(f)
    id_to_token = {v: k for k, v in asr_vocab.items()}
    print(f"   ASR ready in {time.time() - t1:.1f}s (vocab size={len(asr_vocab)})")

    print("3. Smoke test: rendering 'ˈpɑ ˈtɑ ˈkɑ' across all 6 voices and recognizing...")
    test_phonemes = "ˈpɑ, ˈtɑ, ˈkɑ."
    for v in VOICES:
        t2 = time.time()
        output = KPipeline.infer(model, test_phonemes, voice_packs[v], speed=1.0)
        audio_24k = output.audio.detach().cpu().numpy().astype(np.float32)
        audio_16k = resample_poly(audio_24k, 2, 3).astype(np.float32)
        inputs = feat_extractor(audio_16k, sampling_rate=16000, return_tensors="pt")
        with torch.no_grad():
            logits = asr_model(inputs.input_values).logits
        pred_ids = torch.argmax(logits, dim=-1)[0].tolist()
        pred_phones = decode_ctc_greedy(pred_ids, id_to_token, pad_id=asr_model.config.pad_token_id)
        dur = len(audio_24k) / 24000.0
        print(f"   {v:10s} | dur={dur:.2f}s | time={time.time()-t2:.2f}s | heard={' '.join(pred_phones)}")


if __name__ == "__main__":
    main()
