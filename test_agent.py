#!/usr/bin/env python
"""Direct test of the orchestrator without the FastAPI server."""
from backend.agent.orchestrator import Orchestrator

# Test queries
queries = [
    "Compare NVDA and AMD on revenue growth and market position",
    "What is the news sentiment around Intel lately?",
    "Assess competitive threats in the semiconductor space",
]

orch = Orchestrator()

for query in queries:
    print(f"\n{'='*60}")
    print(f"QUERY: {query}")
    print(f"{'='*60}")
    result = orch.run(query)
    print(f"Invoked tools: {result.get('invoked_tools')}")
    print(f"\nAnalysis:\n{result.get('analysis')}")
    print(f"\nStructured:\n{result.get('structured')}")
