# Procurement Decision Engine

The original engine in `src/procurement/engine.py` remains intact and is covered by its original tests. It checks exact product type, material grade and dimensions; MOQ and quantity; delivery deadline; quotation validity; and essential freight/tax completeness. Missing freight or tax yields `REQUIRES_REVIEW`. Landed cost includes goods, setup, freight and tax on the stated taxable base.

The added `src/procurement/marketplace_engine.py` adds a configurable five-day delivery flexibility window, stock check and explicit `FLEXIBLE_ALTERNATIVE` status. Mandatory specification mismatch, insufficient quantity/stock, excessive MOQ, expired quote and delivery beyond flexibility are ineligible. Missing freight/tax is review-required. A known landed cost above budget is ineligible.

Formula used by original engine:
- Goods = quantity × unit price
- Taxable base = goods + setup + freight
- Tax = taxable base × tax rate
- Landed cost = taxable base + tax

The tax base is an explicit prototype assumption, not universal tax advice. The marketplace evaluator currently accepts normalized dictionaries; the original Pydantic ingestion model is still used for uploaded quotation records.
