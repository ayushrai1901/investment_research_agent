#!/usr/bin/env python
"""API client that tests the orchestrator directly and outputs formatted results."""
import sys
import json
from backend.agent.orchestrator import Orchestrator

def main():
    orch = Orchestrator()
    
    # Sample queries from the demo file
    sample_queries = [
        "Compare NVDA and AMD on revenue growth and market position over the last 2 years",
        "Assess Intel's competitive threats from AMD and NVIDIA",
        "Show a side-by-side comparison of NVDA, AMD, and INTC on P/E and market cap",
    ]
    
    print("=" * 70)
    print("INVESTMENT RESEARCH AGENT - DEMO")
    print("=" * 70)
    
    for i, query in enumerate(sample_queries, 1):
        print(f"\n[QUERY {i}]")
        print(f">>> {query}\n")
        
        result = orch.run(query)
        
        print(f"[Invoked Tools] {', '.join(result.get('invoked_tools', []))}")
        print(f"\n[Analysis Output]\n{result.get('analysis', 'N/A')}")
        
        if result.get("data", {}).get("market_data"):
            print("\n[Market Data Retrieved]")
            for ticker, metrics in result["data"]["market_data"].items():
                print(f"  {ticker}:")
                for k, v in metrics.items():
                    if v is not None:
                        print(f"    {k}: {v}")
        
        if result.get("data", {}).get("news"):
            print("\n[News Sentiment]")
            sentiment = result["data"]["news"].get("summary", {})
            print(f"  Headlines found: {sentiment.get('count', 0)}")
            print(f"  Avg sentiment: {sentiment.get('avg_sentiment', 0):.2f}")
        
        print(f"\n[Structured Output]\n{json.dumps(result.get('structured', {}), indent=2)}")
        print("\n" + "-" * 70)

if __name__ == "__main__":
    main()
