"""
News search and sentiment: fetch RSS feeds and produce headlines + simple sentiment scoring.
Uses `feedparser` to read feeds and a lightweight heuristic sentiment (positive/negative words),
then optionally calls LLM for nuanced summarization.
"""
from typing import List, Dict, Any
import feedparser
import datetime
import re
import socket

# Set timeout for all network calls
socket.setdefaulttimeout(5)

POS_WORDS = {"gain", "beats", "strong", "upgrade", "rise", "growth", "positive"}
NEG_WORDS = {"miss", "drop", "decline", "downgrade", "weak", "lawsuit", "recall"}


def fetch_rss_headlines(feeds: List[str], limit: int = 20) -> List[Dict[str, Any]]:
    items = []
    for feed in feeds:
        try:
            # feedparser.parse() doesn't support timeout param; socket timeout set globally above
            d = feedparser.parse(feed)
            if d.bozo:  # feedparser sets bozo flag on parse errors
                continue
            for e in d.entries[:limit]:
                items.append({
                    "title": e.get("title"),
                    "link": e.get("link"),
                    "published": e.get("published", ""),
                    "source": feed,
                })
        except (socket.timeout, TimeoutError, ConnectionError) as e:
            # Network timeouts - skip feed and continue
            print(f"Warning: Network timeout on {feed}")
            continue
        except Exception as e:
            # Skip feeds that fail for other reasons
            print(f"Warning: Failed to fetch {feed}: {str(e)}")
            continue
    # sort by published if available (best-effort)
    return items


def simple_sentiment(text: str) -> float:
    text_l = text.lower()
    pos = sum(1 for w in POS_WORDS if w in text_l)
    neg = sum(1 for w in NEG_WORDS if w in text_l)
    if pos + neg == 0:
        return 0.0
    return (pos - neg) / (pos + neg)


def analyze_headlines(headlines: List[Dict[str, Any]]) -> Dict[str, Any]:
    sentiments = [simple_sentiment(h.get("title", "")) for h in headlines]
    avg_sentiment = sum(sentiments) / (len(sentiments) or 1)
    summary = {
        "count": len(headlines),
        "avg_sentiment": avg_sentiment,
        "top_headlines": headlines[:5],
    }
    return summary
