"""Extended deterministic evaluation for marketplace quotations."""
from datetime import date
from src.procurement.engine import calculate_landed_cost
def evaluate_market_offer(requirement, offer, today=None, flexibility_days=5):
    today=today or date.today()
    reasons=[]
    for field,label in [("product_type","Product type"),("material_grade","Material grade")]:
        if str(offer.get(field,"")).casefold()!=str(requirement.get(field,"")).casefold(): reasons.append(f"{label} mismatch.")
    for field,label in [("length_mm","Length"),("width_mm","Width"),("height_mm","Height")]:
        if offer.get(field)!=requirement.get(field): reasons.append(f"{label} mismatch.")
    if offer.get("quantity",0)<requirement.get("quantity",0): reasons.append("Insufficient quoted quantity.")
    if offer.get("moq",1)>requirement.get("quantity",0): reasons.append("MOQ exceeds requested quantity.")
    if offer.get("stock") is not None and offer["stock"]<requirement.get("quantity",0): reasons.append("Insufficient stock.")
    if offer.get("valid_until") and str(offer["valid_until"])<str(today): reasons.append("Quotation expired.")
    days=offer.get("delivery_days")
    if days is None: return {"status":"REQUIRES_REVIEW","reason":"Delivery timeline is missing.","landed_cost_inr":None}
    late=days-requirement.get("delivery_deadline_days",days)
    if late>flexibility_days: reasons.append("Delivery exceeds the configured flexibility window.")
    if reasons: return {"status":"INELIGIBLE","reason":" ".join(reasons),"landed_cost_inr":None}
    if offer.get("freight_inr") is None or offer.get("tax_rate") is None:
        return {"status":"REQUIRES_REVIEW","reason":"Freight or tax is missing; confirm before comparing landed cost.","landed_cost_inr":None}
    # Minimal compatible quote object: reuse existing tested calculation
    class Q: pass
    q=Q()
    q.quantity=offer["quantity"]; q.unit_price_inr=offer["unit_price_inr"]
    q.setup_charge_inr=offer.get("setup_charge_inr",0); q.freight_inr=offer["freight_inr"]; q.tax_rate=offer["tax_rate"]
    cost=calculate_landed_cost(q)
    if cost["landed_cost_inr"]>requirement.get("budget_inr",float("inf")):
        return {"status":"INELIGIBLE","reason":"Landed cost exceeds buyer budget.","landed_cost_inr":cost["landed_cost_inr"],**cost}
    if late>0: status="FLEXIBLE_ALTERNATIVE"; reason=f"Delivery is {late} days later than requested but within configured flexibility."
    else: status="ELIGIBLE"; reason="All configured hard constraints passed."
    return {"status":status,"reason":reason,**cost}
def rank_market_offers(evaluations, preference="Balanced"):
    weights={"Lowest price":(1,0),"Fastest delivery":(0,1),"Balanced":(.7,.3),"Best overall":(.7,.3),"Nearest seller":(.5,.2)}
    w=weights.get(preference,weights["Balanced"])
    eligible=[e for e in evaluations if e.get("status")=="ELIGIBLE"]
    def score(e):
        costs=[x.get("landed_cost_inr") for x in eligible if x.get("landed_cost_inr") is not None]
        ds=[x.get("delivery_days",0) for x in eligible]
        cn=(e.get("landed_cost_inr") or max(costs or [1]))/(max(costs or [1]) or 1)
        dn=e.get("delivery_days",0)/(max(ds or [1]) or 1)
        return w[0]*cn+w[1]*dn
    return sorted(eligible,key=score)
