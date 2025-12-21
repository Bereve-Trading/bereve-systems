# intelligence

Applies intelligence logic to normalized events.

Responsibilities:
- Filtering (signal vs noise)
- Enrichment (tags, severity, relevance)
- Routing decisions (which channel / audience)

Rules:
- Do not fetch raw data here (that belongs in ingest).
- Do not publish here (that belongs in publish).
