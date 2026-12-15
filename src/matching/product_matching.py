"""Baseline TF-IDF and optional pretrained sentence-embedding matching."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Iterable
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.metrics import precision_recall_fscore_support

@dataclass
class MatchResult:
    query: str
    candidate: str
    score: float
    same_product: bool
    method: str
    critical_attributes_match: bool = True
    accepted: bool = False


def critical_attributes_match(left: dict, right: dict) -> bool:
    """Hard gates: type, grade and dimensions must match when both are supplied."""
    keys = ("product_type", "material_grade", "length_mm", "width_mm", "height_mm")
    return all(left.get(k) is None or right.get(k) is None or
               str(left.get(k)).casefold() == str(right.get(k)).casefold() for k in keys)


def tfidf_similarity(query: str, candidates: Iterable[str]) -> list[float]:
    candidates = list(candidates)
    if not candidates:
        return []
    corpus = [query] + candidates
    matrix = TfidfVectorizer(ngram_range=(1, 2), lowercase=True).fit_transform(corpus)
    return cosine_similarity(matrix[0:1], matrix[1:]).ravel().tolist()


def match_tfidf(query: str, candidates: list[str], threshold: float = 0.45) -> list[MatchResult]:
    scores = tfidf_similarity(query, candidates)
    return [MatchResult(query, candidate, float(score), False, "tfidf", accepted=score >= threshold)
            for candidate, score in zip(candidates, scores)]


def match_sentence_embeddings(query: str, candidates: list[str], threshold: float = 0.70,
                               model_name: str = "sentence-transformers/all-MiniLM-L6-v2") -> list[MatchResult]:
    try:
        from sentence_transformers import SentenceTransformer
    except ImportError as exc:
        raise RuntimeError("Install sentence-transformers to run embedding matching: pip install sentence-transformers") from exc
    model = SentenceTransformer(model_name)
    embeddings = model.encode([query] + candidates, normalize_embeddings=True)
    scores = np.dot(embeddings[1:], embeddings[0])
    return [MatchResult(query, candidate, float(score), False, "sentence_embedding", accepted=score >= threshold)
            for candidate, score in zip(candidates, scores)]


def evaluate_binary_matches(y_true: list[int], y_pred: list[int]) -> dict[str, float]:
    precision, recall, f1, _ = precision_recall_fscore_support(
        y_true, y_pred, average="binary", zero_division=0
    )
    return {"precision": float(precision), "recall": float(recall), "f1": float(f1)}
