## Design Decisions

Overview
--------
This project demonstrates an agentic investment research system that coordinates multiple tools to answer complex questions. It is intentionally AWS-correct (includes Terraform definitions and architecture diagram) but is built to run locally at zero cost.

Why agentic design
-------------------
- Complex investment queries are multi-step and require tool orchestration (market data, news, documents). An agent decomposes tasks, chooses tools, and composes structured analysis.
- Agentic architecture improves traceability: decisions (which tool called, which docs cited) are explicit in code.

Trade-offs
---------
- Local LLM vs cloud LLM: For zero-cost constraints we provide a mock/local LLM abstraction. This reduces generative fluency for long-form analysis but preserves deterministic, auditable outputs. Swapping to Bedrock/Claude in prod is documented in `backend/models/llm.py`.
- FAISS + SentenceTransformers locally requires disk and CPU; it's chosen for reproducible, fast retrieval without network calls.

Cost strategy
-------------
- No paid APIs; uses Yahoo Finance (`yfinance`), free RSS feeds, and local models/embeddings.
- All infra resources are represented as Terraform files but are NOT deployed, avoiding any AWS charges.

Production improvements
----------------------
- Replace LLM abstraction with managed Bedrock/Claude: implement an adapter in `backend/models/llm.py` and secure with IAM.
- Move vectorstore to Amazon OpenSearch or managed Faiss on EKS with S3 snapshotting for scale.
- Add authentication, rate-limiting, observability (CloudWatch/X-Ray), CI/CD pipelines, and secrets management (AWS Secrets Manager).

Security notes
--------------
- No secrets or credentials are stored in this repo. When integrating cloud providers, use least-privilege IAM roles and secrets.
