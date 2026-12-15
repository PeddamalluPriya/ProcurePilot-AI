import numpy as np
import pytest

from src.matching.deep_learning import pair_similarity, semantic_similarity, EmbeddingModelUnavailable


class FakeModel:
    def encode(self, texts, **kwargs):
        # Deterministic stand-in used only to test adapter plumbing, not model quality.
        out = []
        for text in texts:
            v = np.zeros(4, dtype=np.float32)
            v[sum(map(ord, text)) % 4] = 1.0
            out.append(v)
        return np.asarray(out)


def test_pair_similarity_uses_aligned_embeddings(monkeypatch):
    import src.matching.deep_learning as dl
    monkeypatch.setattr(dl, "load_sentence_model", lambda name=dl.DEFAULT_MODEL: FakeModel())
    scores = pair_similarity(["same"], ["same"])
    assert scores == pytest.approx([1.0])


def test_pair_similarity_rejects_unequal_inputs():
    with pytest.raises(ValueError):
        pair_similarity(["a"], ["a", "b"])


def test_semantic_similarity_empty_candidates():
    assert semantic_similarity("carton", []) == []
