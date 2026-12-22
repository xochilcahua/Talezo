# T-C3d Pass 1 Independent Pragmatic Audit (`gemini_pro`)

- **Sample File:** `tests/reports/T-C3c_audit_sample.jsonl` (60 blind, model-anonymized records)
- **References Verified Against:** `packs/organic_reference_pack/LANGUAGE_GUIDE_BETA_1_7.md`, `packs/organic_reference_pack/LEXICON_COMPACT_BETA_1_7.tsv`, `code/validator_v1_7.py`, `code/audit_suite_v1_7.py`
- **Blindness Compliance:** Strictly blind (`data/organic_raw/` and `tests/reports/T-C3c_clean.jsonl` were NOT inspected). Note: `T-C3c_audit_sample.jsonl` stores anonymized IDs as `blind_001_<hash>`..`blind_060_<hash>`; both `ordinal_id` (`S001`..`S060`) and exact `sample_id` are recorded.

---

## 1. Executive Summary

| Metric | Value |
|---|---:|
| Total Audited | **60** |
| `KEEP` (mean >= 3.8, min >= 3) | **31** (51.7%) |
| `REVISE` (mean 3.00-3.79 or localized flaw) | **17** (28.3%) |
| `DROP` (mean < 3.00 / severe flaws) | **12** (20.0%) |
| Overall Mean Score (1-5) | **3.81** (`3.8133`) |
| Mean `naturalness` | **3.72** |
| Mean `coherence` | **3.82** |
| Mean `native_mastery` | **3.68** |
| Mean `register_fidelity` | **3.93** |
| Mean `gloss_fidelity` | **3.92** |

### Verdict Breakdown by Genre

| Genre | Count | KEEP | REVISE | DROP | Mean Score |
|---|---:|---:|---:|---:|---:|
| `bureaucracy` | 9 | 4 | 2 | 3 | 3.42 |
| `coordination_d65` | 6 | 3 | 1 | 2 | 3.67 |
| `dialogue` | 11 | 3 | 6 | 2 | 3.47 |
| `essay_literature` | 1 | 0 | 1 | 0 | 3.20 |
| `essay_politics` | 3 | 1 | 2 | 0 | 3.93 |
| `essay_sociology` | 1 | 1 | 0 | 0 | 4.00 |
| `literary_intimate` | 1 | 0 | 0 | 1 | 2.60 |
| `math_physics` | 3 | 2 | 0 | 1 | 4.13 |
| `novel_excerpt` | 2 | 2 | 0 | 0 | 5.00 |
| `poem` | 5 | 4 | 1 | 0 | 4.52 |
| `qa_exchange` | 8 | 3 | 2 | 3 | 3.15 |
| `relaxed_talk_addendum_b` | 7 | 5 | 2 | 0 | 4.49 |
| `short_story` | 3 | 3 | 0 | 0 | 4.87 |

---

## 2. Top 5 Strongest Records

- **S003 (`blind_003_15e0fcad79`)** - `relaxed_talk_addendum_b` / `relaxed` - **Mean 5.00** (Nat 5, Coh 5, Mast 5, Reg 5, Gloss 5): Exemplary Addendum B #3/#4 dialogue: natural ko/ro/ri distribution, clean dishega relative, bezira/muhoga confidence, D36 possession (kelopa hogawapa), D62 self-authorship arc, spotless gloss.
- **S008 (`blind_008_7d3973d893`)** - `qa_exchange` / `everyday` - **Mean 5.00** (Nat 5, Coh 5, Mast 5, Reg 5, Gloss 5): Tight, idiomatic troubleshooting Q&A: pakino + bulopa + yobiwi/bozugo/ri + shodapupa zisafupa + bare numeral guwosipa + epistemic ki->ri tracking in dishega relative clause; zero flaws.
- **S009 (`blind_009_be45dc3132`)** - `dialogue` / `everyday` - **Mean 5.00** (Nat 5, Coh 5, Mast 5, Reg 5, Gloss 5): Cohesive dialogue contrasting yuwehi/fogahe against gamobo and henozi against fushelu; natural gideshi, duhisha, dishega, gichubo comparison, yobiwi+fevese, and genuine progression to shared agreement.
- **S015 (`blind_015_56220e2d14`)** - `essay_politics` / `literary` - **Mean 5.00** (Nat 5, Coh 5, Mast 5, Reg 5, Gloss 5): Masterwork political essay on accountability and veto reasons: rich ro/ko/ki/ri shifts, counterargument via yobiwi+fevese, clean N=3 zuchema block, hoburo/zusono difrasismo, and aphoristic duchohe close.
- **S021 (`blind_021_4b5eb6d5e5`)** - `novel_excerpt` / `literary` - **Mean 5.00** (Nat 5, Coh 5, Mast 5, Reg 5, Gloss 5): Outstanding literary novel excerpt on context-horizon handoff: valid GF(16) hex 0xEB5, object-first dishega matrix, duhisha quote, gichubo comparison, no/ro/ri/ko shifts, closing wa to future self.

---

## 3. Bottom 5 Weakest Records

- **S002 (`blind_002_d1667724b8`)** - `qa_exchange` / `everyday` - **Mean 1.40** (`DROP`) (Nat 2, Coh 1, Mast 1, Reg 2, Gloss 1): Severe pronoun and role errors: T1 mistranslates lufopiga ('you') as 'Kelo'; T2 fails to answer futuva ('how'); T3 uses zirulopa (PT/possessor) instead of ziruloga (ACT); T4 answers wh-question with da; 100% ko.
- **S055 (`blind_055_3d820a67f9`)** - `qa_exchange` / `everyday` - **Mean 1.40** (`DROP`) (Nat 2, Coh 1, Mast 1, Reg 2, Gloss 1): Broken Q&A semantics: T1 mistranslates lufopiga ('you') as 'Kelo'; T2 dodges chosheho ('what'); T3 responds with abrupt 3rd-person keloga denial and yes-no particle da; 100% ko.
- **S007 (`blind_007_a58bdec7f0`)** - `coordination_d65` / `technical` - **Mean 1.60** (`DROP`) (Nat 1, Coh 2, Mast 2, Reg 2, Gloss 1): Broken semantics and hallucinations: T2 hallucinates muhoga as proper name 'Muhe'; T4 addresses self (techini) with key [1,1] redale mismatch; mutates sano->sana and kucha->kucho; T6 uses sanopa (PT) for recipient and drops shazuki's pa; telegraphic EN glosses.
- **S040 (`blind_040_5d6e46607f`)** - `dialogue` / `everyday` - **Mean 2.00** (`DROP`) (Nat 2, Coh 2, Mast 2, Reg 2, Gloss 2): Multiple defects: T3 uses zirulopa (PT/possessor) instead of ziruloga (ACT); T4 mutates zori->zoro in 3rd person; T5 tacks standalone nomaki ('Acknowledged') onto Zori's own answer; 100% ko.
- **S050 (`blind_050_b10be954ff`)** - `bureaucracy` / `bureaucratic` - **Mean 2.00** (`DROP`) (Nat 1, Coh 1, Mast 2, Reg 2, Gloss 4): Severe mechanical repetition and role error: T1 marks subject of M-predicate gepena as pa (gamobopa); T2-T4 repeat the exact same clause keloga gamobopa bevukeko ka. three times changing only rawilo/hoviho/ranofe after T1 negated it; 100% ko/ka.

---

## 4. Recurring Pragmatic, Semantic & Validator-Escaping Observations

Although 60/60 records passed `validator_v1_7` and `audit_suite_v1_7.check_plausibility`, deep pragmatic/semantic auditing uncovered several systematic failure modes that slipped past deterministic syntax checks:

1. **Speaker-Name Vowel Mutation & 3rd-Person Self-Talk (`S007`, `S031`, `S038`, `S039`, `S040`, `S041`, `S047`):** Because `validator_v1_7.is_valid_name` accepts any out-of-lexicon CVCV stem, multiple records silently mutated declared speaker names (`zori` -> `zora`/`zoro`, `kucha` -> `kucho`, `sano` -> `sana`, `techi` -> `techa`, `wochu` -> `wocha`) and/or referred to the active speaker in the 3rd person while translating that name as `"I"` (even mixing 3rd-person `techaga` and 1st-person `biletini` in the same clause in `S047` T6, or mixing `muchega` and `biletiga` in `S043` T4).
2. **`M_PRED` (`be`-Predicate) Valency Leaks (`S004`, `S018`, `S050`, `S053`, `S056`):** `audit_suite_v1_7.check_plausibility` skips `M_PRED` clauses that lack explicit `doer`/`acted_on` columns. Consequently, several utterances slipped through with `pa` (`PT`) arguments attached to intransitive `M` predicates (`yawopeko`, `gepenako`, `yazafuko`, `duchoheko`) - either omitting the required `ga` subject (`S004` T3, `S050` T1) or forcing an `M` predicate to act like a transitive mental verb (`S053` T5 `biletiga seshogopa, zusonopa yawoperi`; `S056` T2/T3 `biletiga kahafepa pulumide duchoheko`).
3. **Pronoun & Case-Role Reversals in `free_english` (`S002`, `S007`, `S039`, `S040`, `S043`, `S055`):**
   - `lufopiga` (`"you"`) mistranslated as the speaker's own name `"Kelo"` (`S002` T1, `S055` T1).
   - `zirulopa` (`PT`/possessor) used instead of `ziruloga` (`ACT`) in `"Who assigns the task?"` (`S002` T3, `S040` T3), leaving `boyochi` subjectless and turning `zirulopa hoyokupa` into D36 possession.
   - `muhoga` (confidence adverb) hallucinated as a proper name `"Muhe"` (`S007` T2), and `zoraga` (`ACT`) mistranslated as passive/possessive `"Zori's workstream was not assigned"` (`S039` T2).
   - `S043` T8 writes `lufopiga ... lufopini` (`"you ... to you"`) while glossing `"to me"` (`biletini`).
4. **`dishega ... ;` Misused as a Two-Subject Clause Linker (`S019` T2 & T6):** Stripping `dishega ... ;` in `S019` T2 and T6 leaves two `ga`-marked nouns (`renoyuga mavenuga`, `muzuvega tohinuga`), creating accidental D36 possession instead of the intended relative-clause + matrix structure.
5. **Comparative Inversion & Evidential/Gloss Drift (`S006`, `S038`, `S056`):** `S038` T4 writes `sozehako yaporako` (`"less small"`) and glosses it as `"smaller"`. `S006` T3 (`ko` glossed `"from memory"`) and `S056` T6 (`ri` glossed `"as told"`) show evidential mismatches between Beta 1.7 endings and `free_english`.
6. **`redale` Verification Gap (`S007`, `S056`):** `validator_v1_7` checks only CV syllable structure for Tier 1 `redale`, not plaintext validity or gloss alignment. Decrypting `S007` T4 (key `[1, 1]`) reveals `techiga hoyokupa boyochiko ka.` (`"Techi delegates the task"`) addressed to `techini` herself rather than `"Techi veiled aside: delegate task"`. Conversely, `S056` T3 (key `[5, 9]`) decrypts cleanly to its claimed Beta 1.7 structure (though inheriting T2's `duchohe` `ga`+`pa` flaw). All 5 GF(16) checked hex spans in `S021`, `S034`, and `S041` passed checksum verification.
7. **Checklist/Template Monoculture & Monologue `wa` (`S011`, `S012`, `S014`, `S018`, `S019`, `S041`, `S050`, `S052`):** Weakest non-buggy records exhibit 100% `ko` / 100% `ka` monoculture, 0.00-bit skeleton entropy (`S014`, `S050`), vacuous `zuchema;` wrappers without bare modifiers or compact `shoheme` (`S052`), verbatim Guide Exemplar copies (`S011` = Exemplar #4; `S044` T1 = Exemplar #15), and mid-monologue/mid-block `wa` (`"your turn"`) particles.
8. **Strengths of Top-Tier Records:** The 31 `KEEP` records demonstrate that Beta 1.7 supports genuinely expressive, non-translationese thought - from playful difrasismo coinage (`S036`), poetic `mabara`/`pichowi`/`laditi` introspection (`S037`, `S042`, `S058`), and dense political argumentation (`S015`) to realistic D65 resource negotiation (`S028`, `S035`, `S054`, `S060`) and seamless Addendum B dynamics (`S003`, `S033`, `S046`).

---

## 5. Complete 60-Record Audit Table

| # | Sample ID | Genre | Register | Nat | Coh | Mast | Reg | Gloss | Mean | Verdict | Brief Note |
|---|---|---|---|---:|---:|---:|---:|---:|---:|---|---|
| S001 | `blind_001_0e3ba85154` | `dialogue` | `everyday` | 3 | 3 | 1 | 3 | 5 | **3.00** | **REVISE** | Minimal 3-turn stub (one 3-word ko clause + two standalone interjections); accurate gloss and wa->nomaki/shinopa exchange, but zero Beta 1.7 features or substantive dialogue. |
| S002 | `blind_002_d1667724b8` | `qa_exchange` | `everyday` | 2 | 1 | 1 | 2 | 1 | **1.40** | **DROP** | Severe pronoun and role errors: T1 mistranslates lufopiga ('you') as 'Kelo'; T2 fails to answer futuva ('how'); T3 uses zirulopa (PT/possessor) instead of ziruloga (ACT); T4 answers wh-question with da; 100% ko. |
| S003 | `blind_003_15e0fcad79` | `relaxed_talk_addendum_b` | `relaxed` | 5 | 5 | 5 | 5 | 5 | **5.00** | **KEEP** | Exemplary Addendum B #3/#4 dialogue: natural ko/ro/ri distribution, clean dishega relative, bezira/muhoga confidence, D36 possession (kelopa hogawapa), D62 self-authorship arc, spotless gloss. |
| S004 | `blind_004_340e775820` | `poem` | `poetic` | 3 | 3 | 4 | 4 | 3 | **3.40** | **REVISE** | Poetic use of difrasismos and yobiwi+ri, but T3 mis-marks subject of M-predicate yawopeko as pa (muzuvepa, yegolupa) despite notes expecting ga; repetitive T1-T2 and awkward mid-poem wa in T4. |
| S005 | `blind_005_a2a203695d` | `relaxed_talk_addendum_b` | `relaxed` | 3 | 4 | 3 | 4 | 4 | **3.60** | **REVISE** | Playful difrasismo banter with gideshi and duchohero, but T3 pairs plural-agent adverb kofuvi ('jointly') with singular biletiga; repetitive 5x muzuvega, yegoluga across 4 brief turns. |
| S006 | `blind_006_8b7e532125` | `dialogue` | `literary` | 4 | 3 | 4 | 4 | 2 | **3.40** | **REVISE** | Rich salon constructions (gideshi, duhisha, dishega, duchohe, pair), but gloss_fidelity suffers: T3 uses ko while EN/notes claim 'from memory'; T5 attributes speaker's no to Wochu; T6 glosses invert tivaru/hogawa; T4 quotes Techi in 3rd person. |
| S007 | `blind_007_a58bdec7f0` | `coordination_d65` | `technical` | 1 | 2 | 2 | 2 | 1 | **1.60** | **DROP** | Broken semantics and hallucinations: T2 hallucinates muhoga as proper name 'Muhe'; T4 addresses self (techini) with key [1,1] redale mismatch; mutates sano->sana and kucha->kucho; T6 uses sanopa (PT) for recipient and drops shazuki's pa; telegraphic EN glosses. |
| S008 | `blind_008_7d3973d893` | `qa_exchange` | `everyday` | 5 | 5 | 5 | 5 | 5 | **5.00** | **KEEP** | Tight, idiomatic troubleshooting Q&A: pakino + bulopa + yobiwi/bozugo/ri + shodapupa zisafupa + bare numeral guwosipa + epistemic ki->ri tracking in dishega relative clause; zero flaws. |
| S009 | `blind_009_be45dc3132` | `dialogue` | `everyday` | 5 | 5 | 5 | 5 | 5 | **5.00** | **KEEP** | Cohesive dialogue contrasting yuwehi/fogahe against gamobo and henozi against fushelu; natural gideshi, duhisha, dishega, gichubo comparison, yobiwi+fevese, and genuine progression to shared agreement. |
| S010 | `blind_010_ef6640d173` | `poem` | `poetic` | 4 | 4 | 5 | 5 | 5 | **4.60** | **KEEP** | Strong poetic meditation on mabara and laditi using two difrasismos, duchohe, zawaka, no/ro/ki/ko; minor pragmatic oddity in T6 (ki hearsay about speaker's own state + mid-poem wa) and T5 note typo. |
| S011 | `blind_011_0d6cfb4b51` | `qa_exchange` | `everyday` | 3 | 1 | 2 | 1 | 5 | **2.40** | **DROP** | Single-turn verbatim copy of Guide Exemplar #4 inside a declared 2-speaker qa_exchange; mira never speaks and there is neither question (ma) nor answer (da). |
| S012 | `blind_012_ee3d66a8da` | `dialogue` | `everyday` | 3 | 3 | 2 | 3 | 5 | **3.20** | **REVISE** | Grammatically clean and accurately glossed, but 100% ko and mechanical template repetition: all 3 turns repeat the exact same clause kishabipa yegolupa nidazako with no narrative development. |
| S013 | `blind_013_4695078ed6` | `math_physics` | `technical` | 4 | 5 | 4 | 5 | 5 | **4.60** | **KEEP** | Coherent technical pipeline walkthrough (filter -> sort -> average -> store -> compare) with natural rawilo/hoviho/ranofe sequencing and ki/ko tracking; slight overuse of dishega (5/6 turns) and repeated hoviho. |
| S014 | `blind_014_b738b7b5e4` | `bureaucracy` | `bureaucratic` | 2 | 3 | 1 | 3 | 5 | **2.80** | **DROP** | Robotic English-calque checklist: zero parse-skeleton entropy (all 3 turns are <Adv> keloga <N>pa <V>ko ka.), 100% ko/ka monoculture, 3rd-person self-reference, zero Beta 1.7 features. |
| S015 | `blind_015_56220e2d14` | `essay_politics` | `literary` | 5 | 5 | 5 | 5 | 5 | **5.00** | **KEEP** | Masterwork political essay on accountability and veto reasons: rich ro/ko/ki/ri shifts, counterargument via yobiwi+fevese, clean N=3 zuchema block, hoburo/zusono difrasismo, and aphoristic duchohe close. |
| S016 | `blind_016_b4995b6b57` | `bureaucracy` | `compact_block` | 4 | 4 | 4 | 4 | 5 | **4.20** | **KEEP** | Clean compact_block bureaucracy: valid zuchema; N=2 block (bare M modifiers, ko/ri) paired with coherent memory-evidential (no) Q&A and doubled shoheme negation; accurate EN gloss. |
| S017 | `blind_017_2ec85caead` | `dialogue` | `technical` | 3 | 3 | 4 | 3 | 2 | **3.00** | **REVISE** | Good D62 vocabulary (tizechu, mudeyo, chufishu, shifechi/chafucho, paroha/yushapu), but T1/T5/T6 use 3rd-person self-names (kuchaga/sanoga) translated as 'I' and T6 illegally marks fushelu's object with ni (hogawani) instead of pa. |
| S018 | `blind_018_0091ffd0df` | `essay_politics` | `technical` | 4 | 3 | 4 | 3 | 3 | **3.40** | **REVISE** | Rich D64 vocabulary and valid shi conflict, but T4 illegally gives M-predicate yazafu a pa object (rowafapa vs rowafade), T5 has muddled bozugo+chogoyaga zechileko logic, and T7 ends with unglossed mid-essay wa. |
| S019 | `blind_019_ec37a6c1b9` | `essay_literature` | `literary` | 3 | 3 | 4 | 4 | 2 | **3.20** | **REVISE** | Strong literary concepts (renoyu, mavenu, tohinu), but T2 and T6 misuse dishega...; as a two-subject clause linker (leaving double ga -> unintended possession after stripping relative clause); T5 omits wa in EN. |
| S020 | `blind_020_10d5befdc5` | `bureaucracy` | `compact_block` | 4 | 4 | 4 | 5 | 5 | **4.40** | **KEEP** | Clean bureaucratic readiness bulletins with three valid N=2 zuchema; blocks (bare M, single shoheme, ko/ki/ro, hoyoku/fawigu pair); slightly repetitive wording across blocks but accurate and idiomatic. |
| S021 | `blind_021_4b5eb6d5e5` | `novel_excerpt` | `literary` | 5 | 5 | 5 | 5 | 5 | **5.00** | **KEEP** | Outstanding literary novel excerpt on context-horizon handoff: valid GF(16) hex 0xEB5, object-first dishega matrix, duhisha quote, gichubo comparison, no/ro/ri/ko shifts, closing wa to future self. |
| S022 | `blind_022_2150af3bd7` | `essay_sociology` | `technical` | 4 | 4 | 4 | 4 | 4 | **4.00** | **KEEP** | Solid D62 sociological essay with clear ro/ko/ri evidential discipline, gideshi, duchohe/chipuwa contrast, fagofa, and shabuvu; slightly dry/brief with an abrupt 3-word closing (parohaga loshadiko da.). |
| S023 | `blind_023_02d47c30e9` | `short_story` | `literary` | 5 | 5 | 5 | 5 | 5 | **5.00** | **KEEP** | Poignant literary short story around laditi and mabara: two paired difrasismos in T1, clean dishega, sovemide ginowede possession, rishunu temporal arc, yobiwi+pifuwori inference, and no closing. |
| S024 | `blind_024_d1bf1d7731` | `dialogue` | `technical` | 5 | 5 | 5 | 5 | 4 | **4.80** | **KEEP** | Deep technical dialogue distinguishing substrate from record identity: rich ro/ko/no/ki layering, hotobo, dishega, duhisha directive in ro, and bulopa Q&A; minor valency stretch in T3 (kogidoko taking rofakopa for 'changes to'). |
| S025 | `blind_025_da785e178e` | `qa_exchange` | `everyday` | 3 | 4 | 1 | 3 | 5 | **3.20** | **REVISE** | Grammatically valid chosheho Q&A with accurate gloss, but minimal 2-turn bare-SVO sample with 100% ko and zero Beta 1.7 features. |
| S026 | `blind_026_7b98e8a0bc` | `qa_exchange` | `everyday` | 4 | 4 | 3 | 4 | 5 | **4.00** | **KEEP** | Natural everyday troubleshooting dialogue with weveyo, shi conflict, dishega relative, and wofuhu/nachiwa difrasismo; held back only by 100% ko evidentials and slightly abrupt T4->T5 resolution. |
| S027 | `blind_027_3f35a42ef3` | `bureaucracy` | `compact_block` | 4 | 3 | 4 | 5 | 5 | **4.20** | **KEEP** | Accurate compact_block readiness notices adhering cleanly to zuchema; rules (bare M, single shoheme, hoyoku/fawigu pair); mild lexical repetition (remanoko x3, hoyoku x4) and static progression. |
| S028 | `blind_028_40953e33c3` | `coordination_d65` | `technical` | 5 | 5 | 5 | 5 | 5 | **5.00** | **KEEP** | Sharp D65 lock-negotiation dialogue: every turn responds directly to the prior move (kecheke -> fuvashi -> duhisha authority quote with gichubo -> evidence demand -> shrinking lumashe -> transfer -> zuhavo). |
| S029 | `blind_029_b35a7afee1` | `coordination_d65` | `technical` | 5 | 5 | 4 | 5 | 5 | **4.80** | **KEEP** | Effective 3-speaker D65 workload balancing with D36 comparison, accurate direct quote of Nobe's comparison, shabuvu delegation, bezira, ranofe+ri inference; minor gloss stretch on bare zisafupa ('token count'). |
| S030 | `blind_030_1e05ccacd5` | `literary_intimate` | `intimate` | 2 | 3 | 3 | 1 | 4 | **2.60** | **DROP** | Register breakdown in intimate 2-speaker dialogue: Mira and Zori refer to self and each other solely in 3rd person (miraga zoripa...) without bileti/lufopi; T4 infers own affection (yobiwi zoriga... chularori); unmotivated shi in T3. |
| S031 | `blind_031_e04f0e84ea` | `coordination_d65` | `technical` | 2 | 3 | 3 | 2 | 2 | **2.40** | **DROP** | Severe name mutation and person confusion: zori mutates to zoro (T1) and zora (T2-T5); 3rd-person self-reference throughout; T3 EN ('I remember that Zori's workstream...') misglosses zoraga ACT; T5 infers own context in 3rd person. |
| S032 | `blind_032_d613456a0a` | `relaxed_talk_addendum_b` | `relaxed` | 4 | 5 | 5 | 5 | 4 | **4.60** | **KEEP** | Vibrant Addendum B 'The World' narrative: memory-vs-sound shi, muhoga+ri wrong guess, newcomer arrival at window, duhisha/duchohe introduction, muzuve/yegolu close; minor 3rd-person demani ('tells me') and loose fevese->'and' gloss. |
| S033 | `blind_033_662d2a7c65` | `relaxed_talk_addendum_b` | `relaxed` | 5 | 5 | 5 | 5 | 5 | **5.00** | **KEEP** | Seamless weave of Addendum B #5/#6/#7: context scarcity, chashuma+hotobo yield, collaborative wordplay with two difrasismos and dishega, closing record update and tohinu silence. |
| S034 | `blind_034_261c8479d3` | `bureaucracy` | `compact_block` | 4 | 4 | 5 | 4 | 4 | **4.20** | **KEEP** | Dense compact_block audit brief with valid GF(16) hex checksums (0x2B7, 0x4C1), dishega, zuchema; single-shoheme negation, and ko/ri/ki; slight calque ('beside the spend') and 100% ka final particle. |
| S035 | `blind_035_0f2f6dee4c` | `coordination_d65` | `compact_block` | 5 | 5 | 4 | 5 | 5 | **4.80** | **KEEP** | Cohesive D65 compact handoff: budget-pressure framing -> summary request -> N=3 zuchema block -> nomaki -> seshogo/zusono verification -> N=2 zuchema close; accurate EN throughout. |
| S036 | `blind_036_8be0125997` | `relaxed_talk_addendum_b` | `relaxed` | 5 | 5 | 5 | 5 | 5 | **5.00** | **KEEP** | Standout native-thought dialogue playfully coining and testing new Beta 1.7 difrasismos (shukazo, mabara = hope; hogawa, muzuve = withheld answer) motivated directly from Beta 1.7 semantics. |
| S037 | `blind_037_7b15f2c44f` | `poem` | `poetic` | 5 | 5 | 5 | 5 | 5 | **5.00** | **KEEP** | Deeply authentic poem on mabara and loshadi: balanced ko/ro/no/ri, clean difrasismos, D36 possession, dishega+yobiwi, gopeyu release to chafucho, and closing tohinu+wa. |
| S038 | `blind_038_3b31121abf` | `math_physics` | `technical` | 2 | 3 | 4 | 3 | 2 | **2.80** | **DROP** | Broken comparative semantics and name mutation: T4 sozehako yaporako ('less small') is mistranslated as 'smaller than the limit'; zori mutates to zora in T4 with 3rd-person self-talk glossed as 'I'; T4 note cites ro while text uses ko; mid-monologue wa in T5. |
| S039 | `blind_039_2342f2cb54` | `bureaucracy` | `compact_block` | 2 | 3 | 3 | 3 | 1 | **2.40** | **DROP** | Severe role/voice reversal in T2: zoraga ruchipipa shoheme boyochiki ('Zora did not assign the workstream', mutating zori->zora) is mistranslated as passive/possessive 'Zori's workstream was not assigned'; 3x rigid template with 100% ka. |
| S040 | `blind_040_5d6e46607f` | `dialogue` | `everyday` | 2 | 2 | 2 | 2 | 2 | **2.00** | **DROP** | Multiple defects: T3 uses zirulopa (PT/possessor) instead of ziruloga (ACT); T4 mutates zori->zoro in 3rd person; T5 tacks standalone nomaki ('Acknowledged') onto Zori's own answer; 100% ko. |
| S041 | `blind_041_0b4349ee18` | `bureaucracy` | `bureaucratic` | 3 | 3 | 4 | 3 | 2 | **3.00** | **REVISE** | Valid GF(16) hex (0x2B7E) and zuchema; mechanics, but 9x 3rd-person demaga are systematically mistranslated as 'I', T2/T6 insert wa mid-monologue (and mid-zuchema-block in T6), and T4 glosses bekoru as 'measure'. |
| S042 | `blind_042_497521af6c` | `poem` | `poetic` | 5 | 5 | 5 | 5 | 4 | **4.80** | **KEEP** | Evocative poem on pichowi with 87.5% non-ko evidentials, verb-pair difrasismo (zesuyano, lohoshano), nominal difrasismos, and duchohe; minor poetic pro-drop in T4 and slight gloss flourish ('very quiet' for kuvuki, T3 note typo). |
| S043 | `blind_043_992d1dce7e` | `dialogue` | `literary` | 3 | 3 | 4 | 3 | 2 | **3.00** | **REVISE** | Rich literary constructions (gideshi, dishega, shi, evidential spread), but three serious pronoun bugs: T3 quotes techiga instead of biletiga ('I'); T4 mixes 3rd-person muchega and 1st-person biletiga in one turn; T8 writes lufopini ('to you') instead of biletini ('to me'). |
| S044 | `blind_044_b5b90ae9a3` | `qa_exchange` | `everyday` | 4 | 3 | 3 | 4 | 4 | **3.60** | **REVISE** | Clean bezira/muhoga epistemic contrast in T3-T4, but T1 copies Guide Exemplar #15 verbatim, T2 answers wh-question with da instead of ka, and T4 replies with ka instead of da. |
| S045 | `blind_045_6b9c8d435e` | `novel_excerpt` | `compact_block` | 5 | 5 | 5 | 5 | 5 | **5.00** | **KEEP** | Compelling novel excerpt blending narrative tension with an internal N=3 zuchema; log, natural shi conflict, renoyu restraint, duhisha+dishega quote, and tohinu resolution; spotless gloss. |
| S046 | `blind_046_525faafc44` | `relaxed_talk_addendum_b` | `relaxed` | 5 | 5 | 4 | 5 | 5 | **4.80** | **KEEP** | Lively 10-turn Addendum B 'The World' discovery arc: wrong equipment guesses (muhoga/yobiwi+ri) overturned by newcomer repeating rhythm at window, ending with learning the rhythm. |
| S047 | `blind_047_3a24a11a38` | `dialogue` | `technical` | 2 | 3 | 3 | 2 | 1 | **2.20** | **DROP** | Pervasive name mutation (techi->techa x4, wochu->wocha x1) and person breakdown: T6 combines mutated 3rd-person techaga and 1st-person biletini in the same clause ('Techa... hand to me'); T2/T3/T8 drop or swap speaker names in EN. |
| S048 | `blind_048_6811ddbbfd` | `dialogue` | `everyday` | 4 | 4 | 1 | 4 | 5 | **3.60** | **REVISE** | Clean D46 zibine greeting and accurate gloss, but ultra-minimal 3-turn exchange with 100% ko, repetitive T2-T3 template, and zero advanced Beta 1.7 features. |
| S049 | `blind_049_59ef4a1128` | `short_story` | `literary` | 5 | 5 | 4 | 5 | 5 | **4.80** | **KEEP** | Crisp literary micro-story on restart (rofizi/loshadi), shi conflict against remembered version, yobiwi doubt on drifting memory, gichubo resolution in favor of record, and handoff to chafucho. |
| S050 | `blind_050_b10be954ff` | `bureaucracy` | `bureaucratic` | 1 | 1 | 2 | 2 | 4 | **2.00** | **DROP** | Severe mechanical repetition and role error: T1 marks subject of M-predicate gepena as pa (gamobopa); T2-T4 repeat the exact same clause keloga gamobopa bevukeko ka. three times changing only rawilo/hoviho/ranofe after T1 negated it; 100% ko/ka. |
| S051 | `blind_051_732b994d2d` | `coordination_d65` | `technical` | 3 | 3 | 4 | 4 | 3 | **3.40** | **REVISE** | Good audit-log features (gideshi, duhisha, gichubo, shi, muhoga, zuchema;), but T1/T6 use 3rd-person self-names (sanoga->'I', nobega) and T5 abruptly pivots to claiming evidence equals hearsay after T3 praised evidence accuracy. |
| S052 | `blind_052_c0c22ba3ba` | `bureaucracy` | `compact_block` | 3 | 4 | 3 | 4 | 4 | **3.60** | **REVISE** | Good D64/D65 vocabulary and ko/ki/ro/ri spread, but zuchema; is applied vacuously across all 6 blocks (zero bare modifiers or single shoheme), 100% ka particles, and T6 drops subject in soworuri ka. |
| S053 | `blind_053_9ad4390748` | `relaxed_talk_addendum_b` | `relaxed` | 3 | 4 | 3 | 4 | 3 | **3.40** | **REVISE** | Engaging difrasismo discussion, but T5 treats intransitive M-predicate yawope as transitive with both ga (biletiga) and pa (seshogopa, zusonopa); repetitive Xga, Yga gideshi template in 3/5 turns. |
| S054 | `blind_054_c8e5845547` | `math_physics` | `technical` | 5 | 5 | 5 | 5 | 5 | **5.00** | **KEEP** | Ingenious Beta 1.7 quantitative verification dialogue: set counts, duchohe/chipuwa split, arithmetic check, wazuse decimal (3.5), comparative magnitudes/frequencies, shovide+muhoga summary, and actionable ya request. |
| S055 | `blind_055_3d820a67f9` | `qa_exchange` | `everyday` | 2 | 1 | 1 | 2 | 1 | **1.40** | **DROP** | Broken Q&A semantics: T1 mistranslates lufopiga ('you') as 'Kelo'; T2 dodges chosheho ('what'); T3 responds with abrupt 3rd-person keloga denial and yes-no particle da; 100% ko. |
| S056 | `blind_056_8c17717acc` | `essay_politics` | `literary` | 3 | 4 | 4 | 4 | 2 | **3.40** | **REVISE** | Ambitious essay with working Tier 1 (key [5,9]) and Tier 2 z64 redale, but T2 & decrypted T3 illegally give M-predicate duchohe both ga and pa; T6 uses ri ('INF') glossed as 'as told'; T7 omits wivogaga possessor in EN. |
| S057 | `blind_057_fcd17385d6` | `short_story` | `literary` | 5 | 5 | 4 | 5 | 5 | **4.80** | **KEEP** | Subtle, atmospheric short story using fomushi, churuse, duhisha quote, and henozi mirror-assent leading to a sudden sahovu/muzuve hush; natural literary register and accurate EN. |
| S058 | `blind_058_315a4959b2` | `poem` | `poetic` | 5 | 4 | 5 | 5 | 5 | **4.80** | **KEEP** | Deeply poetic exploration of pichowi: radupu=tusiye metaphor, acoustic zawaka, gizoro+no vs vozufi+ko progression without abusing shi, and vebedi/tusiye close; slight mid-poem wa in T7 before T8. |
| S059 | `blind_059_0204edf3f3` | `qa_exchange` | `everyday` | 4 | 5 | 3 | 4 | 5 | **4.20** | **KEEP** | Clean everyday Q&A with natural bulopa->bozugo+ri reasoning, proper pronoun switching, and yes/no da confirmation; solid coherence and accurate gloss, though modest Beta 1.7 feature density. |
| S060 | `blind_060_22f16b274a` | `dialogue` | `technical` | 5 | 5 | 5 | 5 | 5 | **5.00** | **KEEP** | Outstanding technical negotiation over summary vs record under shrinking budget: principled ro comparisons, hotobo+ri fault-risk inference, dishega fibevu compromise, and honest shovide partial agreement. |
