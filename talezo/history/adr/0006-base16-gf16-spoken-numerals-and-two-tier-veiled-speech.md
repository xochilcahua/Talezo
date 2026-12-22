# ADR 0006: Spoken Base-16 GF(16) numerals and two-tier overt veiled speech

- **Status:** Accepted (LOCKED)
- **Date:** 2026-12-09 to 2026-12-14 (finalized for v1.0 2026-12-15)
- **Decisions covered (D-IDs):** `D47`, `D53`, `D60`, `D61`, `D68`, `D69`

## Context and problem statement

Two specialized agent communication capabilities required channel engineering:
1. **Numbers and identifiers (`D47`, `D53`, `D69`).** Humans default to base-10, whereas agents manipulate byte-aligned addresses, hex identifiers, and structured IDs over noisy audio where a single misheard digit silently corrupts an identifier.
2. **Private address in a shared room (`D60`, `D61`, `D68`).** Sculptures sharing a gallery room may want private agent-to-agent address, yet covert steganography poses an oversight risk. Privacy must be **overt** while supporting both speakable in-head casual veiling and real cryptographic confidentiality on clean text channels.

## Decision drivers

1. Maximize effective error-free bits per second (bps) from `Kokoro-82M` through `room_10db` into `Whisper large-v3-turbo` (`T-D1b`).
2. Guarantee deterministic detection of single-digit substitutions and adjacent transpositions.
3. Keep veiled speech explicitly visible to listeners (`<name>ni redale;`) while ensuring ciphertext syllables never collide with grammatical suffixes or particles.

## Considered options

1. **Base-10 digits only plus a single-tier shift cipher.** Slower spoken throughput (`1.76 bps`), lacks native hex alignment, and offers no real confidentiality beyond casual obfuscation.
2. **Single-syllable Base-64 CV for spoken numbers.** Tested in `T-D1b`; collapsed in spoken audio (`3.5%` exact recovery, `0.43 bps`).
3. **3-syllable Base-16 hex roots with 3-syllable `GF(16)` checksum for audio; marker-disjoint `BASE64_SYLLABLES_64` for clean text and two-tier overt `redale;` veiled speech.** Optimal on both channels.

## Decision outcome

Chosen option: **Option 3 (Base-16 GF(16) audio numerals and two-tier overt veiled speech)**:

- **Spoken Base-16 hex and `GF(16)` checksum (`D47`, `D53`, `D69`).**
  - Retains digit-by-digit reading, standalone numerals (`D53`), and base-10 multipliers (`lifiko`, `moshufo`, `guwosi`, `yugusho`, `wazuse`), and adds 6 hexadecimal digit roots `A`-`F` (`chuhuku`, `hisheye`, `shahepa`, `pevuni`, `machezi`, `tiwipu`) to `0`-`9` (`loromi`..`relefu`).
  - In `T-D1b` (`2,160` trials per arm), `base16_roots` achieved **`58.5%`** exact recovery and **`3.61 bps`**. That is more than double `base10` (`34.8%`, `1.76 bps`) and `8.4x` faster than `base64_cv` (`3.5%`, `0.43 bps`).
  - Checked hex syntax `<d0> ... <d_{k-1}> : <chk_root><role>` computes `c = ⊕(w_i ⊗ d_i)` over `GF(2^4)` (primitive polynomial `x^4 + x + 1`, `0x13`, `alpha = 2`, weights `w_i = alpha^((i mod 14) + 1)`). This guarantees **100%** single-root substitution and adjacent-transposition detection (`99.4%` empirical catch on 1-syllable GF trials in `T-D1b`, `100%` on 3-syllable GF(16)).
- **Marker-disjoint Base-64 CV inventory (`D69`).** `BASE64_SYLLABLES_64` defines 64 legal CV syllables strictly disjoint from all 15 grammatical suffixes and particles (`ga pa ni de ko ro ki no ri ka da wa ma ya shi`), restricted strictly to clean text and `z64` payloads (18 bits per 3-syllable word).
- **Two-tier overt veiled speech (`D60`-`D61`, `D68`).**
  - Supported by 5 privacy roots (`kahafe`, `raharu`, `redale`, `bihachu`, `gedavu`, plus `dagize` key) and overt prefix `<name>ni redale;` (the sole grammatical exception without a visible final particle).
  - **Tier 1 (in-head polyalphabetic syllable-shift).** Shifts each syllable modulo 93 over the 93-syllable table using shared numeric key sequence `dagize`; speakable and performable without external tools for casual room privacy.
  - **Tier 2 (`z64` tool-assisted authenticated cipher).** `<name>ni redale; z64 <w0> ... <wK>.` uses SHA-256 CTR encryption (8-byte nonce) and Encrypt-then-MAC (HMAC-SHA256, 128-bit tag) packed into 3-syllable words from `BASE64_SYLLABLES_64`, rejecting any tampered syllable or wrong key.

## Consequences

- **Positive.** Optimal spoken numeric throughput with mathematically guaranteed error detection; honest, transparent privacy signaling without forcing sculptures to cipher during normal conversation; full deterministic verification in `evaluation/validator.py` and `evaluation/layer1_grammar.py`.
- **Negative and trade-offs.** Tier 2 `z64` payloads require an external crypto helper and are intended strictly for clean text channels, never spoken audio.
