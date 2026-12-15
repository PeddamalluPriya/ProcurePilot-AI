"""Train/test evaluation for TF-IDF similarity on the labelled synthetic pairs.
Threshold selection uses only the development split; test labels remain held out.
"""
from pathlib import Path
import csv
import json
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.metrics import precision_recall_fscore_support, accuracy_score
from src.matching.generate_pairs import generate_pairs
from src.matching.product_matching import tfidf_similarity


def run_evaluation(seed: int = 42) -> dict:
    rows = generate_pairs(300, seed=seed)
    indices = np.arange(len(rows))
    train_idx, test_idx = train_test_split(indices, test_size=0.2, random_state=seed,
                                           stratify=[r["same_product"] for r in rows])
    scores = np.array([tfidf_similarity(r["description_a"], [r["description_b"]])[0] for r in rows])
    labels = np.array([r["same_product"] for r in rows])
    # Select threshold on development split only.
    candidates = np.linspace(0.05, 0.95, 181)
    best_threshold, best_f1 = 0.5, -1.0
    for threshold in candidates:
        pred = (scores[train_idx] >= threshold).astype(int)
        f1 = precision_recall_fscore_support(labels[train_idx], pred, average="binary", zero_division=0)[2]
        if f1 > best_f1:
            best_f1, best_threshold = float(f1), float(threshold)
    pred_test = (scores[test_idx] >= best_threshold).astype(int)
    precision, recall, f1, _ = precision_recall_fscore_support(
        labels[test_idx], pred_test, average="binary", zero_division=0
    )
    return {
        "dataset": "synthetic product-description pairs",
        "total_pairs": len(rows), "development_pairs": len(train_idx), "test_pairs": len(test_idx),
        "threshold_selected_on_development": round(best_threshold, 4),
        "test_precision": round(float(precision), 4),
        "test_recall": round(float(recall), 4),
        "test_f1": round(float(f1), 4),
        "test_accuracy": round(float(accuracy_score(labels[test_idx], pred_test)), 4),
        "note": "Synthetic baseline result only; not a real supplier dataset result. Critical specification checks remain separate hard gates."
    }

if __name__ == "__main__":
    result = run_evaluation()
    out = Path("artifacts/tfidf_matching_evaluation.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))
