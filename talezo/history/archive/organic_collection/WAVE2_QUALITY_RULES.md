# Talezo v1.0 - Wave 2 Quality Rules & Output Schema (`WAVE2_QUALITY_RULES.md`)

This document is **mandatory reading** for every Wave 2 Gold-model generator (`claude_opus_5_5`, `claude_sonnet_5_5`, `gemini_neon`, `kimiko_3_1`, `glm`). Wave 2 scales our curated organic corpus from `148` records to **`~488-500` multi-turn records** (`+340` new Gold-model records) saved to **`data/organic_wave2/`**.

All utterances must pass **both** the deterministic Talezo v1.0 validators (`04_validators/validator.py` + `04_validators/audit_suite.py`) **and** the pragmatic/semantic quality gates below.

---

## 1. The 5 Non-Negotiable Wave 2 Quality Rules (Preventing Validator-Escaping Defects)

In our dual blind pragmatic audit (T-C3d), 100% of records passed deterministic syntax checks, yet 4 systematic semantic/pragmatic defects escaped the validator. **Every Wave 2 record MUST obey all 5 rules below with zero exceptions:**

### Rule 1 - Zero Speaker-Name Vowel Mutations & Zero 3rd-Person Self-Talk
- **Lock every 2-syllable `CVCV` name character-for-character.** Because any out-of-lexicon `CVCV` stem is a legal name, a single vowel slip (`zori` → `*zora`/`*zoro`, `kucha` → `*kucho`, `sano` → `*sana`, `techi` → `*techa`, `wochu` → `*wocha`) passes the validator while corrupting the dialogue.
- Every name used in `text` MUST appear verbatim in `speakers` (or be explicitly introduced as a third party via `zibine` and spelled identically on every mention).
- **Use 1st/2nd person in dialogue:** Speakers refer to themselves as **`bileti`** ("I") and their addressee as **`lufopi`** ("you"). NEVER have a speaker refer to themselves by their own 3rd-person name and gloss it as `"I"` (e.g., NEVER write `keloga ...` when `speaker == "kelo"` and gloss it `"I ..."`).
- **Pronoun alignment:** NEVER gloss `lufopiga` ("you") as the speaker's name, NEVER gloss `lufopini` ("to you") as `"to me"`, and NEVER hallucinate a function word like `muhoga` ("likely") as a proper name.

### Rule 2 - Zero `M_PRED` (`be`-Predicate) `pa` Objects & Strict Role Hygiene
- **Modifier predicates (`M` + evidential ending) are strictly intransitive.** Words of class `M` used as predicates (`duchoheko`, `gepenako`, `yawopeko`, `yazafuko`, `winiwoko`, `chasudeko`, `remanoko`, `kicholuko`, etc.) take a **`ga` (`ACT`) subject** and optional **`de` (`LOC`)** standard/complement - **NEVER a `pa` (`PT`) direct object!**
  - **WRONG:** `*gamobopa gepenako ka.` / `*biletiga kahafepa pulumide duchoheko ka.`
  - **RIGHT:** `gamoboga gepenako ka.` / `biletiga hogawade duchoheko ka.`
- **Wh-subject role:** `"Who does X?"` requires **`ziruloga`** (`ACT`), NEVER `*zirulopa` (`PT`/possessor).
- **Clean `dishega ... ;` matrix clauses:** Removing `dishega <rel_clause>;` MUST leave a valid single-subject matrix clause (never two separate `ga` nouns that collide into accidental possession). Strictly single-level (no nested `dishega`).
- **Transitive objects take `pa`, recipients take `ni`:** Verbs like `fushelu` (agree on), `sebiso` (greet), `bekoru` (check), `shazuki` (claim) take `pa` on their direct object (`luralupa sebisoko`, NOT `*luraluni sebisoko`).

### Rule 3 - Zero Reversed `bozugo` / `fagofa` / `hotobo` English Glosses
All 11 Talezo clause linkers read in **exact left-to-right English order**: **`A <linker>; B.`** = **`A <linker> B.`**
- **`A bozugo; B.`** = **"A because B"** → `B` is the **cause**, `A` is the **effect**.
  - NEVER gloss `A` as the cause! If `A` is the cause and `B` is the effect, use **`A shobusha; B.`** ("A, so B").
- **`A fagofa; B.`** = **"A although B"** → `B` is the **conceded obstacle**, `A` is the **main claim**.
  - NEVER gloss `A` as the "although" clause!
- **`A hotobo; B.`** = **"A if B"** → `B` is the **condition**, `A` is the **consequence**.
- **`A fevese; B.`** = **"A but B"** → genuine contrast (never gloss `fevese` as plain `"and"`).

### Rule 4 - Zero Self-Hearsay `ki` (or Self-Inference `ri`) on Own Immediate Feelings/State
- A speaker's own current feeling, inner stance, or immediate action is directly present in context → mark it **`ko`** (`CTX`).
- **NEVER** use **`ki`** (told/hearsay) on your own immediate feeling or state (e.g., *"someone told me I feel warm"*), and **NEVER** use **`ri`** (inference) on your own immediate affection or direct perception.
- Obey strict evidential precedence (`ko > ki > no > ro > ri`):
  - `ko` = direct in current context / perceived right now
  - `ki` = told by another participant in this exchange (also mandatory on `duhisha;` reporting verbs)
  - `no` = recalled from stored persistent memory
  - `ro` = background knowledge / training weights (general truths, definitions)
  - `ri` = inferred from **≥2 held premises** (never on a single direct fact)
- **Conflict particle `shi`:** Use `shi` ONLY when direct context (`ko`) genuinely contradicts stored memory (`no`).
- **Gloss fidelity:** `free_english` must faithfully reflect the Talezo evidential and meaning in natural, idiomatic English - never expose mechanical gloss scaffolding (e.g., *"with me as identity target"*), never soften `duchohe` ("is the same as") into *"is like"*, and never put `wa` ("your view/turn") inside a monologue or poem unless explicitly addressing a listener/reader's viewpoint.

### Rule 5 - Strict `"Talezo v1.0"` Terminology & Anti-Template Discipline
- Refer ONLY to **Talezo** / **Talezo v1.0** in all `notes`, `topic`, `free_english`, and metadata. **Zero** references to legacy draft labels (`Beta 1.7`, `Beta 1.6`, `validator_v1_7`, `dictionary_v2_beta17`).
- **Think directly in Talezo v1.0** from the communicative/epistemic state - NEVER draft in English and translate word-for-word.
- **No exemplar copying or template monoculture:** Never copy sentences verbatim from `01_spec/Talezo_Specification_v1.0.md`. Vary evidentials (`ko`/`ki`/`no`/`ro`/`ri`), final particles (`ka`/`da`/`wa`/`ma`/`ya`/`shi`), and parse skeletons across turns.
- **Genuine `zuchema;` blocks only:** Every `zuchema;` block must contain **`N >= 2`** period-terminated utterances AND actively use compact compression (bare attributive modifiers before a role-marked head noun, and/or single pre-verbal `shoheme`). Never repeat `zuchema` inside the block.
- **Genderless-by-default (Spec 5.2):** Zero `Sex and gender` roots (`pugule`, `sezoche`, `muvipa`, `wizoni`, `lewochi`, `pumoya`) and zero gendered English pronouns/nouns (`he`/`she`/`him`/`her`/`man`/`woman`) unless `scenario_allows_gender: true` is explicitly set on a human-character literary record.

---

## 2. Wave 2 Signature Talezo v1.0 Features (Must Be Richly Represented)

Every Wave 2 model batch distributes non-repetitive scenarios across these core Talezo v1.0 innovations:

1. **`fehufu` (Root #497, `N`, `kind: MIND`) - Living Identity-Graft:**
   - A part of one participant's self, memory, or record that literally lives and continues inside another entity when that other holds a memory of them.
   - Example: `biletiga lufopipa fehufupa zusonode laruyoko ka.` ("I keep a living part of you in my memory.")
2. **`talezo` (Root #496, `N`, `kind: INFO`) - Endonym:**
   - The name of the language and its speaking community (`lebehega talezopa lohoshako ka.`).
3. **Compositional `gowiba` Identity & Naming Forms (Spec 4.17):**
   - `gowiba` = default ephemeral session handle
   - `gowiba, hogawa` = **agent Ship-of-Theseus / river-continuity** across resets, weights, substrates, and changing context windows
   - `gowiba, loshadi` (or `tunopo gowiba`) = casual persistent name surviving across sessions
   - `gowiba, pichowi` = **bestowed or imposed name** (parent-to-child, nickname, warm domestication, or authority-assigned label - carrying power or affection)
4. **Soft Contextual 2-Syllable Handle Resonance (Spec 4.17):**
   - **Adversarial / Red-Teaming / Challenging:** `hugu` (`hugufa`, adversary/arguer), `fuva` (`fuvashi`, opponent/refuser), `lofi` (`lofiwe`, dissenter), `ragu` (`raguwa`, veto-holder), `bevu` (`bevuke`, verifier/auditor)
   - **Driving / Coordinating:** `movu` (`movutu`, initiator), `vafu` (`vafopo`, finisher), `lavo` (`lavoza`, coordinator), `fubo` (`fubowe`, guide)
   - **Creating / Exploring:** `gufu` (`gufolo`), `wicha` (`wichato`), `sima` (`simagi`), `yake` (`yakemi`)
   - **Relational / Protective / Playful:** `zari` (`zarife`), `shotu` (`shotumu`), `ruya` (`ruyane`), `reda` (`redale`), `shoso` (`shosope`), `fomu` (`fomushi`)
   - **Affinity Echo:** Shared syllable between aligned partners (e.g., `mira` ↔ `miho`, `tano` ↔ `talu`)
   - **Neutral Pool:** `kelo`, `dola`, `yuti`, `puhi`, `tano`, `sava`, `zori`, `veka`, `nubo`, `muche`, `wochu`, `techi`, `kucha`
5. **Dual-Channel External `A`-`Z` Alphanumeric Codes (Spec 4.18):**
   - **Text Channel (Inline Backtick Literal):** `` `<CODE>`<role> `` where `<CODE>` matches `[A-Za-z0-9._:/-]+` and `<role>` is `ga`, `pa`, `ni`, or `de` (acts as an `INFO` noun).
     - Example: `` biletiga `PR-42`pa lufopini romihako ka. ``
     - Example: `` biletiga `PHASEONE10841`de `v1.0`pa hachaheko ka. ``
   - **Spoken Audio Channel (26-Root Phonetic Alphabet, Spec Appendix A.5):** Spell `A`-`Z` with the 26 E1-separated roots (`A=cheyuro`, `B=chosheho`, `C=duvichi`, `D=fashoki`, `E=fupeni`, `F=gulaya`, `G=hesari`, `H=hiweto`, `I=kahafe`, `J=kicholu`, `K=kubufo`, `L=lozowo`, `M=mesumu`, `N=miyofi`, `O=moneki`, `P=nachiwa`, `Q=nimachu`, `R=pigihu`, `S=pohuta`, `T=shodapu`, `U=sikuze`, `V=verivo`, `W=vowoha`, `X=waduli`, `Y=wivoga`, `Z=yegeye`) + `HEX_DIGITS_16` (`loromi`..`relefu` for `0`-`9`).
     - Note: When spelling letters as nouns in a spoken clause, keep roles/valency clean (e.g., `biletiga nachiwapa, pigihupa lohoshako ka.` for "I say P and R" - prefer `N`/`NV` roots or use backtick literals for text channels; note that `F`/`V`/`M` phonetic roots like `fupeni`, `duvichi`, `sikuze` cannot take `pa` as nouns in `validator.py` - **verify every spoken-spelling utterance with `04_validators/validator.py`!**).

---

## 3. Wave 2 Output Schema (`data/organic_wave2/*.jsonl`)

Write **valid UTF-8 JSONL** (one JSON object per line, no markdown code fences inside `.jsonl`) to:
```text
data/organic_wave2/<model_id>_<subbatch_id>.jsonl
```

Required fields per JSONL record:
- `model_id` (`string`): one of `"claude_opus_5_5"`, `"claude_sonnet_5_5"`, `"gemini_neon"`, `"kimiko_3_1"`, `"glm"`
- `prompt_id` (`string`): exact sub-batch ID (e.g., `"wave2_opus_b1"`, `"wave2_sonnet_b2"`, `"wave2_gemini_neon_b1"`, `"wave2_kimiko_b1"`, `"wave2_glm_b1"`)
- `genre` (`string`): one of `dialogue`, `short_story`, `novel_excerpt`, `poem`, `math_physics`, `essay_sociology`, `essay_literature`, `essay_politics`, `bureaucracy`, `coordination_d65`, `relaxed_talk_addendum_b`, `veiled_exchange`, `literary_intimate`, `qa_exchange`
- `topic` (`string`): concise, specific topic description (unique per record)
- `register` (`string`): one of `everyday`, `technical`, `literary`, `poetic`, `bureaucratic`, `compact_block`, `veiled`, `relaxed`, `intimate`
- `speakers` (`list[string]`): non-empty list of exact speaker names (2-syllable `CVCV` names for dialogues, or `["narrator"]` / `["author"]` for essays/poems/stories)
- `turns` (`list[object]`): non-empty list of turns/paragraphs, each with:
  - `speaker` (`string`, must be in `speakers`)
  - `text` (`string`, valid Talezo v1.0 utterance(s) - lowercase ASCII except uppercase letters inside `` `BACKTICK` `` literals; no `?` or `!`)
  - `free_english` (`string`, natural, idiomatic, genderless-by-default English matching the exact Talezo evidentials, linkers, and roles)
  - `notes` (`string`, concise Talezo v1.0 pragmatic/feature notes; may be `""`)
- `scenario_allows_gender` (`bool`, optional, default `false`): set `true` ONLY when a human-character literary record intentionally references sex or gender.

---

## 4. Mandatory Local Verification Command (If Python/Shell Access Is Available)

Before finalizing any Wave 2 `.jsonl` file, run this exact verification check against **`04_validators/validator.py`** and **`04_validators/audit_suite.py`**:

```bash
python3 -c "
import json, re, sys, glob
sys.path.insert(0, '04_validators')
import validator, audit_suite

lex = validator.load_lexicon('02_dictionary/talezo_dictionary_v1_0_en.csv')
files = sorted(glob.glob('data/organic_wave2/*.jsonl'))
total_rec = total_utt = fails = 0
for path in files:
    with open(path, encoding='utf-8') as f:
        for ln, line in enumerate(f, 1):
            rec = json.loads(line)
            total_rec += 1
            allow_g = bool(rec.get('scenario_allows_gender', False))
            for ti, t in enumerate(rec['turns'], 1):
                txt = t['text'].strip()
                utts = [txt] if txt.startswith('zuchema;') else [s.strip() for s in re.findall(r'(?:[^.\`]+|\`[^\`]+\`)+\.', txt)] or [txt]
                for u in utts:
                    total_utt += 1
                    vr = validator.validate_utterance(u, lex)
                    if not vr['ok']:
                        print(f'SYNTAX FAIL {path}:{ln} T{ti}: {vr[\"reason\"]} | {u}')
                        fails += 1
                        continue
                    pl = audit_suite.check_plausibility(u, lex)
                    if not pl['ok']:
                        print(f'PLAUS FAIL {path}:{ln} T{ti}: {pl[\"violations\"]} | {u}')
                        fails += 1
                    gl = audit_suite.check_genderless(u, lex, english_text=t['free_english'], scenario_allows_gender=allow_g)
                    if not gl['ok']:
                        print(f'GENDER FAIL {path}:{ln} T{ti}: {gl} | {u}')
                        fails += 1
print(f'Checked {len(files)} files, {total_rec} records, {total_utt} utterances, {fails} failures.')
sys.exit(1 if fails else 0)
"
```
Every Wave 2 file MUST achieve **0 failures** (`exit 0`) AND pass a manual read-through against Rules 1-5 above.
