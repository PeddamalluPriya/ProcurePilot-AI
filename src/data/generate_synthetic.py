from datetime import date, timedelta
from pathlib import Path
import csv
from src.models import PurchaseRequirement, SupplierQuote

def generate_scenario():
    requirement = PurchaseRequirement(
        scenario_id="SCN-001",
        product_type="printed_corrugated_carton",
        material_grade="5-ply",
        length_mm=300, width_mm=200, height_mm=150,
        quantity=5000, budget_inr=120000,
        delivery_deadline_days=10,
    )
    expiry = date.today() + timedelta(days=30)
    quotes = [
        SupplierQuote(
            quote_id="Q-A", supplier_name="Supplier A",
            product_description="Printed corrugated carton, 5 ply, 300x200x150 mm",
            product_type="printed_corrugated_carton", material_grade="5-ply",
            length_mm=300, width_mm=200, height_mm=150, quantity=5000,
            unit_price_inr=18.0, setup_charge_inr=2500,
            freight_inr=9000, tax_rate=0.18, moq=1000,
            delivery_days=14, valid_until=expiry
        ),
        SupplierQuote(
            quote_id="Q-B", supplier_name="Supplier B",
            product_description="Custom printed 5-ply shipping carton, 300x200x150 mm",
            product_type="printed_corrugated_carton", material_grade="5-ply",
            length_mm=300, width_mm=200, height_mm=150, quantity=5000,
            unit_price_inr=19.0, setup_charge_inr=2500,
            freight_inr=0, tax_rate=0.18, moq=1000,
            delivery_days=7, valid_until=expiry
        ),
        SupplierQuote(
            quote_id="Q-C", supplier_name="Supplier C",
            product_description="Printed corrugated carton, 3 ply, 300x200x150 mm",
            product_type="printed_corrugated_carton", material_grade="3-ply",
            length_mm=300, width_mm=200, height_mm=150, quantity=5000,
            unit_price_inr=17.0, setup_charge_inr=1500,
            freight_inr=4000, tax_rate=0.18, moq=1000,
            delivery_days=6, valid_until=expiry
        ),
    ]
    return requirement, quotes

def write_synthetic_files(output_dir: Path | None = None):
    output_dir = output_dir or Path("data/generated")
    output_dir.mkdir(parents=True, exist_ok=True)
    requirement, quotes = generate_scenario()
    with (output_dir / "purchase_scenarios.json").open("w", encoding="utf-8") as f:
        import json
        json.dump([requirement.model_dump(mode="json")], f, indent=2)
    with (output_dir / "supplier_quotations.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(quotes[0].model_dump(mode="json").keys()))
        writer.writeheader()
        for quote in quotes:
            writer.writerow(quote.model_dump(mode="json"))
    return output_dir

if __name__ == "__main__":
    path = write_synthetic_files()
    print(f"Generated labelled synthetic demo data in: {path.resolve()}")
