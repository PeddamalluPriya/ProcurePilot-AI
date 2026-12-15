from pathlib import Path
import json

from src.data.generate_synthetic import generate_scenario
from src.procurement.engine import evaluate_quotes

def main() -> None:
    scenario, quotes = generate_scenario()
    results = evaluate_quotes(scenario, quotes)

    print("\nPROCUREPILOT AI — SYNTHETIC DEMO")
    print("=" * 58)
    print(f"Requirement: {scenario.quantity:,} {scenario.product_type}")
    print(f"Specification: {scenario.material_grade}, {scenario.length_mm} x "
          f"{scenario.width_mm} x {scenario.height_mm} mm")
    print(f"Deadline: {scenario.delivery_deadline_days} days | Budget: ₹{scenario.budget_inr:,.2f}\n")

    for item in results:
        print(f"{item.supplier_name}: {item.status}")
        print(f"  Reason: {item.reason}")
        if item.landed_cost_inr is not None:
            print(f"  Landed cost: ₹{item.landed_cost_inr:,.2f}")
        print()

    eligible = [x for x in results if x.status == "ELIGIBLE"]
    if eligible:
        winner = min(eligible, key=lambda x: (x.landed_cost_inr, x.delivery_days))
        print(f"Lowest-cost eligible offer: {winner.supplier_name}")
    else:
        print("No eligible supplier. Review the rejection reasons.")
    print("\nNOTE: All sample supplier data is synthetic and illustrative.")

if __name__ == "__main__":
    main()
