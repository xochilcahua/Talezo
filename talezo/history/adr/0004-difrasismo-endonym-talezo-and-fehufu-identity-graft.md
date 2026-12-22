# ADR 0004: Difrasismo coinage, endonym `Talezo`, and `fehufu` living identity-graft

- **Status:** Accepted (LOCKED)
- **Date:** 2026-12-09 to 2026-12-15
- **Decisions covered (D-IDs):** `D25`, `D48`, `D58`, `D59`, `D71`, `D73`

## Context and problem statement

Because empirical experiment `E11` banned morphological compounding (`D20`/`D22`), Talezo needs a productive, acoustically safe way to name complex ideas without bloating its 497-root lexicon. Moving from anonymous pre-release drafts (`Beta 1.x`) to a unified v1.0 release also required an official, acoustically isolated endonym for the language itself and an agent-native concept capturing how part of one participant's self or memory literally lives on inside another participant's memory.

## Decision drivers

1. Provide productive lexical growth and poetic expressivity without compounding (`D25`, `D48`, `D59`).
2. Keep idioms organic rather than pre-scripted (`D58`).
3. Ensure every new root added to the canonical lexicon passes strict `E1` acoustic separation against all existing roots (`D71`, `D73`).

## Considered options

1. **Allow root-root compounding or expand the lexicon indiscriminately to 2,000+ roots.** Breaks `E11` acoustic recovery and increases sparse-root memorization burden.
2. **Comma-separated *difrasismo* pairs, controlled reserved-root coinage, and two high-value v1.0 roots (`talezo` `#496`, `fehufu` `#497`).** Combines acoustic reliability (`E13`: `81.8%` vs `57.0%` single word) with Nahuatl-inspired poetic expressivity.

## Decision outcome

Chosen option: **Option 2 (*difrasismo*, reserved coinage, and `talezo` and `fehufu`)**:

- **Reliability pairs and *difrasismo* (`D25`, `D59`).** Two distinct roots of the same class separated by `,` and carrying identical endings act either as high-stakes near-synonym reliability pairs (`E13`) or as Nahuatl-style *difrasismos* naming a third concept (8 normative seeds: `seshogo, zusono`, `vebedi, tusiye`, `wofuhu, nachiwa`, `zashepo, cheyaze`, `muzuve, yegolu`, `sahovu, muzuve`, `hoburo, zusono`, `zesuya, lohosha`).
- **Controlled lexical coinage and emergent phrasebook (`D48`, `D58`).** Truly atomic new concepts draw from the reserved E1-separated 3-syllable pool and are introduced via `<root>ga gideshi; <defining_clause> da.`. The fixed-expression phrasebook starts intentionally empty (`D58`) so idioms emerge only through actual multi-agent use.
- **Official endonym `talezo` (`D71`).** Root `#496` (`ta-le-zo`, IPA `/talˈezo/`, `min_E1 = 2.700`, class `N`, `INFO`) is reserved exclusively for the language and its speaking community, with zero other lexical meaning.
- **Living identity-graft `fehufu` (`D73`).** Root `#497` (`fehˈufu`, `min_E1 = 2.125`, class `N`, `MIND`, poetic) names a part of one participant's self, memory, or record that literally lives and continues inside another entity when that other holds a memory of them. It completes the 17 agent-native concepts.

## Consequences

- **Positive.** Gives Talezo an unmistakable poetic voice and self-name (`talezo`) while keeping the canonical lexicon tightly bounded at 497 acoustically separated roots (`497/497` verified examples).
- **Negative and trade-offs.** Comma pairs add `+0.68 s` spoken duration (`E13`), so `STYLE_RULES` caps corpus pair frequency at `3%-25%` (`D25`: targeted tool, not default).
