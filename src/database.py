"""SQLite persistence for ProcurePilot AI demo marketplace."""
import sqlite3, hashlib, hmac, os, json
from pathlib import Path
from contextlib import contextmanager

DB_PATH = Path(os.getenv("PROCUREPILOT_DB", Path(__file__).resolve().parents[1] / "database" / "procurepilot.db"))

SCHEMA = """
PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, email TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL, role TEXT NOT NULL CHECK(role IN ('buyer','seller')), created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS sellers(id INTEGER PRIMARY KEY, user_id INTEGER REFERENCES users(id), name TEXT NOT NULL, seller_type TEXT, address TEXT, latitude REAL, longitude REAL, rating REAL, is_demo INTEGER DEFAULT 1);
CREATE TABLE IF NOT EXISTS categories(id INTEGER PRIMARY KEY, name TEXT UNIQUE NOT NULL);
CREATE TABLE IF NOT EXISTS products(id INTEGER PRIMARY KEY, seller_id INTEGER NOT NULL REFERENCES sellers(id), category_id INTEGER REFERENCES categories(id), name TEXT NOT NULL, description TEXT, specifications TEXT, unit_price REAL NOT NULL, moq INTEGER DEFAULT 1, stock INTEGER, delivery_days INTEGER, delivery_charge REAL, is_demo INTEGER DEFAULT 1);
CREATE TABLE IF NOT EXISTS requirements(id INTEGER PRIMARY KEY, buyer_user_id INTEGER REFERENCES users(id), purchase_type TEXT, product_name TEXT, description TEXT, quantity INTEGER, budget REAL, delivery_days INTEGER, location TEXT, latitude REAL, longitude REAL, status TEXT DEFAULT 'OPEN', created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS quotations(id INTEGER PRIMARY KEY, requirement_id INTEGER REFERENCES requirements(id), seller_id INTEGER REFERENCES sellers(id), product_id INTEGER REFERENCES products(id), unit_price REAL, freight REAL, tax_rate REAL, quantity INTEGER, delivery_days INTEGER, status TEXT DEFAULT 'SUBMITTED', source_label TEXT DEFAULT 'SYNTHETIC DEMO');
CREATE TABLE IF NOT EXISTS negotiation_drafts(id INTEGER PRIMARY KEY, quotation_id INTEGER REFERENCES quotations(id), draft TEXT NOT NULL, status TEXT DEFAULT 'PENDING_REVIEW', created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS audit_log(id INTEGER PRIMARY KEY, actor TEXT, action TEXT, details TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
"""
def connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    c=sqlite3.connect(DB_PATH); c.row_factory=sqlite3.Row; c.execute("PRAGMA foreign_keys=ON")
    return c
def init_db():
    with connect() as c:
        c.executescript(SCHEMA)
        # Backward-compatible migrations for catalogue-originated negotiation drafts.
        draft_columns = {row[1] for row in c.execute("PRAGMA table_info(negotiation_drafts)").fetchall()}
        if "buyer_user_id" not in draft_columns:
            c.execute("ALTER TABLE negotiation_drafts ADD COLUMN buyer_user_id INTEGER REFERENCES users(id)")
        if "product_id" not in draft_columns:
            c.execute("ALTER TABLE negotiation_drafts ADD COLUMN product_id INTEGER REFERENCES products(id)")
def hash_password(password, salt=None):
    salt=salt or os.urandom(16).hex()
    digest=hashlib.pbkdf2_hmac("sha256",password.encode(),bytes.fromhex(salt),240000).hex()
    return f"{salt}${digest}"
def verify_password(password, stored):
    try:
        salt,digest=stored.split("$",1)
        return hmac.compare_digest(hashlib.pbkdf2_hmac("sha256",password.encode(),bytes.fromhex(salt),240000).hex(),digest)
    except Exception: return False
def log_action(actor, action, details=""):
    with connect() as c: c.execute("INSERT INTO audit_log(actor,action,details) VALUES(?,?,?)",(actor,action,details))
def create_user(email,password,role):
    if role not in ("buyer","seller"): raise ValueError("Role must be buyer or seller")
    with connect() as c:
        cur=c.execute("INSERT INTO users(email,password_hash,role) VALUES(?,?,?)",(email.lower().strip(),hash_password(password),role))
        return cur.lastrowid
def authenticate(email,password):
    with connect() as c: row=c.execute("SELECT * FROM users WHERE email=?",(email.lower().strip(),)).fetchone()
    return dict(row) if row and verify_password(password,row["password_hash"]) else None
