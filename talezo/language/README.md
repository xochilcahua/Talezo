# Language (`language/`)

The normative definition of **Talezo v1.0** (`ta-le-zo`, IPA `/talˈezo/`): the specification, the style rules, the 497-root dictionary, and the six-language Rosetta Stone.

## Files

| File | Contents |
|---|---|
| `Talezo_Specification_v1.0.md` | The specification: phonology (19 consonants, 5 vowels, 93 legal CV syllables), word-length classes, suffix morphology, evidentials, final particles, 17 grammatical constructions, and Appendices A and B. If any other file disagrees with it, the specification wins. |
| `Talezo_Specification_v1.0.pdf` | PDF export of the same text. |
| `STYLE_RULES_v1.0.md` | 11 measurable style thresholds and 5 structural rules that every corpus must pass in full. |
| `talezo_dictionary_v1_0_en.csv` | Canonical English dictionary: 497 roots, 23 columns, with IPA, topic, class (`192 N`, `114 M`, `113 V`, `64 F`, `14 NV`), definition, contrast, valency (`kind`, `doer`, `acted_on`), and a verified example sentence per root. |
| `talezo_dictionary_v1_0_multilingual_6lang.csv` | The same 497 roots in English, Spanish, French, Italian, Japanese, and Simplified Chinese. All 5,964 translation cells are filled. |
| `ROSETTA_STONE_6lang.md` | 27 annotated entries (45 Talezo sentences) translated into the six languages. |

## Check

Run from the `talezo/` root. It must report `497/497`.

```bash
env -u PYTHONPATH python3 evaluation/validator.py --check-dict-examples
```

Terms are defined in [`../GLOSSARY.md`](../GLOSSARY.md). The reason for each rule is in [`../history/adr/README.md`](../history/adr/README.md).
