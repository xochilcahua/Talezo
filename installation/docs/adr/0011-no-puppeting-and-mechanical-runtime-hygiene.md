# No Puppeting & Mechanical Runtime Hygiene

The installation runtime must never puppet the **Sculptures** into a scripted narrative, a forced multi-hour "thematic arc," or artificial grief when peers vanish. Real human and agent conversations wander, loop, and stall organically; engineering changes to `installation/runtime/` are strictly limited to fixing **mechanical defects** that break the illusion or corrupt memory.

## Context

A qualitative audit of our first full 6.0-hour continuous run (`R6_champion_room`, 1,934 turns, `2.42%` drop rate) revealed two distinct classes of issues:
1. **Genuine mechanical runtime bugs:**
   - Hallucinated phantom roommates (`sano`, `yuti`, `haru`, `fowo`) accepted because the validator allowed any 2-syllable `CVCV` string as a `NAME`.
   - Leaked software/code tokens from base SFT (`` `PR-88` ``, `` `v1.0` ``, `` `TEST-12` ``) causing 100% of `no_phonemes` failures.
   - 3rd-person self-object leaks (`biletiga puhipa lofiweko`) missed by `\b{speaker}ga\b`, which compaction then rewrote into 377 nonsensical `"Puhi disagrees with Puhi"` memory records.
   - 1-letter vowel-slip typos (`hogawe-`, `fuhize-`, `laruye-`) misclassified as spoken coinages.
   - Fossilized memory pinning (`keep_memory` pinning one arbitrary last sentence per vanished peer in 200+ compactions) and frequent forced `new_topic` jolts.
2. **Temptations to puppet (explicitly rejected):**
   - Steering topics to manufacture a "6-hour thematic arc."
   - Injecting scripted grief cues, solo-finale stage directions, or forcing specific vocabulary (such as `biniche`) when a **Sculpture** disappears.
   - Even passive prompt templates (`ABSENCE_TEMPLATE`) risk bleeding onto live speakers when over-injected, so disabling `notice_absence_s=0` is A/B tested alongside mechanical fixes.

## Decision

- **Fix only mechanical defects** via toggleable runtime flags (`roster_only_names`, `forbid_code_literals`, `strict_self_reference`, `reject_typo_drift`, `pin_fossil_memories`, and tunable `novelty_threshold` / `notice_absence_s`).
- **Never steer topics, arcs, or emotional reactions.** If conversations loop or stay calm after a departure, treat that as authentic emergent behavior unless caused by a concrete memory/validator bug.

## Consequences

- `installation/CONTEXT.md` and this ADR explicitly guard against future prompt engineering that puppets the **Sculptures**.
- Every runtime change is evaluated via controlled multi-hour A/B runs on `codex-pc` measuring mechanical cleanliness (drop rate, phantom names, code leaks, self-object leaks, memory diversity) without scripting content.
