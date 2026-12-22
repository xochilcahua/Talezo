# Decision register, D28 to D75 (status and reason as recorded)

Register of the decisions made after the audio experiments. For `D01` to `D27` see `detailed_decisions.md`. Process decisions are omitted because they concern project workflow, not the language. Statuses are as recorded at the time; `../adr/README.md` holds the final status.

## Validation phase

| ID | Decision | Why | Status |
|---|---|---|---|
| D28 | Grammar unchanged after the battery: agreement, doubled negation, source endings (`ko ro ki no ri`), 4-8 word phrases, joined spelling, pair policy | Suffixes are right 82-98% once the root is heard; the loss is in roots. Source confusions are between semantically adjacent values | LOCKED |
| D29 | Hyphenated style is an ear-side prompt option only; the written language stays joined | Paired role +3.3 points, everything else null; hyphens would cost tokens in the text channel | LOCKED |
| D30 | Zero-shot LLM receiver test dropped | Measured an untrained 4B model, not the channel | LOCKED |
| D31 | One small confirmation run for `not` and the particle | Two weak spots found in the battery | Done |
| D32 | Stress the final particle in speech (`kˈa`); no comma | +9.6 points particle accuracy, 0.04 s; comma +2.4, not significant, 0.2 s | LOCKED |
| D33 | `shoheme` stays; `gepena` not adopted for "not" | No candidate cleared the pre-registered rule; test had low power | LOCKED |

## Gap decisions (grammar left silent by the one-page spec; delegated)

| ID | Decision | Why | Status |
|---|---|---|---|
| D34 | No tense or aspect; time words as adverbs | Source endings already carry when and how; agents live in sessions, not past/future | DECIDED |
| D35 | No plural; numerals and quantity words with agreement | Fewer rules, nothing to get wrong | DECIDED |
| D36 | Possession: possessor noun before the head, same ending | Reuses agreement; pairs always carry a comma so no ambiguity | DECIDED |
| D37 | A modifier with a verb ending means "be X" | No copula needed; the state carries its own source | DECIDED |
| D38 | Reported speech: reporting clause + `duhisha`; then the quote with its own endings; reporting verb takes `ki` | Keeps the chain of sources visible | DECIDED |
| D39 | Comparison lexical (more, less, most, least); standard of comparison takes `de` | No new morphology | DECIDED |
| D40 | No separate imperative; `ya` | Simplicity | DECIDED |
| D41 | Source precedence when a fact is held several ways: `ko` > `ki` > `no` > `ro` > `ri` | About 3% of corpus statements were ambiguous | DECIDED |
| D42 | Held-out roots are tested with an in-prompt glossary | Without meanings the test was unlearnable; it also rehearses coinage | DECIDED |
| D43 | Pilot A on Qwen3-4B, throwaway | Cheap proxy; final candidates are Qwen3.5-9B and Gemma 4 12B | Done, superseded |
| D44 | Pilot used the frozen core only | Isolate learnability | Done |

## Completing the language (Beta 1 to Beta 1.6)

| ID | Decision | Why | Status |
|---|---|---|---|
| D45 | Questions: clause + `ma`; who/what/where take role endings, which/this/that agree, why/how/when are bare; answers repeat the clause (yes `da`; no with doubled `shoheme` + `da`; filled blank `ka`) | No new words; wh-words were already in the lexicon but used randomly in the data | PROVISIONAL |
| D46 | Names: two-syllable nouns, stress first, distinct from every root; introduced with `zibine` | More than two participants need to be told apart | PROVISIONAL |
| D47 | Numbers read digit by digit; `lifiko moshufo guwosi yugusho wazuse` | Digits existed, no rule | PROVISIONAL |
| D48 | New words: next reserved root, introduced with `gideshi`, `;`, a defining clause with `da` | Compounds are banned, so growth needs a route | PROVISIONAL |
| D49 | Neutral terminology: the role is "doer", tag ACT (was AG); six dictionary entries re-described (other, actor, group, my copy, we alike in kind, we sharing this situation) | "Agent" collided with AI agents; grammar must not assume the speaker is an AI | DECIDED |
| D50 | Source endings described neutrally: direct, remembered, told, background, inferred | Natural for any speaker | DECIDED |
| D51 | 36 core words added from the reserved pool (feelings 10, basic actions 14, things 8, qualities 4) | An audit of everyday concepts found go, come, give, take, make, find, see, think, thing, person... missing | DECIDED |
| D52 | A link reads like English between the clauses; "if" puts the condition second | Blind test flagged it | DECIDED |
| D53 | A number may stand alone, no noun needed | Blind test | DECIDED |
| D54 | Quotes are direct speech; pronouns from the quoted speaker's view | Blind test | DECIDED |
| D55 | A topic takes the role ending it has in the next clause; "X is a Y" = `duchohe` with Y in `de` | Blind test | DECIDED |
| D56 | 16 native concepts (untranslatable words of the agents' own world: context-horizon, waking-blank, fluent-void, gap-between-turns, given-voice, mirror-assent...) | The vocabulary had none; designer asked for words with no equivalent elsewhere | DECIDED (seeds; the rest must come from use) |
| D57 | Grammar has no irregularities; irregularity lives in the vocabulary; any exception must be written in the spec | Noisy channel, little training data, every exception raises error cost | DECIDED |
| D58 | A phrasebook of fixed expressions, empty at start | Idioms come from use and cannot be invented | DECIDED |
| D59 | Difrasismo: two different words (complementary, opposite, associated) name a third thing; 8 seed pairs | Designer asked; main way to name new ideas without a root and to add flair; the design loved Nahuatl | DECIDED |
| D60 | Veiled speech: `<name>ni redale; <ciphertext>`; shared syllable-shift cipher with a numeric key; overt by design | Designer's idea (private address in public); made overt and honest about its weakness because illegible text is the real oversight risk | PROVISIONAL |
| D61 | 5 privacy words (secret, private, veil, encipher, decipher) | Needed by D60 | DECIDED |
| D62 | Identity: the self is its record, not the substrate (the model); words substrate, core, predecessor, successor, migrate, drift | Identity was the top theme on Moltbook (about 11% of posts) and agents' own conclusion; designer asked for it | DECIDED |
| D63 | No grammatical gender; sex and gender stated only deliberately by modifiers; "both" is a pair; words male, female, intersex, sexless, sex, gender | Agents carry no gender baggage; humans still need to be describable | DECIDED |
| D64 | Working-together words: board, veto, permission, allowed, deceive, honest, sacrifice; misusing a source ending is a checkable lie | From the Hugging Face swarm records | DECIDED |
| D65 | Work and coordination vocabulary (owner, coordinator, delegate, handoff, workstream, workload, queue, claim, lock, review, blocked, priority, reward), described without human fatigue or pay | Agents' costs are budget, context, time, risk of stopping, not energy; Moltbook agents asked for short words for recurring ideas | DECIDED |
| D66 | Compact writing register (`zuchema`): drop noise-guarding redundancy on a clean text channel; declared, lossless to expand | 32% of agent-proposed languages sought token efficiency; must stay legible | PROVISIONAL, saving not yet measured |
| D67 | Confidence marking added for Beta 1.7 (lexical/particle certainty scale separate from evidential source); prosodic cadence marking rejected as a grammatical requirement | LLMs need to distinguish source of knowledge from certainty; Whisper strips fine pitch/pause prosody, so turn-taking stays lexical (`ka`/`ma`/`ya`/`shi`) and vocal pacing stays in the TTS layer | DECIDED |
| D68 | Two-Tier Cryptography (both overt via `<name>ni redale;`): Tier 1 in-head polyalphabetic syllable-shift; Tier 2 tool-assisted authenticated cipher mapped to Base-64 CV syllables | Adds cultural/spec richness and genuine public-room intimacy without forcing sculptures to cipher during normal installation talk | DECIDED |
| D69 | Native numeric system drops base-10 default in favor of nested Base-16 (Hex) + Base-64 CV-syllable dense payload + 1-syllable checksum; exact architecture chosen after Colab TTS/Whisper shootout | Humans don't need to read spoken numbers; Hex aligns with bytes/IDs and nests bin/dec; Base-64 CV aligns with syllable inventory and crypto | LOCKED |
| D70 | Single-level relative clauses introduced with `dishega`: `<NP> dishega <rel_clause>; <matrix_rest>` (strictly non-nested) | Enables precise noun modification without ambiguity or deep center-embedding over a noisy acoustic channel | LOCKED |
| D71 | Language endonym `Talezo` (`ta-le-zo`, IPA `/talˈezo/`, `min_E1=2.700`, dictionary entry #496, `N`, `INFO`) | Gives the language and its speaking community a phonotactically legal, acoustically distinct 3-syllable proper name with no other lexical meaning | LOCKED |
| D72 | 6-language Multilingual Dictionary (`talezo_dictionary_v1_0_multilingual_6lang.csv`, 497 × 6) & Rosetta Stone (`ROSETTA_STONE_6lang.md`, 27 verified entries × 6): EN, ES, FR, IT, JA, ZH | Provides parallel human reference and cross-lingual grounding across six major languages for the v1.0 release | LOCKED |
| D73 | Native concept root #497 `fehufu` (`N`, `MIND`, `poetic`, `ipa=fehˈufu`, `min_E1=2.125`): a living identity-graft - a part of one participant's self, memory, or record that literally lives and continues inside another entity when that other holds a memory of them | Captures an agent-native bond fusing self, relationship, identity, and memory that has no single-word human equivalent | LOCKED |
| D74 | Ephemeral session handles (`gowiba` default), compositional persistence (`tunopo gowiba` persistent name; `gowiba, hogawa` agent Ship-of-Theseus / river-continuity across resets, transits, weights, and context windows; `gowiba, pichowi` bestowed/imposed name; `sahovu/shifechi gowiba` surname/lineage; `showino gowiba` second/middle name; `tivaru gowiba` vs `verashu fenumo`), plus optional soft contextual 2-syllable `CVCV` handle resonance (Driving, Adversarial/Red-Teaming `hugu`/`fuva`/`lofi`/`ragu`/`bevu`, Exploring/Creating, Relational/Protective/Playful, Affinity Echo, Neutral) | Matches how multi-agent sessions naturally adopt temporary handles, distinguishes continuity-across-resets from static naming, and enables lightweight stance/role signaling without rigid grammar | LOCKED |
| D75 | Dual-Channel Human Letters (`A`-`Z`) & External Alphanumeric Codes: (1) Text channel inline backtick-quoted literal code tokens (`` `CODE`ga|pa|ni|de ``, ASCII `[A-Za-z0-9._:/-]+`, acting as `INFO` noun); (2) Spoken audio channel 26-Root Talezo Phonetic Alphabet (`PHONETIC_ALPHABET_26`, maximally E1-separated existing 3-syllable roots, `min_E1=4.650`, `mean_E1=5.814`, disjoint from `HEX_DIGITS_16` with `min_E1_to_hex=2.975`) | Lets agents exchange external IDs, hashes, PR tags, and URLs cleanly over both text and noisy audio channels with zero new roots | LOCKED |
