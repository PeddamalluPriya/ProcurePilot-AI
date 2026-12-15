from datetime import date
from typing import Iterable
from src.models import PurchaseRequirement, SupplierQuote, SupplierEvaluation

def calculate_landed_cost(quote: SupplierQuote) -> dict:
    """Calculate cost only when freight and tax are explicitly known.

    Tax is applied to goods + setup + freight in this starter scenario.
    This is an explicit demo assumption, not universal tax advice.
    """
    if quote.freight_inr is None or quote.tax_rate is None:
        raise ValueError("Freight or tax is unknown; landed cost cannot be confirmed.")

    goods = quote.quantity * quote.unit_price_inr
    taxable_base = goods + quote.setup_charge_inr + quote.freight_inr
    tax = taxable_base * quote.tax_rate
    total = taxable_base + tax
    return {
        "goods_cost_inr": round(goods, 2),
        "setup_charge_inr": round(quote.setup_charge_inr, 2),
        "freight_inr": round(quote.freight_inr, 2),
        "tax_inr": round(tax, 2),
        "landed_cost_inr": round(total, 2),
    }

def evaluate_quote(requirement: PurchaseRequirement, quote: SupplierQuote,
                   today: date | None = None) -> SupplierEvaluation:
    today = today or date.today()
    problems = []
    review = []

    if quote.product_type.casefold() != requirement.product_type.casefold():
        problems.append("Product type does not match.")
    if quote.material_grade.casefold() != requirement.material_grade.casefold():
        problems.append("Material grade does not match.")
    dims = (quote.length_mm, quote.width_mm, quote.height_mm)
    required_dims = (requirement.length_mm, requirement.width_mm, requirement.height_mm)
    if dims != required_dims:
        problems.append("Dimensions do not match the required specification.")
    if quote.moq > requirement.quantity:
        problems.append("Supplier MOQ exceeds the required quantity.")
    if quote.quantity != requirement.quantity:
        problems.append("Quoted quantity differs from the requested quantity.")
    if quote.delivery_days > requirement.delivery_deadline_days:
        problems.append("Delivery exceeds the buyer's deadline.")
    if quote.valid_until < today:
        problems.append("Quotation has expired.")
    if quote.freight_inr is None:
        review.append("Freight is missing.")
    if quote.tax_rate is None:
        review.append("Tax rate is missing.")

    if problems:
        return SupplierEvaluation(
            supplier_name=quote.supplier_name, status="INELIGIBLE",
            reason=" ".join(problems), delivery_days=quote.delivery_days
        )
    if review:
        return SupplierEvaluation(
            supplier_name=quote.supplier_name, status="REQUIRES_REVIEW",
            reason=" ".join(review), delivery_days=quote.delivery_days
        )

    cost = calculate_landed_cost(quote)
    if cost["landed_cost_inr"] > requirement.budget_inr:
        return SupplierEvaluation(
            supplier_name=quote.supplier_name, status="INELIGIBLE",
            reason="Landed cost exceeds the buyer's budget.",
            delivery_days=quote.delivery_days, **cost
        )

    return SupplierEvaluation(
        supplier_name=quote.supplier_name, status="ELIGIBLE",
        reason="All configured hard constraints passed.",
        delivery_days=quote.delivery_days, **cost
    )

def evaluate_quotes(requirement: PurchaseRequirement,
                    quotes: Iterable[SupplierQuote],
                    today: date | None = None) -> list[SupplierEvaluation]:
    results = [evaluate_quote(requirement, q, today) for q in quotes]
    # Eligible offers first, ordered by landed cost then delivery.
    return sorted(results, key=lambda x: (
        {"ELIGIBLE": 0, "REQUIRES_REVIEW": 1, "INELIGIBLE": 2}[x.status],
        x.landed_cost_inr if x.landed_cost_inr is not None else float("inf"),
        x.delivery_days
    ))
