# Daily Resets, Zero Carry-Over, and Arbiter-Scheduled Compaction

Each **Daily Run** sustains continuous conversation for 6 to 8 hours (minimum 4 hours) and ends with a clean-slate **Daily Reset** with **zero carry-over** from previous days. Within a **Daily Run**, each **Sculpture** keeps a rolling verbatim tail (~15 to 25 recent **Turns**), fixed **Peer Primers**, and a background **Rolling Summary** (~300 to 500 tokens). The **Arbiter** schedules **Compaction** per **Sculpture** while that **Sculpture** is idle, ahead of context or latency limits, ideally at a topic transition boundary, and withholds the floor from that **Sculpture** while its **Compaction** runs.

## Context

- Every **Daily Run** is a self-contained performance: the first and last day of life of the **Sculptures** as they undergo progressive **Disappearance**.
- Context growth over 6 to 8 hours will degrade latency and overflow KV-cache budgets if left unbounded.
- Visitors read or listen to local stretches (~5 contiguous paragraphs), not an unbroken 8-hour transcript.

## Considered Options

- **Carrying a daily private `hogawa` summary across Daily Resets:** Rejected. If **Sculptures** remember previous days, they would eventually learn that **Disappearance** is temporary and they reunite the next morning, breaking the core artistic premise of performing their last day together.
- **Unbounded full-day context window:** Rejected. Latency and KV-cache memory grow steadily over 6 to 8 hours and eventually overflow VRAM on a 16 GB GPU.
- **Hard sliding-window truncation with no Compaction:** Rejected. Causes abrupt mid-topic amnesia and broken references inside a **Mid-Term Window**.
- **Synchronous Compaction triggered mid-turn:** Rejected. Stalls the active conversation or degrades a mid-thought exchange if the summary is rough.

## Consequences

- **Sculptures** always start a **Daily Run** knowing who each other is (**Peer Primers**, **Personality LoRAs**, and shared baseline history), with zero recollection of prior **Daily Runs**.
- Because the **Arbiter** runs **Compaction** off-turn at conversation boundaries and withholds the floor from the compacting **Sculpture**, the remaining **Sculptures** keep conversing without stalls, and any minor summary imperfection lands at a natural topic shift rather than mid-argument.
- Long-term drift or recurring themes across hours are acceptable; local **Mid-Term Window** readability (~5 contiguous paragraphs) is the hard quality bar.
