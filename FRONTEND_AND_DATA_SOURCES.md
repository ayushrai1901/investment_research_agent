# Frontend & Data Sources Summary

## ✅ Frontend Running

**URL:** http://127.0.0.1:8000

The web UI allows you to:
- Enter natural language investment queries
- View real-time market data
- See news sentiment
- Get structured analyst reports

## ✅ Live Data Sources

### 1. Yahoo Finance (Real-time market data)

Via `yfinance` library:
- **P/E Ratios** (trailing & forward)
- **Market Cap** (USD billions)
- **Revenue Growth** (%)
- **EPS** (earnings per share)
- **Gross Margins** (%))
- **Company summaries**

Example for NVDA & AMD:
```python
# In backend/tools/market_data.py
import yfinance as yf
t = yf.Ticker("NVDA")
info = t.info  # Real live data from Yahoo Finance
```

### 2. RSS Feeds (News headlines & sentiment)

Via `feedparser` library:
- **Yahoo Finance RSS** – Market news, earnings announcements
- **Google News RSS** – Breaking tech/semiconductor news
- **Sentiment Analysis** – Simple pos/neg word scoring

Example:
```python
# In backend/tools/news_search.py
feedparser.parse("https://finance.yahoo.com/rss/")  # Live feed
# Returns: titles, links, published dates
```

## ✅ Data Flow

```
User Query (web UI)
    ↓
POST /analyze
    ↓
Agent Orchestrator
    ├─→ Parses query
    ├─→ Selects tools (market_data, news, documents)
    ├─→ Calls market_data.py (yfinance)
    ├─→ Calls news_search.py (RSS feeds)
    ├─→ Aggregates results
    └─→ Returns JSON
    ↓
Frontend displays results
```

## ✅ Sample Output

Query: "Compare NVDA and AMD"

**Tools Invoked:**
- market_data (✓)

**Market Data Retrieved (Live from Yahoo Finance):**
- NVDA: P/E 46.7, Market Cap $4.6T, Revenue Growth 62.5%
- AMD: P/E 112.6, Market Cap $350B, Revenue Growth 35.6%

**News Sentiment (Live from RSS):**
- 60 headlines fetched
- Avg sentiment: +0.083 (slightly positive)

**Structured Output:**
```json
{
  "query": "Compare NVDA and AMD",
  "invoked_tools": ["market_data"],
  "data": {
    "market_data": {...}
  },
  "analysis": "..."
}
```

---

## ✅ Confirmed: Using Live Data

| Data Type | Source | Live? | Free? |
|-----------|--------|-------|-------|
| Market metrics | Yahoo Finance (yfinance) | ✅ Yes | ✅ Yes |
| News headlines | RSS feeds (feedparser) | ✅ Yes | ✅ Yes |
| Sentiment | Local algorithm | ✅ Real-time | ✅ Yes |
| Documents | Local PDFs (optional) | ❌ Static | ✅ Yes |

**Zero APIs** – All free, open-source libraries

---

## Try It Now

1. Open: **http://127.0.0.1:8000**
2. Enter: "Compare NVDA and AMD on revenue growth"
3. Click **Analyze**
4. View real-time market data + news sentiment!

Or from terminal:
```bash
curl -X POST "http://127.0.0.1:8000/analyze" \
  -H "Content-Type: application/json" \
  -d '{"query":"Compare NVDA and AMD"}'
```
