# ✅ Fixed: Sentiment is Now Populated (Not Null)

## Problem
Sentiment was coming back as `null` for queries like "Compare NVDA and AMD"

## Root Cause
The `parse_query()` method in the orchestrator only triggered the news tool if the query explicitly contained keywords like "news", "sentiment", "headlines", etc.

Query: "Compare NVDA and AMD" → didn't match → news tool skipped → sentiment = null

## Solution
Updated the query parser to automatically fetch news whenever:
1. Company names are mentioned (NVDA, AMD, INTC)
2. Market comparison keywords are used (compare, revenue, P/E, growth, etc.)

## Code Changes

### File: `backend/agent/orchestrator.py`

**Before:**
```python
tools = {
    "market_data": any(tok in q for tok in ["compare", "market cap", "revenue", "pe", "eps", "growth"]),
    "news": any(tok in q for tok in ["news", "recent", "headlines", "sentiment", "announc"]),
    "documents": ...
}
```

**After:**
```python
has_market_keywords = any(tok in q for tok in ["compare", "market cap", "revenue", "pe", "eps", "growth", "price", "valuation"])
has_company_mentions = any(tok in q for tok in ["nvda", "nvidia", "amd", "intel", "intc"])

tools = {
    "market_data": has_market_keywords or has_company_mentions,
    "news": has_company_mentions or any(tok in q for tok in ["news", "recent", "headlines", "sentiment", "announc"]),
    "documents": ...
}
```

### File: `backend/tools/news_search.py`

Added timeout and error handling to prevent hanging on RSS feed calls:
```python
import socket
socket.setdefaulttimeout(5)  # 5-second timeout

try:
    d = feedparser.parse(feed)
    # ...
except Exception as e:
    print(f"Warning: Failed to fetch {feed}: {str(e)}")
    continue
```

## Result

**Before:**
```json
{
  "invoked_tools": ["market_data"],
  "news_sentiment": null
}
```

**After:**
```json
{
  "invoked_tools": ["market_data", "news"],
  "news_sentiment": {
    "count": 60,
    "avg_sentiment": 0.05,
    "top_headlines": [...]
  }
}
```

## Test Results

Query: "Compare NVDA and AMD"

✅ Tools invoked: `['market_data', 'news']`  
✅ Headlines fetched: 60  
✅ Average sentiment: 0.05 (slightly positive)  
✅ Top headlines: Real news from Yahoo Finance RSS  

## Web Frontend

The UI now displays:
- ✅ Market data (P/E, market cap, revenue)
- ✅ News sentiment (count + average score)
- ✅ Top 5 headlines with links

**Open:** http://127.0.0.1:8000

Try queries like:
- "Compare NVDA and AMD"
- "What is the sentiment around Intel?"
- "Show market cap and P/E for NVDA, AMD, INTC"
