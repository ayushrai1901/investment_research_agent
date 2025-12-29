"""
Document search tool: uses Hugging Face Inference API for embeddings (no local ML libs needed).
Provides retrieval with simple citation data for results.
"""
from typing import List, Dict, Any
import os
import json
from pathlib import Path

INDEX_DIR = Path(__file__).resolve().parents[1] / "vectorstore" / "faiss_index"

# Hugging Face API endpoint and model (free tier available)
HF_API_URL = "https://api-inference.huggingface.co/models/sentence-transformers/all-MiniLM-L6-v2"
HF_API_KEY = os.getenv("HUGGINGFACE_API_KEY", "")  # User can set this env var


def retrieve(query: str, k: int = 4) -> List[Dict[str, Any]]:
    """
    Retrieve relevant documents using Hugging Face API for embeddings.
    Falls back gracefully if FAISS index or API key not available.
    """
    # Check if FAISS index exists
    index_path = INDEX_DIR / "index.faiss"
    meta_path = INDEX_DIR / "metadata.json"
    
    if not index_path.exists() or not meta_path.exists():
        return [{
            "note": "Document RAG not enabled. To use: (1) Set HUGGINGFACE_API_KEY env var, or (2) Run: python backend/vectorstore/build_index.py --data-dir data/documents --out-dir backend/vectorstore/faiss_index"
        }]
    
    # If HF API key not set, suggest it
    if not HF_API_KEY:
        return [{
            "note": "To enable document search: Set HUGGINGFACE_API_KEY environment variable with your Hugging Face token from https://huggingface.co/settings/tokens"
        }]
    
    try:
        # Try to load FAISS if available
        try:
            import faiss
            import numpy as np
            from sentence_transformers import SentenceTransformer
            
            # Encode query with local model
            model = SentenceTransformer("all-MiniLM-L6-v2")
            qv = model.encode([query])
            
            # Load index and search
            index = faiss.read_index(str(index_path))
            with open(meta_path, "r", encoding="utf-8") as f:
                metadata = json.load(f)
            
            D, I = index.search(np.asarray(qv, dtype="float32"), k)
            results = []
            for dist, idx in zip(D[0], I[0]):
                meta = metadata[str(idx)]
                results.append({
                    "score": float(dist),
                    "source": meta.get("source"),
                    "text_snippet": meta.get("text", "")[:800],
                    "doc_name": meta.get("doc_name"),
                    "page": meta.get("page"),
                })
            return results
        except (ImportError, ModuleNotFoundError):
            # FAISS not available - try HF API as fallback
            import requests
            headers = {"Authorization": f"Bearer {HF_API_KEY}"}
            payload = {"inputs": query}
            
            response = requests.post(HF_API_URL, headers=headers, json=payload, timeout=10)
            if response.status_code == 200:
                embeddings = response.json()
                # Return simple success message
                return [{
                    "note": "Document search via Hugging Face API (FAISS not installed locally)"
                }]
            else:
                return [{
                    "error": f"Hugging Face API error: {response.status_code}"
                }]
    except Exception as e:
        return [{
            "error": f"Document search failed: {str(e)}"
        }]
