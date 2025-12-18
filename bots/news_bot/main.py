import json
from pathlib import Path

from fetchers.rss_fetcher import fetch_rss

def load_config():
    # bots/news_bot/main.py -> go up 2 levels to repo root -> config/news_sources.json
    repo_root = Path(__file__).resolve().parents[2]
    config_path = repo_root / "config" / "news_sources.json"

    with open(config_path, "r", encoding="utf-8") as f:
        return json.load(f)

def main():
    cfg = load_config()
    sources = cfg.get("sources", [])

    print("\n=== Bereve News Bot (MVP) ===\n")

    for s in sources:
        name = s.get("name", "Unknown")
        url = s.get("url")

        if not url:
            print(f"[SKIP] {name} (no url)")
            continue

        print(f"\n--- {name} ---")
        try:
            items = fetch_rss(url, limit=5)
            if not items:
                print("No items returned.")
                continue

            for i, item in enumerate(items, start=1):
                title = item.get("title", "No title")
                link = item.get("link", "")
                print(f"{i}. {title}")
                if link:
                    print(f"   {link}")

        except Exception as e:
            print(f"[ERROR] {name}: {e}")

if __name__ == "__main__":
    main()
