# bereve-systems
Bereve core systems: bots, infrastructure,
# Bereve Session Bot

Automates Discord session opens/closes (Asia / London / New York), posts embeds, and manages channel locks/unlocks.

## What it does
- Posts session open/close embeds
- Locks/unlocks specific channels automatically
- Supports manual override commands
- Configurable session times + timezone handling

## Tech
- Python
- discord.py
- Hosted on: (TBD — local/VM)

## Quick start (local)
1) Clone:
   git clone <repo-url>
2) Create venv:
   python -m venv .venv
   .venv\Scripts\activate
3) Install:
   pip install -r requirements.txt
4) Configure env:
   copy .env.example .env
   (fill values)
5) Run:
   python main.py

## Environment variables
See `.env.example`

## Folder structure
- /src        main bot code
- /config     session config
- /docs       setup + notes
- /scripts    helper scripts

## Next upgrades
- Automatic DST handling
- Role-based access for overrides
- Logging + error reporting
- Persistent storage (sqlite)
