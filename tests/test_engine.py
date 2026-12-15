from datetime import date, timedelta
import pytest
from src.data.generate_synthetic import generate_scenario
from src.models import SupplierQuote
from src.procurement.engine import calculate_landed_cost, evaluate_quote, evaluate_quotes

def test_landed_cost_calculation():
    _, quotes = generate_scenario()
    result = calculate_landed_cost(quotes[1])
    # (5,000 * 19 + 2,500 + 0 freight) + 18% tax = ₹115,050
    assert result["goods_cost_inr"] == 95000
    assert result["tax_inr"] == 17550
    assert result["landed_cost_inr"] == 115050

def test_low_price_late_supplier_is_ineligible():
    requirement, quotes = generate_scenario()
    result = evaluate_quote(requirement, quotes[0])
    assert result.status == "INELIGIBLE"
    assert "delivery" in result.reason.lower()

def test_wrong_grade_is_ineligible():
    requirement, quotes = generate_scenario()
    result = evaluate_quote(requirement, quotes[2])
    assert result.status == "INELIGIBLE"
    assert "grade" in result.reason.lower()

def test_missing_freight_requires_review():
    requirement, quotes = generate_scenario()
    quote = quotes[1].model_copy(update={"freight_inr": None})
    result = evaluate_quote(requirement, quote)
    assert result.status == "REQUIRES_REVIEW"

def test_only_eligible_offer_is_supplier_b():
    requirement, quotes = generate_scenario()
    results = evaluate_quotes(requirement, quotes)
    eligible = [r.supplier_name for r in results if r.status == "ELIGIBLE"]
    assert eligible == ["Supplier B"]

def test_cost_rejects_unknown_freight_or_tax():
    _, quotes = generate_scenario()
    quote = quotes[0].model_copy(update={"tax_rate": None})
    with pytest.raises(ValueError):
        calculate_landed_cost(quote)
