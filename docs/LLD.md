# Investment Research Agent — Low-Level Design (LLD)

## 1. Overview
This document describes the low-level design of the Investment Research Agent, a local-first, agentic system for investment analysis. The system orchestrates multiple tools (market data, news, document RAG) and exposes both a web UI and HTTP API. All components are designed for zero-cost local execution, with AWS-correct stubs for future productionization.

---

## 2. Component Diagram

```
+-------------------+         +-------------------+
|   Web Frontend    | <-----> |    HTTP API       |
+-------------------+         +-------------------+
         |                             |
         v                             v
+-------------------+         +-------------------+
|   Agent Orchestrator         |  Tools Layer      |
+-------------------+         +-------------------+
         |                             |
         v                             v
+-------------------+         +-------------------+
|  LLM Abstraction  |         | Market Data Tool  |
+-------------------+         +-------------------+
         |                             |
         v                             v
+-------------------+         +-------------------+
| Document RAG Tool |         | News Tool         |
+-------------------+         +-------------------+
```

---

## 3. Key Modules

### 3.1 Agent Orchestrator (`backend/agent/orchestrator.py`)
- Parses user queries, detects intent (market data, news, document, or combo)
- Selects tools based on keywords (e.g., "earnings", "SEC", "filings" trigger document RAG)
- Aggregates tool outputs into a structured response
- Surfaces document citations in the response

### 3.2 Market Data Tool (`backend/tools/market_data.py`)
- Uses `yfinance` to fetch real-time financial metrics for tickers
- Handles ticker validation and correction

### 3.3 News Tool (`backend/tools/news_search.py`)
- Fetches live RSS feeds (Yahoo Finance, Google News)
- Performs simple sentiment analysis

### 3.4 Document RAG Tool (`backend/tools/document_search.py`)
- Uses FAISS + SentenceTransformers for local document retrieval
- Returns text snippets and citation metadata (doc name, page, source)

### 3.5 LLM Abstraction (`backend/models/llm.py`)
- Local mock LLM by default (zero-cost)
- Explicit toggle for Amazon Bedrock + Claude (see `USE_BEDROCK` env var)
- Production swap point is clearly commented

---

## 4. Data Flow

1. User submits query via web UI or API
2. Orchestrator parses query, selects tools
3. Each tool returns structured data (market metrics, news, document snippets)
4. LLM layer generates analyst-style summary
5. Response includes structured fields and document citations

---

## 5. API Contract

- **POST /analyze**
  - Input: `{ "query": "Compare NVDA and AMD on earnings" }`
  - Output: `{ "analysis": "...", "structured": { ... }, "document_citations": [ ... ] }`

---

## 6. Extensibility & Productionization
- Swap LLM to Bedrock/Claude by setting `USE_BEDROCK=true`
- Move FAISS to OpenSearch for scale
- Add authentication, monitoring, and CI/CD as needed
- Terraform files in `infra/terraform/` provide AWS resource stubs (not deployed)

---

## 7. Security & Cost
- No secrets or credentials in repo
- All execution is local and free by default
- AWS resources are reference-only

---

## 8. References
- See `README.md` for usage
- See `docs/design-decisions.md` for architecture rationale
- See `architecture/architecture-diagram.png` for system diagram
