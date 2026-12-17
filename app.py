import os
import sqlite3
import hashlib
import random
from datetime import datetime
from flask import Flask, render_template_string, request, redirect, session

try:
    import psycopg2
    from psycopg2.extras import DictCursor
except ImportError:
    psycopg2 = None

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "biniai_enterprise_v52_tibeb_v6_2026")
DATABASE_URL = os.environ.get("DATABASE_URL")
DB_NAME = os.environ.get("ERP_DB_NAME", "biniyam_enterprise_v52.db")


class DBWrapper:
    def __init__(self, conn, is_pg=False):
        self.conn = conn
        self.is_pg = is_pg

    def execute(self, query, params=()):
        cur = self.conn.cursor(cursor_factory=DictCursor) if self.is_pg else self.conn.cursor()
        if self.is_pg:
            query = query.replace("INTEGER PRIMARY KEY AUTOINCREMENT", "SERIAL PRIMARY KEY")
            query = query.replace("?", "%s")
        cur.execute(query, params)
        return cur

    def commit(self):
        self.conn.commit()

    def rollback(self):
        self.conn.rollback()

    def close(self):
        self.conn.close()


def get_db():
    if DATABASE_URL and psycopg2:
        url = DATABASE_URL
        if url.startswith("postgres://"):
            url = url.replace("postgres://", "postgresql://", 1)
        conn = psycopg2.connect(url)
        return DBWrapper(conn, is_pg=True)
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return DBWrapper(conn, is_pg=False)


def get_lang():
    return session.get("lang", "am")


def tr(am_text, en_text):
    return am_text if get_lang() == "am" else en_text


@app.context_processor
def inject_lang():
    return {"lang": get_lang(), "t": tr}


@app.route("/set_lang/<lang>")
def set_lang(lang):
    if lang in ("am", "en"):
        session["lang"] = lang
    return redirect(request.referrer or "/")


def init_db():
    db = get_db()
    db.execute("""
        CREATE TABLE IF NOT EXISTS tenants (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            plan TEXT DEFAULT 'Enterprise',
            status TEXT DEFAULT 'Active',
            created_at TEXT
        )
    """)
    db.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tenant_id INTEGER DEFAULT 1,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT DEFAULT 'Admin',
            full_name TEXT
        )
    """)
    db.execute("""
        CREATE TABLE IF NOT EXISTS patients (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tenant_id INTEGER DEFAULT 1,
            mrn TEXT,
            full_name TEXT,
            age INTEGER,
            gender TEXT,
            department TEXT,
            diagnosis TEXT,
            triage_level TEXT DEFAULT 'Standard',
            call_lang TEXT DEFAULT 'Amharic',
            status TEXT DEFAULT 'Waiting',
            created_at TEXT
        )
    """)
    db.execute("""
        CREATE TABLE IF NOT EXISTS prescriptions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tenant_id INTEGER DEFAULT 1,
            patient_mrn TEXT,
            patient_name TEXT,
            doctor_name TEXT,
            medication TEXT,
            dosage TEXT,
            instructions TEXT,
            created_at TEXT
        )
    """)
    db.execute("""
        CREATE TABLE IF NOT EXISTS lab_tests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tenant_id INTEGER DEFAULT 1,
            patient_mrn TEXT,
            patient_name TEXT,
            test_type TEXT,
            result TEXT DEFAULT 'Pending',
            is_critical INTEGER DEFAULT 0,
            tested_at TEXT
        )
    """)
    db.execute("""
        CREATE TABLE IF NOT EXISTS radiology_scans (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tenant_id INTEGER DEFAULT 1,
            patient_mrn TEXT,
            patient_name TEXT,
            scan_type TEXT,
            findings TEXT,
            created_at TEXT
        )
    """)
    db.execute("""
        CREATE TABLE IF NOT EXISTS mch_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tenant_id INTEGER DEFAULT 1,
            mother_child_name TEXT,
            visit_type TEXT,
            next_date TEXT,
            notes TEXT,
            created_at TEXT
        )
    """)
    db.execute("""
        CREATE TABLE IF NOT EXISTS inventory (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tenant_id INTEGER DEFAULT 1,
            sku TEXT,
            item_name TEXT NOT NULL,
            category TEXT,
            unit_price REAL NOT NULL,
            stock_qty INTEGER NOT NULL,
            updated_at TEXT
        )
    """)
    db.execute("""
        CREATE TABLE IF NOT EXISTS pos_sales (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tenant_id INTEGER DEFAULT 1,
            receipt_no TEXT,
            customer_name TEXT DEFAULT 'Walk-in Customer',
            item_name TEXT,
            category TEXT,
            qty INTEGER,
            total_price REAL,
            source TEXT DEFAULT 'POS',
            created_at TEXT
        )
    """)
    db.execute("""
        CREATE TABLE IF NOT EXISTS ifmis_ledger (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tenant_id INTEGER DEFAULT 1,
            voucher_no TEXT,
            description TEXT,
            tx_type TEXT,
            amount REAL,
            created_at TEXT
        )
    """)
    db.execute("""
        CREATE TABLE IF NOT EXISTS audit_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT,
            action TEXT,
            timestamp TEXT
        )
    """)

    # Lightweight schema check for existing SQLite databases missing newer columns
    if not db.is_pg:
        p_cols = [r["name"] for r in db.execute("PRAGMA table_info(patients)").fetchall()]
        if "triage_level" not in p_cols:
            db.execute("ALTER TABLE patients ADD COLUMN triage_level TEXT DEFAULT 'Standard'")
        if "call_lang" not in p_cols:
            db.execute("ALTER TABLE patients ADD COLUMN call_lang TEXT DEFAULT 'Amharic'")

    cur = db.execute("SELECT id FROM tenants WHERE id = 1")
    if not cur.fetchone():
        db.execute(
            "INSERT INTO tenants (name, plan, status, created_at) VALUES (?, ?, ?, ?)",
            ("Biniyam Unified Enterprise HQ", "Enterprise Unlimited", "Active", datetime.now().strftime("%Y-%m-%d %H:%M"))
        )

    cur = db.execute("SELECT id FROM users WHERE username = ?", ("admin",))
    if not cur.fetchone():
        pw_hash = hashlib.sha256("admin123".encode()).hexdigest()
        db.execute(
            "INSERT INTO users (tenant_id, username, password, role, full_name) VALUES (?, ?, ?, ?, ?)",
            (1, "admin", pw_hash, "SuperAdmin", "Biniyam Tachbele Bekele")
        )

    cur = db.execute("SELECT id FROM inventory LIMIT 1")
    if not cur.fetchone():
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
        db.execute(
            "INSERT INTO inventory (tenant_id, sku, item_name, category, unit_price, stock_qty, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (1, "MED-001", "Amoxicillin 500mg", "Pharmacy", 180.0, 45, now_str)
        )
        db.execute(
            "INSERT INTO inventory (tenant_id, sku, item_name, category, unit_price, stock_qty, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (1, "SHP-002", "Digital Thermometer", "Retail / Shop", 450.0, 12, now_str)
        )

    db.commit()
    db.close()


init_db()


def log_action(username, action):
    try:
        db = get_db()
        db.execute(
            "INSERT INTO audit_logs (username, action, timestamp) VALUES (?, ?, ?)",
            (username, action, datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
        )
        db.commit()
        db.close()
    except Exception:
        pass


def compute_triage_advice(symptoms, age=0):
    text = (symptoms or "").lower()
    urgent_keywords = [
        "chest pain", "shortness of breath", "breathing", "bleeding", "unconscious",
        "fainting", "stroke", "seizure", "severe pain", "high fever", "trauma",
        "የደረት ህመም", "መተንፈስ", "ደም መፍሰስ", "ራስ መሳት", "ከፍተኛ ትኩሳት", "አደጋ"
    ]
    if any(k in text for k in urgent_keywords) or age >= 65:
        return (
            "Urgent / Priority",
            tr("አስቸኳይ ክሊኒካዊ ምርመራ እና የህይወት ምልክቶች ቁጥጥር ይመከራል።", "Immediate clinical triage & vital signs check recommended.")
        )
    if any(w in text for w in ["cough", "fever", "headache", "malaria", "ሳል", "ራስ ምታት", "ትኩሳት"]):
        return (
            "Moderate",
            tr("መደበኛ የ OPD ምርመራ፤ ትኩሳት እና የውሃ መጠን ይመረመር።", "Routine OPD evaluation; check temperature and hydration.")
        )
    return (
        "Standard",
        tr("መደበኛ የ OPD ምዝገባ እና አጠቃላይ የሐኪም ምክር።", "Standard OPD registration and general consultation.")
    )


def get_voice_call_phrase(patient_name, department, lang):
    dept_map = {
        "Amharic": f"ታካሚ {patient_name}፣ እባክዎ ወደ {department} ይግቡ።",
        "Afaan Oromo": f"Dhukkubsataan {patient_name}, maaloo gara {department} seenaa.",
        "Soomaali": f"Bukaan {patient_name}, fadlan u gudub {department}.",
        "Tigrigna": f"ሕሙም {patient_name}፣ በጃኹም ናብ {department} ይእተዉ።",
        "Afar": f"Buxa {patient_name}, {department} fan culay.",
        "English": f"Patient {patient_name}, please proceed to {department}."
    }
    return dept_map.get(lang, dept_map["English"])


LOGIN_HTML = """
<!DOCTYPE html>
<html lang="{{ lang }}">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{{ t('ቢኒያም ኢንተርፕራይዝ v5.2 - መግቢያ', 'BINIAI Enterprise v5.2 - Login') }}</title>
<style>
body { font-family: 'Segoe UI', sans-serif; background: #0b1120; color: #f8fafc; display: flex; justify-content: center; align-items: center; height: 100vh; margin: 0; position: relative; }
.top-lang { position: fixed; top: 18px; right: 20px; display: inline-flex; background: #1e293b; border: 1px solid #334155; border-radius: 8px; overflow: hidden; }
.top-lang a { padding: 7px 14px; font-size: 13px; text-decoration: none; color: #cbd5e1; font-weight: 600; }
.top-lang a.active { background: #0284c7; color: #fff; }
.card { background: #1e293b; padding: 35px; border-radius: 14px; width: 360px; box-shadow: 0 10px 30px rgba(0,0,0,0.5); border: 1px solid #334155; }
h2 { margin: 0 0 8px; color: #38bdf8; text-align: center; }
p.sub { text-align: center; color: #94a3b8; font-size: 13px; margin-bottom: 24px; }
input { width: 100%; padding: 12px; margin-bottom: 15px; border-radius: 8px; border: 1px solid #475569; background: #0f172a; color: #fff; box-sizing: border-box; }
button { width