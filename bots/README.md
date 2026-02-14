# bots

Orchestration layer.

Bots coordinate runs between:
ingest → normalize → intelligence → publish → storage

Rules:
- Bots should not contain business logic.
- Bots call modules in other folders.
- Keep secrets out of code (use env + config).
