# Amazon Bedrock Alignment & Migration Path

## Why Amazon Bedrock + Claude?

### Strategic Rationale

**Amazon Bedrock** is the serverless foundation for the production system. Here's why:

#### 1. Claude (Anthropic) for Financial Analysis
- **Long context window** (100K+ tokens): Handles entire SEC filings without chunking
- **Strong reasoning**: Constitutional AI training excels at multi-step financial reasoning
- **Interpretability**: Outputs are traceable, reducing hallucination risk in financial claims
- **Cost-effective**: Pay per token; no enterprise licensing

#### 2. Bedrock as Platform
- **Serverless**: No infrastructure management; seamless scaling
- **Managed**: AWS handles model updates, monitoring, compliance
- **Integrated**: Native logging (CloudWatch), tracing (X-Ray), IAM security
- **Multi-model**: Can swap between Claude, other Anthropic models, or third-party models

#### 3. Investment Research Context
- SEC documents are **structured, machine-readable**: Perfect for RAG
- **Regulatory compliance**: Bedrock offers audit trails; all queries/responses loggable
- **Financial accuracy**: Claude's reasoning is strong for balance sheet analysis, risk decomposition
- **Latency tolerance**: Financial decisions accept 1–2 second response times (not real-time)

---

## Mapping Local Agent to Bedrock Concepts

The current local architecture maps directly to Bedrock's agent semantics:

### Concept Alignment

| Local Component | Bedrock Equivalent | Purpose |
|---|---|---|
| `Orchestrator` (tool selector) | **Agent Planning Loop** | Decides which tools to invoke based on query |
| `Tools` (market_data, news, documents) | **Tool Definitions** | Bedrock Agent invokes registered tools |
| `LLM.generate()` | **bedrock.invoke_model()** or **bedrock.invoke_agent()** | Synthesizes tool outputs into analysis |
| `Tool results aggregation` | **Agent Execution Trace** | Bedrock tracks tool calls, results, and final response |
| `Query → Response` | **Agent Loop** | Single API call orchestrates entire flow |

### Local Agent Execution Flow

```
User Query
    ↓
Orchestrator.parse_query()  [Detect tools needed]
    ↓
Tool Selection (explicit if/else)
    ├─→ market_data.compare_companies() → Dict
    ├─→ news_search.fetch_rss_headlines() → List
    └─→ document_search.retrieve() → List[Dict]
    ↓
LLM.generate(prompt + tool_outputs)  [Synthesis]
    ↓
Return structured { analysis, citations, ... }
```

### Bedrock Agent Execution Flow (Equivalent)

```
User Query
    ↓
bedrock.invoke_agent({
  agentId: "ira-agent",
  query: "Compare NVDA and AMD earnings...",
  toolInput: { ... }
})
    ↓
Bedrock Agent Planning Loop:
  1. Claude reads query + tool definitions
  2. Decides which tools to invoke
  3. Invokes tools (market_data, news, documents) via Lambda
  4. Receives tool outputs
  5. Synthesizes final response
    ↓
Return agent_response { response_text, citations, tool_trace }
```

---

## Pseudo-Code: Bedrock Migration

### Current Local Code

```python
# backend/agent/orchestrator.py
def run(self, query: str) -> Dict[str, Any]:
    plan = self.parse_query(query)  # Explicit tool selection
    
    results = {
        "query": query,
        "invoked_tools": [],
        "data": {}
    }
    
    # Explicit tool calls
    if plan["tools"]["market_data"]:
        results["data"]["market_data"] = market_data.compare_companies(plan["tickers"])
    
    if plan["tools"]["news"]:
        results["data"]["news"] = news_search.fetch_rss_headlines(...)
    
    if plan["tools"]["documents"]:
        results["data"]["documents"] = document_search.retrieve(...)
    
    # Synthesis
    llm_out = self.llm.generate(prompt_with_tool_outputs)
    results["analysis"] = llm_out["text"]
    
    return results
```

### Bedrock Agent Code (Proposed)

```python
# backend/agent/bedrock_orchestrator.py
import boto3
import json

bedrock_agent = boto3.client("bedrock-agent-runtime", region_name="us-east-1")

def run_bedrock_agent(query: str) -> Dict[str, Any]:
    """
    Invokes Bedrock Agent for investment research.
    Bedrock handles tool selection, invocation, and synthesis automatically.
    """
    
    # Define tool specifications (would be registered in AWS Bedrock console)
    tools_spec = [
        {
            "name": "market_data",
            "description": "Fetch real-time financial metrics from Yahoo Finance",
            "input_schema": {
                "type": "object",
                "properties": {
                    "tickers": {"type": "array", "items": {"type": "string"}}
                }
            }
        },
        {
            "name": "news_search",
            "description": "Fetch and analyze news headlines from RSS feeds",
            "input_schema": {
                "type": "object",
                "properties": {
                    "query": {"type": "string"}
                }
            }
        },
        {
            "name": "document_search",
            "description": "Retrieve SEC filings and financial documents via FAISS RAG",
            "input_schema": {
                "type": "object",
                "properties": {
                    "query": {"type": "string"},
                    "k": {"type": "integer", "default": 3}
                }
            }
        }
    ]
    
    # Invoke Bedrock Agent (Claude handles all orchestration)
    response = bedrock_agent.invoke_agent(
        agentId="ira-investment-agent",  # Pre-registered in Bedrock
        sessionId="session-123",
        inputText=query,
        toolInput=json.dumps({"query": query}),
        sessionState={}
    )
    
    # Parse response with embedded tool trace
    result = {
        "query": query,
        "analysis": response["responseText"],
        "tool_trace": response.get("toolTrace", []),
        "invoked_tools": [t["toolName"] for t in response.get("toolTrace", [])],
        "execution_trace": response  # Full trace for audit/debug
    }
    
    return result


# Tool handler functions (invoked by Bedrock)
def handle_market_data(tickers: list) -> dict:
    """Tool handler registered with Bedrock."""
    from backend.tools import market_data
    return market_data.compare_companies(tickers)

def handle_news_search(query: str) -> dict:
    """Tool handler registered with Bedrock."""
    from backend.tools import news_search
    return news_search.fetch_rss_headlines(..., query=query)

def handle_document_search(query: str, k: int = 3) -> dict:
    """Tool handler registered with Bedrock."""
    from backend.tools import document_search
    return {"results": document_search.retrieve(query, k=k)}
```

### Migration Checklist

- [ ] Register agent in AWS Bedrock console
- [ ] Define tool schemas in Bedrock
- [ ] Create Lambda wrappers for each tool (or use Bedrock tool Lambda integration)
- [ ] Update orchestrator to call `bedrock_agent.invoke_agent()` instead of local `run()`
- [ ] Test tool invocations via Bedrock console
- [ ] Add CloudWatch logging for audit trail
- [ ] Set up IAM role with S3 (documents), Bedrock invoke permissions

---

## Key Advantages of Bedrock Migration

| Aspect | Local | Bedrock |
|---|---|---|
| **Tool orchestration** | Manual if/else in code | Automatic agent planning loop |
| **LLM quality** | Mock responses | Claude (production-grade reasoning) |
| **Scalability** | Single server | Serverless, unlimited concurrency |
| **Logging** | File-based | CloudWatch, integrated tracing |
| **Cost at scale** | $0 local, compute for server | $0.01–$0.10 per query (token-based) |
| **Compliance** | Manual audit logs | Built-in execution trace + IAM audit |

---

## Cost Assumptions (Bedrock)

Using Claude via Bedrock at production scale:

- **Per query**: ~2,000 input tokens (query + tool outputs) + 500 output tokens
- **Token cost**: $0.003 (input/1K) + $0.015 (output/1K) = ~$0.01 per query
- **Daily volume** (100 analyst queries): ~$1/day = **~$30/month**
- **Peak** (1,000 queries/day): ~$300/month

Compare to on-premise server cost ($500–$2,000/month) or third-party research APIs ($2,000–$50,000/month).

---

## Conclusion

**The Investment Research Agent is architected for Bedrock from day one.** Tool definitions, explicit orchestration, and structured outputs mirror Bedrock's agent paradigm. Migration from local to production Bedrock is a **configuration change, not a rewrite**—swap `self.llm.generate()` for `bedrock_agent.invoke_agent()` and wire up tool handlers.
