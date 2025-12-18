# RSS fetching will go here
import feedparser

def fetch_rss(url: str, limit: int = 5):
    """
    Returns a list of items: {title, link, published}
    """
    feed = feedparser.parse(url)
    items = []

    for entry in feed.entries[:limit]:
        items.append({
            "title": getattr(entry, "title", "").strip(),
            "link": getattr(entry, "link", "").strip(),
            "published": getattr(entry, "published", "").strip()
        })

    return items

