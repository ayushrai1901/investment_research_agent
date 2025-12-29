from fastapi import FastAPI
from pydantic import BaseModel
from backend.agent.orchestrator import Orchestrator

app = FastAPI(title="Investment Research Agent (local demo)")


class AnalyzeRequest(BaseModel):
    query: str


class AnalyzeResponse(BaseModel):
    query: str
    invoked_tools: list
    data: dict
    analysis: str
    structured: dict


orch = Orchestrator()


@app.get("/")
def root():
    return {"message": "Investment Research Agent API. POST to /analyze with {\"query\": \"...\"}", "status": "running"}


@app.post("/analyze", response_model=AnalyzeResponse)
def analyze(req: AnalyzeRequest):
    res = orch.run(req.query)
    return {
        "query": res.get("query"),
        "invoked_tools": res.get("invoked_tools"),
        "data": res.get("data"),
        "analysis": res.get("analysis"),
        "structured": res.get("structured"),
    }
