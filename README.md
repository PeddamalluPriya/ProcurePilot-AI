# 🧭 ProcurePilot AI
**Intelligent Supplier Quotation Analysis and Negotiation**

[![Live App](https://img.shields.io/badge/Live%20App-Streamlit-FF4B4B?logo=streamlit&logoColor=white)](https://YOUR-APP.streamlit.app)
[![Interactive Tour](https://img.shields.io/badge/Interactive%20Tour-GitHub%20Pages-2F80FF)](https://YOUR-USERNAME.github.io/ProcurePilotAI/)
![Python](https://img.shields.io/badge/Python-3.10--3.12-3776AB?logo=python&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green)

> **Smarter Procurement. Better Decisions. Stronger Negotiations.**
> A procurement decision-support prototype. **All suppliers, prices, stock and locations are synthetic demo data.** The buyer always decides; the app never places orders, makes payments or contacts suppliers.

🔗 **[Try the live app](https://YOUR-APP.streamlit.app)** · 🎬 **[Interactive tour](https://YOUR-USERNAME.github.io/ProcurePilotAI/)** · 🖥️ **[Slide-style tour](https://YOUR-USERNAME.github.io/ProcurePilotAI/slides.html)**

## The problem
The cheapest unit price is often not the cheapest decision. In an illustrative 500-unit example, Supplier A (₹92/unit, ₹9,500 freight) lands at ₹65,490, while Supplier B (₹97/unit, ₹1,500 freight) lands at ₹59,000. Supplier C looks cheapest at ₹85 but requires a 1,000-unit minimum order. Landed total = (qty × unit price + freight) × (1 + tax).

## Screenshots
| Overview | Buyer Portal |
|---|---|
| ![Overview](docs/screenshots/01_overview.png) | ![Buyer Portal](docs/screenshots/02_buyer_portal.png) |
| **Marketplace** | **Seller Portal** |
| ![Marketplace](docs/screenshots/03_marketplace.png) | ![Seller Portal](docs/screenshots/04_seller_portal.png) |

![Analytics](docs/screenshots/05_analytics.png)

## What it does
- **Two-sided marketplace:** buyers post requirements; sellers create profiles, list products and submit quotations.
- **Quotation ingestion:** CSV, XLSX and text-based PDF, validated with Pydantic and kept with source evidence. Missing price terms are flagged for review, never guessed. *(No OCR for scanned PDFs yet.)*
- **Deterministic decision engine:** landed cost plus hard checks for spec, budget, MOQ, stock, validity and delivery (5-day flexibility).
- **Product matching:** TF-IDF baseline and a pretrained Sentence Transformer (`all-MiniLM-L6-v2`, 384-d, cosine similarity). Critical-attribute gates are independent, so semantic similarity cannot override a spec mismatch.
- **Policy Assistant:** retrieves source-referenced passages (BM25 or TF-IDF). It retrieves; it does not write answers.
- **Negotiation Workspace:** editable draft, local approval, audit logged. Nothing is sent.
- **Analytics:** Plotly catalogue charts.

## Design principles
1. Missing essential pricing terms remain unknown.
2. Semantic similarity cannot override critical specification mismatches.
3. Calculations and eligibility are deterministic Python.
4. AI output is advisory and needs human review.
5. No supplier is contacted and no purchase is made automatically.
6. Synthetic data is always labelled.

## Architecture
```
Buyers / Sellers → Streamlit UI (app.py) → ingestion · matching · decision engine · policy retrieval · negotiation drafts → SQLite
```
`src/ingestion` · `src/procurement` · `src/matching` · `src/retrieval` · `src/negotiation` · `src/marketplace.py` · `src/database.py`

## Tech stack
Python · Streamlit · SQLite · Pandas · Pydantic · scikit-learn · Sentence Transformers · rank-bm25 · Plotly · pdfplumber · openpyxl

## Run locally (quick)
```bash
python -m venv .venv
.venv\Scripts\activate          # Windows (PowerShell)
pip install -r requirements-full.txt
streamlit run app.py
```
The demo catalogue seeds itself on first start. The online demo uses the lean `requirements.txt`; the neural model needs `requirements-full.txt`.

## Honest scope
Prototype on synthetic data. The embedding model is **pretrained, not fine-tuned**; a fine-tuning script and a 5,000-pair synthetic dataset are included but no trained results are claimed. No OCR, no payments, no email, no seller-side counteroffers or messaging yet. Evaluation scores are on small synthetic sets and must not be generalised.

## Roadmap
OCR for scanned quotations · fine-tuning on real labelled data · counteroffer lifecycle and messaging · LLM-assisted policy answers · live supplier integrations · purchase-order and payment integrations · richer analytics

## Documentation
[Architecture](docs/architecture.md) · [Database](docs/database_schema.md) · [Decision Engine](docs/decision_engine.md) · [AI/ML Methodology](docs/ai_ml_methodology.md) · [User Guide](docs/user_guide.md) · [Known Limitations](docs/known_limitations.md) · [Evaluation report](reports/evaluation_report.md)

## Full setup (Windows PowerShell)
Python 3.10–3.12 recommended.
```powershell
cd ProcurePilotAI
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements-full.txt
Copy-Item .env.example .env
python -m src.marketplace
streamlit run app.py
```
If activation is blocked: `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`

```powershell
python -m pytest -q                       # run tests
python run_analysis.py                    # original deterministic example
python -m src.matching.evaluate_models    # TF-IDF vs pretrained neural model, held-out split
```
No API key is required for the implemented functionality. Copy `.env.example` to `.env` and never commit `.env`.

## Demo walkthrough
1. Overview: inspect the synthetic catalogue metrics.
2. Buyer Portal: save a bulk or retail requirement.
3. Marketplace: search categories and select a product.
4. Quotation Analysis: upload a CSV / XLSX / text PDF and inspect extracted records and evidence.
5. Policy Assistant: ask a question and inspect the source passages.
6. Negotiation Workspace: generate a draft, edit and approve it. Nothing is sent.
7. Seller Portal: register as a seller, create a profile and add a listing.
8. Deep Learning Lab: compare two descriptions, then run the TF-IDF vs Sentence Transformer evaluation (first run may download weights).
9. Analytics: inspect catalogue distribution.

## Testing and evaluation
Last local run: **33 passed, 0 failed, 0 skipped** (see `reports/testing_report.md`). TF-IDF and policy-retrieval scores come from small synthetic datasets and must not be generalised to live procurement (see `reports/evaluation_report.md`).

## Deep-learning fine-tuning experiment (Phase 2)
- Dataset: `data/generated/product_matching_pairs_5000.csv` (5,000 synthetic pairs: 2,500 positive, 2,500 negative).
- Notebook: `notebooks/ProcurePilotAI_Deep_Learning_FineTuning.ipynb` · Script: `scripts/train_finetuned_model.py` (GPU recommended).
- The app prefers `artifacts/deep_learning/fine_tuned_sentence_transformer` if it exists, otherwise falls back to the pretrained model. Training never runs during Streamlit reruns, and no trained results are claimed unless you run it and report the measured metrics.

## Author
**[YOUR NAME]** · [LinkedIn](https://linkedin.com/in/YOUR-PROFILE) · [Email](mailto:YOUR-EMAIL)
