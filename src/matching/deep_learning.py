"""Semantic product matching with automatic fine-tuned-model preference.

If artifacts/deep_learning/fine_tuned_sentence_transformer exists, it is loaded.
Otherwise the original all-MiniLM-L6-v2 checkpoint is used. No model is trained
inside Streamlit; training is an explicit offline/Colab task.
"""
from __future__ import annotations
from functools import lru_cache
from pathlib import Path
from typing import Iterable
import numpy as np

DEFAULT_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
PROJECT_ROOT = Path(__file__).resolve().parents[2]
FINE_TUNED_MODEL_PATH = PROJECT_ROOT / "artifacts" / "deep_learning" / "fine_tuned_sentence_transformer"

class EmbeddingModelUnavailable(RuntimeError):
    pass

def active_model_spec() -> dict[str, str | bool]:
    if FINE_TUNED_MODEL_PATH.is_dir():
        return {"model": str(FINE_TUNED_MODEL_PATH), "label": "Fine-tuned Sentence Transformer", "fine_tuned": True}
    return {"model": DEFAULT_MODEL, "label": "Pretrained Sentence Transformer", "fine_tuned": False}

@lru_cache(maxsize=2)
def load_sentence_model(model_name: str | None = None):
    chosen = model_name or str(active_model_spec()["model"])
    try:
        from sentence_transformers import SentenceTransformer
    except ImportError as exc:
        raise EmbeddingModelUnavailable("sentence-transformers is not installed. Run: python -m pip install 'sentence-transformers>=3,<6'") from exc
    try:
        return SentenceTransformer(chosen)
    except Exception as exc:
        raise EmbeddingModelUnavailable(f"Could not load {chosen}. Check the model path, installed package and first-run internet access. Original error: {exc}") from exc

def encode_texts(texts: Iterable[str], model_name: str | None = None) -> np.ndarray:
    texts=[str(t).strip() for t in texts]
    if not texts: return np.empty((0,384),dtype=np.float32)
    model=load_sentence_model(model_name)
    vectors=model.encode(texts,convert_to_numpy=True,normalize_embeddings=True,show_progress_bar=False)
    return np.asarray(vectors,dtype=np.float32)

def semantic_similarity(query: str,candidates: list[str],model_name: str | None = None) -> list[float]:
    if not candidates: return []
    vectors=encode_texts([query,*candidates],model_name)
    scores=vectors[1:] @ vectors[0]
    return [float(np.clip(s,-1.0,1.0)) for s in scores]

def pair_similarity(left_texts: list[str],right_texts: list[str],model_name: str | None = None) -> list[float]:
    if len(left_texts)!=len(right_texts): raise ValueError("left_texts and right_texts must have equal lengths")
    if not left_texts: return []
    vectors=encode_texts([*left_texts,*right_texts],model_name); n=len(left_texts)
    scores=np.sum(vectors[:n]*vectors[n:],axis=1)
    return [float(np.clip(s,-1.0,1.0)) for s in scores]

def model_status(model_name: str | None = None) -> dict[str, str | bool]:
    spec=active_model_spec(); chosen=model_name or str(spec["model"])
    try:
        model=load_sentence_model(chosen)
        return {"available":True,"model":chosen,"label":spec["label"],"fine_tuned":bool(spec["fine_tuned"]),"dimension":str(model.get_embedding_dimension()),"message":f"{spec['label']} loaded and ready."}
    except Exception as exc:
        reason=str(exc) if isinstance(exc,EmbeddingModelUnavailable) else f"Model loading failed: {exc}"
        return {"available":False,"model":chosen,"label":spec["label"],"fine_tuned":bool(spec["fine_tuned"]),"dimension":"—","message":reason}
