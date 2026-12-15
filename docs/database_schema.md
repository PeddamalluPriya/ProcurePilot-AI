# Database Schema

SQLite database defaults to `database/procurepilot.db`; override with `PROCUREPILOT_DB`.

| Table | Purpose | Key relationships |
|---|---|---|
| users | Buyer/seller login identity, PBKDF2 hash, role | One seller profile may reference a user |
| sellers | Supplier business profile and optional coordinates | One-to-many products, quotations |
| categories | Product category lookup | One-to-many products |
| products | Supplier listings, price, MOQ, stock, lead time, delivery charge | seller_id, category_id |
| requirements | Buyer purchase request | optional buyer_user_id |
| quotations | Supplier response / imported offer record | requirement_id, seller_id, product_id |
| negotiation_drafts | Draft awaiting human review | quotation_id |
| audit_log | Actor, action and details | Append-oriented event history |

Foreign keys are enabled. Database initialization is idempotent. Demo seeding is skipped when seller rows already exist. User passwords are stored as PBKDF2-HMAC-SHA256 salted hashes, not plaintext.
