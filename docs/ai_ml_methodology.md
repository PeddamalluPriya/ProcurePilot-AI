# AI / ML Methodology

## Deep-learning product matching

The primary neural component is the pretrained Sentence Transformer `sentence-transformers/all-MiniLM-L6-v2`. It converts product descriptions into 384-dimensional contextual embeddings. Embeddings are normalized and compared using cosine similarity. The model is loaded lazily and cached for the running process. On first use, the Hugging Face model weights must be downloaded; later runs can use the local model cache. The project does not claim to train this pretrained transformer from scratch.

The application exposes a **Deep Learning Lab** where a user can compare two descriptions using both TF-IDF and neural sentence embeddings. It also runs a reproducible held-out comparison against the labelled synthetic pair dataset. The evaluation uses a stratified 80/20 split, fixed random seed 42, and fits the TF-IDF vocabulary only on the training descriptions. Accuracy, precision, recall, F1 and confusion matrices are saved to `reports/model_comparison.json`.

Semantic similarity is advisory. Product type, material grade and dimensions remain independent hard constraints. A semantic score cannot make a failed critical-attribute comparison eligible.

## TF-IDF baseline

The baseline uses lowercase word n-grams and cosine similarity. It is retained as a transparent traditional ML comparator, not presented as deep learning.

## Evaluation integrity

The 300 labelled description pairs are synthetic. The test split contains 60 pairs. Thresholds are explicitly recorded in the evaluation JSON (TF-IDF 0.35; Sentence Transformer 0.70). These are demonstration thresholds, not production-calibrated values. The Sentence Transformer result is reported only if the model and weights load successfully. If unavailable, the report records `status: unavailable`; no neural metrics are fabricated.

## Quotation extraction

CSV/XLSX are parsed structurally. Text PDFs are parsed with pdfplumber using conservative labelled-field extraction. Every recognized value records a source row/field snippet. Pydantic validates the record. Scanned PDFs and OCR are not supported.

## Policy retrieval

Policy markdown is chunked by paragraph. TF-IDF similarity is always available. BM25 is blended when `rank-bm25` is installed; otherwise TF-IDF alone is used. Retrieved results include filename and chunk number. Embedding-based policy retrieval is not yet wired into the policy assistant.

## Negotiation and LLM

A deterministic template uses only supplied verified values. A numeric allow-list validator is provided. Drafts are returned for human review; no outbound channel exists. Groq integration and LangGraph orchestration are not implemented in this build.
