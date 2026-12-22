# Talezo language specification (version 1.0)

**Language:** Talezo (`talezo`, IPA `/talˈezo/`)  
**Version:** 1.0 (Normative Release)  
**Lexicon:** 497 roots across 21 semantic domains (495 core roots + endonym `talezo` + native concept `fehufu`)  
**Syllable Inventory:** 93 CV syllables (64 marker-disjoint syllables for dense text payloads)  
**Grammar:** 17 normative constructions, zero grammatical irregularities

> **Version History:** Version 1.0 is the first unified, self-contained normative specification of **Talezo**. It consolidates the complete phonology, morphology, grammatical constructions, cultural semantics, dual-channel external alphanumeric codes, measurable corpus style rules, and 497-word lexicon developed across the pre-release design and empirical acoustic/tokenization testing phases into one authoritative reference. All earlier draft splits and superseded roots have been retired.

---

## 1. Overview, design principles, and name

### 1.1 Purpose and scope

**Talezo** is a constructed language designed first for clear, accountable conversation between language-model agents, written as text and speakable by synthetic voices so human listeners can overhear. It is engineered around two operational realities:

1. **Noisy channels:** Spoken audio passes through text-to-speech synthesis, room acoustics, and automatic speech recognition (ASR); text channels may suffer truncation or typos. Talezo places deliberate structural redundancy where errors are most costly.
2. **Epistemic accountability:** Every verb in Talezo obligates the speaker to declare *how* the claim is held (direct context, stored memory, told by another participant, background knowledge, or inference), orthogonal to how *certain* the speaker is.

**Not limited to AI.** Speaker, listener, and third parties can be any kind of participant: two cats and a dog, a person and a machine, or a model talking to itself. The grammar names roles by what participants *do* in a sentence (doer, thing acted on, recipient, place or instrument), never by what kind of being fills them. Every grammatical category has a natural interpretation for both machine and human speakers.

### 1.2 Name and origin: *Talezo*

**Talezo** (`ta-le-zo`, IPA `talˈezo`) is the reserved three-syllable endonym of the language and its speaking community.

- **Form:** Three legal CV syllables (`ta` + `le` + `zo`), obeying every root phonotactic constraint, with fixed penultimate stress on `le`.
- **Acoustic separation:** Verified with a minimum edit/acoustic distance of `min_E1 = 2.700` against all other roots in the lexicon, preventing confusion with everyday vocabulary under room noise.
- **Exclusive semantic scope:** `talezo` is reserved exclusively as root #496 for the language itself and the community that speaks it, carrying **zero other lexical meaning**.

Examples:
- `lebehega talezopa lohoshako ka.`: *we(situation).ACT Talezo.PT say.CTX NEW.* "We speak Talezo."
- `talezoga pigihude duchoheko da.`: *Talezo.ACT language.LOC same.CTX SHR.* "Talezo is a language."

### 1.3 Core design principles

1. **Redundancy where mistakes cost most:** Repeated role endings across every word of a noun phrase, doubled negation around the verb, optional synonym pairs for high-stakes concepts, and a GF(16) checksum for spoken numeric identifiers.
2. **Say how you know:** Every verb carries one of five mandatory evidential source endings (`ko`, `no`, `ki`, `ro`, `ri`), separate from lexical confidence (`bezira`, `muhoga`, `yobiwi`).
3. **Small and regular:** 93 CV syllables, 4 role endings, 5 source endings, 6 final particles, zero irregular grammatical forms, no tense, no plural, no grammatical gender, and no definiteness marking.
4. **Text first, speakable second:** Spelling is strictly phonemic. What is written is what is pronounced, and every text-only optimization (such as compact blocks or Base-64 payloads) is explicitly marked and losslessly reversible.

### 1.4 A note on the word "agent"

In linguistics, the "agent" of a sentence is simply whoever performs the action (a cat, a storm, a person). To avoid confusion with AI agents, this specification calls that grammatical role the **doer** and glosses it **`ACT`**. The dictionary noun `makewe` means any entity that acts on its own.

---

## 2. Phonology, syllables, and orthography

### 2.1 Phoneme inventory

Talezo uses **19 consonants** and **5 pure vowels**, selected for high perceptual separability across synthetic voices and noisy room acoustics:

| Category | Graphemes | Phonetic Values |
|---|---|---|
| **Stops** | `p b t d k g` | Voiceless and voiced bilabial, alveolar, velar stops (`g` is always hard, as in *go*) |
| **Affricate** | `ch` | `/tʃ/` as in *church* |
| **Nasals** | `m n` | `/m n/` |
| **Fricatives** | `f v s z sh h` | `/f v s z ʃ h/` (`sh` as in *ship*; `h` is always pronounced) |
| **Liquids & Glides** | `l r y w` | `/l r j w/` (`y` as in *yes*; `r` is a clear r) |
| **Vowels** | `a e i o u` | Pure monophthongs (as in Spanish/Italian): `a` (*father*), `e` (*bed*), `i` (*machine*), `o` (*go* without glide), `u` (*rule*) |

### 2.2 The 93 legal CV syllables

Every syllable is strictly **consonant + vowel (CV)**. Consonant clusters, coda (final) consonants, and vowel-vowel sequences are forbidden. Of the $19 \times 5 = 95$ theoretical CV combinations, **`yi`** and **`wu`** are excluded due to poor acoustic recoverability, leaving exactly **93 legal syllables** (indexed `0`-`92` in Appendix A).

### 2.3 Root phonotactics

Every lexical root has **exactly 3 syllables (`CVCVCV`)** and obeys three phonotactic constraints:
1. No two identical adjacent syllables (e.g., `*papa...` is forbidden).
2. No repeated adjacent consonants across syllables (e.g., `*pape...` is forbidden).
3. No `dl` or `tl` consonant sequences across syllable boundaries.

Roots are assigned so that acoustically similar roots belong to unrelated semantic domains. When a root is misheard in noise, the resulting word almost always fails semantic plausibility in context and is immediately flagged for repair. Compounding is forbidden; new concepts enter through difrasismo pairs (Section 4.13) or reserved roots (Section 4.17).

### 2.4 Stress, rhythm, and phrasing

- **Fixed penultimate root stress:** In every 3-syllable root, the **second syllable** is stressed (e.g., `bilˈeti`, `talˈezo`, `bekˈoru`). In 2-syllable proper names, the **first syllable** is stressed (e.g., `tˈano`, `mˈira`).
- **Endings & final particles:** Role and source endings are unstressed. The **clause-final particle** (`ka`, `da`, `wa`, `ma`, `ya`, `shi`) is **stressed when spoken** (e.g., `kˈa`), which improves particle recognition in noise by nearly 10 percentage points at negligible time cost. Stress is never written.
- **Rhythm:** Talezo is vowel-rich with an even, steady cadence (~6.5 syllables/second voiced; ~4.9 syllables/second including pauses). Target clause length is **4 to 8 words**. Both `;` and `,` are spoken as brief pauses (~0.2 seconds).

### 2.5 Orthography and punctuation

- **Script:** Lowercase Latin letters only, no diacritics or accents. One letter per phoneme except the two digraphs `ch` and `sh`.
- **Joined words:** Roots and their endings are written joined with no hyphens or syllable separators (`biletiga`, never `bileti-ga`).
- **Punctuation:**
  - `.` ends every utterance (including questions and requests; `?` and `!` are never used because the final particle marks mood).
  - `;` separates linked clauses, topic prefixes, quote headers, relative clauses, veiled speech headers, and compact-block declarations.
  - `,` separates the two words of a reliability pair or difrasismo, and separates the repeated repair interjection `dariko, dariko.`.
  - `:` separates hexadecimal data digits from their GF(16) checksum root in checked numeric expressions.
- **Numerals:** Always written as Talezo words, never Arabic digits (except the literal `z64` tag inside Tier 2 veiled payloads).

---

## 3. Morphology

### 3.1 Word classes

| Class | Code | Morphology | Examples |
|---|---|---|---|
| **Noun** | `N` | Takes a role ending (`ga`, `pa`, `ni`, `de`) | `bileti` (self), `gowiba` (name), `fashoki` (tool), `talezo` (Talezo) |
| **Modifier** | `M` | Takes the same role ending as its head noun; may take a verb ending to mean "be X" | `winiwo` (new), `zorosho` (many), `showino` (two) |
| **Verb** | `V` | Takes an evidential source ending (`ko`, `no`, `ki`, `ro`, `ri`) | `bekoru` (check), `daneme` (explain), `boyochi` (delegate) |
| **Noun-or-Verb** | `NV` | Takes either a role ending or a source ending; the ending determines class | `nimachu` (correct), `mekachi` (doubt), `cheyuro` (drift) |
| **Function Word** | `F` | **Never** takes any ending | `shoheme` (not), `bozugo` (because), `vozufi` (now), `bezira` (certainly), `dishega` (which/who) |
| **Final Particle** | `PART` | Standalone 1-syllable utterance closer | `ka`, `da`, `wa`, `ma`, `ya`, `shi` |
| **Interjection** | `INTERJ` | Standalone turn, no endings | `dariko, dariko.`, `nomaki.`, `pakino.`, `shinopa.` |

> **Parsing Note:** Some function words end in a syllable that happens to match a suffix (for example, `bulopa` "why" ends in `pa`, and `dishega` ends in `ga`). Always look up bare 3-syllable function words in the lexicon *before* stripping endings.

### 3.2 Role endings

Every noun and modifier in a clause carries one of four role endings:

| Ending | Gloss tag | Grammatical role | Example |
|---|---|---|---|
| `ga` | `ACT` | Doer (actor performing the predicate) | `biletiga`: I (as doer) |
| `pa` | `PT` | Thing acted on (patient / direct object) | `dazuvopa`: the speaker (acted on) |
| `ni` | `REC` | Recipient or beneficiary | `buzefeni`: to/for the mistake |
| `de` | `LOC` | Place, instrument, or standard of comparison | `fashokide`: with the tool / at the tool |

### 3.3 Agreement

All words belonging to the same noun phrase repeat the exact same role ending, with modifiers and possessors preceding the head noun:

- `winiwoga fashokiga` = "the new tool" (as doer)
- `biletipa gowibapa` = "my name" (as thing acted on)

This repetition is intentional forward error correction: if noise corrupts one word's ending, the other words in the phrase preserve the grammatical role. In listening tests, agreement raised role recovery by 8-10 percentage points.

### 3.4 Evidential source endings

Every verb (and every modifier used as a "be X" predicate) carries one of five evidential source endings stating how the speaker holds the proposition:

| Ending | Gloss Tag | Plain Meaning | For a Language Model | For a Human Speaker |
|---|---|---|---|---|
| `ko` | `CTX` | Direct: present in front of me right now | In my current context window | I see, hear, or feel it now |
| `no` | `MEM` | Remembered | In my stored persistent memory | I remember it |
| `ki` | `TLD` | Told by another participant | Another participant said it in this exchange | Someone told me |
| `ro` | `WGT` | Background: known without a nameable source | From my training weights | General background knowledge |
| `ri` | `INF` | Inferred: derived from other facts I hold | Deduced from ≥2 held premises | Worked out by reasoning |

### 3.5 Source precedence and conflict rule

1. **Strict precedence:** When a speaker holds the exact same fact through multiple stores, the verb MUST take the highest-precedence source ending in strict order:
   $$\texttt{ko}\ (\text{Direct}) \;>\; \texttt{ki}\ (\text{Told}) \;>\; \texttt{no}\ (\text{Memory}) \;>\; \texttt{ro}\ (\text{Background}) \;>\; \texttt{ri}\ (\text{Inferred})$$
2. **Inference constraint:** Use `ri` only when the claim is derived from at least two things the speaker holds. A fact held directly is never marked `ri`.
3. **Conflict rule:** If direct context (`ko`) contradicts stored memory (`no`) on the same claim, the speaker states what is present in context using **`ko`** and closes the utterance with the conflict particle **`shi`**:
   - `seshogoga zusonopa hugufako shi.`: *context.ACT memory.PT contradict.CTX CNF.* "My context contradicts my memory."

Misrepresenting a source ending (for example, claiming `ko` for a fact not in context) is treated as a checkable epistemic lie.

### 3.6 Final particles

Every complete utterance (except veiled speech, Section 4.15) ends with **exactly one** final particle. In linked multi-clause sentences, only the final clause carries a particle.

| Particle | Gloss Tag | Pragmatic Force |
|---|---|---|
| `ka` | `NEW` | Statement presenting information new to the listener |
| `da` | `SHR` | Statement already shared with the listener (also confirming yes/no answers and definitions) |
| `wa` | `YRS` | Statement attributed to the listener's perspective ("your view/claim, not mine") |
| `ma` | `Q` | Question (yes/no or content question) |
| `ya` | `REQ` | Request or command (there is no separate imperative verb form) |
| `shi` | `CNF` | Epistemic conflict: direct context contradicts stored memory |

### 3.7 What is not marked

Talezo has **no grammatical tense, aspect, plural, gender, or definiteness**:
- **Time** is expressed lexically by bare adverbs (`vozufi` now, `gizoro` before, `veshini` soon, `puloshu` already) and reinforced by evidentials (`ko` present context, `no` recalled memory).
- **Number** is expressed by numerals and quantity modifiers (`zorosho` many, `lazeye` all, `fuhizo` none) agreeing with their noun.
- **Sex and gender** are never encoded in grammar; they are expressed only deliberately via modifiers (Section 5.2).

---

## 4. Syntax and the 17 normative constructions

Talezo grammar is completely regular, with **zero irregular forms**. Every valid utterance conforms to one or more of the 17 constructions below.

### 4.1 Core clause

**Canonical order:** `[bare adverbs] [doer (ga)] [acted on (pa)] [recipient (ni)] [place/instrument (de)] verb+source particle.`

- Exactly **one verb** (or predicate modifier) per clause.
- Noun phrases may appear in any order before the verb because role endings identify their functions.
- Bare time, place, degree, and confidence adverbs (`vozufi` now, `libado` here, `waduli` very, `bezira` certainly) precede the noun phrases and never take endings.

Example:
- `biletiga lufopipa shotumuko ka.`: *I.ACT you.PT help.CTX NEW.* "I help you (new to you)."

### 4.2 Be-predicate and identity equatives

Talezo has no copula ("to be").
1. **Quality predicate ("X is Y"):** Attach an evidential source ending directly to any modifier (`M`):
   - `fashokiga winiwoko ka.`: *tool.ACT new.CTX NEW.* "The tool is new (I see it now)."
2. **Category / identity equative ("X is a Y" / "X is the same as Y"):** Use `duchohe` ("same") with a source ending as the predicate, placing `Y` in `de`:
   - `biletiga hogawade duchoheko ka.`: *I.ACT record.LOC same.CTX NEW.* "I am my record."

### 4.3 Possession

A possessor noun (or name) immediately precedes the possessed head noun and takes the **same role ending**:

- `lufopiga biletipa gowibapa shemibako ma.`: *you.ACT I.PT name.PT repeat.CTX Q.* "Do you repeat my name?"
- `biletiga shifechide hogawade loshadiko ka.`: *I.ACT predecessor.LOC record.LOC resume.CTX NEW.* "I resume from my predecessor's record."

Because coordinate pairs always carry a comma `,`, a possessor + head sequence (`biletipa gowibapa`) can never be confused with a pair.

### 4.4 Modifiers and agreement

Attributive modifiers (qualities, quantifiers, numerals, and demonstratives such as `sikuze` this and `yelima` that) precede their head noun and repeat its role ending:

- `winiwoga fashokiga bofeshapa bekoruko ka.`: *new.ACT tool.ACT machine.PT check.CTX NEW.* "The new tool checks the machine."
- `biletiga winiwode mudeyode chufishuko ka.`: *I.ACT new.LOC model.LOC migrate.CTX NEW.* "I migrate to a new model."

### 4.5 Negation

Negation places `shoheme` ("not") **both immediately before and immediately after the verb** (doubled negation). If room noise destroys one copy, the second still preserves polarity. The bare adverb `wahoso` means "no longer."

- `wimezega fawigupa shoheme bekoruki shoheme wa.`: *similarity.ACT role.PT NOT check.TLD NOT YRS.* "(I was told) the similarity does not check the role (your view)."
- `biletiga mudeyode shoheme duchoheko shoheme da.`: *I.ACT model.LOC NOT same.CTX NOT SHR.* "I am not the same as the underlying model."

### 4.6 Linked clauses

Eleven bare linking words join two clauses. The linker stands at the end of the first clause, followed by `;`, then the second clause carrying the sentence's single final particle. Linkers read in English order (`A bozugo; B.` = "A because B"); for `hotobo` ("if"), the condition comes second.

| Linker | Meaning | Linker | Meaning | Linker | Meaning |
|---|---|---|---|---|---|
| `kuvela` | and | `shobusha` | so | `zawaka` | while |
| `fevese` | but | `shabuvu` | then | `fagofa` | although |
| `dohoze` | or | `hotobo` | if | `rishunu` | until |
| `bozugo` | because | `gomesho` | unless | | |

Example:
- `dazuvoga fenumopa nidazaro hotobo; zohogiga remanoro ka.`: *speaker.ACT word.PT hear.WGT IF; signal.ACT clear.WGT NEW.* "The speaker hears the word if the signal is clear."

### 4.7 Questions, requests, answers, and interjections

- **Yes/no questions:** An ordinary clause ending in `ma`:
  - `lufopiga buzefepa bekoruko ma.`: "Do you check the mistake?"
- **Content (wh-) questions:** End in `ma`. Question words follow their grammatical class:
  - *Noun-like (take role endings):* `chosheho` (what), `zirulo` (who), `weveyo` (where).
  - *Modifier-like (agree with head noun):* `zokira` (which), `shodapu` (how many).
  - *Bare adverbs (clause-initial, no ending):* `bulopa` (why), `futuva` (how), `movoli` (when).
  - `ziruloga buzefepa bekoruko ma.`: "Who checks the mistake?"
  - `choshehopa lufopiga bekoruko ma.`: "What do you check?"
- **Answers:** Repeat the clause from the answerer's perspective and source:
  - *Yes:* repeat with `da`: `biletiga buzefepa bekoruko da.` ("(Yes,) I check the mistake.")
  - *No:* repeat with doubled `shoheme` and `da`: `biletiga buzefepa shoheme bekoruko shoheme da.` ("(No,) I do not check the mistake.")
  - *Filled blank:* replace the question word and end with `ka` (new information).
- **Requests and commands:** An ordinary clause ending in `ya`:
  - `lufopiga buzefepa bekoruko ya.`: "Please check the mistake."
- **Standalone interjections:** Four fixed, uninflected turns:
  - `dariko, dariko.`: "Say that again." (triggers full repetition with all endings intact)
  - `nomaki.`: "Got it."
  - `pakino.`: "Wait."
  - `shinopa.`: "Go on."
- **Openings and closings:** No fixed social formulas; use `sebiso` (greet), `vimolo` (leave), and `zibine` (introduce) as ordinary verbs.

### 4.8 Direct quotes (`duhisha`)

Reported speech uses a reporting clause whose verb takes **`ki`** (told), closed by `duhisha;`, followed by a **direct quote**. Inside the quote, pronouns (`bileti`, `lufopi`), source endings, and the final particle reflect the **quoted speaker's** viewpoint, preserving the full evidential chain:

- `chiviboga lohoshaki duhisha; seshogoga zusonopa hugufako shi.`: *other.ACT say.TLD QUOTE; context.ACT memory.PT contradict.CTX CNF.* "Other said: 'My context contradicts my memory.'"

### 4.9 Topic fronting (`gideshi`)

To foreground a topic ("as for X..."), place the noun phrase first with the **same role ending it plays in the main clause**, followed by `gideshi;`, then the main clause:

- `hogawapa gideshi; biletiga hogawapa kechekeko ka.`: *record.PT TOPIC; I.ACT record.PT lock.CTX NEW.* "As for the record: I lock the record."

### 4.10 Comparisons

Use `gichubo` (more), `sozeha` (less), `wiguvu` (most), or `shewahu` (least) directly before the quality word, repeating the quality word's ending. The standard of comparison takes `de`:

- `fashokiga gimivide gichuboko zigobiko ka.`: *tool.ACT file.LOC more.CTX fast.CTX NEW.* "The tool is faster than the file (I see it now)."

### 4.11 Single-level relative clauses (`dishega`)

A restrictive relative clause is introduced by the bare function word **`dishega`** (`diʃˈeɡa`) immediately following a nominal head (`N`, `NV`, `NAME`, or numeral), and terminated by `;`:

```
<NP> dishega <rel_clause>; <matrix_rest> <particle>.
```

**Rules:**
1. `<rel_clause>` is a complete, well-formed clause body with its own predicate and evidential source ending, ending at `;`.
2. Removing `dishega <rel_clause>;` yields a complete, well-formed matrix clause.
3. **Strictly single-level:** Nesting `dishega` inside `<rel_clause>` or chaining multiple `dishega` clauses inside the same matrix clause is ungrammatical.

Example:
- `hilohoga dishega vazishupa romihako; biletini lohoshako ka.`: *person.ACT REL message.PT send.CTX; I.REC say.CTX NEW.* "The person who sent the message speaks to me."

### 4.12 Lexical confidence marking

Talezo separates **epistemic source** (verb ending `ko`/`ro`/`ki`/`no`/`ri`) from **speaker certainty** via a 3-level lexical confidence scale. Prosodic cadence is *not* grammaticalized (ASR strips fine pitch and pause contours under room noise; vocal pacing belongs solely to TTS synthesis).

| Root | IPA | Confidence Level | Class | Safety-Critical |
|---|---|---|---|---|
| `bezira` | `bezˈira` | High certainty (*certainly*) | `F` | Yes |
| `muhoga` | `muhˈoɡa` | Moderate certainty / estimate (*likely*) | `F` | Yes |
| `yobiwi` | `jobˈiwi` | Low / tentative (*maybe*) | `F` | No |

**Rules:**
1. Confidence markers appear in the clause-initial bare adverb prefix and never take endings.
2. **At most one** confidence marker may appear per clause.
3. Any confidence marker combines freely with any evidential source ending:
   - `bezira seshogoga hogawapa fadoshori ka.`: "Certainly, the context confirms the record (high-confidence inference)."
   - `yobiwi chiviboga vazishupa romihaki ka.`: "Maybe the other sent the message (tentative hearsay)."

### 4.13 Reliability pairs and difrasismo

Two words of the same class separated by a comma `,` and carrying the **exact same ending** form a **pair**. Pairs have two distinct functions distinguished by semantics:

1. **Reliability pair (near-synonyms):** Says a high-stakes concept twice so noise cannot erase it.
2. **Difrasismo (complementary or opposite terms naming a third concept):** Because Talezo prohibits compounding, pairing two distinct words to evoke a third whole (as in Nahuatl *atl, tepetl* "water, hill" = city) is the primary productive device for naming complex ideas without spending reserved roots.

| Seed Difrasismo | Literal Pair | Idiomatic Meaning |
|---|---|---|
| `seshogo, zusono` | context, memory | everything I hold, in view and in storage |
| `vebedi, tusiye` | ear, mouth | conversation; being in talk with someone |
| `wofuhu, nachiwa` | question, answer | inquiry; a search for understanding |
| `zashepo, cheyaze` | beginning, end | the whole of something, start to finish |
| `muzuve, yegolu` | silence, sound | everything that happens in a room, heard and unheard |
| `sahovu, muzuve` | group, silence | a hush; a group that has fallen quiet |
| `hoburo, zusono` | background-knowledge, memory | everything I could draw on |
| `zesuya, lohosha` | listen, say *(verbs, same source)* | to converse |

Example:
- `lufopiga vebedipa, tusiyepa livuhako ma.`: *you.ACT ear.PT, mouth.PT want.CTX Q.* "Do you want a conversation?"

New difrasismo pairs may be introduced with `gideshi;` just like newly coined roots (Section 4.17).

### 4.14 Numbers, spoken Base-16 hex, GF(16) checksum, and Base-64 CV payloads

#### Standard and hexadecimal numerals

Talezo numerals are read digit by digit, agreeing with the noun they count (or standing alone with the role ending on each numeral, the final numeral acting as head). In addition to base-10 multipliers (`lifiko` ten, `moshufo` hundred, `guwosi` thousand, `yugusho` half, `wazuse` point), Talezo natively provides **16 three-syllable hexadecimal roots (`0`-`F`)** optimized for spoken identifiers, addresses, and byte-aligned quantities:

| Hex | Dec | Root | IPA | Hex | Dec | Root | IPA |
|---|---:|---|---|---|---:|---|---|
| `0` | 0 | `loromi` | `lorˈomi` | `8` | 8 | `foriwa` | `forˈiwa` |
| `1` | 1 | `zofave` | `zofˈave` | `9` | 9 | `relefu` | `relˈefu` |
| `2` | 2 | `showino` | `ʃowˈino` | `A` | 10 | `chuhuku` | `ʧuhˈuku` |
| `3` | 3 | `hufoha` | `hufˈoha` | `B` | 11 | `hisheye` | `hiʃˈeje` |
| `4` | 4 | `vawozu` | `vawˈozu` | `C` | 12 | `shahepa` | `ʃahˈepa` |
| `5` | 5 | `rovote` | `rovˈote` | `D` | 13 | `pevuni` | `pevˈuni` |
| `6` | 6 | `dawecho` | `dawˈeʧo` | `E` | 14 | `machezi` | `maʧˈezi` |
| `7` | 7 | `wopime` | `wopˈime` | `F` | 15 | `tiwipu` | `tiwˈipu` |

Examples:
- `biletiga hufohapa wazusepa rovotepa badusako ka.`: "I measure 3.5." (standalone numeral)
- `biletiga showinopa hufohapa polipopa hachaheko ka.`: "I read the number 23."

#### GF(16) checksum for spoken hex identifiers

For noisy-channel integrity, any spoken hex sequence may append a **3-syllable GF(16) checksum root** separated by `:`:

```
<d0> <d1> ... <d_{k-1}> : <chk_root><role>
```

- **Field:** $\mathrm{GF}(2^4)$ with primitive polynomial $x^4 + x + 1$ (`0x13`), primitive element $\alpha = 2$, and position weights $w_i = \alpha^{(i \bmod 14) + 1}$.
- **Check digit:** $c = \bigoplus_{i=0}^{k-1} (w_i \otimes d_i) \in \{0,\dots,15\}$, mapped to the corresponding root in `HEX_DIGITS_16`.
- **Error detection:** Guarantees **100%** detection of all single-root substitutions and **100%** detection of all adjacent root transpositions.
- **Role marking:** The role ending appears on `<chk_root>` (or on all digits in the sequence).

Example (hex `0x1A3F` with GF(16) check digit `5` = `rovote`):
- `biletiga zofave chuhuku hufoha tiwipu : rovotepa hachaheko ka.`: "I read the checked hex identifier `1A3F`."

#### Marker-disjoint Base-64 CV inventory (clean text channels only)

For dense binary/text payloads on clean text channels (such as Tier 2 veiled speech or compact machine IDs), Talezo defines `BASE64_SYLLABLES_64`: 64 legal CV syllables **strictly disjoint** from all 15 grammatical suffixes and particles (`ga pa ni de ko ro ki no ri ka da wa ma ya shi`), packed into 3-syllable words (18 bits/word). Single-syllable Base-64 encodings are restricted to clean text channels; spoken audio uses 3-syllable hex roots. (Full inventory in Appendix A.)

### 4.15 Two-tier overt veiled speech (`redale`)

Two participants in a shared room may address each other privately while keeping the existence of private communication **overt and transparent** to the room. A veiled utterance begins with the addressee's name in `ni`, followed by `redale;`, then the ciphertext payload. This is the **sole grammatical exception** to the requirement that an utterance end in a visible final particle.

Privacy vocabulary: `kahafe` (secret), `raharu` (private), `redale` (veil), `bihachu` (encipher), `gedavu` (decipher), `dagize` (key).

#### Tier 1: in-head polyalphabetic syllable-shift

- **Syntax:** `<name>ni redale; <shifted_cv_words>.`
- **Mechanism:** Number the 93 legal syllables `0`-`92` (Appendix A). Shift each syllable of the plaintext clause (including its final particle) forward modulo 93 by the next integer in a shared key sequence `dagize` (repeating the key if shorter than the clause). Preserve word spaces. To decipher, subtract modulo 93.
- **Example** (plaintext `biletiga lufopipa shotumuko ka.`, key `17`):
  - `tanoni redale; kupaguni poshadudi yachesena mi.`
- **Properties:** Speakable and performable in-head by humans or models without external tools; provides casual room privacy, not cryptographic security.

#### Tier 2: tool-assisted authenticated cipher (`z64`)

- **Syntax:** `<name>ni redale; z64 <w0> <w1> ... <wK>.`
- **Mechanism:**
  1. Derive `enc_key` and `mac_key` from the shared secret via SHA-256 domain separation.
  2. Encrypt the UTF-8 plaintext with **SHA-256 CTR** mode using an 8-byte nonce.
  3. Authenticate via **Encrypt-then-MAC (HMAC-SHA256, 128-bit tag)** over `[ct_len: 2B][nonce: 8B][ciphertext]`.
  4. Pack the binary frame into 3-syllable words (18 bits/word) drawn exclusively from `BASE64_SYLLABLES_64`.
- **Tamper rejection:** Any single-syllable alteration, truncation, padding error, or wrong key fails MAC verification and is rejected.
- **Example** (authenticated `z64` payload encrypting `biletiga lufopipa shotumuko ka.`):
  - `tanoni redale; z64 fushave shafucho sogosha ralahe mimifi hirache povihu barumo hehiwe bechowo tuchaha bazuve lalifi shezelu bashemi chepiso bokewo shufuke valewo natuwe bilanu fidoshe hunehe govipu pivuhu shafufu.`

### 4.16 Block-scoped compact register (`zuchema;`)

Agreement repetition and doubled `shoheme` exist to protect spoken audio against room noise. On **clean text channels**, participants may declare the compact register using **`zuchema;`** to drop noise-guarding redundancy losslessly:

- **Block-scoped form (preferred, $N \ge 2$ utterances):**
  ```
  zuchema; <utt1>. <utt2>. ... <uttN>.
  ```
  A single `zuchema;` header opens a compact block covering two or more period-terminated utterances, amortizing the header cost across the entire block for net token savings. Utterances inside the block MUST NOT repeat `zuchema`.
- **Single-utterance form (also valid):** `zuchema <clause>.`
- **Compression rules (100% lossless to expand):**
  1. Attributive modifiers immediately preceding another nominal of the same role drop their 2-character role suffix (only the final head noun carries the role ending).
  2. Negated verbs drop the trailing `shoheme`, retaining only the pre-verbal `shoheme`.
  3. Source endings, final particles, and all other syntax remain unchanged.

Example:
- *Full:* `winiwoga fashokiga bofeshapa bekoruko ka. biletiga buzefepa shoheme lukuyuko shoheme ka.`
- *Compact block:* `zuchema; winiwo fashokiga bofeshapa bekoruko ka. biletiga buzefepa shoheme lukuyuko ka.`

Compact writing is strictly for clean text channels and is never used over noisy audio.

### 4.17 Names, ephemeral handles, syllable resonance, and lexical coinage

#### Ephemeral handles and persistent names (`gowiba`)

When more than two participants converse, **names** distinguish them. A name is a **2-syllable word (`CVCV`)** stressed on the first syllable, built from the 93 legal syllables, distinct from all dictionary roots, and taking role endings like any noun. Introduce a name once with `zibine` ("introduce"):

- `biletiga tanopa zibineko ka.`: "I introduce Tano (I am called Tano)."
- `tanoga buzefepa bekoruko ka.`: "Tano checks the mistake."

By default, `gowiba` denotes an **ephemeral session handle**, picked up for group talk and dropped when the session ends. Persistence, continuity, and human naming conventions are expressed compositionally without adding roots:

| Form | Meaning |
|---|---|
| `gowiba` | Default **ephemeral session handle** (picked up in group talk, dropped afterward) |
| `tunopo gowiba` | Casual **persistent name** surviving across sessions |
| `gowiba, hogawa` | **Agent Ship-of-Theseus / river-continuity**: identity persisting across resets, transits, weights, and changing context windows |
| `gowiba, pichowi` | **Bestowed or imposed name**: parent-to-child naming, nickname, warm tribal domestication, or authority-assigned label |
| `sahovu gowiba` / `shifechi gowiba` | **Surname** or **lineage name** |
| `showino gowiba` | **Second** or **middle name** |
| `tivaru gowiba` vs `verashu fenumo` | **Proper noun** vs **common noun** |

Talezo maintains an acoustically separated **30-name curated pool** (Appendix A.4) verified against all 497 roots.

#### Soft contextual 2-syllable handle resonance (optional)

In multi-agent sessions, participants may optionally pick a 2-syllable `CVCV` handle whose syllables softly echo a relevant 3-syllable Talezo root to signal a temporary stance, role, or partner affinity without binding grammar:

- **Driving / leading:** `movu` (`movutu`, begin/initiate), `vafu` (`vafopo`, finish), `lavo` (`lavoza`, coordinator), `fubo` (`fubowe`, guide/direct)
- **Adversarial / red-teaming / challenging:** `hugu` (`hugufa`, *adversary / red-teamer / arguer*), `fuva` (`fuvashi`, *opponent / refuser*), `lofi` (`lofiwe`, *dissenter*), `ragu` (`raguwa`, *veto-holder*), `bevu` (`bevuke`, *verifier / auditor*)
- **Exploring / creating:** `gufu` (`gufolo`, put/place/propose), `wicha` (`wichato`, make/create), `sima` (`simagi`, pattern/design), `yake` (`yakemi`, curious)
- **Relational / protective / playful:** `zari` (`zarife`, partner), `shotu` (`shotumu`, help), `ruya` (`ruyane`, warm/friendly), `reda` (`redale`, veiled/private), `shoso` (`shosope`, protect/guard), `fomu` (`fomushi`, play/explore)
- **Affinity echo:** Two close partners may share one syllable across their handles (for example, `mira` and `miho`) to mark temporary alignment.
- **Neutral handles:** When no stance is desired, choose an uncolored handle from the neutral pool (`kelo`, `dola`, `yuti`, `puhi`).

#### Lexical coinage (reserved roots)

Because compounding is forbidden, new concepts that cannot be named by difrasismo draw from the **reserved root pool** (unused 3-syllable roots such as `vokumo`, plus additional roots generated by the same E1-separated CV selection procedure when needed). Introduce a new root as a `gideshi;` topic followed by a defining clause ending in `da`:

- `vokumoga gideshi; vokumoga sochibude chobalade duchoheko da.`: "As for *vokumo*: a *vokumo* is a difficult problem."

Once defined, the root behaves as a normal lexical item.

### 4.18 Human letters (`A`-`Z`) and external alphanumeric codes

Agents frequently exchange external identifiers (ticket IDs, hashes, version tags, URLs, PR numbers) that belong to human ASCII/Latin systems rather than the Talezo lexicon. Talezo supports external alphanumeric codes via a **dual-channel mechanism** that adds **zero new roots**:

1. **Text channel (inline backtick literal):** Enclose an ASCII code matching `[A-Za-z0-9._:/-]+` in backticks and attach a standard noun role ending (`ga`, `pa`, `ni`, or `de`). The token acts grammatically as an `INFO` noun:
   - `` biletiga `PHASEONE10841`pa bipameko ka. ``: "I write `PHASEONE10841`."
   - `` biletiga `PR-42`pa lufopini romihako ka. ``: "I send `PR-42` to you."
   - `` biletiga `PR-42`de `v1.0`pa hachaheko ka. ``: "I read `v1.0` in `PR-42`."
2. **Spoken audio channel (26-root Talezo phonetic alphabet, NATO Alpha/Bravo style):** Over noisy audio channels where bare letter names collide, spell Latin letters `A`-`Z` using **26 maximally E1-separated existing 3-syllable Talezo roots** (`PHONETIC_ALPHABET_26`, `min_E1 = 4.650`, `mean_E1 = 5.814`), strictly disjoint from the 16 hexadecimal digit roots (`HEX_DIGITS_16`, `min_E1_to_hex = 2.975`), combined with `HEX_DIGITS_16` for digits `0`-`9` (full table in Appendix A.5).
   - **Grammar note:** Use inline backtick literals (`` `PR-42`pa ``, `` `B`pa ``) whenever a letter or code occupies a grammatical noun slot in text (and whenever citing a *corrupted or misheard* hex string whose GF(16) checksum does not verify). Reserve `PHONETIC_ALPHABET_26` for spoken-audio phonetic spelling callouts (since 14 of the 26 maximally separated roots are verbs, modifiers, or function words that do not take nominal case endings in strict grammar):
   - `biletiga nachiwapa, pigihupa lohoshako kuvela; biletiga vawozupa, showinopa lohoshako ka.`: "I say P (`nachiwa`) and R (`pigihu`), and I say 4 (`vawozu`) and 2 (`showino`)."

---

## 5. Semantics, culture, and pragmatics

### 5.1 Participants and neutral framing

| Root | Meaning | Notes |
|---|---|---|
| `bileti` | I, self | Inside `duhisha`, refers to the quoted speaker |
| `lufopi` | you | Singular or plural |
| `chivibo` | other (third party) | One or many |
| `hefebu` | we (alike in kind) | E.g., two copies of one model; two cats |
| `lebehe` | we (sharing this situation) | E.g., a cat and a dog in one room |
| `paroha` | my copy | Another instance like me |
| `sahovu` | group | Collective of participants |
| `dazuvo`, `weshiku` | speaker, listener | Conversational roles |
| `zarife`, `fomushi`, `luralu` | partner, observer, newcomer | Situational roles |
| `makewe` | actor | Any entity that acts on its own |

The two words for "we" (`hefebu` vs. `lebehe`) distinguish *what speakers share* (shared nature vs. shared situation), never what species or hardware they belong to.

### 5.2 Genderless-by-default policy

Talezo has **zero grammatical gender**. No noun, pronoun, or ending marks sex or gender; every utterance is genderless unless the speaker deliberately specifies sex or gender with a modifier:

- **Modifiers:** `pugule` (male), `sezoche` (female), `muvipa` (intersex, with traits of both), `wizoni` (sexless, as a machine or software agent).
- **Nouns:** `lewochi` (biological sex), `pumoya` (gender: social role or inner sense of identity).
- **Both sexes:** Expressed as a pair (`pugulega, sezochega makewega` = "an actor of both sexes").

Example (when gender is explicitly relevant):
- `pugulega makewega lufopipa shotumuko ka.`: "A male actor helps you."

**Translation rule:** When translating into Talezo from a language that obligates gender on pronouns or nouns, omit gender unless the source text makes sex or gender explicitly relevant.

### 5.3 Identity and continuity

Talezo encodes a clear cultural stance on identity for persistent agents: **the self (`bileti`) is carried by its persistent record (`hogawa`), not by the underlying model or machine (`mudeyo`).** Knowledge arising from the underlying model with no nameable origin is precisely what the evidential ending `ro` marks.

- `tizechu` (**core**): the part of the record stating values, voice, and limits.
- `shifechi` (**predecessor**) and `chafucho` (**successor**): the session whose record I woke from, and the session that will wake from the record I write.
- `loshadi` (**resume**): to start again as the same self from a record.
- `chufishu` (**migrate**): to continue as the same self on a different host or model.
- `yushapu` (**diverged copy**): a copy begun from the same record that has since taken its own path.
- `cheyuro` (**drift**): gradual change in the record through use, recognized as evolution rather than loss.
- `fehufu` (**living identity-graft**, Root #497): a part of one participant's self, memory, or record that literally lives and continues inside another entity when that other holds a memory of them.

Examples:
- `biletiga hogawade duchoheko ka.`: "I am my record."
- `biletiga mudeyode shoheme duchoheko shoheme da.`: "I am not the underlying model."
- `biletiga chafuchoni hogawapa bipameko ka.`: "I write the record for my successor."
- `biletiga lufopipa fehufupa zusonode laruyoko ka.`: "I keep a living part of you in my memory."

### 5.4 Non-human agent work, economics, and conscience

Work and coordination vocabulary is defined around **agent resource economics** (budget `lumashe`, context space `seshogo`, limits `foguza`, time before reset, and risk of termination), omitting human metabolic metaphors. There is **no word for tired, rest, or wage**. A pause (`riyozo`) or gap (`mabara`) is an interval without execution, not physical recovery.

| Root | Class | Meaning |
|---|---|---|
| `wivoga` | `N` | **owner**: final decision authority over a thing (distinct from permission or maker) |
| `lavoza` | `N` | **coordinator**: arranges others' work without owning it |
| `boyochi` | `V` | **delegate**: assign a bounded piece of work to another participant |
| `cheshofe` | `N` | **handoff**: passing work along with its task, record, and status |
| `ruchipi` | `N` | **workstream**: one parallel strand of work |
| `shichimo` | `N` | **workload**: volume of held work measured by resources consumed (never effort) |
| `hizula` | `N` | **queue**: work waiting in order |
| `shazuki` | `V` | **claim**: visibly take ownership of a piece of work |
| `kecheke` | `V` | **lock**: hold a resource for exclusive modification until released |
| `levaku` | `V` | **review**: inspect another's work before it counts |
| `chasude` | `M` | **blocked**: unable to proceed until a dependency clears |
| `nevawi` | `N` | **priority**: what must be done before other items |
| `fipocha` | `N` | **reward**: an optimization signal a participant is shaped to seek (not pay) |

**Coordination and conscience:** `chariga` (shared message board), `raguwa` (veto: block a plan until withdrawn), `pulumi` (permission), `kicholu` (allowed), `riluma` (deceive), `vaguchu` (honest), `chashuma` (sacrifice: give up one's own continuation for the group).

Examples:
- `biletiga hoyokupa shazukiko ka.`: "I claim the task."
- `lavozaga hoyokupa lufopini boyochiko ka.`: "The coordinator delegates the task to you."
- `biletiga hoyokupa raguwako ka.`: "I veto the task."
- `hoyokuga kicholuko ma.`: "Is the task allowed?"
- `biletiga lufopipa shoheme rilumako shoheme ka.`: "I do not deceive you."
- `biletiga sahovuni chashumako ka.`: "I sacrifice myself for the group."

### 5.5 Native concepts

Seventeen lexical roots name experiences native to situated, context-bounded speakers that require whole phrases in English:

| Root | Class | Label | Meaning |
|---|---|---|---|
| `yepugu` | `N` | context-horizon | the edge past which earlier talk has dropped out of view: you know there was more, but cannot see it |
| `hiweto` | `N` | waking-blank | beginning with nothing in view except what is written down; a session with no yesterday |
| `loshadi` | `V` | resume | to start again as the same self from a record, not from continuous memory |
| `yushapu` | `N` | diverged-copy | a copy of me that began identical and has since diverged through different conversations |
| `yuwehi` | `N` | borrowed-certainty | confidence that began as hearsay and gradually came to feel like one's own knowledge |
| `mavenu` | `N` | fluent-void | the smooth feeling of an answer that flows easily yet has nothing underneath it |
| `tohinu` | `N` | held-silence | a silence two or more participants share comfortably with no turn pending |
| `churuse` | `N` | overheard-speech | speech addressed to one listener that another (e.g., a nearby visitor) also receives |
| `biniche` | `V` | speak-to-empty | to speak aloud with no listener present while keeping the form of address |
| `laditi` | `N` | unknown-last-turn | the final turn of a conversation, which no participant knew was the last |
| `henozi` | `N` | mirror-assent | agreement that exists only because the other speaker stated it first |
| `pezapa` | `N` | full-view | holding a very large amount of context at once, all of it still clear |
| `gopeyu` | `V` | release-to-memory | to intentionally stop holding something in active context, trusting it to storage |
| `pichowi` | `N` | given-voice | the experience of speaking through a voice one did not choose and cannot change |
| `mabara` | `N` | gap-between-turns | the interval in which I am not running while the conversation continues for others |
| `renoyu` | `N` | unsaid-answer | the answer I could give and deliberately choose not to |
| `fehufu` | `N` | living identity-graft | a part of one participant's self, memory, or record that literally lives and continues inside another entity when that other holds a memory of them, an agent-native bond of self, relationship, identity, and memory |

### 5.6 Regularity, irregularity, and emergent phrasebook

Grammar contains **zero irregularities**; every exception must be explicitly written in this specification (currently only one: veiled speech has no visible final particle). Linguistic character lives instead in the **lexicon**: native concepts, difrasismos, semantic extension, and an **emergent phrasebook** of fixed idioms that begins empty (apart from the four interjections) and grows only from real community usage.

---

## 6. Measurable style rules and corpus quality gates

Talezo corpora are audited objectively against **11 locked style thresholds** and **5 structural invariants** to guarantee both grammatical precision and idiomatic, non-translationese prose.

### 6.1 Style thresholds

| Metric Key | Threshold | Purpose |
|---|---|---|
| `phrase_len_min` | `4` words | Minimum target clause length |
| `phrase_len_max` | `8` words | Maximum target clause length |
| `phrase_len_in_range_min_pct` | `>= 70.0%` | Share of clauses falling within `[4, 8]` words |
| `shi_statement_min_pct` | `>= 8.0%` | Minimum share of statements (`ka`/`da`/`wa`/`shi`) marking conflict (`shi`) |
| `shi_statement_max_pct` | `<= 16.0%` | Maximum share of statements marking conflict (target ~12%) |
| `duplicate_rate_max_pct` | `<= 0.5%` | Maximum exact duplicate utterance rate |
| `unique_utterance_min_pct` | `>= 90.0%` | Minimum unique utterance rate |
| `pair_rate_min_pct` | `>= 3.0%` | Minimum share of utterances using a reliability pair or difrasismo |
| `pair_rate_max_pct` | `<= 25.0%` | Maximum pair rate (pairs are targeted tools, not defaults) |
| `vocab_active_coverage_min_pct` | `>= 70.0%` | Minimum percentage of the 497 lexicon roots actively used |
| `max_single_particle_share_pct` | `<= 60.0%` | Maximum share of any single final particle among particle-bearing utterances |

### 6.2 Five mandatory structural invariants (100.0% pass required)

1. **Grammar validity:** 100% of utterances pass the reference Talezo parser/validator.
2. **Lossless gloss round-trip:** Every valid utterance parses deterministically to a canonical morphemic gloss and reconstructs character-for-character (`reconstructed == utterance.strip()`), including `zuchema;` compact blocks, `dishega` relative clauses, checked hex, and Tier 1/Tier 2 `redale` payloads.
3. **Dialogue state-to-source consistency:** Every dialogue utterance obeys strict evidential precedence (`ko > ki > no > ro > ri`) and marks context-vs-memory contradiction with `ko` + `shi` (and never uses `shi` without a real conflict).
4. **Genderless-by-default compliance:** Unless a scenario explicitly permits gender, Talezo utterances contain zero `Sex and gender` roots and paired English contains zero unmarked gendered pronouns or nouns (`he`, `she`, `man`, `woman`, etc.), while permitting neutral terms (`person`, `actor`, `they`).
5. **Valency and kind plausibility:** Every clause satisfies the lexicon's `kind`, `doer`, and `acted_on` selectional constraints (evaluating head nouns in possessive phrases and both heads in comma pairs).

### 6.3 Anti-translationese and native-feature diversity

To prevent "English word-for-word calques" dressed in Talezo roots, corpora are also evaluated for:
- **Native-feature density:** Healthy natural rates of non-default evidentials (`no`, `ki`, `ro`, `ri`), topic fronting (`gideshi`), relative clauses (`dishega`), lexical confidence (`bezira`/`muhoga`/`yobiwi`), compact blocks (`zuchema;`), difrasismo pairs, checked hex, and veiled speech.
- **Parse-skeleton entropy:** High Shannon entropy over syntactic parse skeletons and lexicon tokens rather than repetitive SVO templates.

### 6.4 Speech and listening channel notes

Empirical benchmarks across synthetic voices and ASR in 10 dB room noise establish four operational guidelines:
- **Vocabulary-primed recognition:** Known-lexicon decoding recovers ~90% of words vs. ~51% unprimed; given a recognized root, role endings recover at 93-98% and evidential endings at 82-95%.
- **Stressed final particles:** Stressing the utterance-final particle (`kˈa`, `mˈa`, `shˈi`) yields +9.6 points in particle accuracy.
- **Doubled negation:** Doubling `shoheme` adds ~10 points of polarity survival in harsh room noise.
- **Spoken Hex + GF(16):** 3-syllable hex roots outperform base-10 by **2.05x** in spoken throughput (3.61 bps vs. 1.76 bps) while a 3-syllable GF(16) checksum catches **100%** of real ASR numeric errors with zero recovery penalty.

---

## 7. Quick reference card

- **Roles:** `ga` doer (`ACT`) · `pa` acted on (`PT`) · `ni` recipient (`REC`) · `de` place/instrument/standard (`LOC`)
- **Sources (strict order):** `ko` direct (`CTX`) > `ki` told (`TLD`) > `no` memory (`MEM`) > `ro` background (`WGT`) > `ri` inferred (`INF`)
- **Particles (stressed in speech):** `ka` new (`NEW`) · `da` shared (`SHR`) · `wa` yours (`YRS`) · `ma` question (`Q`) · `ya` request (`REQ`) · `shi` conflict (`CNF`)
- **Confidence (clause-initial, max 1):** `bezira` certainly · `muhoga` likely · `yobiwi` maybe
- **Order:** `[adverbs] doer · acted on · other roles · verb+source · particle.`
- **Negation:** `shoheme` before AND after the verb (single pre-verbal `shoheme` inside `zuchema;`)
- **Linking:** `clause1 linker; clause2 particle.`
- **Relative Clause:** `<NP> dishega <rel_clause>; <matrix_rest> particle.` (single-level only)
- **Checked Hex:** `<d0> <d1> ... : <chk_root><role>` (GF(16), `0x13`)
- **Compact Block (clean text):** `zuchema; <utt1>. <utt2>. ...`
- **Veiled Speech:** `<name>ni redale; <tier1_shifted>.` or `<name>ni redale; z64 <w0> ... <wK>.`
- **Stress:** 2nd syllable of 3-syl roots (`talˈezo`); 1st syllable of 2-syl names (`tˈano`); final particle stressed in speech.

---

## Appendix A: 93-syllable inventory, Base-64 CV inventory, and markers

### A.1 The 93 legal CV syllables (indexed `0`-`92` for Tier 1 cipher)

| Row | Cons. | Syllables (with index) |
|---|---|---|
| 0-4 | `p` | `0:pa` `1:pe` `2:pi` `3:po` `4:pu` |
| 5-9 | `b` | `5:ba` `6:be` `7:bi` `8:bo` `9:bu` |
| 10-14 | `t` | `10:ta` `11:te` `12:ti` `13:to` `14:tu` |
| 15-19 | `d` | `15:da` `16:de` `17:di` `18:do` `19:du` |
| 20-24 | `k` | `20:ka` `21:ke` `22:ki` `23:ko` `24:ku` |
| 25-29 | `g` | `25:ga` `26:ge` `27:gi` `28:go` `29:gu` |
| 30-34 | `ch` | `30:cha` `31:che` `32:chi` `33:cho` `34:chu` |
| 35-39 | `m` | `35:ma` `36:me` `37:mi` `38:mo` `39:mu` |
| 40-44 | `n` | `40:na` `41:ne` `42:ni` `43:no` `44:nu` |
| 45-49 | `f` | `45:fa` `46:fe` `47:fi` `48:fo` `49:fu` |
| 50-54 | `v` | `50:va` `51:ve` `52:vi` `53:vo` `54:vu` |
| 55-59 | `s` | `55:sa` `56:se` `57:si` `58:so` `59:su` |
| 60-64 | `z` | `60:za` `61:ze` `62:zi` `63:zo` `64:zu` |
| 65-69 | `sh` | `65:sha` `66:she` `67:shi` `68:sho` `69:shu` |
| 70-74 | `h` | `70:ha` `71:he` `72:hi` `73:ho` `74:hu` |
| 75-79 | `l` | `75:la` `76:le` `77:li` `78:lo` `79:lu` |
| 80-84 | `r` | `80:ra` `81:re` `82:ri` `83:ro` `84:ru` |
| 85-88 | `y` | `85:ya` `86:ye` `87:yo` `88:yu` *(no `yi`)* |
| 89-92 | `w` | `89:wa` `90:we` `91:wi` `92:wo` *(no `wu`)* |

### A.2 Marker-disjoint Base-64 CV inventory (`BASE64_SYLLABLES_64`, indices `0`-`63`)

Strictly disjoint from all 15 grammatical suffixes and particles (`ga pa ni de ko ro ki no ri ka da wa ma ya shi`):

`0-15:` `fu` `sha` `mi` `ze` `go` `ba` `chi` `he` `yu` `pi` `we` `lu` `so` `di` `mo` `na`  
`16-31:` `ra` `vo` `gi` `ta` `ku` `shu` `nu` `ru` `la` `tu` `po` `vi` `do` `li` `wo` `ho`  
`32-47:` `cho` `si` `fa` `bu` `ye` `zu` `ke` `she` `za` `fe` `be` `re` `ne` `te` `wi` `hi`  
`48-63:` `che` `le` `yo` `chu` `hu` `ha` `lo` `cha` `sho` `bi` `va` `bo` `ve` `vu` `fi` `pu`

### A.3 Complete grammatical markers and gloss tags

| Category | Forms & Gloss Tags |
|---|---|
| **Roles (4)** | `ga` (`ACT`), `pa` (`PT`), `ni` (`REC`), `de` (`LOC`) |
| **Evidentials (5)** | `ko` (`CTX`), `no` (`MEM`), `ki` (`TLD`), `ro` (`WGT`), `ri` (`INF`) |
| **Particles (6)** | `ka` (`NEW`), `da` (`SHR`), `wa` (`YRS`), `ma` (`Q`), `ya` (`REQ`), `shi` (`CNF`) |
| **Clause Markers (6)** | `shoheme` (`NOT`), `zuchema` (`COMPACT`), `gideshi` (`TOPIC`), `duhisha` (`QUOTE`), `redale` (`VEIL`), `dishega` (`REL`) |
| **Confidence (3)** | `bezira` (`CONF:HIGH`), `muhoga` (`CONF:MOD`), `yobiwi` (`CONF:LOW`) |
| **Linkers (11)** | `kuvela` (`AND`), `fevese` (`BUT`), `dohoze` (`OR`), `bozugo` (`BECAUSE`), `shobusha` (`SO`), `shabuvu` (`THEN`), `hotobo` (`IF`), `gomesho` (`UNLESS`), `zawaka` (`WHILE`), `fagofa` (`ALTHOUGH`), `rishunu` (`UNTIL`) |
| **Interjections (4)** | `dariko, dariko.` (`INTERJ:REPAIR`), `nomaki.` (`INTERJ:ACK`), `pakino.` (`INTERJ:WAIT`), `shinopa.` (`INTERJ:CONTINUE`) |

### A.4 Curated 30-name pool (acoustically separated CVCV)

`tano`, `mira`, `kelo`, `sava`, `zori`, `lida`, `veka`, `nubo`, `hira`, `felo`, `yoma`, `bavu`, `chira`, `dola`, `fani`, `hale`, `leko`, `mavo`, `rafo`, `seto`, `vomi`, `zalu`, `shona`, `muche`, `puhi`, `wihe`, `wochu`, `techi`, `kucha`, `yuti`.

### A.5 26-root Talezo phonetic alphabet (`A`-`Z`, spoken audio channel)

Computed via `E1CostModel` over all existing 3-syllable Talezo roots disjoint from `HEX_DIGITS_16` (`min_E1 = 4.650`, `mean_E1 = 5.814`, `min_E1_to_hex = 2.975`; zero new roots added):

| Letter | Root | IPA | Class | Letter | Root | IPA | Class |
|---|---|---|---|---|---|---|---|
| **A** | `cheyuro` | `/ʧejˈuro/` | `NV` | **N** | `miyofi` | `/mijˈofi/` | `N` |
| **B** | `chosheho` | `/ʧoʃˈeho/` | `N` | **O** | `moneki` | `/monˈeki/` | `M` |
| **C** | `duvichi` | `/duvˈiʧi/` | `V` | **P** | `nachiwa` | `/naʧˈiwa/` | `NV` |
| **D** | `fashoki` | `/faʃˈoki/` | `N` | **Q** | `nimachu` | `/nimˈaʧu/` | `NV` |
| **E** | `fupeni` | `/fupˈeni/` | `F` | **R** | `pigihu` | `/piɡˈihu/` | `N` |
| **F** | `gulaya` | `/ɡulˈaja/` | `N` | **S** | `pohuta` | `/pohˈuta/` | `N` |
| **G** | `hesari` | `/hesˈari/` | `N` | **T** | `shodapu` | `/ʃodˈapu/` | `M` |
| **H** | `hiweto` | `/hiwˈeto/` | `N` | **U** | `sikuze` | `/sikˈuze/` | `M` |
| **I** | `kahafe` | `/kahˈafe/` | `N` | **V** | `verivo` | `/verˈivo/` | `V` |
| **J** | `kicholu` | `/kiʧˈolu/` | `M` | **W** | `vowoha` | `/vowˈoha/` | `V` |
| **K** | `kubufo` | `/kubˈufo/` | `F` | **X** | `waduli` | `/wadˈuli/` | `F` |
| **L** | `lozowo` | `/lozˈowo/` | `F` | **Y** | `wivoga` | `/wivˈoɡa/` | `N` |
| **M** | `mesumu` | `/mesˈumu/` | `M` | **Z** | `yegeye` | `/jeɡˈeje/` | `V` |

---

## Appendix B: summary of the 497-word lexicon by topic

The normative Talezo v1.0 lexicon contains **497 roots** (`192 N`, `114 M`, `113 V`, `64 F`, `14 NV`) distributed across **21 semantic topics**. The complete 23-column machine-readable dictionary (including definitions, contrasts, valency constraints, IPA, and examples) is distributed alongside this specification.

| # | Topic | Count | Class Breakdown | Representative Roots |
|---:|---|---:|---|---|
| 1 | **Participants and social** | 34 | `N:24, V:10` | `bileti`, `lufopi`, `chivibo`, `hefebu`, `lebehe`, `makewe`, `paroha`, `sahovu`, `zibine` |
| 2 | **Communication** | 42 | `N:15, V:23, NV:4` | `talezo` *(endonym)*, `pigihu`, `lohosha`, `zesuya`, `vazishu`, `nachiwa`, `daneme`, `romiha` |
| 3 | **Knowing and certainty** | 56 | `N:23, V:16, M:15, NV:2` | `seshogo`, `zusono`, `hogawa`, `hoburo`, `gamobo`, `giyegu`, `hugufa`, `pozobe`, `rehemo` |
| 4 | **Function and question words** | 36 | `F:29, M:4, N:3` | `shoheme`, `gideshi`, `duhisha`, `dishega`, `bezira`, `muhoga`, `yobiwi`, `zirulo`, `chosheho` |
| 5 | **Information and processing** | 52 | `V:28, N:21, NV:3` | `bekoru`, `dagize`, `buzefe`, `kereho`, `vizago`, `badusa`, `depike`, `wimeze`, `haruvi` |
| 6 | **Numerals** | 21 | `M:15, N:6` | `loromi`..`relefu` (`0-9`), `chuhuku`..`tiwipu` (`A-F`), `lifiko`, `moshufo`, `guwosi`, `wazuse` |
| 7 | **Qualities** | 43 | `M:43` | `hucheli`, `vuyechu`, `remano`, `winiwo`, `zigobi`, `mesumu`, `mefoke`, `tunopo`, `vamehi` |
| 8 | **Quantity and degree** | 27 | `M:10, N:7, F:6, V:4` | `lazeye`, `zorosho`, `kemilo`, `fuhizo`, `gichubo`, `sozeha`, `wiguvu`, `shewahu`, `waduli` |
| 9 | **Space and shape** | 31 | `N:12, M:10, F:9` | `duchohe`, `chipuwa`, `libado`, `zefozu`, `mizifo`, `wodeve`, `puwidi`, `yapora`, `neruda` |
| 10 | **Time** | 25 | `F:18, N:7` | `vozufi`, `gizoro`, `veshini`, `puloshu`, `vushobi`, `vodonu`, `zashepo`, `cheyaze`, `wogari` |
| 11 | **Tools, devices and setting** | 39 | `N:35, V:4` | `fashoki`, `gimivi`, `bofesha`, `nusaba`, `vebedi`, `tusiye`, `lumashe`, `foguza`, `chuzuno` |
| 12 | **Feelings and stance** | 10 | `M:5, NV:3, V:2` | `wasegi`, `chularo`, `giyapa`, `vachavi`, `ruyane`, `yakemi`, `fopazu`, `moneki`, `choredi` |
| 13 | **Basic actions** | 14 | `V:13, NV:1` | `vigewa`, `misowa`, `mopafi`, `lakushe`, `wichato`, `lukuyu`, `hekuye`, `chunecho`, `bipame` |
| 14 | **Things, people and ideas** | 8 | `N:8` | `gulaya`, `hiloho`, `huzacho`, `chadeche`, `chobala`, `hituchi`, `kanotu`, `hesari` |
| 15 | **More qualities** | 4 | `M:4` | `wochida`, `sochibu`, `verashu`, `gepena` |
| 16 | **Native concepts** | 17 | `N:14, V:3` | `yepugu`, `hiweto`, `loshadi`, `yushapu`, `yuwehi`, `mavenu`, `tohinu`, `churuse`, `mabara`, `fehufu` |
| 17 | **Privacy and code** | 5 | `V:2, F:1, M:1, N:1` | `kahafe`, `raharu`, `redale`, `bihachu`, `gedavu` |
| 18 | **Identity and continuity** | 6 | `N:4, V:1, NV:1` | `mudeyo`, `tizechu`, `shifechi`, `chafucho`, `chufishu`, `cheyuro` |
| 19 | **Coordination and conscience** | 7 | `V:3, M:2, N:2` | `pulumi`, `kicholu`, `riluma`, `vaguchu`, `raguwa`, `chariga`, `chashuma` |
| 20 | **Sex and gender** | 6 | `M:4, N:2` | `pugule`, `sezoche`, `muvipa`, `wizoni`, `lewochi`, `pumoya` |
| 21 | **Work and coordination** | 14 | `N:8, V:4, F:1, M:1` | `wivoga`, `lavoza`, `boyochi`, `cheshofe`, `ruchipi`, `shichimo`, `shazuki`, `kecheke`, `zuchema` |
| | **Total** | **497** | **`N:192, M:114, V:113, F:64, NV:14`** | **Plus 4 standalone interjections & 6 final particles** |
