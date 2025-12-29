"""
Agent orchestrator: explicit decision logic to select tools, aggregate results,
and produce structured analyst-grade output.

OBSERVABILITY NOTE:
- Every request is logged with an execution trace (request_id, tools invoked, latencies)
- Tool invocations are explicit if/else blocks (not implicit in prompts)
- Failures are gracefully handled; partial results returned with warnings
- Document citations are extracted and surfaced for compliance audit trails
"""
from typing import List, Dict, Any
import uuid
import time
from backend.tools import market_data, news_search
from backend.tools.ticker_validator import extract_and_validate_tickers
from backend.models.llm import get_llm
from backend.agent.prompts import ANALYST_SUMMARY_PROMPT


class Orchestrator:
    def __init__(self, llm=None):
        self.llm = llm or get_llm()

    def parse_query(self, query: str) -> Dict[str, Any]:
        """
        Very explicit, simple parsing rules to decide which tools to call.
        This is NOT implicit in a single prompt; it's explicit code.
        Also validates and corrects ticker names.
        
        TASK 3 FIX: Document RAG is non-optional for earnings/SEC/filings queries.
        These queries MUST trigger document retrieval to reduce hallucination risk.
        """
        q = query.lower()
        
        # Check for market data keywords
        has_market_keywords = any(tok in q for tok in ["compare", "market cap", "revenue", "pe", "eps", "growth", "price", "valuation"])
        
        # Extract and validate tickers (handles misspellings)
        tickers, corrections = extract_and_validate_tickers(query)
        has_company_mentions = len(tickers) > 0
        
        # --- TASK 3: Enforce document RAG for earnings/SEC/filings ---
        # These keywords indicate queries where hallucination risk is HIGH
        # and sourced documents are CRITICAL for accuracy and compliance.
        sec_keywords = ["filing", "10-k", "10q", "10-q", "sec", "earnings", "report", "financials", "document", 
                        "quarterly report", "quarterly reports", "filings", "risk factor", "risk factors", "guidance"]
        document_mandatory = any(tok in q for tok in sec_keywords)
        
        tools = {
            "market_data": has_market_keywords or has_company_mentions,
            # Always fetch news if we're analyzing companies
            "news": has_company_mentions or any(tok in q for tok in ["news", "recent", "headlines", "sentiment", "announc"]),
            "documents": document_mandatory,  # Non-optional for SEC/earnings/financial document queries
        }

        return {
            "tools": tools,
            "tickers": tickers,
            "ticker_corrections": corrections,  # Track any corrections made
            "document_required": document_mandatory  # Signal that this query needs SEC sources
        }

    def run(self, query: str) -> Dict[str, Any]:
        """
        Execute the agent orchestration pipeline with full observability.
        
        Returns:
        - Structured analysis with citations
        - Execution trace (tools invoked, latencies, errors)
        - Partial results if tool failure (graceful degradation)
        """
        # TASK 4: Initialize execution trace for observability
        request_id = str(uuid.uuid4())[:8]
        start_time = time.time()
        execution_trace = {
            "request_id": request_id,
            "timestamp": time.time(),
            "query": query,
            "tool_invocations": []
        }
        
        plan = self.parse_query(query)
        results: Dict[str, Any] = {
            "query": query,
            "request_id": request_id,
            "invoked_tools": [],
            "data": {},
            "ticker_corrections": plan.get("ticker_corrections", []),
            "execution_trace": execution_trace,
            "warnings": []
        }
        
        # If no tickers found, notify user
        if not plan["tickers"]:
            results["message"] = "No valid stock tickers found. Try: NVDA, AMD, INTC or their full names (NVIDIA, Advanced Micro, Intel)"
            return results
        
        # TASK 3: Warn if document-required query cannot retrieve documents
        if plan.get("document_required") and not plan["tools"]["documents"]:
            results["warnings"].append("⚠️  This query appears to ask about SEC/earnings documents, but document retrieval is not available. To enable: python backend/vectorstore/build_index.py --data-dir data/documents --out-dir backend/vectorstore/faiss_index")

        # Market data
        if plan["tools"]["market_data"] and plan["tickers"]:
            tool_start = time.time()
            results["invoked_tools"].append("market_data")
            try:
                md = market_data.compare_companies(plan["tickers"])  # real numeric data
                results["data"]["market_data"] = md
                # TASK 4: Log tool invocation
                execution_trace["tool_invocations"].append({
                    "tool": "market_data",
                    "status": "success",
                    "latency_ms": int((time.time() - tool_start) * 1000)
                })
            except Exception as e:
                results["warnings"].append(f"Market data retrieval failed: {str(e)}")
                execution_trace["tool_invocations"].append({
                    "tool": "market_data",
                    "status": "error",
                    "error": str(e)
                })

        # News
        if plan["tools"]["news"]:
            tool_start = time.time()
            results["invoked_tools"].append("news")
            try:
                feeds = [
                    "https://finance.yahoo.com/rss/",
                    "https://news.google.com/rss/search?q=NVDA+OR+AMD+OR+INTC&hl=en-US&gl=US&ceid=US:en",
                ]
                headlines = news_search.fetch_rss_headlines(feeds, limit=30)
                news_summary = news_search.analyze_headlines(headlines)
                results["data"]["news"] = {"headlines": headlines, "summary": news_summary}
                execution_trace["tool_invocations"].append({
                    "tool": "news",
                    "status": "success",
                    "headlines_count": len(headlines),
                    "latency_ms": int((time.time() - tool_start) * 1000)
                })
            except Exception as e:
                results["warnings"].append(f"News retrieval failed: {str(e)}")
                execution_trace["tool_invocations"].append({
                    "tool": "news",
                    "status": "error",
                    "error": str(e)
                })

        # Document retrieval (lazy import to avoid heavy deps at server startup)
        if plan["tools"]["documents"]:
            tool_start = time.time()
            results["invoked_tools"].append("documents")
            docs = {}
            try:
                from backend.tools import document_search
                doc_result_count = 0
                for t in plan["tickers"]:
                    qterm = f"{t} earnings revenue guidance"
                    try:
                        retrieved = document_search.retrieve(qterm, k=3)
                        docs[t] = retrieved
                        doc_result_count += len(retrieved)
                    except FileNotFoundError as e:
                        docs[t] = [{"error": str(e)}]
                    except Exception as e:
                        docs[t] = [{"error": f"Could not retrieve documents: {str(e)}"}]
                results["data"]["documents"] = docs
                execution_trace["tool_invocations"].append({
                    "tool": "documents",
                    "status": "success",
                    "documents_retrieved": doc_result_count,
                    "latency_ms": int((time.time() - tool_start) * 1000)
                })
            except (ImportError, ModuleNotFoundError) as e:
                # Should not happen now, but keep as safety net
                results["data"]["documents"] = {"note": "Document search skipped"}
                if "documents" in results["invoked_tools"]:
                    results["invoked_tools"].remove("documents")
                results["warnings"].append(f"Document search unavailable: {str(e)}")
                execution_trace["tool_invocations"].append({
                    "tool": "documents",
                    "status": "error",
                    "error": f"Module unavailable: {str(e)}"
                })

        # Compose analysis using LLM abstraction (mock/local).
        llm_start = time.time()
        inputs = {
            "market_data": results["data"].get("market_data"),
            "news": results["data"].get("news"),
            "documents": results["data"].get("documents"),
        }

        prompt = ANALYST_SUMMARY_PROMPT.format(inputs=inputs)
        llm_out = self.llm.generate(prompt)
        results["analysis"] = llm_out.get("text")
        
        # TASK 4: Log LLM invocation
        execution_trace["tool_invocations"].append({
            "tool": "llm_synthesis",
            "model": "local-mock",
            "status": "success",
            "latency_ms": int((time.time() - llm_start) * 1000)
        })

        # TASK 3: Surface document citations in structured output
        doc_citations = []
        docs = results["data"].get("documents", {})
        if isinstance(docs, dict):
            for t, doclist in docs.items():
                if isinstance(doclist, list):
                    for doc in doclist:
                        if isinstance(doc, dict) and ("source" in doc or "doc_name" in doc):
                            citation = {
                                "ticker": t,
                                "source": doc.get("source"),
                                "doc_name": doc.get("doc_name"),
                                "page": doc.get("page"),
                                "snippet": doc.get("text_snippet", "")[:200]  # Truncate for response
                            }
                            doc_citations.append(citation)

        # Also provide a structured JSON extraction (best-effort from the mock LLM)
        results["structured"] = {
            "financial_comparison": "See analysis",
            "competitive_threats": "See analysis",
            "news_sentiment": results["data"].get("news", {}).get("summary"),
            "risk_assessment": "See analysis",
            "document_citations": doc_citations if doc_citations else None
        }
        
        # TASK 4: Finalize execution trace
        execution_trace["total_latency_ms"] = int((time.time() - start_time) * 1000)
        execution_trace["success"] = len([t for t in execution_trace["tool_invocations"] if t["status"] == "success"])
        execution_trace["errors"] = len([t for t in execution_trace["tool_invocations"] if t["status"] == "error"])

        return results


def create_and_run(query: str):
    orch = Orchestrator()
    return orch.run(query)
