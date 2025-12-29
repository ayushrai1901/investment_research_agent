"""
Market data tool using yfinance to fetch real metrics.
Returns structured numeric data (no hallucinated values).
"""
from typing import Dict, Any, List
import yfinance as yf


def fetch_ticker_metrics(ticker: str) -> Dict[str, Any]:
    t = yf.Ticker(ticker)
    info = t.info if hasattr(t, "info") else {}

    # Safely extract numeric metrics with defaults
    metrics = {
        "ticker": ticker.upper(),
        "marketCap": info.get("marketCap"),
        "trailingPE": info.get("trailingPE"),
        "forwardPE": info.get("forwardPE"),
        "trailingEPS": info.get("trailingEps"),
        "revenueGrowth": info.get("revenueGrowth"),
        "grossMargins": info.get("grossMargins"),
        "longBusinessSummary": info.get("longBusinessSummary"),
    }
    return metrics


def compare_companies(tickers: List[str]) -> Dict[str, Any]:
    results = {t: fetch_ticker_metrics(t) for t in tickers}
    return results


def fetch_historical_prices(ticker: str, period: str = "1y", interval: str = "1d") -> List[Dict[str, Any]]:
    """
    Fetch historical price series for a ticker using yfinance.

    Returns a list of {date: iso-date-string, close: float} ordered from oldest to newest.
    """
    t = yf.Ticker(ticker)
    try:
        hist = t.history(period=period, interval=interval)
    except Exception:
        return []

    series = []
    if hist is None or hist.empty:
        return series

    # Ensure we iterate in chronological order
    for idx, row in hist.reset_index().iterrows():
        date = None
        if 'Date' in row:
            date = row['Date']
        elif 'date' in row:
            date = row['date']
        else:
            # fallback to index name
            date = idx
        try:
            date_str = date.isoformat()
        except Exception:
            date_str = str(date)

        close = row.get('Close') if 'Close' in row else row.get('close')
        try:
            close_val = float(close) if close is not None else None
        except Exception:
            close_val = None

        if close_val is not None:
            series.append({"date": date_str, "close": close_val})

    return series
