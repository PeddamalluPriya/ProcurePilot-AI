# Phase 2 — Fine-tuning handoff

## What is included
- 5,000-pair labelled synthetic matching dataset and EDA notebook.
- Fine-tuning using `CosineSimilarityLoss` starting from `sentence-transformers/all-MiniLM-L6-v2`.
- Stratified train/validation/test split; threshold selected on validation only; one final held-out test evaluation.
- TF-IDF, original pretrained and fine-tuned model comparison.
- Model checkpoint export and JSON/CSV experiment reports.
- Streamlit adapter automatically loads the fine-tuned checkpoint if present, otherwise uses pretrained fallback.

## One required execution
Run `python scripts/train_finetuned_model.py` from the project root (or run the notebook top-to-bottom in Colab). This downloads the base checkpoint if needed, performs actual training, and creates `artifacts/deep_learning/fine_tuned_sentence_transformer`. A GPU is recommended.

## Important
The app changes and notebook are prepared, but no fine-tuned weights or performance metrics are bundled because training has not been executed. Do not describe the model as fine-tuned until this step completes. Data is synthetic; specification hard gates remain mandatory.
