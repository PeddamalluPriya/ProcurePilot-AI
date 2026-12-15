from src.marketplace import haversine_km,seed_demo,catalogue
from src.retrieval.policy_rag import retrieve
from src.negotiation.assistant import create_negotiation_draft,validate_draft_numbers
from src.database import init_db,connect,hash_password,verify_password
from src.procurement.marketplace_engine import evaluate_market_offer

def req():
 return {"product_type":"carton","material_grade":"5-ply","length_mm":300,"width_mm":200,"height_mm":150,"quantity":100,"budget_inr":5000,"delivery_deadline_days":5}
def offer(**kw):
 d={"product_type":"carton","material_grade":"5-ply","length_mm":300,"width_mm":200,"height_mm":150,"quantity":100,"unit_price_inr":30,"setup_charge_inr":0,"freight_inr":100,"tax_rate":.18,"moq":10,"delivery_days":5,"valid_until":"2099-12-31","stock":200}
 d.update(kw); return d
def test_distance():
 assert round(haversine_km(17.385,78.4867,17.4399,78.4983),1)==6.2
def test_missing_location():
 assert haversine_km(None,1,2,3) is None
def test_marketplace_seed_has_six_sellers_and_26_products():
 seed_demo()
 with connect() as c:
  assert c.execute("select count(*) from sellers").fetchone()[0]==6
  assert c.execute("select count(*) from products").fetchone()[0]>=26
def test_policy_retrieval_has_citation():
 hits=retrieve("approval required for purchase above fifty thousand")
 assert hits and hits[0]["source"]=="purchasing_policy.md"
def test_negotiation_draft_uses_verified_data():
 d=create_negotiation_draft("Demo",19,500,10000,7,10)
 assert "₹19.00" in d["draft"] and "500 units" in d["draft"]
 assert validate_draft_numbers(d["draft"],[19,500,10000,7,10])["valid"]
def test_hard_mismatch_blocks_low_price():
 result=evaluate_market_offer(req(),offer(material_grade="3-ply",unit_price_inr=1))
 assert result["status"]=="INELIGIBLE"
def test_delivery_flexible_window():
 result=evaluate_market_offer(req(),offer(delivery_days=8))
 assert result["status"]=="FLEXIBLE_ALTERNATIVE"
def test_delivery_outside_window_ineligible():
 result=evaluate_market_offer(req(),offer(delivery_days=11))
 assert result["status"]=="INELIGIBLE"
def test_missing_tax_requires_review():
 assert evaluate_market_offer(req(),offer(tax_rate=None))["status"]=="REQUIRES_REVIEW"
def test_over_budget_ineligible():
 assert evaluate_market_offer(req(),offer(unit_price_inr=100))["status"]=="INELIGIBLE"
def test_password_hash_roundtrip():
 stored=hash_password("demo-password")
 assert verify_password("demo-password",stored)
 assert not verify_password("wrong",stored)

def test_dimension_mismatch_ineligible():
 assert evaluate_market_offer(req(),offer(width_mm=201))["status"]=="INELIGIBLE"
def test_quantity_mismatch_ineligible():
 assert evaluate_market_offer(req(),offer(quantity=99))["status"]=="INELIGIBLE"
def test_moq_restriction_ineligible():
 assert evaluate_market_offer(req(),offer(moq=101))["status"]=="INELIGIBLE"
def test_stock_restriction_ineligible():
 assert evaluate_market_offer(req(),offer(stock=99))["status"]=="INELIGIBLE"
def test_database_user_registration_and_authentication(tmp_path,monkeypatch):
 import src.database as database
 monkeypatch.setattr(database,"DB_PATH",tmp_path/"test.db")
 database.init_db()
 database.create_user("buyer@example.test","safe-password","buyer")
 assert database.authenticate("buyer@example.test","safe-password")["role"]=="buyer"
 assert database.authenticate("buyer@example.test","wrong") is None
