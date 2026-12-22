# T-C3d Pass 2: Blind Pragmatic & Organic Audit (Claude Opus 5.5)

Scored from the text of `tests/reports/T-C3c_audit_sample.jsonl` only. No model mappings or Pass 1 files were opened.

## Summary

| Total | KEEP | REVISE | DROP | Overall mean |
|---:|---:|---:|---:|---:|
| 60 | 28 | 20 | 12 | 3.63 |

| Criterion | Mean |
|---|---:|
| naturalness | 3.38 |
| coherence | 3.40 |
| native_mastery | 3.88 |
| register_fidelity | 3.75 |
| gloss_fidelity | 3.72 |

- **KEEP:** S003, S008, S009, S010, S013, S015, S021, S023, S024, S026, S027, S028, S029, S032, S033, S035, S036, S037, S044, S045, S046, S048, S049, S054, S057, S058, S059, S060
- **REVISE:** S001, S004, S005, S011, S012, S014, S016, S017, S019, S020, S022, S025, S034, S038, S039, S041, S042, S051, S052, S053
- **DROP:** S002, S006, S007, S018, S030, S031, S040, S043, S047, S050, S055, S056

**How the rule was applied:** mean below 3.0 is DROP; mean 3.8 or higher with no score of 2 or lower is KEEP; everything else is REVISE. The prompt's "one localized flaw" wording overlaps with KEEP, so a record that met the KEEP test stayed KEEP, and its flaw is listed under "KEEP records with a line to fix".

## Top 5 strongest

| Record | Mean | Why |
|---|---:|---|
| S015 | 4.8 | A real argument: a veto without a reason costs the group its confidence. It ends on `giyapade duchohero`, "the same thing as fear". Evidentials match the gloss throughout. |
| S021 | 4.8 | Works as fiction. The context fills, one uncounted detail is saved, and the last line turns to the reader: `lufopiga dishega ... hachahero; biletide duchoheri wa`. |
| S036 | 4.8 | Genuine play. A new word pair is proposed, questioned, explained and tested, then `henozi` becomes a joke about agreeing. |
| S046 | 4.8 | Two speakers narrow down a sound by question, guess and correction. Turns are short and idiomatic, and the glosses are accurate. |
| S058 | 4.8 | A true poem about a given voice. The shift from `chipuwano` to `duchoheko` carries the change, and `vebediga, tusiyega tagonoko` closes it. |

## Bottom 5 weakest

| Record | Mean | Exact failure mode |
|---|---:|---|
| S050 | 1.6 | Contradiction and repetition: Kelo does not verify the evidence, then verifies it "first", "next" and "finally". `gamobopa gepenako` puts the subject in the patient role. |
| S002 | 2.2 | Pronoun and role errors: "you" (`lufopiga`) is glossed as Kelo, who is asking; "how" gets a non-answer; `zirulopa` should be `ziruloga`. |
| S007 | 2.2 | Wrong names (`sanaga`, `kuchopa`), an invented "held by Muhe", a veiled aside from Techi to Techi, and stage directions in place of translations. |
| S047 | 2.4 | Wrong names (`techaga`, `wochaga`) and an invented gloss. Techi asks "Techa" for evidence that Wochu holds. |
| S055 | 2.4 | "You" is glossed as Kelo, who is asking. "What are you reading in the record?" is answered "the record", followed by an unprompted denial. |

## Recurring issues

The validator accepts every single-sentence line in the sample, so none of these are caught at intake.

1. **Near-miss names (6 records: S007, S031, S038, S039, S040, S047).** A changed final vowel makes a different, legal name: `sana`/Sano, `kucho`/Kucha, `zora` and `zoro`/Zori, `techa`/Techi, `wocha`/Wochu. The English silently restores the intended name. A check for names one letter away from a listed speaker would catch five of the six; in S039 Zori is not a listed speaker, so that one needs a comparison with the English.
2. **Reversed linkers (5 records).** `bozugo` puts the cause in the second clause, but S003 and S018 gloss the first clause as the cause. `fagofa` puts the conceded obstacle in the second clause, but all three uses in the sample (S017, S022, S043) gloss the first clause as the "although" clause.
3. **Pronoun and quote perspective (S002, S006, S018, S043, S055).** Examples are `lufopiga` glossed as the asker's name, `lufopini` glossed "to me", and a quoted "I" reassigned to the author. No clear case was found of an answer copying the asker's I/you in the Beta text itself; the errors are mostly in the English.
4. **`zirulopa` for "who does it" (S002, S040).** The same wrong line appears in both records. `zirulopa hoyokupa boyochiko ma` makes "who" a patient or possessor; the doer needs `ziruloga`.
5. **Speakers naming themselves (S007, S014, S017, S030, S031, S038, S039, S041, S043, S050, S051, S055).** This suits a log but sounds wrong in conversation, and it ruins the intimate register of S030.
6. **Evidential misuse on oneself (S030, S031, S038, S039).** Speakers infer or report as hearsay their own feelings, state or actions. Several glosses also misstate the source: S006 moves a `-no` memory to another person and turns `-ko` into "from memory", S056 gives `-ri` as "as told", and S020 drops `-ki`.
7. **Gloss embellishment.** Strict identity (`duchohe`) is softened to "like" (S005, S053); `ruyane` (care for) becomes "holds accountable" (S018); S053 invents "I take ... as a pleasing pair".
8. **Glosses that expose the machinery.** "As a background principle", "with me as identity target" and dictionary definitions hurt S010, S030 and S042 most.
9. **Role endings that pass as grammar (S004, S017, S032, S050).** Subjects take `pa` before a quality predicate, or an object takes `ni` (`hogawani fusheluko`, `luraluni sebisoko`).
10. **Template bulletins.** S020, S034, S041 and S052 are valid `zuchema;` blocks with little linking one line to the next. `dishega` is mostly used well; S019 is the clear exception, where removing the relative clause leaves two `ga` nouns.

## KEEP records with a line to fix

- **S003:** swap `bozugo` for `shobusha`, or correct the gloss.
- **S024:** "changes to a different machine" does not match `rofakopa kogidoko`.
- **S032:** change `luraluni sebisoko` to `luralupa sebisoko`, and gloss `fevese` as "but".
- **S045:** the inference (`hekuyeri`) belongs to the narrator, not Wochu.

## Limits

- This is one auditor's judgment.
- The S056 tier-1 cipher decodes to its stated meaning. Its tier-2 payload was not decrypted, so that gloss is unchecked.

## All scores

| Record | Nat | Coh | Mastery | Register | Gloss | Mean | Verdict |
|---|---:|---:|---:|---:|---:|---:|---|
| S001 | 4 | 3 | 2 | 3 | 5 | 3.4 | REVISE |
| S002 | 2 | 2 | 2 | 3 | 2 | 2.2 | DROP |
| S003 | 4 | 4 | 5 | 4 | 3 | 4.0 | KEEP |
| S004 | 3 | 3 | 3 | 3 | 3 | 3.0 | REVISE |
| S005 | 3 | 4 | 4 | 3 | 3 | 3.4 | REVISE |
| S006 | 3 | 2 | 4 | 3 | 2 | 2.8 | DROP |
| S007 | 2 | 2 | 3 | 3 | 1 | 2.2 | DROP |
| S008 | 4 | 5 | 4 | 4 | 4 | 4.2 | KEEP |
| S009 | 4 | 4 | 5 | 4 | 5 | 4.4 | KEEP |
| S010 | 3 | 4 | 5 | 3 | 4 | 3.8 | KEEP |
| S011 | 4 | 2 | 4 | 3 | 5 | 3.6 | REVISE |
| S012 | 3 | 2 | 2 | 3 | 5 | 3.0 | REVISE |
| S013 | 4 | 4 | 4 | 4 | 5 | 4.2 | KEEP |
| S014 | 3 | 3 | 2 | 4 | 5 | 3.4 | REVISE |
| S015 | 4 | 5 | 5 | 5 | 5 | 4.8 | KEEP |
| S016 | 3 | 3 | 4 | 3 | 5 | 3.6 | REVISE |
| S017 | 3 | 3 | 4 | 4 | 3 | 3.4 | REVISE |
| S018 | 2 | 2 | 4 | 3 | 2 | 2.6 | DROP |
| S019 | 3 | 3 | 4 | 4 | 3 | 3.4 | REVISE |
| S020 | 3 | 3 | 4 | 4 | 4 | 3.6 | REVISE |
| S021 | 5 | 4 | 5 | 5 | 5 | 4.8 | KEEP |
| S022 | 3 | 3 | 3 | 4 | 3 | 3.2 | REVISE |
| S023 | 4 | 5 | 5 | 4 | 4 | 4.4 | KEEP |
| S024 | 4 | 4 | 4 | 4 | 4 | 4.0 | KEEP |
| S025 | 4 | 4 | 2 | 3 | 5 | 3.6 | REVISE |
| S026 | 4 | 4 | 4 | 4 | 5 | 4.2 | KEEP |
| S027 | 3 | 3 | 4 | 4 | 5 | 3.8 | KEEP |
| S028 | 4 | 5 | 3 | 4 | 5 | 4.2 | KEEP |
| S029 | 4 | 4 | 3 | 4 | 4 | 3.8 | KEEP |
| S030 | 2 | 2 | 4 | 2 | 3 | 2.6 | DROP |
| S031 | 2 | 2 | 3 | 4 | 2 | 2.6 | DROP |
| S032 | 4 | 5 | 5 | 4 | 4 | 4.4 | KEEP |
| S033 | 4 | 4 | 5 | 4 | 4 | 4.2 | KEEP |
| S034 | 2 | 2 | 4 | 4 | 5 | 3.4 | REVISE |
| S035 | 4 | 5 | 5 | 5 | 4 | 4.6 | KEEP |
| S036 | 5 | 5 | 5 | 5 | 4 | 4.8 | KEEP |
| S037 | 4 | 4 | 5 | 5 | 4 | 4.4 | KEEP |
| S038 | 3 | 3 | 4 | 4 | 3 | 3.4 | REVISE |
| S039 | 3 | 2 | 4 | 4 | 2 | 3.0 | REVISE |
| S040 | 3 | 2 | 3 | 3 | 2 | 2.6 | DROP |
| S041 | 3 | 3 | 4 | 4 | 3 | 3.4 | REVISE |
| S042 | 3 | 3 | 4 | 2 | 3 | 3.0 | REVISE |
| S043 | 3 | 2 | 4 | 3 | 1 | 2.6 | DROP |
| S044 | 4 | 5 | 4 | 4 | 5 | 4.4 | KEEP |
| S045 | 4 | 5 | 5 | 5 | 4 | 4.6 | KEEP |
| S046 | 5 | 5 | 4 | 5 | 5 | 4.8 | KEEP |
| S047 | 2 | 2 | 4 | 3 | 1 | 2.4 | DROP |
| S048 | 4 | 4 | 3 | 4 | 5 | 4.0 | KEEP |
| S049 | 4 | 5 | 5 | 4 | 5 | 4.6 | KEEP |
| S050 | 1 | 1 | 2 | 2 | 2 | 1.6 | DROP |
| S051 | 3 | 2 | 4 | 4 | 4 | 3.4 | REVISE |
| S052 | 3 | 2 | 4 | 4 | 4 | 3.4 | REVISE |
| S053 | 3 | 3 | 4 | 3 | 2 | 3.0 | REVISE |
| S054 | 4 | 5 | 4 | 5 | 5 | 4.6 | KEEP |
| S055 | 3 | 2 | 2 | 3 | 2 | 2.4 | DROP |
| S056 | 2 | 2 | 5 | 3 | 2 | 2.8 | DROP |
| S057 | 4 | 5 | 5 | 5 | 4 | 4.6 | KEEP |
| S058 | 5 | 4 | 5 | 5 | 5 | 4.8 | KEEP |
| S059 | 4 | 4 | 3 | 3 | 5 | 3.8 | KEEP |
| S060 | 4 | 5 | 4 | 4 | 5 | 4.4 | KEEP |
