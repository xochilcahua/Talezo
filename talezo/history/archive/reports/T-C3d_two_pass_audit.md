# T-C3d Two-Pass Pragmatic & Organic Audit - Side-by-Side Synthesis

- **Sample size:** `60` blind records
- **Inter-rater correlation (Pearson r):** **`0.853`**
- **Exact 3-way verdict agreement:** `45/60` (`75.0%`)
- **Binary DROP agreement:** `52/60` (`86.7%`) · Both KEEP: `26` · Both DROP: `8`

## 1. Unblinded Model Quality Leaderboard (Combined Mean)

| Model ID | Sampled | Pass 1 (Gemini) | Pass 2 (Opus 5.5) | Combined | Both KEEP | Any DROP |
|---|---:|---:|---:|---:|---:|---:|
| `claude_opus_5_5` *(self-audited in P2)* | 4 | 4.90 | 4.80 | **4.85** | 4/4 | 0/4 |
| `claude_sonnet_5_5` | 4 | 4.95 | 4.45 | **4.70** | 4/4 | 0/4 |
| `gemini_neon` | 4 | 5.00 | 4.30 | **4.65** | 4/4 | 0/4 |
| `gemini_carbon` | 4 | 4.85 | 4.40 | **4.62** | 4/4 | 0/4 |
| `kimiko_3_1` | 3 | 4.80 | 4.40 | **4.60** | 3/3 | 0/3 |
| `glm` | 3 | 4.60 | 4.07 | **4.33** | 3/3 | 0/3 |
| `inkling` | 3 | 4.07 | 3.93 | **4.00** | 1/3 | 0/3 |
| `claude_haiku_5_5` | 4 | 3.80 | 3.60 | **3.70** | 1/4 | 0/4 |
| `bigpickle` | 4 | 3.80 | 3.50 | **3.65** | 1/4 | 0/4 |
| `muse_ember_1_1` | 3 | 4.00 | 3.13 | **3.57** | 1/3 | 1/3 |
| `iceman` | 3 | 3.47 | 3.33 | **3.40** | 0/3 | 0/3 |
| `deepseek_v4_1` | 4 | 3.60 | 3.20 | **3.40** | 0/4 | 1/4 |
| `gemini_hydrogen` | 3 | 2.87 | 3.53 | **3.20** | 0/3 | 1/3 |
| `mistral_large_4` | 3 | 3.27 | 2.73 | **3.00** | 0/3 | 3/3 |
| `step5_preview` | 3 | 2.67 | 3.07 | **2.87** | 0/3 | 2/3 |
| `minimax_3_1_flash` | 3 | 2.27 | 2.73 | **2.50** | 0/3 | 3/3 |
| `flint` | 4 | 1.90 | 2.40 | **2.15** | 0/4 | 4/4 |
| `nymotron_ultra_55_ob` | 1 | 1.60 | 2.20 | **1.90** | 0/1 | 1/1 |

## 2. Notable Disagreements (`|diff| >= 1.0` or `KEEP` vs `DROP`: 5 records)

| ID | Model | Genre | Pass 1 | Pass 2 | Diff |
|---|---|---|---|---|---:|
| `S003` | `gemini_neon` | `relaxed_talk_addendum_b` | 5.00 (KEEP) | 4.00 (KEEP) | +1.00 |
| `S011` | `gemini_hydrogen` | `qa_exchange` | 2.40 (DROP) | 3.60 (REVISE) | -1.20 |
| `S029` | `glm` | `coordination_d65` | 4.80 (KEEP) | 3.80 (KEEP) | +1.00 |
| `S042` | `muse_ember_1_1` | `poem` | 4.80 (KEEP) | 3.00 (REVISE) | +1.80 |
| `S055` | `flint` | `qa_exchange` | 1.40 (DROP) | 2.40 (DROP) | -1.00 |
