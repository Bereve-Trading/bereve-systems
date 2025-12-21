# Decisions Log

## Locked
- Pipeline separation is enforced (no mixing concerns)
- Fewer, higher-quality alerts > more alerts
- Intelligence makes decisions; Publish only delivers
- No secrets stored in repo (env only)

## Deferred
- Advanced ML scoring / sentiment analysis
- Multi-platform publish (Telegram/Twitter/etc.)
- Full UI dashboard

## Anti-goals
- Becoming a “signals group”
- Alert spam
- Overbuilding data sources before we have a clean filter
