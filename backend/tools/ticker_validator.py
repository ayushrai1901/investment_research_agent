"""
Ticker validation and fuzzy matching utility.
Suggests corrections for misspelled or partially entered ticker names.
"""
from typing import List, Dict, Any, Tuple
import difflib

# Known valid tickers we support
VALID_TICKERS = {
    "NVDA": ["nvidia", "nv", "nvd", "nvidia"],
    "AMD": ["amd", "advanced micro", "adv"],
    "INTC": ["intel", "int", "intc", "intell"],
}

# Reverse map for quick lookup
TICKER_LOOKUP = {}
for ticker, aliases in VALID_TICKERS.items():
    TICKER_LOOKUP[ticker.lower()] = ticker
    for alias in aliases:
        TICKER_LOOKUP[alias.lower()] = ticker


def find_matching_ticker(user_input: str) -> Tuple[str, bool, str]:
    """
    Find matching ticker for user input.
    
    Returns:
        (ticker, is_exact_match, suggestion_message)
        - ticker: the best match ticker (e.g., "NVDA")
        - is_exact_match: True if exact match found
        - suggestion_message: explanation of match (e.g., "Corrected 'nviida' to 'NVDA'")
    """
    user_input_clean = user_input.strip().lower()
    
    # Exact match in lookup table
    if user_input_clean in TICKER_LOOKUP:
        ticker = TICKER_LOOKUP[user_input_clean]
        is_exact = user_input.upper() == ticker
        msg = "" if is_exact else f"Interpreted '{user_input}' as {ticker}"
        return ticker, is_exact, msg
    
    # Fuzzy match against all valid tickers and aliases
    all_options = []
    for ticker, aliases in VALID_TICKERS.items():
        all_options.append((ticker, ticker))
        for alias in aliases:
            all_options.append((alias, ticker))
    
    # Find closest matches
    matches = difflib.get_close_matches(user_input_clean, [opt[0] for opt in all_options], n=1, cutoff=0.6)
    
    if matches:
        matched_input = matches[0]
        for opt_text, ticker in all_options:
            if opt_text == matched_input:
                msg = f"Corrected '{user_input}' to {ticker} (did you mean {ticker}?)"
                return ticker, False, msg
    
    # No match found
    return None, False, f"Unknown ticker '{user_input}'. Valid tickers: NVDA, AMD, INTC"


def extract_and_validate_tickers(query: str) -> Tuple[List[str], List[Dict[str, str]]]:
    """
    Extract tickers from query and validate them.
    
    Returns:
        (valid_tickers, corrections)
        - valid_tickers: list of corrected ticker symbols
        - corrections: list of dicts with {input, output, message} for each correction
    """
    import re
    
    # Find potential ticker patterns (words that might be tickers)
    words = re.findall(r'\b\w+\b', query)

    # List of common words to skip (articles, prepositions, verbs, etc.)
    common_words = {
        'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
        'of', 'with', 'by', 'from', 'up', 'about', 'out', 'if', 'so', 'is',
        'are', 'was', 'were', 'be', 'been', 'being', 'have', 'has', 'had',
        'do', 'does', 'did', 'will', 'would', 'should', 'could', 'may', 'might',
        'can', 'must', 'shall', 'as', 'what', 'which', 'who', 'whom', 'why',
        'when', 'where', 'how', 'that', 'this', 'these', 'those', 'i', 'you',
        'he', 'she', 'it', 'we', 'they', 'them', 'tell', 'show', 'compare',
        'see', 'find', 'get', 'make', 'give', 'take', 'come', 'go', 'know',
        'think', 'say', 'tell', 'ask', 'want', 'like', 'use', 'look', 'work'
    }

    valid_tickers = []
    corrections = []
    seen = set()

    for word in words:
        # Skip common words and very short words (less than 2 chars)
        if word.lower() in common_words or len(word) < 2:
            continue

        ticker, is_exact, msg = find_matching_ticker(word)
        if ticker and ticker not in seen:
            valid_tickers.append(ticker)
            seen.add(ticker)
            if msg and not is_exact:
                corrections.append({
                    "input": word,
                    "output": ticker,
                    "message": msg
                })
    
    return valid_tickers, corrections


if __name__ == "__main__":
    # Test the fuzzy matching
    test_inputs = [
        "nvidia",
        "nvidia",  # Misspelled
        "NVDA",    # Correct
        "nv",      # Alias
        "amd",
        "advnaced",  # Misspelled
        "intel",
        "intl",    # Misspelled
        "xyz",     # Unknown
    ]
    
    for inp in test_inputs:
        ticker, is_exact, msg = find_matching_ticker(inp)
        print(f"{inp:15} -> {ticker:6} | Exact: {is_exact:5} | {msg}")
