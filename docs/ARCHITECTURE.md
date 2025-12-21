# Architecture Overview

## Goal
Deliver high-signal, low-noise intelligence to traders in Discord.

## Principles
- Separation of concerns by pipeline stage
- Config-driven behavior (routing, thresholds)
- Auditable outputs (store what was sent and why)
- Minimal dependencies for reliability

## Main Components
- ingest/: source connectors
- normalize/: canonical schema + mapping
- intelligence/: filtering + enrichment + routing
- publish/: Discord output formatting + delivery
- storage/: persistence + audit trail
- bots/: orchestration and scheduling
