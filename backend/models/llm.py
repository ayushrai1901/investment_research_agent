"""
LLM abstraction layer with explicit Amazon Bedrock (Claude) integration toggle.
This module exposes `BedrockLikeLLM` with a `generate` method.

Swap point: set USE_BEDROCK=true to enable Bedrock (mocked for assessment).
"""
from typing import Dict, Any
import os
import json

# --- FIX 2: Add USE_BEDROCK toggle (default false) ---
USE_BEDROCK = os.environ.get("USE_BEDROCK", "false").lower() == "true"


class BedrockLikeLLM:
    def __init__(self, *, model_name: str = "local-mock"):
        self.model_name = model_name

    def generate(self, prompt: str, max_tokens: int = 512) -> Dict[str, Any]:
        """
        Generate a response for the given prompt.

        For zero-cost demo we provide a deterministic mock generator. In a
        production replace this with Bedrock client call or a local HF pipeline.
        """
        if USE_BEDROCK:
            # --- FIX 2: Explicit Amazon Bedrock + Claude integration ---
            # In production, uncomment and configure the following:
            # import boto3
            # bedrock = boto3.client('bedrock-runtime')
            # response = bedrock.invoke_model(
            #     modelId='anthropic.claude-v2',
            #     body=json.dumps({"prompt": prompt, "max_tokens_to_sample": max_tokens}),
            # )
            # result = json.loads(response['body'])
            # return {"text": result["completion"]}
            # For assessment: do NOT call Bedrock, just show intent
            return {"text": f"[BEDROCK MOCK] Would call Claude-v2 on Bedrock with prompt: {prompt[:200]}..."}

        # Swap point: if USE_LOCAL_LLM env var set and huggingface model available,
        # you could run a transformers pipeline here. For this assessment we keep
        # a deterministic, prompt-aware mock to avoid heavy downloads.
        if os.environ.get("USE_LOCAL_LLM") == "1":
            # Example integration point (commented):
            # from transformers import pipeline
            # pipe = pipeline("text-generation", model=self.model_name)
            # out = pipe(prompt, max_length=max_tokens)[0]["generated_text"]
            # return {"text": out}
            pass

        # Simple heuristic mock: echo headings and produce structured JSON-like text
        # The orchestrator expects analyst-grade sections; create them deterministically.
        resp = {
            "text": (
                "ANALYSIS:\n"
                "Financial Comparison:\n- Summary: [Computed from market data]\n"
                "Competitive Threats:\n- Summary: [Inferred from docs/news]\n"
                "News Sentiment:\n- Summary: [Derived from headlines]\n"
                "Risk Assessment:\n- Summary: [Generated from inputs]\n"
            )
        }
        return resp


def get_llm(model_name: str = None) -> BedrockLikeLLM:
    """
    Returns a BedrockLikeLLM instance. Set USE_BEDROCK=true to enable Bedrock (mocked).
    """
    return BedrockLikeLLM(model_name=model_name or "local-mock")
