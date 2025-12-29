"""
Build a FAISS index from PDFs in the data/documents folder.
Produces `index.faiss` and `metadata.json` in `backend/vectorstore/faiss_index`.

Usage:
  python build_index.py --data-dir data/documents --out-dir backend/vectorstore/faiss_index
"""
import argparse
from pathlib import Path
import json
from typing import List

from sentence_transformers import SentenceTransformer
import faiss
from PyPDF2 import PdfReader


def extract_text_from_pdf(path: Path) -> List[str]:
    reader = PdfReader(str(path))
    pages = []
    for p, page in enumerate(reader.pages):
        try:
            text = page.extract_text() or ""
        except Exception:
            text = ""
        pages.append((p + 1, text))
    return pages


def chunk_text(text: str, max_chars: int = 1000):
    chunks = []
    start = 0
    while start < len(text):
        chunks.append(text[start : start + max_chars])
        start += max_chars
    return chunks


def build_index(data_dir: Path, out_dir: Path):
    model = SentenceTransformer("all-MiniLM-L6-v2")
    out_dir.mkdir(parents=True, exist_ok=True)

    embeddings = []
    metadata = {}
    idx = 0
    for pdf in sorted(data_dir.glob("*.pdf")):
        pages = extract_text_from_pdf(pdf)
        for page_num, text in pages:
            for chunk in chunk_text(text):
                emb = model.encode(chunk)
                embeddings.append(emb.astype("float32"))
                metadata[idx] = {
                    "doc_name": pdf.name,
                    "page": page_num,
                    "text": chunk[:2000],
                    "source": f"data/documents/{pdf.name}#page={page_num}",
                }
                idx += 1

    import numpy as np

    X = np.vstack(embeddings)
    dim = X.shape[1]
    index = faiss.IndexFlatL2(dim)
    index.add(X)
    faiss.write_index(index, str(out_dir / "index.faiss"))
    with open(out_dir / "metadata.json", "w", encoding="utf-8") as f:
        json.dump(metadata, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", required=True)
    parser.add_argument("--out-dir", required=True)
    args = parser.parse_args()
    build_index(Path(args.data_dir), Path(args.out_dir))
