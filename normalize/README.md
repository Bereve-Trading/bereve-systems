# normalize

Converts raw inputs into a standard internal format.

Responsibilities:
- Clean fields, fix types, unify timestamps
- Map source-specific fields → canonical schema
- Deduplicate if needed (lightweight)

Rules:
- No “is this important?” logic here.
- No publishing here.
