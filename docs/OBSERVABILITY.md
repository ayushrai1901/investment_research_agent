# Observability, Traceability & Debugging

## Overview

This document describes how the Investment Research Agent provides visibility into request execution, tool invocations, and error handling—enabling rapid debugging and compliance auditing.

---

## 1. Request Tracing Architecture

Every request flows through the orchestrator with explicit tracing:

```
Request Entry
    ↓
[TRACE] Parse query, detect intent
    ├─→ Ticker extraction
    ├─→ Tool selection rules
    └─→ Detected corrections
    ↓
[TRACE] Tool invocation phase
    ├─→ [INVOKE] market_data.compare_companies(tickers)
    │   └─→ [RESULT] { P/E, revenue, market_cap, ... }
    ├─→ [INVOKE] news_search.fetch_rss_headlines()
    │   └─→ [RESULT] { headlines, sentiment_score, ... }
    └─→ [INVOKE] document_search.retrieve(query)
        └─→ [RESULT] { doc_snippets, citations, ... }
    ↓
[TRACE] LLM synthesis
    ├─→ [INPUT] Constructed prompt with all tool outputs
    ├─→ [MODEL] Claude (local mock | Bedrock)
    └─→ [OUTPUT] Structured analysis
    ↓
Response + Execution Trace
```

---

## 2. Structured Logging Examples

### Example 1: Successful Multi-Tool Query

```json
{
  "request_id": "req_20250101_123456_abc",
  "timestamp": "2025-01-01T12:34:56Z",
  "query": "Compare NVDA and AMD on earnings and SEC risks",
  "status": "success",
  
  "parsing": {
    "extracted_tickers": ["NVDA", "AMD"],
    "ticker_corrections": [],
    "detected_tools": ["market_data", "news", "documents"],
    "confidence": 0.95
  },
  
  "tool_invocations": [
    {
      "tool": "market_data",
      "tickers": ["NVDA", "AMD"],
      "latency_ms": 1240,
      "result": {
        "NVDA": { "pe_ratio": 45.2, "revenue_growth": "18%", "market_cap_b": 1100 },
        "AMD": { "pe_ratio": 38.5, "revenue_growth": "12%", "market_cap_b": 180 }
      },
      "status": "success"
    },
    {
      "tool": "news",
      "latency_ms": 890,
      "headlines_fetched": 25,
      "sentiment_score": 0.62,
      "status": "success"
    },
    {
      "tool": "documents",
      "query": "earnings revenue guidance",
      "documents_retrieved": 6,
      "latency_ms": 342,
      "result": [
        {
          "source": "AMD_10K_2024.txt",
          "page": 42,
          "snippet": "...[earnings guidance for 2025]...",
          "confidence": 0.89
        },
        {
          "source": "NVDA_10Q_Q4_2024.txt",
          "page": 15,
          "snippet": "...[risk factors]...",
          "confidence": 0.85
        }
      ],
      "status": "success"
    }
  ],
  
  "llm_synthesis": {
    "model": "local-mock",
    "input_tokens": 2450,
    "output_tokens": 524,
    "latency_ms": 145,
    "status": "success"
  },
  
  "response": {
    "analysis": "...",
    "structured": {
      "financial_comparison": "NVDA: Higher P/E (45.2 vs 38.5), stronger growth (18% vs 12%)",
      "competitive_threats": "...",
      "document_citations": [
        {
          "ticker": "AMD",
          "source": "AMD_10K_2024.txt",
          "doc_name": "2024 Annual Report",
          "page": 42
        }
      ]
    }
  },
  
  "total_latency_ms": 2627,
  "all_tools_successful": true
}
```

### Example 2: Partial Failure (Document Retrieval Unavailable)

```json
{
  "request_id": "req_20250101_123457_def",
  "timestamp": "2025-01-01T12:35:00Z",
  "query": "Summarize risks from NVDA 10-K filing",
  "status": "partial_success",
  
  "parsing": {
    "extracted_tickers": ["NVDA"],
    "detected_tools": ["market_data", "news", "documents"]
  },
  
  "tool_invocations": [
    {
      "tool": "market_data",
      "status": "success",
      "latency_ms": 1100
    },
    {
      "tool": "news",
      "status": "success",
      "latency_ms": 850
    },
    {
      "tool": "documents",
      "status": "error",
      "error_type": "FileNotFoundError",
      "error_message": "FAISS index not found at backend/vectorstore/faiss_index/",
      "fallback": "Continued with market_data + news, flagged missing document context",
      "latency_ms": 15,
      "recovery_suggestion": "Run: python backend/vectorstore/build_index.py --data-dir data/documents --out-dir backend/vectorstore/faiss_index"
    }
  ],
  
  "llm_synthesis": {
    "model": "local-mock",
    "warning": "Document tool unavailable; analysis based on market data + news only",
    "status": "success"
  },
  
  "response": {
    "analysis": "...",
    "structured": {
      "risk_assessment": "[Based on news sentiment; SEC filing context unavailable]",
      "document_citations": null
    },
    "warnings": [
      "Document RAG not available. To enable: python backend/vectorstore/build_index.py --data-dir data/documents --out-dir backend/vectorstore/faiss_index"
    ]
  },
  
  "total_latency_ms": 1980
}
```

### Example 3: Ticker Validation with Corrections

```json
{
  "request_id": "req_20250101_123458_ghi",
  "timestamp": "2025-01-01T12:35:30Z",
  "query": "Compare nvidai and intell stock prices",
  "status": "success_with_corrections",
  
  "parsing": {
    "input_tickers": ["nvidai", "intell"],
    "extracted_tickers": ["NVDA", "INTC"],
    "ticker_corrections": [
      {
        "input": "nvidai",
        "output": "NVDA",
        "match_type": "fuzzy_correction",
        "confidence": 0.98,
        "message": "Corrected 'nvidai' to NVDA (Nvidia Corporation)"
      },
      {
        "input": "intell",
        "output": "INTC",
        "match_type": "fuzzy_correction",
        "confidence": 0.97,
        "message": "Corrected 'intell' to INTC (Intel Corporation)"
      }
    ]
  },
  
  "response": {
    "analysis": "...",
    "ticker_corrections": [
      {
        "input": "nvidai",
        "output": "NVDA",
        "message": "Corrected 'nvidai' to NVDA"
      },
      {
        "input": "intell",
        "output": "INTC",
        "message": "Corrected 'intell' to INTC"
      }
    ]
  }
}
```

---

## 3. Debugging Guide: How to Use Traces

### Scenario 1: "The agent gave wrong market data"

1. Retrieve the execution trace for that request ID
2. Check `tool_invocations[tool="market_data"].result`
3. Verify ticker symbol (check `parsing.extracted_tickers`)
4. If correct: Data came from Yahoo Finance; verify against live Yahoo Finance data
5. If incorrect ticker: Check `parsing.ticker_corrections` to see if fuzzy match was too aggressive

### Scenario 2: "The agent didn't retrieve documents"

1. Check `tool_invocations[tool="documents"].status`
2. If `error`: Check `error_message` and `recovery_suggestion`
3. If `success` but no citations: Check if query actually needed documents (see `parsing.detected_tools`)
4. If documents should have been triggered: Check tool selection logic in `orchestrator.parse_query()`

### Scenario 3: "The agent cited the wrong source"

1. Check `response.structured.document_citations`
2. Verify `doc_name` and `page` match the snippet text
3. Check `tool_invocations[tool="documents"].result` for confidence scores
4. If confidence is low (<0.80): FAISS retrieval may have returned semantically similar but incorrect doc

---

## 4. Error Handling & Graceful Degradation

The orchestrator implements **progressive degradation**: if a tool fails, the agent continues with available data.

### Current Implementation (orchestrator.py)

```python
# Document retrieval with error handling
if plan["tools"]["documents"]:
    results["invoked_tools"].append("documents")
    docs = {}
    try:
        from backend.tools import document_search
        for t in plan["tickers"]:
            qterm = f"{t} earnings revenue guidance"
            try:
                docs[t] = document_search.retrieve(qterm, k=3)
            except FileNotFoundError as e:
                # FAISS index not found; log and continue
                docs[t] = [{"error": str(e), "type": "missing_index"}]
            except Exception as e:
                docs[t] = [{"error": f"Retrieval failed: {str(e)}", "type": "unknown"}]
        results["data"]["documents"] = docs
    except (ImportError, ModuleNotFoundError) as e:
        # Module not installed; remove tool from invoked list and continue
        results["data"]["documents"] = {"note": "Document search skipped"}
        results["invoked_tools"].remove("documents")

# LLM synthesis always succeeds (mock mode)
prompt = ANALYST_SUMMARY_PROMPT.format(inputs=results["data"])
llm_out = self.llm.generate(prompt)
results["analysis"] = llm_out.get("text")

# Return partial results with warnings
results["warnings"] = [...]
return results
```

### Graceful Degradation Levels

| Level | Scenario | Behavior |
|-------|----------|----------|
| **Level 0** | All tools succeed | Full analysis with all citations |
| **Level 1** | One tool fails | Continue with remaining tools; flag missing context |
| **Level 2** | Multiple tools fail | Return market data only; warn analyst |
| **Level 3** | No tickers found | Return helpful message; suggest tickers |

---

## 5. Audit Trail for Compliance

Every request is traceable for compliance review:

```python
# Example: Export audit trail for SOX/FINRA review
audit_entry = {
    "request_id": "req_...",
    "analyst_id": "analyst_123",  # Future: add auth
    "timestamp": "2025-01-01T12:34:56Z",
    "query": "...",
    "tools_invoked": ["market_data", "news", "documents"],
    "data_sources": [
        "yahoo_finance",
        "rss_feeds",
        "sec_filings_faiss"
    ],
    "document_citations": [
        {
            "ticker": "AMD",
            "source": "AMD_10K_2024.txt",
            "page": 42,
            "snippet_hash": "sha256:abc123..."  # Verify immutability
        }
    ],
    "analysis_output": "...",
    "execution_trace": { ... }
}

# Persist to audit log (future: DynamoDB, S3, Athena for analysis)
audit_log.append(audit_entry)
```

---

## 6. Monitoring Dashboard (Bedrock Production)

When deployed to Bedrock, CloudWatch dashboards should show:

- **Agent success rate** (% successful queries)
- **Tool invocation frequency** (which tools most used)
- **Average latency** (by tool)
- **Error rate** (by type)
- **LLM token usage** (cost tracking)
- **Document citation frequency** (RAG adoption)

Example CloudWatch metric:

```python
cloudwatch.put_metric_data(
    Namespace="InvestmentResearchAgent",
    MetricData=[
        {
            "MetricName": "ToolInvocationCount",
            "Value": 1,
            "Unit": "Count",
            "Dimensions": [
                {"Name": "ToolName", "Value": "documents"},
                {"Name": "Status", "Value": "success"}
            ]
        }
    ]
)
```

---

## Conclusion

**Observability is built into the agent from day one.** Every request is traceable, errors are gracefully handled, and execution traces provide evidence for compliance audits. This design enables rapid debugging, cost tracking, and confidence in production deployments.
