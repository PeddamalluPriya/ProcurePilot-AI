import streamlit as st
import re
import pandas as pd
import plotly.express as px
from src.marketplace import seed_demo,catalogue,haversine_km
from src.database import init_db,connect,create_user,authenticate,log_action
from src.retrieval.policy_rag import retrieve
from src.negotiation.assistant import create_negotiation_draft
from src.procurement.marketplace_engine import evaluate_market_offer,rank_market_offers

st.set_page_config(page_title="ProcurePilot AI",page_icon="🧭",layout="wide")
st.markdown("""<style>
.block-container{padding-top:1.4rem;max-width:1450px}
[data-testid="stSidebar"]{background:#101d32}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"],
[data-testid="stSidebar"] label,
[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p,
[data-testid="stSidebar"] [data-testid="stRadio"] label{color:#f2f5fa !important}
[data-testid="stSidebar"] [data-testid="stExpander"] details,
[data-testid="stSidebar"] [data-testid="stExpander"] summary,
[data-testid="stSidebar"] [data-testid="stExpander"] summary:hover{background:#1b2b45 !important;color:#ffffff !important}
[data-testid="stSidebar"] [data-testid="stTextInput"] input,
[data-testid="stSidebar"] [data-testid="stTextInput"] input:focus,
[data-testid="stSidebar"] [data-testid="stPasswordInput"] input{background:#ffffff !important;color:#172033 !important;-webkit-text-fill-color:#172033 !important;border:1px solid #cbd5e1 !important}
[data-testid="stSidebar"] input::placeholder{color:#64748b !important;-webkit-text-fill-color:#64748b !important}
[data-testid="stSidebar"] [data-testid="stForm"]{background:transparent}
[data-testid="stSidebar"] [data-testid="stFormSubmitButton"] button{color:#ffffff !important}
.hero{padding:1.3rem 1.6rem;border-radius:14px;background:linear-gradient(110deg,#13243e,#245b70);color:white;margin-bottom:1rem}
.hero h1{color:white;margin:0}.muted{color:#64748b}
div[data-testid="stMetric"]{background:#f5f8fc;padding:14px;border-radius:12px}
</style>""",unsafe_allow_html=True)
init_db(); seed_demo()
st.sidebar.title("🧭 ProcurePilot AI")
st.sidebar.caption("INTELLIGENT PROCUREMENT • DEMO DATA")
page=st.sidebar.radio("Workspace",["Overview","Buyer Portal","Marketplace","Quotation Analysis","Seller Portal","Policy Assistant","Negotiation Workspace","Deep Learning Lab","Analytics"])
st.sidebar.caption("All seeded sellers, catalogue items and activity are SYNTHETIC DEMO DATA.")
with st.sidebar.expander("Account / sign in", expanded=not bool(st.session_state.get("user"))):
    current_user = st.session_state.get("user")
    if current_user:
        st.success(f"Signed in as {current_user['email']} ({current_user['role']})")
        if st.button("Sign out", key="auth_signout"):
            st.session_state.pop("user", None)
            st.rerun()
    else:
        mode = st.radio("Account action", ["Sign in", "Register"], key="auth_mode")
        with st.form("account_form", clear_on_submit=False):
            email = st.text_input("Email address", key="auth_email").strip().lower()
            password = st.text_input("Password", type="password", key="auth_password")
            role = st.selectbox("Account type", ["buyer", "seller"], key="auth_role") if mode == "Register" else "buyer"
            submitted = st.form_submit_button("Continue", type="primary", use_container_width=True)
        if submitted:
            if not email or not re.fullmatch(r"[^@\\s]+@[^@\\s]+\\.[^@\\s]+", email):
                st.error("Enter a valid email address.")
            elif not password:
                st.error("Enter your password.")
            elif mode == "Register" and len(password) < 8:
                st.error("Use a password with at least 8 characters.")
            else:
                try:
                    if mode == "Register":
                        uid = create_user(email, password, role)
                        st.session_state["user"] = {"id": uid, "email": email, "role": role}
                        st.success("Account created. You are now signed in.")
                    else:
                        user = authenticate(email, password)
                        if user:
                            st.session_state["user"] = user
                            st.success("Signed in successfully.")
                        else:
                            st.error("Email or password is incorrect.")
                    st.rerun()
                except Exception as ex:
                    message = str(ex)
                    if "UNIQUE constraint failed" in message:
                        st.error("An account with this email already exists. Choose Sign in instead.")
                    else:
                        st.error(f"Account action failed: {message}")

st.markdown('<div class="hero"><h1>ProcurePilot AI</h1><p>Intelligent Supplier Quotation Analysis & Negotiation</p></div>',unsafe_allow_html=True)

def product_frame(rows): return pd.DataFrame(rows)
if page=="Overview":
    rows=catalogue()
    with connect() as c:
        sellers=c.execute("SELECT COUNT(*) FROM sellers").fetchone()[0]
        products=c.execute("SELECT COUNT(*) FROM products").fetchone()[0]
        req=c.execute("SELECT COUNT(*) FROM requirements").fetchone()[0]
        quotes=c.execute("SELECT COUNT(*) FROM quotations").fetchone()[0]
    a,b,d,e=st.columns(4)
    a.metric("Demo suppliers",sellers); b.metric("Demo products",products); d.metric("Requirements",req); e.metric("Quotations",quotes)
    st.subheader("Procurement workspace")
    st.write("Discover products, capture requirements, compare supplier offers and prepare evidence-backed negotiation drafts. The buyer retains final decision authority.")
    st.info("Synthetic demonstration environment. No real supplier, transaction, savings, payment or purchase is represented.")
    st.subheader("Marketplace snapshot")
    st.dataframe(product_frame(rows)[["name","category","seller_name","unit_price","moq","stock","delivery_days"]].head(12),use_container_width=True)
elif page=="Marketplace":
    st.subheader("Explore supplier products")
    st.write("Browse the catalogue freely. Sign in only when you want to create requirements or prepare a negotiation draft.")
    q = st.text_input("Search products or suppliers", key="market_search")
    cat = st.selectbox("Category", ["All", "Packaging", "Furniture", "Home", "Electronics"], key="market_category")
    rows = catalogue(cat, q)
    st.caption(f"{len(rows)} catalogue offers · synthetic demo data")
    if rows:
        selected_id = st.session_state.get("market_selected_product_id")
        valid_ids = {r["id"] for r in rows}
        if selected_id not in valid_ids:
            selected_id = None
            st.session_state.pop("market_selected_product_id", None)

        # Compact, familiar catalogue rows. Only the product name is the detail link.
        for product in rows:
            with st.container(border=True):
                name_col, supplier_col, spec_col, price_col = st.columns([2.2, 2.1, 2.0, 1.25])
                with name_col:
                    if st.button(product["name"], key=f"open_product_{product['id']}", type="tertiary"):
                        st.session_state["market_selected_product_id"] = product["id"]
                        st.rerun()
                    st.caption(f"{product['category']} · {product['seller_name']}")
                with supplier_col:
                    st.write(f"**Supplier**  {product['seller_name']}")
                    st.caption(product["address"])
                with spec_col:
                    st.write(product["specifications"] or "Specifications not provided")
                    st.caption(f"MOQ {product['moq']} · Stock {product['stock']} · {product['delivery_days']} days")
                with price_col:
                    st.caption("Unit price")
                    st.markdown(f"### ₹{product['unit_price']:,.2f}")

        selected = next((r for r in rows if r["id"] == st.session_state.get("market_selected_product_id")), None)
        if selected:
            st.markdown("---")
            st.subheader(f"{selected['name']} — Product details")
            with st.container(border=True):
                st.write(f"**Supplier:** {selected['seller_name']} · {selected['seller_type']}")
                st.write(f"**Location:** {selected['address']}")
                st.write(f"**Description:** {selected['description'] or selected['name']}")
                st.write(f"**Specifications:** {selected['specifications'] or 'Not provided'}")
                a,b,c,d = st.columns(4)
                a.metric("Unit price", f"₹{selected['unit_price']:,.2f}")
                b.metric("Minimum order", f"{selected['moq']:,}")
                c.metric("Available stock", f"{selected['stock']:,}")
                d.metric("Delivery", f"{selected['delivery_days']} days")
                st.caption("Catalogue values are synthetic demonstration data, not a live supplier quotation.")
                buyer = st.session_state.get("user")
                if buyer and buyer.get("role") == "buyer":
                    st.markdown("#### Prepare a negotiation draft")
                    qty_col, budget_col = st.columns(2)
                    quantity = qty_col.number_input("Required quantity", min_value=int(selected['moq']), max_value=max(int(selected['stock']), int(selected['moq'])), value=int(selected['moq']), key=f"market_qty_{selected['id']}")
                    budget = budget_col.number_input("Your total budget (₹, optional)", min_value=0.0, value=0.0, key=f"market_budget_{selected['id']}")
                    if st.button("Create editable negotiation draft", key=f"market_draft_{selected['id']}", type="primary"):
                        try:
                            draft_data = create_negotiation_draft(
                                selected['seller_name'], selected['unit_price'], int(quantity),
                                budget_inr=(budget if budget > 0 else None),
                                delivery_days=selected['delivery_days']
                            )
                            with connect() as c:
                                cur = c.execute("INSERT INTO negotiation_drafts(quotation_id,buyer_user_id,product_id,draft,status) VALUES(NULL,?,?,?, 'PENDING_REVIEW')", (buyer['id'], selected['id'], draft_data['draft']))
                                draft_id = cur.lastrowid
                            log_action(buyer['email'], "catalogue_negotiation_draft_created", f"draft={draft_id}; product={selected['id']}")
                            st.session_state["created_market_draft_id"] = draft_id
                            st.success("Draft created. Open Negotiation Workspace to edit and approve it. Nothing has been sent.")
                        except Exception as ex:
                            st.error(f"Could not create draft: {ex}")
                elif not buyer:
                    st.info("Sign in with a buyer account to prepare a negotiation draft. You can continue browsing without registering.")
                else:
                    st.info("A buyer account is required to prepare a negotiation draft.")
                if st.button("Close details", key="close_product_details"):
                    st.session_state.pop("market_selected_product_id", None)
                    st.rerun()
    else:
        st.info("No products match your search. Try another product name, supplier or category.")

elif page=="Buyer Portal":
    st.subheader("Buyer procurement workspace")
    user = st.session_state.get("user")
    if not user or user.get("role") != "buyer":
        st.info("Browse products and inspect supplier offers without registering. Sign in with a buyer account when you are ready to create requirements, compare quotations or negotiate.")
        guest_q = st.text_input("Find a product or supplier", key="buyer_guest_search")
        guest_cat = st.selectbox("Product category", ["All", "Packaging", "Furniture", "Home", "Electronics"], key="buyer_guest_category")
        guest_rows = catalogue(guest_cat, guest_q)
        st.caption(f"{len(guest_rows)} catalogue offers · synthetic demonstration data")
        for product in guest_rows:
            name_col, supplier_col, spec_col, price_col = st.columns([1.35, 1.25, 1.5, 0.8])
            with name_col:
                if st.button(product["name"], key=f"buyer_open_product_{product['id']}", type="tertiary"):
                    st.session_state["buyer_selected_product_id"] = product["id"]
                    st.rerun()
                st.caption(f"{product['category']} · {product['seller_name']}")
            with supplier_col:
                st.write(f"**Supplier**  {product['seller_name']}")
                st.caption(product.get("address", ""))
            with spec_col:
                st.write(product.get("specifications") or "Specifications not provided")
                st.caption(f"MOQ {product['moq']} · Stock {product['stock']} · {product['delivery_days']} days")
            with price_col:
                st.caption("Unit price")
                st.markdown(f"**₹{product['unit_price']:,.2f}**")
            st.divider()

        selected_buyer_product = next((p for p in guest_rows if p["id"] == st.session_state.get("buyer_selected_product_id")), None)
        if selected_buyer_product:
            st.markdown("### Product details")
            with st.container(border=True):
                st.subheader(selected_buyer_product["name"])
                st.write(f"**Supplier:** {selected_buyer_product['seller_name']} · {selected_buyer_product.get('seller_type', 'Supplier')}")
                st.write(f"**Location:** {selected_buyer_product.get('address', 'Not provided')}")
                st.write(f"**Description:** {selected_buyer_product.get('description') or selected_buyer_product['name']}")
                st.write(f"**Specifications:** {selected_buyer_product.get('specifications') or 'Not provided'}")
                c1,c2,c3,c4 = st.columns(4)
                c1.metric("Unit price", f"₹{selected_buyer_product['unit_price']:,.2f}")
                c2.metric("Minimum order", f"{selected_buyer_product['moq']:,}")
                c3.metric("Available stock", f"{selected_buyer_product['stock']:,}")
                c4.metric("Delivery", f"{selected_buyer_product['delivery_days']} days")
                st.caption("Catalogue information is synthetic demo data and is not a live quotation.")
                st.info("To request a quotation, compare offers or prepare a negotiation draft, sign in with a buyer account. You can browse without registering.")
                if st.button("Close product details", key="buyer_close_product_details"):
                    st.session_state.pop("buyer_selected_product_id", None)
                    st.rerun()
    else:
        st.markdown("### Create a purchase requirement")
        with st.form("requirement"):
            purchase = st.radio("Purchase type", ["Business / Bulk Procurement", "Individual / Retail Purchase"], horizontal=True)
            name = st.text_input("Product required", "Corrugated carton" if "Business" in purchase else "Dressing table")
            desc = st.text_area("Specifications / description")
            qty = st.number_input("Quantity", 1, 1000000, 5000 if "Business" in purchase else 1)
            budget = st.number_input("Total budget (₹)", min_value=1.0, value=125000.0 if "Business" in purchase else 12000.0)
            days = st.number_input("Required delivery (days)", 1, 365, 10)
            location = st.text_input("Buyer location", "Kukatpally, Hyderabad")
            submitted = st.form_submit_button("Save requirement")
        if submitted:
            if not name.strip():
                st.error("Enter the product required.")
            else:
                with connect() as c:
                    c.execute("""INSERT INTO requirements
                        (buyer_user_id,purchase_type,product_name,description,quantity,budget,delivery_days,location)
                        VALUES(?,?,?,?,?,?,?,?)""",
                        (user["id"],purchase,name.strip(),desc,int(qty),float(budget),int(days),location))
                log_action(user["email"], "requirement_created", name.strip())
                st.success("Requirement saved.")
                st.rerun()

        with connect() as c:
            reqs = [dict(r) for r in c.execute(
                "SELECT * FROM requirements WHERE buyer_user_id=? ORDER BY id DESC", (user["id"],)
            ).fetchall()]
        st.markdown("### Your requirements and supplier quotations")
        if not reqs:
            st.info("You have not created a requirement yet.")
        for req in reqs:
            with st.container(border=True):
                st.markdown(f"**Requirement #{req['id']}: {req['product_name']}**")
                st.write(f"{req['description'] or 'No additional specifications'}")
                st.caption(f"Quantity: {req['quantity']} · Budget: ₹{req['budget']:,.2f} · Delivery: {req['delivery_days']} days · Status: {req['status']}")
                with connect() as c:
                    offers = [dict(r) for r in c.execute("""
                        SELECT q.*, s.name AS supplier_name, p.name AS product_name
                        FROM quotations q JOIN sellers s ON s.id=q.seller_id
                        LEFT JOIN products p ON p.id=q.product_id
                        WHERE q.requirement_id=? ORDER BY q.unit_price ASC
                    """, (req["id"],)).fetchall()]
                if offers:
                    display = []
                    for offer in offers:
                        total = None
                        if offer["unit_price"] is not None and offer["quantity"] is not None:
                            total = offer["unit_price"] * offer["quantity"] + (offer["freight"] or 0)
                            if offer["tax_rate"] is not None: total *= (1 + offer["tax_rate"])
                        display.append({"Quotation":offer["id"],"Supplier":offer["supplier_name"],
                            "Product":offer["product_name"] or "Custom offer","Unit price (₹)":offer["unit_price"],
                            "Quantity":offer["quantity"],"Freight (₹)":offer["freight"],
                            "Tax rate":offer["tax_rate"],"Delivery (days)":offer["delivery_days"],
                            "Indicative total (₹)":round(total,2) if total is not None else None,"Status":offer["status"]})
                    st.dataframe(pd.DataFrame(display), use_container_width=True, hide_index=True)
                    chosen = st.selectbox("Select a quotation to review", [o["id"] for o in offers],
                                          format_func=lambda oid: next(f"#{o['id']} · {o['supplier_name']} · ₹{o['unit_price']:,.2f}/unit" for o in offers if o["id"]==oid),
                                          key=f"quote_select_{req['id']}")
                    if st.button("Select supplier and create negotiation draft", key=f"select_quote_{req['id']}"):
                        selected_offer = next(o for o in offers if o["id"] == chosen)
                        draft_result = create_negotiation_draft(
                            selected_offer["supplier_name"], selected_offer["unit_price"],
                            selected_offer["quantity"], req["budget"],
                            selected_offer["delivery_days"], req["delivery_days"])
                        with connect() as c:
                            c.execute("INSERT INTO negotiation_drafts(quotation_id,draft,status) VALUES(?,?,?)",
                                      (chosen,draft_result["draft"],"PENDING_REVIEW"))
                            c.execute("UPDATE quotations SET status='SELECTED_FOR_NEGOTIATION' WHERE id=?", (chosen,))
                        st.success("Supplier selected. An editable negotiation draft has been created in Negotiation Workspace.")
                        st.rerun()
                else:
                    st.caption("No supplier quotations have been submitted for this requirement yet.")

elif page=="Quotation Analysis":
    st.subheader("Upload supplier quotations")
    file=st.file_uploader("CSV, XLSX or text-based PDF",type=["csv","xlsx","xls","pdf"])
    if file:
        import tempfile,os
        from src.ingestion.quotation_ingestion import ingest_quotation
        suffix="."+file.name.rsplit(".",1)[-1]
        with tempfile.NamedTemporaryFile(delete=False,suffix=suffix) as tmp: tmp.write(file.getvalue()); path=tmp.name
        try:
            result=ingest_quotation(path)
            st.success(f"Rows: {result['rows_read']} • Valid: {result['valid_count']} • Review: {result['review_count']}")
            if result["valid_quotes"]:
                st.dataframe(pd.DataFrame([q.model_dump() for q in result["valid_quotes"]]),use_container_width=True)
            if result["review_required"]: st.warning("Rows requiring human extraction review"); st.json(result["review_required"])
        except Exception as ex: st.error(str(ex))
        finally: os.unlink(path)
    st.markdown("**Decision principles:** mandatory product type, grade and dimensions are hard gates; late delivery up to five days may be a flexible alternative; missing freight or tax requires review.")
elif page=="Seller Portal":
    st.subheader("Seller workspace")
    user = st.session_state.get("user")
    if not user or user.get("role") != "seller":
        st.markdown("### Manage your supplier business")
        st.write("The Seller Portal is your workspace for managing listings and responding to buyer demand. Product discovery is available separately in the Marketplace and does not require registration.")
        left, right = st.columns([1.15, 1])
        with left:
            st.markdown("#### What sellers can do")
            st.markdown("- Create and maintain a business profile")
            st.markdown("- Add products, prices, minimum order quantities and stock")
            st.markdown("- Review open buyer purchase requirements")
            st.markdown("- Submit quotations and track their status")
            st.markdown("- Respond to buyer negotiation requests")
        with right:
            with st.container(border=True):
                st.markdown("#### Seller account required")
                st.write("Sign in with a seller account or register and choose the **Seller** role to access your business workspace.")
                st.caption("You can continue browsing the public product catalogue from the Marketplace without signing in.")
        st.markdown("---")
        st.markdown("#### Seller workflow")
        st.write("Create profile  →  Add listings  →  Review buyer requests  →  Submit quotations  →  Respond to negotiations")
    else:
        with connect() as c:
            profile = c.execute("SELECT * FROM sellers WHERE user_id=?", (user["id"],)).fetchone()
        if not profile:
            st.markdown("### Create your seller profile")
            with st.form("seller_profile"):
                pname = st.text_input("Business / seller name")
                stype = st.selectbox("Seller type", ["Manufacturer","Wholesaler","Distributor","Retail shop","Furniture and home store","Individual seller","Other"])
                address = st.text_input("Business address")
                lat = st.number_input("Latitude", value=17.3850, format="%.6f")
                lon = st.number_input("Longitude", value=78.4867, format="%.6f")
                create_profile = st.form_submit_button("Create seller profile")
            if create_profile:
                if not pname.strip():
                    st.error("Enter your business name.")
                else:
                    with connect() as c:
                        c.execute("INSERT INTO sellers(user_id,name,seller_type,address,latitude,longitude,is_demo) VALUES(?,?,?,?,?,?,0)",
                                  (user["id"],pname.strip(),stype,address,lat,lon))
                    st.success("Seller profile created.")
                    st.rerun()
        else:
            seller_id = profile["id"]
            st.caption(f"Business: {profile['name']} · {profile['seller_type']} · {profile['address']}")
            st.markdown("### Add a product listing")
            with st.form("new_listing"):
                pname = st.text_input("Product name")
                cat = st.selectbox("Category", ["Packaging","Furniture","Home","Electronics","Other"])
                spec = st.text_area("Specifications")
                price = st.number_input("Unit price (₹)", min_value=0.01, value=100.0)
                moq = st.number_input("Minimum order quantity", min_value=1, value=1)
                stock = st.number_input("Available stock", min_value=0, value=10)
                lead = st.number_input("Delivery days", min_value=1, value=5)
                freight = st.number_input("Delivery charge (₹)", min_value=0.0, value=0.0)
                add_listing = st.form_submit_button("Add product listing")
            if add_listing:
                if not pname.strip():
                    st.error("Enter a product name.")
                else:
                    with connect() as c:
                        c.execute("INSERT OR IGNORE INTO categories(name) VALUES(?)", (cat,))
                        cid = c.execute("SELECT id FROM categories WHERE name=?", (cat,)).fetchone()[0]
                        c.execute("""INSERT INTO products(seller_id,category_id,name,description,specifications,
                            unit_price,moq,stock,delivery_days,delivery_charge,is_demo)
                            VALUES(?,?,?,?,?,?,?,?,?,?,0)""",
                            (seller_id,cid,pname.strip(),pname.strip(),spec,price,moq,stock,lead,freight))
                    st.success("Product listing added.")
                    st.rerun()

            st.markdown("### Open buyer requirements")
            with connect() as c:
                open_reqs = [dict(r) for r in c.execute(
                    "SELECT * FROM requirements WHERE status='OPEN' ORDER BY id DESC").fetchall()]
                own_products = [dict(r) for r in c.execute(
                    "SELECT * FROM products WHERE seller_id=? ORDER BY name", (seller_id,)).fetchall()]
            if not open_reqs:
                st.info("There are no open buyer requirements at the moment.")
            for req in open_reqs:
                with st.container(border=True):
                    st.markdown(f"**Request #{req['id']}: {req['product_name']}**")
                    st.write(req["description"] or "No additional specifications supplied.")
                    st.caption(f"Quantity: {req['quantity']} · Buyer budget: ₹{req['budget']:,.2f} · Required delivery: {req['delivery_days']} days · Location: {req['location']}")
                    if own_products:
                        with st.form(f"seller_quote_{req['id']}"):
                            product_options = {f"{p['name']} (₹{p['unit_price']:,.2f}/unit)":p for p in own_products}
                            selected_product_label = st.selectbox("Product offered", list(product_options), key=f"seller_product_{req['id']}")
                            selected_product = product_options[selected_product_label]
                            unit_price = st.number_input("Quoted unit price (₹)", min_value=0.01, value=float(selected_product["unit_price"]), key=f"quote_price_{req['id']}")
                            quote_qty = st.number_input("Quantity offered", min_value=1, value=int(req["quantity"]), key=f"quote_qty_{req['id']}")
                            freight_quote = st.number_input("Freight (₹)", min_value=0.0, value=float(selected_product["delivery_charge"] or 0), key=f"quote_freight_{req['id']}")
                            tax_pct = st.number_input("Tax rate (%)", min_value=0.0, max_value=100.0, value=18.0, key=f"quote_tax_{req['id']}")
                            delivery_quote = st.number_input("Delivery days", min_value=1, value=int(selected_product["delivery_days"] or 5), key=f"quote_delivery_{req['id']}")
                            submit_quote = st.form_submit_button("Submit quotation")
                        if submit_quote:
                            with connect() as c:
                                existing = c.execute("SELECT id FROM quotations WHERE requirement_id=? AND seller_id=? AND status!='WITHDRAWN'",
                                                      (req["id"],seller_id)).fetchone()
                                if existing:
                                    st.warning("You have already submitted a quotation for this requirement.")
                                else:
                                    c.execute("""INSERT INTO quotations(requirement_id,seller_id,product_id,unit_price,
                                        freight,tax_rate,quantity,delivery_days,status,source_label)
                                        VALUES(?,?,?,?,?,?,?,?,?,?)""",
                                        (req["id"],seller_id,selected_product["id"],unit_price,freight_quote,
                                         tax_pct/100.0,int(quote_qty),int(delivery_quote),"SUBMITTED","SELLER SUBMITTED"))
                                    log_action(user["email"],"quotation_submitted",f"requirement={req['id']}")
                                    st.success("Quotation submitted to the buyer.")
                                    st.rerun()
                    else:
                        st.warning("Add at least one product listing before submitting a quotation.")

            st.markdown("### Your submitted quotations")
            with connect() as c:
                own_quotes = [dict(r) for r in c.execute("""
                    SELECT q.*, r.product_name AS requirement_name
                    FROM quotations q JOIN requirements r ON r.id=q.requirement_id
                    WHERE q.seller_id=? ORDER BY q.id DESC
                """, (seller_id,)).fetchall()]
            if own_quotes:
                st.dataframe(pd.DataFrame(own_quotes), use_container_width=True, hide_index=True)
            else:
                st.caption("No quotations submitted yet.")

elif page=="Policy Assistant":
    question=st.text_input("Ask about purchasing policy","What approvals are required above ₹50,000?")
    if st.button("Retrieve policy evidence"):
        hits=retrieve(question,4)
        if hits:
            for h in hits:
                with st.container(border=True):
                    st.markdown(f"**{h['source']} — chunk {h['chunk']}** · relevance {h['score']}")
                    st.write(h["text"])
        else: st.warning("No supporting policy passage found. The assistant will not invent an answer.")
elif page=="Negotiation Workspace":
    st.subheader("Negotiation workspace")
    user = st.session_state.get("user")
    if not user or user.get("role") != "buyer":
        st.info("Sign in with a buyer account to review negotiation drafts.")
    else:
        with connect() as c:
            drafts = [dict(r) for r in c.execute("""
                SELECT d.*, q.unit_price, q.quantity, q.delivery_days,
                       COALESCE(s.name, 'Catalogue supplier / quotation supplier') AS supplier_name,
                       COALESCE(r.product_name, (SELECT p.name FROM products p WHERE p.id=d.product_id), 'Catalogue product negotiation') AS requirement_name
                FROM negotiation_drafts d
                LEFT JOIN quotations q ON q.id=d.quotation_id
                LEFT JOIN sellers s ON s.id=q.seller_id
                LEFT JOIN requirements r ON r.id=q.requirement_id
                WHERE (r.buyer_user_id=? OR d.buyer_user_id=?)
                ORDER BY d.id DESC
            """, (user["id"], user["id"])).fetchall()]
        if not drafts:
            st.info("Select a supplier quotation in Buyer Portal to automatically create a draft.")
        for draft in drafts:
            with st.container(border=True):
                st.markdown(f"**Draft #{draft['id']} · {draft['supplier_name']} · {draft['requirement_name']}**")
                price_text = f"₹{draft['unit_price']:,.2f}" if draft.get('unit_price') is not None else "Catalogue-based draft"
                qty_text = str(draft['quantity']) if draft.get('quantity') is not None else "See draft text"
                delivery_text = f"{draft['delivery_days']} days" if draft.get('delivery_days') is not None else "To be confirmed"
                st.caption(f"Price reference: {price_text} · Quantity: {qty_text} · Delivery: {delivery_text} · Status: {draft['status']}")
                edited = st.text_area("Edit negotiation message", draft["draft"], height=200, key=f"draft_edit_{draft['id']}")
                if draft["status"] == "PENDING_REVIEW":
                    if st.button("Approve draft (mark ready)", key=f"approve_draft_{draft['id']}"):
                        with connect() as c:
                            c.execute("UPDATE negotiation_drafts SET draft=?,status='APPROVED' WHERE id=?",
                                      (edited,draft["id"]))
                        log_action(user["email"],"negotiation_draft_approved",str(draft["id"]))
                        st.success("Draft approved and saved. It has not been sent to the supplier.")
                        st.rerun()
                    if st.button("Save edits", key=f"save_draft_{draft['id']}"):
                        with connect() as c:
                            c.execute("UPDATE negotiation_drafts SET draft=? WHERE id=?",(edited,draft["id"]))
                        st.success("Draft edits saved.")
                        st.rerun()
                else:
                    st.info("Approved locally. No email or external message has been sent.")

elif page=="Deep Learning Lab":
    from src.matching.deep_learning import model_status, semantic_similarity, EmbeddingModelUnavailable, DEFAULT_MODEL, active_model_spec
    from src.matching.product_matching import tfidf_similarity, critical_attributes_match
    from src.matching.evaluate_models import evaluate
    import json

    st.subheader("Deep Learning model laboratory")
    st.write("Compare TF-IDF, the original pretrained Sentence Transformer and (after training) the procurement fine-tuned Sentence Transformer.")
    active_spec = active_model_spec()
    if active_spec["fine_tuned"]:
        st.success("Fine-tuned model checkpoint detected. The app will use it for semantic matching.")
    else:
        st.info("No fine-tuned checkpoint detected yet. The app currently uses the original pretrained all-MiniLM-L6-v2 model. Run the supplied training notebook/script once to create the fine-tuned checkpoint; Streamlit will then prefer it automatically.")
    st.markdown("### Dataset overview — 5,000 labelled pairs")
    data_path = __import__("pathlib").Path(__file__).resolve().parent / "data/generated/product_matching_pairs_5000.csv"
    if data_path.exists():
        eda_df = pd.read_csv(data_path)
        e1,e2,e3 = st.columns(3)
        e1.metric("Labelled pairs", f"{len(eda_df):,}")
        e2.metric("Equivalent pairs", f"{int(eda_df.same_product.sum()):,}")
        e3.metric("Non-equivalent pairs", f"{int((eda_df.same_product == 0).sum()):,}")
        eda_counts = eda_df["same_product"].map({0:"Non-match",1:"Match"}).value_counts().rename_axis("Class").reset_index(name="Pairs")
        st.plotly_chart(px.bar(eda_counts,x="Class",y="Pairs",title="Label distribution in the 5,000-pair dataset"),use_container_width=True)
        st.caption("Dataset is a controlled labelled demonstration dataset. Results should not be presented as production performance or real procurement outcomes.")
    status = model_status()
    c1,c2,c3 = st.columns(3)
    c1.metric("Neural model", "Loaded" if status["available"] else "Not available")
    c2.metric("Embedding dimension", status["dimension"])
    c3.metric("Active model", "Fine-tuned" if status.get("fine_tuned") else "Pretrained")
    if status["available"]:
        st.success(status["message"])
    else:
        st.warning(status["message"])
        st.caption("Install the optional dependency and allow the first-run model download. TF-IDF and the rest of the application remain usable without it.")

    st.markdown("### Compare two product descriptions")
    left,right=st.columns(2)
    with left:
        desc_a=st.text_area("Description A", "5-ply corrugated shipping carton, 300 x 200 x 150 mm", height=100)
        grade_a=st.text_input("A — material / grade", "5-ply")
        dims_a=st.text_input("A — dimensions (L × W × H mm)", "300,200,150")
    with right:
        desc_b=st.text_area("Description B", "Five layer corrugated cardboard box size 300x200x150mm", height=100)
        grade_b=st.text_input("B — material / grade", "5-ply")
        dims_b=st.text_input("B — dimensions (L × W × H mm)", "300,200,150")
    if st.button("Run semantic comparison", type="primary"):
        base_score=tfidf_similarity(desc_a,[desc_b])[0]
        st.metric("TF-IDF cosine similarity",f"{base_score:.3f}")
        def parse_dims(value):
            try:
                vals=[int(x.strip()) for x in value.replace("×",",").replace("x",",").split(",") if x.strip()]
                return vals if len(vals)==3 else [None,None,None]
            except ValueError: return [None,None,None]
        da,db=parse_dims(dims_a),parse_dims(dims_b)
        attrs_a={"material_grade":grade_a or None,"length_mm":da[0],"width_mm":da[1],"height_mm":da[2]}
        attrs_b={"material_grade":grade_b or None,"length_mm":db[0],"width_mm":db[1],"height_mm":db[2]}
        hard_gate=critical_attributes_match(attrs_a,attrs_b)
        if not hard_gate:
            st.error("HARD SPECIFICATION GATE FAILED — descriptions cannot be treated as equivalent, regardless of semantic score.")
        else:
            st.success("Supplied critical attributes match. Semantic score can be considered alongside human verification.")
        try:
            dl_score=semantic_similarity(desc_a,[desc_b])[0]
            st.metric("Sentence Transformer cosine similarity",f"{dl_score:.3f}")
            st.caption("Similarity is a semantic signal, not proof of specification equivalence. The hard gate is evaluated independently.")
        except EmbeddingModelUnavailable as ex:
            st.error(str(ex))

    st.markdown("### Held-out model evaluation")
    st.write("Uses the original 300-pair project dataset for backward-compatible baseline evaluation. The separate 5,000-pair EDA/fine-tuning experiment is provided in the training notebook.")
    if st.button("Evaluate TF-IDF vs Deep Learning", key="evaluate_models"):
        with st.spinner("Evaluating models on the held-out test set..."):
            result=evaluate()
        st.session_state["model_eval_result"]=result
    result=st.session_state.get("model_eval_result")
    if result:
        st.caption(f"Dataset: {result['dataset_rows']} pairs · Train: {result['train_rows']} · Test: {result['test_rows']} · {result['split']}")
        rows=[]
        for model_name,metrics in result["models"].items():
            rows.append({"Model":model_name,"Accuracy":metrics["accuracy"],"Precision":metrics["precision"],"Recall":metrics["recall"],"F1":metrics["f1"],"Threshold":metrics["threshold"]})
        if rows: st.dataframe(pd.DataFrame(rows),use_container_width=True,hide_index=True)
        dl_status=result["deep_learning"]["status"]
        if dl_status=="unavailable": st.warning("Deep Learning evaluation was not run: "+result["deep_learning"].get("reason","model unavailable"))
        elif dl_status=="evaluated": st.success("TF-IDF and the currently active neural model were evaluated.")
        st.json({"labels":result["labels"],"confusion_matrices":{k:v["confusion_matrix"] for k,v in result["models"].items()}})
        st.download_button("Download evaluation JSON",json.dumps(result,indent=2),file_name="procurepilot_model_comparison.json",mime="application/json")
        st.caption(result["note"])

elif page=="Analytics":
    with connect() as c:
        p=pd.read_sql_query("SELECT c.name category,COUNT(*) products FROM products p LEFT JOIN categories c ON c.id=p.category_id GROUP BY c.name",c)
        s=pd.read_sql_query("SELECT sellers.name AS name,COUNT(*) AS listings FROM sellers JOIN products ON sellers.id=products.seller_id GROUP BY sellers.id,sellers.name",c)
        r=pd.read_sql_query("SELECT status,COUNT(*) count FROM quotations GROUP BY status",c)
    l,rr=st.columns(2)
    l.plotly_chart(px.pie(p,names="category",values="products",title="Demo catalogue by category"),use_container_width=True)
    rr.plotly_chart(px.bar(s,x="name",y="listings",title="Demo product listings by seller"),use_container_width=True)
    st.caption("Analytics currently reflect seeded catalogue and persisted demo records only; they are not business performance metrics.")
