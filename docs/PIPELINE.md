# Bereve Systems – Pipeline

This repository runs a linear event pipeline:

1) Ingest
- Pull raw events from sources (APIs, feeds, webhooks)

2) Normalize
- Convert raw events into a canonical internal schema

3) Intelligence
- Decide importance, tag, enrich, and route

4) Publish
- Format and send outputs to Discord (or other surfaces)

5) Storage
- Persist raw/processed outputs for audit and learning

Bots orchestrate stage execution. Each stage should stay “pure”:
- Ingest = collect
- Normalize = standardize
- Intelligence = decide
- Publish = deliver
- Storage = save
