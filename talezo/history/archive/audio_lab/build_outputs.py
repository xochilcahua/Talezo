"""Generate plots, REPORT.md, interactive listening_sheet.html, and README.md."""
from pathlib import Path
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

LAB_DIR = Path(__file__).resolve().parent
RESULTS_DIR = LAB_DIR / "results"
PLOTS_DIR = RESULTS_DIR / "plots"
VOICES = ["af_heart", "am_michael", "ef_dora", "ff_siwis", "jf_alpha", "if_sara"]


def make_plots(summary_df: pd.DataFrame, pros_df: pd.DataFrame) -> None:
    PLOTS_DIR.mkdir(parents=True, exist_ok=True)
    plt.rcParams["font.sans-serif"] = ["DejaVu Sans", "Arial Unicode MS", "Helvetica"]
    plt.rcParams["axes.unicode_minus"] = False

    # 1. Ranked horizontal bar charts for Consonants and Vowels
    tier_colors = {"Tier 1": "#2e7d32", "Tier 2": "#ef6c00", "Tier 3": "#c62828"}
    for kind, fname, figsize in [
        ("consonant", "consonants_ranked.png", (10, 14)),
        ("vowel", "vowels_ranked.png", (10, 9)),
    ]:
        sub = summary_df[summary_df["kind"] == kind].sort_values(
            by=["recoverability", "renderability"], ascending=[True, True]
        )
        fig, ax = plt.subplots(figsize=figsize)
        labels = [f"/{r.symbol}/  ({r.subgroup})" for r in sub.itertuples()]
        colors = [tier_colors[r.tier] for r in sub.itertuples()]
        y = np.arange(len(sub))
        ax.barh(y, sub["recoverability"], color=colors, alpha=0.88)
        ax.set_yticks(y)
        ax.set_yticklabels(labels, fontsize=9)
        ax.set_xlabel("Recoverability across 6 voices x 3 frames (%)")
        ax.set_title(f"Kokoro-82M {kind.title()}s — Recoverability & Tier")
        ax.set_xlim(0, 105)
        ax.axvline(60, color="#2e7d32", linestyle="--", linewidth=0.9, alpha=0.6)
        ax.axvline(28, color="#ef6c00", linestyle=":", linewidth=0.9, alpha=0.6)
        ax.grid(axis="x", alpha=0.25)
        fig.tight_layout()
        fig.savefig(PLOTS_DIR / fname, dpi=150)
        plt.close(fig)

    # 2. Prosody probe chart (duration & F0 std)
    fig, axes = plt.subplots(1, 2, figsize=(13, 6))
    p_len = pros_df[pros_df["subgroup"].isin(["length", "punctuation"])].sort_values("mean_dur_s")
    axes[0].barh(p_len["symbol"], p_len["mean_dur_s"], xerr=p_len["std_dur_s"], color="#1565c0", alpha=0.85)
    axes[0].set_xlabel("Mean Duration (s)")
    axes[0].set_title("Length & Punctuation Duration Effect")
    axes[0].grid(axis="x", alpha=0.25)

    p_pitch = pros_df[pros_df["subgroup"] == "pitch"]
    axes[1].barh(p_pitch["symbol"], p_pitch["mean_f0_slope"], color="#6a1b9a", alpha=0.85)
    axes[1].axvline(0, color="#333", linewidth=0.8)
    axes[1].set_xlabel("Mean F0 Slope (Hz/s)")
    axes[1].set_title("Pitch Arrow F0 Slope (Mean Across 6 Voices)")
    axes[1].grid(axis="x", alpha=0.25)

    fig.tight_layout()
    fig.savefig(PLOTS_DIR / "prosody_probes.png", dpi=150)
    plt.close(fig)


def build_report(summary_df: pd.DataFrame, pros_df: pd.DataFrame) -> None:
    cons = summary_df[summary_df["kind"] == "consonant"]
    vows = summary_df[summary_df["kind"] == "vowel"]

    c_t1 = cons[cons["tier"] == "Tier 1"]
    c_t2 = cons[cons["tier"] == "Tier 2"]
    c_t3 = cons[cons["tier"] == "Tier 3"]
    v_t1 = vows[vows["tier"] == "Tier 1"]
    v_t2 = vows[vows["tier"] == "Tier 2"]
    v_t3 = vows[vows["tier"] == "Tier 3"]

    def df_to_md(df: pd.DataFrame, cols: list[str]) -> str:
        if df.empty:
            return "_None._\n"
        header = "| " + " | ".join(cols) + " |\n"
        sep = "| " + " | ".join(["---"] * len(cols)) + " |\n"
        lines = [header, sep]
        for _, row in df.iterrows():
            vals = [str(row[c]) if pd.notna(row[c]) else "—" for c in cols]
            lines.append("| " + " | ".join(vals) + " |\n")
        return "".join(lines)

    cols = ["symbol", "subgroup", "ipa_desc", "renderability", "recoverability", "voices_ge_50", "top_confusions"]

    md = f"""# Kokoro-82M Audition Lab Report

- **TTS Engine:** `hexgrad/Kokoro-82M` (direct phoneme mode via `KPipeline.infer`, seed `42`, 24 kHz)
- **Voice Panel (D06):** `{", ".join(VOICES)}`
- **Phoneme Recognizer:** `facebook/wav2vec2-lv-60-espeak-cv-ft` (16 kHz resampled)
- **Critical Empirical Finding:** Kokoro's stress markers (`ˈ`, `ˌ`) **must precede the vowel** (`pˈɑ`), not the syllable onset (`ˈpɑ`). Placing `ˈ` before a consonant causes Kokoro to hallucinate spurious leading vowels.

## Inventory Summary

| Category | Tier 1 (Rock-solid) | Tier 2 (Conditional) | Tier 3 (Drop) | Total |
|---|---:|---:|---:|---:|
| **Consonants** | {len(c_t1)} | {len(c_t2)} | {len(c_t3)} | {len(cons)} |
| **Vowels** | {len(v_t1)} | {len(v_t2)} | {len(v_t3)} | {len(vows)} |

---

## Consonants — Tier 1 (Rock-solid across voices)
{df_to_md(c_t1, cols)}

## Consonants — Tier 2 (Conditional / Voice-dependent)
{df_to_md(c_t2, cols)}

## Consonants — Tier 3 (Recommended Drops)
{df_to_md(c_t3, cols)}

---

## Vowels — Tier 1 (Rock-solid across voices)
{df_to_md(v_t1, cols)}

## Vowels — Tier 2 (Conditional / Voice-dependent)
{df_to_md(v_t2, cols)}

## Vowels — Tier 3 (Recommended Drops)
{df_to_md(v_t3, cols)}

---

## Prosody, Length, Modifiers & Punctuation Probes
{df_to_md(pros_df, ["subgroup", "symbol", "ipa_desc", "mean_dur_s", "mean_silence", "mean_f0_hz", "mean_f0_slope"])}

---

## Plots
- `plots/consonants_ranked.png`
- `plots/vowels_ranked.png`
- `plots/prosody_probes.png`
"""
    (RESULTS_DIR / "REPORT.md").write_text(md, encoding="utf-8")


def build_listening_sheet(summary_df: pd.DataFrame, pros_df: pd.DataFrame) -> None:
    phoneme_records = summary_df.replace({np.nan: None}).to_dict(orient="records")
    prosody_records = pros_df.replace({np.nan: None}).to_dict(orient="records")
    payload = json.dumps(
        {"voices": VOICES, "phonemes": phoneme_records, "prosody": prosody_records},
        ensure_ascii=False,
    )

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Kokoro-82M Phoneme Audition Lab</title>
<style>
  :root {{ --bg:#121316; --card:#1b1d23; --text:#eceff4; --muted:#9aa3b2; --accent:#7aa2f7; --t1:#2e7d32; --t2:#ef6c00; --t3:#c62828; }}
  * {{ box-sizing: border-box; }}
  body {{ margin:0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; background:var(--bg); color:var(--text); line-height:1.45; }}
  header {{ position:sticky; top:0; z-index:10; background:#16181e; border-bottom:1px solid #2a2d37; padding:12px 16px; display:flex; flex-wrap:wrap; gap:10px; align-items:center; justify-content:space-between; }}
  h1 {{ font-size:1.05rem; margin:0; }}
  .controls {{ display:flex; flex-wrap:wrap; gap:8px; align-items:center; }}
  select, button {{ background:#242834; color:var(--text); border:1px solid #383d4d; border-radius:8px; padding:6px 10px; font-size:0.88rem; cursor:pointer; }}
  button:hover {{ border-color:var(--accent); }}
  .tabs {{ display:flex; gap:6px; padding:12px 16px 4px; flex-wrap:wrap; }}
  .tab {{ padding:7px 13px; border-radius:999px; background:#1e2129; border:1px solid #2f3442; color:var(--muted); cursor:pointer; font-size:0.85rem; }}
  .tab.active {{ background:var(--accent); color:#0f1116; border-color:var(--accent); font-weight:600; }}
  .grid {{ display:grid; grid-template-columns: repeat(auto-fill, minmax(310px, 1fr)); gap:12px; padding:12px 16px 48px; }}
  .card {{ background:var(--card); border:1px solid #2a2e39; border-radius:12px; padding:12px; display:flex; flex-direction:column; gap:8px; }}
  .top {{ display:flex; justify-content:space-between; align-items:center; }}
  .sym {{ font-size:1.55rem; font-weight:700; letter-spacing:0.02em; }}
  .badge {{ font-size:0.75rem; font-weight:600; padding:2px 8px; border-radius:999px; color:#fff; }}
  .badge.t1 {{ background:var(--t1); }} .badge.t2 {{ background:var(--t2); }} .badge.t3 {{ background:var(--t3); }}
  .meta {{ font-size:0.82rem; color:var(--muted); }}
  .scores {{ display:flex; gap:10px; font-size:0.8rem; color:#cdd6f4; }}
  .players {{ display:flex; gap:6px; flex-wrap:wrap; }}
  .play-btn {{ flex:1; min-width:70px; background:#252a38; border:1px solid #3a4156; color:#e5e9f0; border-radius:8px; padding:6px 8px; font-size:0.8rem; }}
  .play-btn.playing {{ background:var(--accent); color:#0e1015; font-weight:600; }}
  .rate-row {{ display:flex; gap:6px; align-items:center; flex-wrap:wrap; font-size:0.8rem; }}
  .rate-row label {{ color:var(--muted); min-width:56px; }}
  .pill {{ padding:4px 9px; border-radius:6px; background:#232733; border:1px solid #353b4c; font-size:0.78rem; }}
  .pill.on {{ background:#3b82f6; border-color:#3b82f6; color:#fff; font-weight:600; }}
  .pill.keep.on {{ background:#2e7d32; border-color:#2e7d32; }}
  .pill.maybe.on {{ background:#ef6c00; border-color:#ef6c00; }}
  .pill.drop.on {{ background:#c62828; border-color:#c62828; }}
  input.note {{ width:100%; background:#14161b; color:var(--text); border:1px solid #2e3340; border-radius:6px; padding:5px 8px; font-size:0.8rem; }}
</style>
</head>
<body>
<header>
  <h1>Kokoro-82M Phoneme Audition Lab</h1>
  <div class="controls">
    <label for="voiceSel" style="font-size:0.85rem;color:var(--muted)">Voice:</label>
    <select id="voiceSel"></select>
    <button id="exportBtn">Export Ratings CSV</button>
  </div>
</header>
<div class="tabs" id="tabs"></div>
<div class="grid" id="grid"></div>
<audio id="player"></audio>

<script>
const DATA = {payload};
const STORE_KEY = "kokoro_audition_ratings_v1";
let ratings = JSON.parse(localStorage.getItem(STORE_KEY) || "{{}}");
let currentVoice = DATA.voices[0];
let currentTab = "c_pass";

const TABS = [
  {{ id: "c_pass", label: "Consonants (Tier 1 & 2)" }},
  {{ id: "v_pass", label: "Vowels (Tier 1 & 2)" }},
  {{ id: "prosody", label: "Prosody & Pitch" }},
  {{ id: "dropped", label: "Tier 3 (Dropped)" }},
];

const voiceSel = document.getElementById("voiceSel");
DATA.voices.forEach(v => {{
  const opt = document.createElement("option");
  opt.value = v; opt.textContent = v;
  voiceSel.appendChild(opt);
}});
voiceSel.onchange = () => {{ currentVoice = voiceSel.value; }};

const player = document.getElementById("player");
let activeBtn = null;
function playWav(relPath, btn) {{
  if (activeBtn) activeBtn.classList.remove("playing");
  activeBtn = btn;
  btn.classList.add("playing");
  player.src = relPath;
  player.play();
  player.onended = () => {{ if (activeBtn) activeBtn.classList.remove("playing"); }};
}}

function saveRatings() {{
  localStorage.setItem(STORE_KEY, JSON.stringify(ratings));
}}

function setField(slug, field, val) {{
  ratings[slug] = ratings[slug] || {{}};
  ratings[slug][field] = val;
  saveRatings();
  renderGrid();
}}

function renderTabs() {{
  const el = document.getElementById("tabs");
  el.innerHTML = "";
  TABS.forEach(t => {{
    const b = document.createElement("button");
    b.className = "tab" + (t.id === currentTab ? " active" : "");
    b.textContent = t.label;
    b.onclick = () => {{ currentTab = t.id; renderTabs(); renderGrid(); }};
    el.appendChild(b);
  }});
}}

function renderGrid() {{
  const grid = document.getElementById("grid");
  grid.innerHTML = "";
  if (currentTab === "prosody") {{
    DATA.prosody.forEach(p => {{
      const card = document.createElement("div");
      card.className = "card";
      card.innerHTML = `
        <div class="top"><span class="sym" style="font-size:1.05rem">${{p.symbol}}</span><span class="badge t1">${{p.subgroup}}</span></div>
        <div class="meta">${{p.ipa_desc}}<br><code>${{p.phonemes}}</code></div>
        <div class="scores"><span>Dur: ${{p.mean_dur_s}}s</span><span>F0: ${{p.mean_f0_hz}}Hz</span><span>Slope: ${{p.mean_f0_slope}}</span></div>
        <div class="players"><button class="play-btn">Play (${{currentVoice}})</button></div>
      `;
      card.querySelector(".play-btn").onclick = (e) => playWav(`audio/${{currentVoice}}/pros_${{p.symbol}}_PROBE.wav`, e.target);
      grid.appendChild(card);
    }});
    return;
  }}

  let items = DATA.phonemes;
  if (currentTab === "c_pass") items = items.filter(x => x.kind === "consonant" && x.tier !== "Tier 3");
  if (currentTab === "v_pass") items = items.filter(x => x.kind === "vowel" && x.tier !== "Tier 3");
  if (currentTab === "dropped") items = items.filter(x => x.tier === "Tier 3");

  items.forEach(p => {{
    const r = ratings[p.slug] || {{}};
    const tClass = p.tier === "Tier 1" ? "t1" : (p.tier === "Tier 2" ? "t2" : "t3");
    const frames = p.kind === "consonant" ? ["CV", "VCV", "VC"] : ["CV", "VCV", "ISO"];
    const card = document.createElement("div");
    card.className = "card";
    card.innerHTML = `
      <div class="top">
        <span class="sym">/${{p.symbol}}/ <span style="font-size:0.8rem;color:var(--muted);font-weight:400">${{p.subgroup}}</span></span>
        <span class="badge ${{tClass}}">${{p.tier}}</span>
      </div>
      <div class="meta">${{p.ipa_desc}} — <em>${{p.example}}</em></div>
      <div class="scores">
        <span>Recov: <b>${{p.recoverability}}%</b></span>
        <span>Rend: <b>${{p.renderability}}</b></span>
        <span>Voices≥50%: <b>${{p.voices_ge_50}}/6</b></span>
      </div>
      <div class="meta" style="font-size:0.76rem">Confusions: ${{p.top_confusions}}</div>
      <div class="players"></div>
      <div class="rate-row">
        <label>Decision:</label>
        ${{["keep","maybe","drop"].map(d => `<button class="pill ${{d}} ${{r.decision===d?'on':''}}" data-d="${{d}}">${{d}}</button>`).join("")}}
      </div>
      <div class="rate-row">
        <label>Clarity:</label>
        ${{[1,2,3,4,5].map(n => `<button class="pill ${{r.clarity===n?'on':''}}" data-c="${{n}}">${{n}}</button>`).join("")}}
      </div>
      <div class="rate-row">
        <label>Musical:</label>
        ${{[1,2,3,4,5].map(n => `<button class="pill ${{r.musical===n?'on':''}}" data-m="${{n}}">${{n}}</button>`).join("")}}
      </div>
      <input class="note" placeholder="Notes..." value="${{(r.note || '').replace(/"/g, '&quot;')}}">
    `;
    const playersDiv = card.querySelector(".players");
    frames.forEach(fr => {{
      const b = document.createElement("button");
      b.className = "play-btn";
      b.textContent = "▶ " + fr;
      b.onclick = () => playWav(`audio/${{currentVoice}}/${{p.slug}}_${{fr}}.wav`, b);
      playersDiv.appendChild(b);
    }});
    card.querySelectorAll("[data-d]").forEach(b => b.onclick = () => setField(p.slug, "decision", b.dataset.d));
    card.querySelectorAll("[data-c]").forEach(b => b.onclick = () => setField(p.slug, "clarity", Number(b.dataset.c)));
    card.querySelectorAll("[data-m]").forEach(b => b.onclick = () => setField(p.slug, "musical", Number(b.dataset.m)));
    card.querySelector(".note").onchange = (e) => setField(p.slug, "note", e.target.value);
    grid.appendChild(card);
  }});
}}

document.getElementById("exportBtn").onclick = () => {{
  const header = "slug,symbol,kind,tier,recoverability,decision,clarity,musical,note\\n";
  const rows = DATA.phonemes.map(p => {{
    const r = ratings[p.slug] || {{}};
    const note = (r.note || "").replace(/"/g, '""');
    return `${{p.slug}},${{p.symbol}},${{p.kind}},${{p.tier}},${{p.recoverability}},${{r.decision||""}},${{r.clarity||""}},${{r.musical||""}},"${{note}}"`;
  }});
  const blob = new Blob([header + rows.join("\\n")], {{ type: "text/csv;charset=utf-8" }});
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = "phoneme_human_ratings.csv";
  a.click();
}};

renderTabs();
renderGrid();
</script>
</body>
</html>
"""
    (RESULTS_DIR / "listening_sheet.html").write_text(html, encoding="utf-8")


def build_readme() -> None:
    readme = """# Kokoro-82M Audition Lab

Reproducible audition suite for selecting the phoneme inventory and prosody system of the LLM-agent conlang.

## How to Rerun

```bash
# 1. Activate the pinned Python 3.12 environment
source ../.venv/bin/activate

# 2. (First time only) Download Kokoro-82M + wav2vec2 phoneme recognizer
python verify_models.py

# 3. Render all 89 phonemes x 3 frames + 24 prosody probes across 6 voices (1,746 WAVs)
HF_HUB_OFFLINE=1 python render_suite.py

# 4. Run wav2vec2 recoverability + acoustic analysis
HF_HUB_OFFLINE=1 python analyze_suite.py

# 5. Regenerate plots, REPORT.md, and interactive listening_sheet.html
python build_outputs.py

# 6. Open the interactive listening sheet locally
python -m http.server 8765 --directory results
# Then visit http://localhost:8765/listening_sheet.html
```
"""
    (LAB_DIR / "README.md").write_text(readme, encoding="utf-8")


def main() -> None:
    summary_df = pd.read_csv(RESULTS_DIR / "phoneme_summary.csv")
    pros_df = pd.read_csv(RESULTS_DIR / "prosody_summary.csv")
    make_plots(summary_df, pros_df)
    build_report(summary_df, pros_df)
    build_listening_sheet(summary_df, pros_df)
    build_readme()
    print(f"Generated plots, REPORT.md, listening_sheet.html, and README.md in {RESULTS_DIR}")


if __name__ == "__main__":
    main()
