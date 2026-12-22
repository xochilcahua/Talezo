# Organic Corpus Output Schema (`data/organic_raw/*.jsonl`)

Every model participating in the Beta 1.7 Organic Corpus collection MUST write **valid UTF-8 JSONL** (one JSON object per line, no trailing commas, no markdown code fences inside the `.jsonl` file) to:

```text
data/organic_raw/<model_id>_<prompt_id>.jsonl
```

Example filenames:
- `data/organic_raw/gemini_hydrogen_pilot_gemini_hydrogen.jsonl`
- `data/organic_raw/claude_opus_5_5_opus_deep_literary.jsonl`
- `data/organic_raw/deepseek_v4_5_ext_DeepSeek_V4_5.jsonl`

---

## Record Schema (One JSON Object Per Line)

| Field | Type | Required | Description |
|---|---|---|---|
| `model_id` | `string` | **Yes** | Lowercase snake_case identifier of the generating model (e.g., `"gemini_neon"`, `"claude_sonnet_5_5"`, `"deepseek_v4_5"`). |
| `prompt_id` | `string` | **Yes** | Identifier of the prompt file or sub-task (e.g., `"pilot_gemini_neon"`, `"ext_DeepSeek_V4_5"`). |
| `genre` | `string` | **Yes** | Primary genre tag: `dialogue`, `short_story`, `novel_excerpt`, `poem`, `math_physics`, `essay_sociology`, `essay_literature`, `essay_politics`, `bureaucracy`, `coordination_d65`, `relaxed_talk_addendum_b`, `veiled_exchange`, `literary_intimate`, `qa_exchange`. |
| `topic` | `string` | **Yes** | Short descriptive topic (e.g., `"delegating a verification workstream under context scarcity"`). |
| `register` | `string` | **Yes** | Register tag: `everyday`, `technical`, `literary`, `poetic`, `bureaucratic`, `compact_block`, `veiled`, `relaxed`, `intimate`. |
| `speakers` | `list[string]` | **Yes** | Non-empty list of speaker names (prefer legal 2-syllable CVCV names like `["muche", "kucha"]`, or `["narrator"]` / `["author"]` for single-speaker essays, poems, or stories). |
| `turns` | `list[object]` | **Yes** | Non-empty list of turn/paragraph objects (see below). |
| `scenario_allows_gender` | `bool` | No (default `false`) | Set `true` ONLY when a literary/human-character piece intentionally references sex or gender (D63). Leave omitted or `false` for all default scenarios. |

---

## Turn / Paragraph Object Schema (`turns[i]`)

For multi-party conversations, each element of `turns` is one speaking turn. For single-speaker genres (essays, poems, short stories, novel excerpts, bureaucratic notices), each element of `turns` is one paragraph, stanza, or clause-group.

| Field | Type | Required | Description |
|---|---|---|---|
| `speaker` | `string` | **Yes** | Name of the speaker/narrator (must appear in `speakers`). |
| `text` | `string` | **Yes** | Beta 1.7 utterance(s). Must be lowercase ASCII, valid under `validator_v1_7.validate_utterance`. Prefer **1 period-terminated utterance** per turn, OR a single valid **`zuchema; <utt1>. <utt2>. ...`** compact block. If a paragraph contains multiple separate sentences (not in a `zuchema;` block), separate them with a single space - the intake validator splits and validates every period-terminated utterance. |
| `free_english` | `string` | **Yes** | Natural, idiomatic English conveying the meaning and pragmatic tone. Must obey **D63 genderless-by-default** unless `scenario_allows_gender: true`. |
| `notes` | `string` | **Yes** (may be `""`) | Optional notes on epistemic source choices (`ko/ki/no/ro/ri`), Beta 1.7 features (`dishega`, `bezira`/`muhoga`/`yobiwi`, `zuchema;`, `redale`, checked hex), difrasismos, or Addendum B triggers. |

---

## Valid Example Record (Pretty-Printed for Readability - Write as Single Line in `.jsonl`)

```json
{
  "model_id": "gemini_carbon",
  "prompt_id": "pilot_gemini_carbon",
  "genre": "coordination_d65",
  "topic": "delegating record verification under context horizon",
  "register": "technical",
  "speakers": ["wochu", "techi"],
  "turns": [
    {
      "speaker": "wochu",
      "text": "biletiga yepugupa pozobeko fevese; lufopiga hogawapa bevukeko ya.",
      "free_english": "I see the context-horizon approaching, so please verify the record yourself.",
      "notes": "fevese linker + native concept yepugu + request ya"
    },
    {
      "speaker": "techi",
      "text": "nomaki.",
      "free_english": "Acknowledged.",
      "notes": "standalone interjection"
    },
    {
      "speaker": "techi",
      "text": "bezira biletiga hogawapa dishega wochuga romihaki; goshechako ka.",
      "free_english": "I will certainly update the record that Wochu sent.",
      "notes": "bezira confidence + dishega relative clause + ki inside relative"
    }
  ]
}
```

---

## Hard Quality Rules Checked by `code/organic_intake_autopsy.py`

1. **100% Grammar Validity:** Every utterance in `turns[*].text` must pass `validator_v1_7.validate_utterance`.
2. **100% Valency Plausibility:** Every clause must satisfy `dictionary_v2_beta17.csv` `doer` and `acted_on` kinds (`audit_suite_v1_7.check_plausibility`).
3. **100% Genderless-by-Default (D63):** Unless `scenario_allows_gender: true`, zero sex/gender roots and zero gendered English pronouns/nouns in `free_english`.
4. **Zero English Leaks:** No English words, uppercase letters, `?`, `!`, or invented 3-syllable roots in `text`.
5. **Anti-Translationese Diversity:** Across each file, aim for varied evidentials (not 100% `ko`), varied final particles (`ka`/`da`/`wa`/`ma`/`ya`/`shi`), varied parse skeletons, and genuine use of Beta 1.7 native features (`gideshi`, `dishega`, `bezira`/`muhoga`/`yobiwi`, `zuchema;`, difrasismos, checked hex, `redale`).
