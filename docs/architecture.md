# ProcurePilot AI — Architecture

```mermaid
flowchart TD
 A[Buyer requirement / supplier catalogue] --> B[Streamlit UI]
 B --> C[SQLite persistence]
 B --> D[Quotation ingestion]
 D --> E[Pydantic validation + evidence]
 E --> F[Product matching]
 F --> G[Deterministic procurement engine]
 G --> H[Eligibility and landed-cost comparison]
 I[Fictional policy Markdown] --> J[Hybrid retrieval]
 J --> K[Source passages and citations]
 H --> L[Negotiation draft generator]
 K --> M[Policy explanation by retrieved evidence]
 L --> N[Human review]
 H --> B
 M --> B
 N --> B
```

## Runtime layers

- **Presentation:** `app.py`, Streamlit pages, Plotly charts.
- **Persistence:** `src/database.py`, SQLite schema, account password hashing and audit records.
- **Marketplace:** `src/marketplace.py`, synthetic seller/product seed data and Haversine distance.
- **Ingestion:** `src/ingestion/quotation_ingestion.py`, pandas/openpyxl/pdfplumber and Pydantic.
- **Decisioning:** `src/procurement/engine.py` (original milestone engine) and `marketplace_engine.py` (extended marketplace checks).
- **ML matching:** `src/matching/product_matching.py`; TF-IDF baseline and optional Sentence Transformer adapter.
- **Retrieval:** `src/retrieval/policy_rag.py`; TF-IDF plus optional BM25.
- **Negotiation:** `src/negotiation/assistant.py`; deterministic template and number allow-list check.

## Trust boundaries

The LLM provider and agent orchestrator described in the proposal are not active in this build. No LLM controls eligibility, money, purchase, payment, or outbound communications. The current policy assistant surfaces matching source passages instead of inventing a synthesized answer.
