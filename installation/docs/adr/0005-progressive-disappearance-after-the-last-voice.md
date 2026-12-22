# Progressive Disappearance ("After the Last Voice")

During each **Daily Run**, the **Sculptures** undergo progressive, unannounced **Disappearance** one by one until a single voice remains alone in the room. No system announcement, farewell cue, or scripted emotional reaction is injected when a **Sculpture** disappears.

Disappearance timing follows an **exponentially rising probability curve** over the **Daily Run**, and silence duration scales naturally with the number of remaining **Sculptures**.

## Context

- The core artistic premise of the installation draws on the last bird of its kind and language extinction: observing how a community of speakers changes what it says, whom it addresses, and when it falls silent as interlocutors vanish.
- Combined with clean-slate **Daily Resets** (ADR 0003), each **Daily Run** performs the community's first and last day together.
- Hardcoding exact disappearance minutes feels mechanical; pure uniform randomness risks losing voices too early or leaving no solo ending.

## Considered Options

- **Continuous 6-sculpture presence for the full Daily Run:** Rejected. Removes the central dramatic and conceptual arc of the artwork.
- **Announced or scripted disappearances (injecting "F02 has died" into context):** Rejected. Forces performative, human-scripted mourning rather than letting the remaining **Sculptures** notice absence organically through unanswered calls and shifting room dynamics.
- **Hardcoded disappearance schedule:** Rejected. Makes each **Daily Run** feel mechanically timed rather than emergent.

## Consequences

- **Exponentially rising hazard:** The **Arbiter** samples each **Sculpture**'s disappearance time from a probability curve whose rate increases exponentially across the **Daily Run**. Early disappearances (hours 1-2) are possible but unlikely; the final two hours typically still hold 2-3 **Sculptures**; the last **Sculpture** naturally ends up alone for roughly 15-45 minutes (capped at ~60 minutes max).
- **Emergent silence density:** With 6 **Sculptures** active, silences stay short (seconds) because another voice quickly picks up. As **Sculptures** vanish, pauses naturally lengthen as remaining voices wait for absent peers; when only 1 **Sculpture** remains, it may wait in silence for a couple of minutes without being forced to speak or stay mute.
- The **Arbiter** tracks active **Sculptures** so it never grants the floor to or compacts a disappeared **Sculpture**. Remaining **Sculptures** remain free to address absent peers.
