"""Create a deterministic, labelled synthetic product-description pair dataset."""
from pathlib import Path
import csv
import random

BASE = [
    ("printed corrugated carton", "printed_corrugated_carton", "5-ply", 300, 200, 150),
    ("kraft shipping box", "kraft_shipping_box", "3-ply", 250, 180, 120),
    ("heavy duty corrugated carton", "corrugated_carton", "7-ply", 400, 300, 250),
    ("folding carton box", "folding_carton", "single-wall", 200, 150, 100),
    ("e-commerce mailer box", "mailer_box", "5-ply", 320, 240, 80),
]
PREFIX = ["custom", "printed", "brown", "kraft", "shipping", "corrugated", "packaging"]


def generate_pairs(n_pairs: int = 300, seed: int = 42) -> list[dict]:
    rng = random.Random(seed)
    rows = []
    for i in range(n_pairs):
        same = i % 2 == 0
        base = rng.choice(BASE)
        desc, ptype, grade, l, w, h = base
        if same:
            left = f"{desc}, {grade}, {l} x {w} x {h} mm"
            variants = [f"{grade} {desc} size {l}x{w}x{h}mm", f"{desc} ({l}*{w}*{h} mm), {grade}", f"{desc} box {grade} {l} x {w} x {h}"]
            right = rng.choice(variants)
            label = 1
        else:
            other = rng.choice([x for x in BASE if x != base])
            od, _, og, ol, ow, oh = other
            right = f"{od}, {og}, {ol} x {ow} x {oh} mm"
            left = f"{desc}, {grade}, {l} x {w} x {h} mm"
            label = 0
        rows.append({"pair_id": f"PAIR-{i+1:04d}", "description_a": left,
                     "description_b": right, "same_product": label,
                     "product_type": ptype, "material_grade": grade,
                     "length_mm": l, "width_mm": w, "height_mm": h})
    return rows

if __name__ == "__main__":
    out = Path("data/generated/product_matching_pairs.csv")
    out.parent.mkdir(parents=True, exist_ok=True)
    rows = generate_pairs()
    with out.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader(); writer.writerows(rows)
    print(f"Wrote {len(rows)} labelled pairs to {out}")
