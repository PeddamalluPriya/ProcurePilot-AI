"""Reproducible TF-IDF vs Sentence Transformer evaluation on labelled pairs."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, precision_recall_fscore_support, confusion_matrix
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from src.matching.deep_learning import DEFAULT_MODEL, pair_similarity, EmbeddingModelUnavailable

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data/generated/product_matching_pairs.csv"
OUTPUT = ROOT / "reports/model_comparison.json"


def _metrics(y_true, scores, threshold):
    pred = (np.asarray(scores) >= threshold).astype(int)
    p, r, f, _ = precision_recall_fscore_support(y_true, pred, average="binary", zero_division=0)
    return {
        "threshold": float(threshold),
        "accuracy": float(accuracy_score(y_true, pred)),
        "precision": float(p), "recall": float(r), "f1": float(f),
        "confusion_matrix": confusion_matrix(y_true, pred, labels=[0, 1]).tolist(),
    }


def evaluate(dataset_path: Path = DATA, output_path: Path | None = OUTPUT) -> dict:
    df = pd.read_csv(dataset_path).dropna(subset=["description_a", "description_b", "same_product"])
    y = df["same_product"].astype(int).to_numpy()
    indices = np.arange(len(df))
    train_idx, test_idx = train_test_split(indices, test_size=0.20, random_state=42, stratify=y)
    test = df.iloc[test_idx]
    truth = y[test_idx]

    # Fit baseline vectorizer only on training descriptions to avoid test leakage.
    train_text = pd.concat([df.iloc[train_idx]["description_a"], df.iloc[train_idx]["description_b"]]).astype(str).tolist()
    vectorizer = TfidfVectorizer(ngram_range=(1, 2), lowercase=True, sublinear_tf=True)
    vectorizer.fit(train_text)
    a = vectorizer.transform(test["description_a"].astype(str))
    b = vectorizer.transform(test["description_b"].astype(str))
    tfidf_scores = cosine_similarity(a, b).diagonal()

    result = {
        "dataset": str(dataset_path.relative_to(ROOT)) if dataset_path.is_relative_to(ROOT) else str(dataset_path),
        "dataset_rows": int(len(df)), "train_rows": int(len(train_idx)), "test_rows": int(len(test_idx)),
        "split": "stratified 80/20; random_state=42",
        "labels": {"same": int(y.sum()), "different": int(len(y) - y.sum())},
        "models": {"tfidf": _metrics(truth, tfidf_scores, 0.35)},
        "deep_learning": {"model": DEFAULT_MODEL, "status": "not_run"},
        "note": "Synthetic labelled pairs; results measure this controlled dataset only.",
    }
    try:
        dl_scores = pair_similarity(
            test["description_a"].astype(str).tolist(),
            test["description_b"].astype(str).tolist(),
        )
        result["models"]["sentence_transformer"] = _metrics(truth, dl_scores, 0.70)
        result["deep_learning"]["status"] = "evaluated"
    except EmbeddingModelUnavailable as exc:
        result["deep_learning"].update({"status": "unavailable", "reason": str(exc)})

    if output_path:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


if __name__ == "__main__":
    print(json.dumps(evaluate(), indent=2))
