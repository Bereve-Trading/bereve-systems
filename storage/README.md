# storage

Persistence layer for raw and processed data.

Responsibilities:
- Save raw events (optional but recommended)
- Save normalized events
- Save final published payloads (for auditing)

Rules:
- Storage should be swappable (file/db/cloud).
- Keep interfaces clean.
