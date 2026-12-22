"""E9: Parallel LLM tokenizer probe on Qwen3-8B (Bonsai) and newest Gemma (Gemma 4 / 3)."""
from pathlib import Path
import json
import pandas as pd
from transformers import AutoTokenizer

LAB_DIR = Path(__file__).resolve().parent.parent
E2_DIR = LAB_DIR / "eval_results" / "e2"
E9_DIR = LAB_DIR / "eval_results" / "e9"

# Two candidate ASCII romanizations for the 25-phoneme inventory (D09):
# 1. Digraph-familiar: ʧ->ch, ʃ->sh, ŋ->ng, ɡ->g, j->y
MAP_DIGRAPH = {"ʧ": "ch", "ʃ": "sh", "ŋ": "ng", "ɡ": "g", "j": "y"}
# 2. Strict 1-char-per-phoneme ASCII: ʧ->c, ʃ->x, ŋ->q, ɡ->g, j->y
MAP_1CHAR = {"ʧ": "c", "ʃ": "x", "ŋ": "q", "ɡ": "g", "j": "y"}


def romanize_syll(syll: str, mapping: dict[str, str]) -> str:
    return "".join(mapping.get(ch, ch) for ch in syll)


def load_tokenizers() -> dict[str, tuple[str, AutoTokenizer]]:
    toks = {}
    # 1. Qwen3-8B (shared identically by PrismML 1-bit & Ternary Bonsai)
    for repo in ["Qwen/Qwen3-8B", "Qwen/Qwen2.5-7B"]:
        try:
            toks["qwen3_bonsai"] = (repo, AutoTokenizer.from_pretrained(repo))
            print(f"Loaded Qwen3/Bonsai tokenizer: {repo}")
            break
        except Exception as e:
            print(f"Could not load {repo}: {e}")

    # 2. Newest Gemma on Hugging Face (Gemma 4 -> ungated mirror -> Gemma 3 fallback)
    for repo in [
        "google/gemma-4-E4B-it",
        "unsloth/gemma-4-E4B-it",
        "mlx-community/gemma-4-e4b-it-4bit",
        "unsloth/gemma-3-4b-it",
        "google/gemma-3-4b-it",
    ]:
        try:
            toks["gemma_newest"] = (repo, AutoTokenizer.from_pretrained(repo))
            print(f"Loaded newest Gemma tokenizer: {repo}")
            break
        except Exception as e:
            print(f"Could not load {repo}: {e}")
    return toks


def probe_scheme(tok: AutoTokenizer, words_sylls: list[list[str]], mapping: dict[str, str], mode: str, delim: str = ", ") -> dict:
    """Measure tokens/syllable, tokens/word, and % single-syllable = single-token."""
    total_sylls = sum(len(w) for w in words_sylls)
    total_words = len(words_sylls)

    # Single-syllable -> single-token rate
    unique_sylls = sorted({romanize_syll(s, mapping) for w in words_sylls for s in w})
    single_tok_hits = sum(1 for s in unique_sylls if len(tok.encode(" " + s, add_special_tokens=False)) == 1)
    single_syll_pct = 100.0 * single_tok_hits / max(len(unique_sylls), 1)

    # Render lexicon in 4-word phrases to measure realistic running text tokenization
    rendered_words = []
    for w in words_sylls:
        rs = [romanize_syll(s, mapping) for s in w]
        if mode == "bare":
            rendered_words.append("".join(rs))
        elif mode == "hyphen":
            rendered_words.append("-".join(rs))
        else:
            rendered_words.append("".join(rs))

    if mode == "phrased":
        chunks = [delim.join(rendered_words[i : i + 4]) + "." for i in range(0, len(rendered_words), 4)]
        text = " ".join(chunks)
    else:
        text = " ".join(rendered_words)

    n_tokens = len(tok.encode(text, add_special_tokens=False))
    return {
        "n_words": total_words,
        "n_sylls": total_sylls,
        "total_tokens": n_tokens,
        "tokens_per_word": round(n_tokens / max(total_words, 1), 3),
        "tokens_per_syll": round(n_tokens / max(total_sylls, 1), 3),
        "pct_single_syll_1tok": round(single_syll_pct, 1),
    }


def main() -> None:
    E9_DIR.mkdir(parents=True, exist_ok=True)
    lex_path = E2_DIR / "winner_lexicon_500.json"
    with open(lex_path, "r", encoding="utf-8") as f:
        lex_data = json.load(f)
    words_sylls = lex_data["words_syllables"]

    toks = load_tokenizers()
    rows = []
    for family, (repo, tok) in toks.items():
        for orth_name, mapping in [("digraph_ch_sh_ng", MAP_DIGRAPH), ("one_char_c_x_q", MAP_1CHAR)]:
            for mode in ["bare", "hyphen", "phrased"]:
                metrics = probe_scheme(tok, words_sylls, mapping, mode)
                rows.append({"model_family": family, "repo": repo, "orthography": orth_name, "format": mode, **metrics})

    df = pd.DataFrame(rows)
    df.to_csv(E9_DIR / "e9_tokenizer_probe.csv", index=False)
    print("\n=== E9 TOKENIZER PROBE ===")
    print(df.to_string(index=False))


if __name__ == "__main__":
    main()
