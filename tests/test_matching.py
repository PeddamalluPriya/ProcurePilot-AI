from src.matching.product_matching import tfidf_similarity, critical_attributes_match, evaluate_binary_matches
from src.matching.generate_pairs import generate_pairs


def test_tfidf_returns_similarity_scores():
    scores = tfidf_similarity("5 ply printed carton", ["printed 5-ply carton", "steel chair"])
    assert len(scores) == 2
    assert scores[0] > scores[1]


def test_critical_specification_gate_blocks_wrong_grade():
    a = {"product_type": "carton", "material_grade": "5-ply", "length_mm": 300}
    b = {"product_type": "carton", "material_grade": "3-ply", "length_mm": 300}
    assert not critical_attributes_match(a, b)


def test_pair_dataset_is_300_and_balanced():
    rows = generate_pairs(300, seed=42)
    assert len(rows) == 300
    assert sum(r["same_product"] for r in rows) == 150


def test_metrics_are_computed():
    metrics = evaluate_binary_matches([1, 0, 1, 0], [1, 0, 0, 0])
    assert metrics == {"precision": 1.0, "recall": 0.5, "f1": 2/3}
