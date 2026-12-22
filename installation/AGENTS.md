# Agent Rules (`AGENTS.md`)

1. **Do not modify `../talezo/`.** The Talezo v1.0 repository is a frozen upstream dependency. Reference it read-only when checking language grammar, vocabulary, datasets, or validators.
2. **Use `/grill-with-docs` conventions.**
   - Maintain [`GLOSSARY.md`](GLOSSARY.md) inline the moment a domain term is resolved. Keep it free of implementation details.
   - Record an ADR in [`docs/adr/`](docs/adr/) only when a decision is hard to reverse, surprising without context, and the result of a real trade-off. Keep ADRs short and direct.
   - Never guess open design choices; map the design tree in rounds and ask before locking.
3. **Create directories lazily.** Do not scaffold empty folders (`runtime/`, `hardware/`, etc.) until concrete files belong in them.
4. **Keep writing plain and concise.** Active voice, short sentences, no em dashes, no en dashes, no curly quotes.
