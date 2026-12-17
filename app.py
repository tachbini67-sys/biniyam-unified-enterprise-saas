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
        return ("Urgent / Priority", "Immediate clinical triage & vital signs check recommended.")
    if any(w in text for w in ["cough", "fever", "headache", "malaria", "ሳል", "ራስ ምታት", "ትኩሳት"]):
        return ("Moderate", "Routine OPD evaluation; check temperature and hydration.")
    return ("Standard", "Standard OPD registration and general consultation.")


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
<html lang="am">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>BINIAI Enterprise v5.2 - Login</title>
    <style>
        body { font-family: 'Segoe UI', sans-serif; background: #0b1120; color: #f8fafc; display: flex; justify-content: center; align-items: center; height: 100vh; margin: 0; }
        .card { background: #1e293b; padding: 35px; border-radius: 14px; width: 360px; box-shadow: 0 10px 30px rgba(0,0,0,0.5); border: 1px solid #334155; }
        h2 { margin: 0 0 8px; color: #38bdf8; text-align: center; }
        p.sub { text-align: center; color: #94a3b8; font-size: 13px; margin-bottom: 24px; }
        input { width: 100%; padding: 12px; margin-bottom: 15px; border-radius: 8px; border: 1px solid #475569; background: #0f172a; color: #fff; box-sizing: border-box; }
        button { width: 100%; padding: 12px; background: #0284c7; color: #fff; border: none; border-radius: 8px; font-weight: bold; cursor: pointer; font-size: 15px; }
        button:hover { background: #0369a1; }
        .err { background: #7f1d1d; color: #fecaca; padding: 10px; border-radius: 8px; margin-bottom: 15px; font-size: 13px; text-align: center; }
        .badge { display: inline-block; background: #064e3b; color: #6ee7b7; padding: 3px 8px; border-radius: 6px; font-size: 11px; margin-top: 12px; }
        .links { display: flex; justify-content: space-between; margin-top: 15px; font-size: 13px; }
        .links a { color: #38bdf8; text-decoration: none; }
    </style>
</head>
<body>
    <div class="card">
        <h2>BINIAI Enterprise v5.2</h2>
        <p class="sub">Unified Cloud ERP, Tibeb BiniAI v6 Hospital, POS & Store</p>
        {% if error %}<div class="err">{{ error }}</div>{% endif %}
        <form method="POST">
            <input type="text" name="username" placeholder="Username (admin)" required>
            <input type="password" name="password" placeholder="Password" required>
            <button type="submit">ግባ (Next -> 2FA)</button>
        </form>
        <div class="links">
            <a href="/hospital">🏥 Tibeb Hospital</a>
            <a href="/store">🛍️ Online Store</a>
        </div>
        <div style="text-align:center;"><span class="badge">DB: {{ db_mode }}</span></div>
    </div>
</body>
</html>
"""

OTP_HTML = """
<!DOCTYPE html>
<html lang="am">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>2FA Security Verification</title>
    <style>
        body { font-family: 'Segoe UI', sans-serif; background: #0b1120; color: #f8fafc; display: flex; justify-content: center; align-items: center; height: 100vh; margin: 0; }
        .card { background: #1e293b; padding: 35px; border-radius: 14px; width: 360px; box-shadow: 0 10px 30px rgba(0,0,0,0.5); border: 1px solid #334155; text-align: center; }
        h2 { color: #38bdf8; margin-bottom: 10px; }
        .code-box { background: #0f172a; border: 1px dashed #38bdf8; padding: 12px; font-size: 22px; letter-spacing: 5px; font-weight: bold; color: #38bdf8; border-radius: 8px; margin: 15px 0; }
        input { width: 100%; padding: 12px; margin-bottom: 15px; border-radius: 8px; border: 1px solid #475569; background: #0f172a; color: #fff; text-align: center; font-size: 18px; letter-spacing: 4px; box-sizing: border-box; }
        button { width: 100%; padding: 12px; background: #16a34a; color: #fff; border: none; border-radius: 8px; font-weight: bold; cursor: pointer; }
        .err { background: #7f1d1d; color: #fecaca; padding: 10px; border-radius: 8px; margin-bottom: 15px; font-size: 13px; }
    </style>
</head>
<body>
    <div class="card">
        <h2>2FA ማረጋገጫ</h2>
        <p style="color:#94a3b8;font-size:13px;">የደህንነት ኮድዎን ከታች ያስገቡ፦</p>
        <div class="code-box">{{ demo_otp }}</div>
        {% if error %}<div class="err">{{ error }}</div>{% endif %}
        <form method="POST">
            <input type="text" name="otp" placeholder="6-Digit OTP" maxlength="6" required>
            <button type="submit">አረጋግጥና ግባ</button>
        </form>
    </div>
</body>
</html>
"""

DASHBOARD_HTML = """
<!DOCTYPE html>
<html lang="am">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>BINIAI Enterprise v5.2 - Command Center</title>
    <style>
        body { font-family: 'Segoe UI', sans-serif; background: #0b1120; color: #f8fafc; margin: 0; }
        header { background: #1e293b; padding: 15px 25px; display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid #334155; flex-wrap: wrap; gap: 10px; }
        header h1 { margin: 0; font-size: 20px; color: #38bdf8; }
        .container { max-width: 1250px; margin: 25px auto; padding: 0 20px; }
        .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 15px; margin-bottom: 25px; }
        .stat { background: #1e293b; padding: 20px; border-radius: 12px; border: 1px solid #334155; }
        .stat h3 { margin: 0; font-size: 13px; color: #94a3b8; }
        .stat p { margin: 8px 0 0; font-size: 24px; font-weight: bold; color: #38bdf8; }
        .panel { background: #1e293b; padding: 20px; border-radius: 12px; border: 1px solid #334155; margin-bottom: 20px; overflow-x: auto; }
        .panel h2 { margin-top: 0; font-size: 17px; color: #e2e8f0; border-bottom: 1px solid #334155; padding-bottom: 10px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px; }
        form.inline { display: flex; flex-wrap: wrap; gap: 10px; margin-bottom: 15px; }
        input, select { padding: 10px; border-radius: 6px; border: 1px solid #475569; background: #0f172a; color: #fff; }
        button { padding: 10px 18px; background: #0284c7; color: #fff; border: none; border-radius: 6px; cursor: pointer; font-weight: bold; }
        button:hover { background: #0369a1; }
        .print-btn { background: #475569; font-size: 13px; padding: 7px 14px; }
        table { width: 100%; border-collapse: collapse; font-size: 14px; }
        th, td { padding: 10px; text-align: left; border-bottom: 1px solid #334155; }
        th { color: #94a3b8; }
        a.btn { background: #dc2626; color: #fff; padding: 8px 14px; border-radius: 6px; text-decoration: none; font-size: 13px; }
        a.hosp { background: #0284c7; color: #fff; padding: 8px 14px; border-radius: 6px; text-decoration: none; font-size: 13px; font-weight: bold; }
        a.tv { background: #7c3aed; color: #fff; padding: 8px 14px; border-radius: 6px; text-decoration: none; font-size: 13px; }
        a.store { background: #059669; color: #fff; padding: 8px 14px; border-radius: 6px; text-decoration: none; font-size: 13px; }
        a.rcpt { background: #334155; color: #38bdf8; padding: 5px 10px; border-radius: 5px; text-decoration: none; font-size: 12px; font-weight: bold; }
        .low-stock { color: #f87171; font-weight: bold; }
        .ok-stock { color: #4ade80; font-weight: bold; }
        .alert { background: #064e3b; color: #6ee7b7; padding: 12px; border-radius: 8px; margin-bottom: 20px; border: 1px solid #059669; }
        .warn { background: #7f1d1d; color: #fecaca; padding: 12px; border-radius: 8px; margin-bottom: 20px; border: 1px solid #dc2626; }
        @media print {
            header, form.inline, a.btn, a.hosp, a.tv, a.store, a.rcpt, .print-btn { display: none !important; }
            body { background: #fff; color: #000; }
            .panel, .stat { border: 1px solid #ccc; background: #fff; color: #000; }
            th, td { border-bottom: 1px solid #ccc; color: #000; }
        }
    </style>
</head>
<body>
    <header>
        <h1>BINIAI Enterprise v5.2 — {{ tenant['name'] }}</h1>
        <div style="display:flex; gap:8px; flex-wrap:wrap;">
            <a href="/hospital" class="hosp">🏥 Tibeb Hospital (/hospital)</a>
            <a href="/store" target="_blank" class="store">🛍️ Online Store</a>
            <a href="/tv" target="_blank" class="tv">📺 Smart TV Queue</a>
            <a href="/logout" class="btn">ውጣ (Logout)</a>
        </div>
    </header>
    <div class="container">
        {% if msg %}<div class="alert">{{ msg }}</div>{% endif %}
        {% if err %}<div class="warn">{{ err }}</div>{% endif %}

        <div class="grid">
            <div class="stat">
                <h3>የዕለቱ POS & Store ሽያጭ</h3>
                <p>{{ "%.2f"|format(daily_sales_total) }} ETB</p>
            </div>
            <div class="stat">
                <h3>ጠቅላላ IFMIS ገቢ (Income)</h3>
                <p style="color:#4ade80;">{{ "%.2f"|format(total_income) }} ETB</p>
            </div>
            <div class="stat">
                <h3>ጠቅላላ IFMIS ወጪ (Expense)</h3>
                <p style="color:#f87171;">{{ "%.2f"|format(total_expense) }} ETB</p>
            </div>
            <div class="stat">
                <h3>የተጣራ ሚዛን (Net Balance)</h3>
                <p>{{ "%.2f"|format(total_income - total_expense) }} ETB</p>
            </div>
            <div class="stat">
                <h3>የዕቃ ክምችት (Inventory)</h3>
                <p>{{ inventory|length }} <span style="font-size:14px; color:#f87171;">({{ low_stock_count }} Low)</span></p>
            </div>
            <div class="stat">
                <h3>የሆስፒታል ታካሚዎች (Patients)</h3>
                <p style="color:#a78bfa;">{{ patients|length }}</p>
            </div>
        </div>

        <div class="panel">
            <h2>📦 የዕቃ እና መድኃኒት ክምችት ቁጥጥር (Inventory Management)</h2>
            <form method="POST" action="/add_inventory" class="inline">
                <input type="text" name="sku" placeholder="SKU (ለምሳሌ MED-005)" required style="width:140px;">
                <input type="text" name="item_name" placeholder="የእቃው / መድኃኒቱ ስም" required>
                <select name="category">
                    <option>Pharmacy</option>
                    <option>Retail / Shop</option>
                </select>
                <input type="number" step="0.01" name="unit_price" placeholder="የአንዱ ዋጋ (ETB)" required style="width:140px;">
                <input type="number" name="stock_qty" placeholder="ብዛት (Stock)" required style="width:120px;">
                <button type="submit">+ ወደ ክምችት አስገባ</button>
            </form>
            <table>
                <tr><th>SKU</th><th>የእቃ ስም</th><th>ምድብ</th><th>የአንዱ ዋጋ</th><th>ቀሪ ክምችት (Stock)</th><th>ሁኔታ</th></tr>
                {% for item in inventory %}
                <tr>
                    <td>{{ item['sku'] }}</td>
                    <td>{{ item['item_name'] }}</td>
                    <td>{{ item['category'] }}</td>
                    <td>{{ "%.2f"|format(item['unit_price']) }} ETB</td>
                    <td>{{ item['stock_qty'] }}</td>
                    <td>
                        {% if item['stock_qty'] <= 0 %}
                            <span class="low-stock">አልቋል (Out of Stock)</span>
                        {% elif item['stock_qty'] <= 5 %}
                            <span class="low-stock">⚠️ እያለቀ ነው (Low Stock)</span>
                        {% else %}
                            <span class="ok-stock">✅ በቂ ክምችት አለ</span>
                        {% endif %}
                    </td>
                </tr>
                {% endfor %}
            </table>
        </div>

        <div class="panel">
            <h2>
                <span>🛒 ፋርማሲ እና ሱቅ ሽያጭ (POS & Receipt Printing)</span>
                <button type="button" class="print-btn" onclick="window.print()">🖨️ የዕለት ሪፖርት አትም (Print Daily Report)</button>
            </h2>
            <form method="POST" action="/add_sale" class="inline">
                <select name="inventory_id" required>
                    <option value="">-- ከክምችት እቃ ይምረጡ --</option>
                    {% for item in inventory %}
                        {% if item['stock_qty'] > 0 %}
                        <option value="{{ item['id'] }}">{{ item['item_name'] }} ({{ item['unit_price'] }} ETB - ቀሪ: {{ item['stock_qty'] }})</option>
                        {% endif %}
                    {% endfor %}
                </select>
                <input type="number" name="qty" placeholder="ብዛት" value="1" min="1" required style="width:80px;">
                <input type="text" name="customer_name" placeholder="የደንበኛ ስም (Optional)">
                <button type="submit">+ ሽያጭ መዝግብና ከክምችት ቀንስ</button>
            </form>
            <table>
                <tr><th>ደረሰኝ ቁጥር</th><th>ደንበኛ</th><th>እቃ</th><th>ብዛት</th><th>ጠቅላላ ዋጋ</th><th>መንገድ</th><th>ጊዜ</th><th>ደረሰኝ</th></tr>
                {% for s in sales %}
                <tr>
                    <td>{{ s['receipt_no'] }}</td>
                    <td>{{ s['customer_name'] }}</td>
                    <td>{{ s['item_name'] }}</td>
                    <td>{{ s['qty'] }}</td>
                    <td>{{ "%.2f"|format(s['total_price']) }} ETB</td>
                    <td>{{ s['source'] }}</td>
                    <td>{{ s['created_at'] }}</td>
                    <td><a href="/receipt/{{ s['id'] }}" target="_blank" class="rcpt">🖨️ ደረሰኝ</a></td>
                </tr>
                {% endfor %}
            </table>
        </div>

        <div class="panel">
            <h2>
                <span>🏥 የሆስፒታል ታካሚ መመዝገቢያ (Hospital EHR & Queue)</span>
                <a href="/hospital" class="hosp">ሙሉ የሆስፒታል ክፍል ይክፈቱ (/hospital)</a>
            </h2>
            <form method="POST" action="/add_patient" class="inline">
                <input type="text" name="mrn" placeholder="MRN (ለምሳሌ P-101)" required>
                <input type="text" name="full_name" placeholder="የታካሚ ሙሉ ስም" required>
                <input type="number" name="age" placeholder="ዕድሜ" required style="width:80px;">
                <select name="gender"><option>Male</option><option>Female</option></select>
                <select name="department">
                    <option>OPD / General</option>
                    <option>MCH (እናቶችና ህጻናት)</option>
                    <option>Radiology & Lab</option>
                    <option>Emergency</option>
                </select>
                <input type="text" name="diagnosis" placeholder="ምርመራ / ማስታወሻ">
                <button type="submit">+ ታካሚ መዝግብ</button>
            </form>
            <table>
                <tr><th>MRN</th><th>ስም</th><th>ዕድሜ/ጾታ</th><th>ክፍል</th><th>Triage</th><th>ሁኔታ</th></tr>
                {% for p in patients %}
                <tr><td>{{ p['mrn'] }}</td><td>{{ p['full_name'] }}</td><td>{{ p['age'] }} / {{ p['gender'] }}</td><td>{{ p['department'] }}</td><td>{{ p['triage_level'] or 'Standard' }}</td><td>{{ p['status'] }}</td></tr>
                {% endfor %}
            </table>
        </div>

        <div class="panel">
            <h2>💰 የፋይናንስ መዝገብ (IFMIS Ledger)</h2>
            <form method="POST" action="/add_ledger" class="inline">
                <input type="text" name="voucher_no" placeholder="Voucher No" required>
                <input type="text" name="description" placeholder="መግለጫ" required>
                <select name="tx_type"><option>Income (ገቢ)</option><option>Expense (ወጪ)</option></select>
                <input type="number" step="0.01" name="amount" placeholder="መጠን (ETB)" required>
                <button type="submit">+ መዝግብ</button>
            </form>
            <table>
                <tr><th>Voucher</th><th>መግለጫ</th><th>አይነት</th><th>መጠን (ETB)</th><th>ጊዜ</th></tr>
                {% for l in ledger %}
                <tr><td>{{ l['voucher_no'] }}</td><td>{{ l['description'] }}</td><td>{{ l['tx_type'] }}</td><td>{{ "%.2f"|format(l['amount']) }}</td><td>{{ l['created_at'] }}</td></tr>
                {% endfor %}
            </table>
        </div>
    </div>
</body>
</html>
"""

HOSPITAL_HTML = """
<!DOCTYPE html>
<html lang="am">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Tibeb BiniAI v6 - Hospital Management (/hospital)</title>
    <style>
        body { font-family: 'Segoe UI', sans-serif; background: #0b1120; color: #f8fafc; margin: 0; }
        header { background: #1e293b; padding: 15px 25px; display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid #334155; flex-wrap: wrap; gap: 10px; }
        header h1 { margin: 0; font-size: 20px; color: #38bdf8; }
        .container { max-width: 1250px; margin: 25px auto; padding: 0 20px; }
        .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr)); gap: 15px; margin-bottom: 25px; }
        .stat { background: #1e293b; padding: 18px; border-radius: 12px; border: 1px solid #334155; }
        .stat h3 { margin: 0; font-size: 13px; color: #94a3b8; }
        .stat p { margin: 8px 0 0; font-size: 24px; font-weight: bold; color: #38bdf8; }
        .panel { background: #1e293b; padding: 20px; border-radius: 12px; border: 1px solid #334155; margin-bottom: 20px; overflow-x: auto; }
        .panel h2 { margin-top: 0; font-size: 17px; color: #e2e8f0; border-bottom: 1px solid #334155; padding-bottom: 10px; }
        form.inline { display: flex; flex-wrap: wrap; gap: 10px; margin-bottom: 15px; }
        input, select { padding: 10px; border-radius: 6px; border: 1px solid #475569; background: #0f172a; color: #fff; }
        button { padding: 10px 16px; background: #0284c7; color: #fff; border: none; border-radius: 6px; cursor: pointer; font-weight: bold; }
        button:hover { background: #0369a1; }
        .call-btn { background: #16a34a; padding: 6px 12px; font-size: 12px; }
        .crit-btn { background: #d97706; padding: 6px 12px; font-size: 12px; }
        table { width: 100%; border-collapse: collapse; font-size: 14px; }
        th, td { padding: 10px; text-align: left; border-bottom: 1px solid #334155; }
        th { color: #94a3b8; }
        a.nav-link { background: #334155; color: #fff; padding: 8px 14px; border-radius: 6px; text-decoration: none; font-size: 13px; }
        a.tv { background: #7c3aed; color: #fff; padding: 8px 14px; border-radius: 6px; text-decoration: none; font-size: 13px; }
        .urgent { color: #f87171; font-weight: bold; }
        .moderate { color: #fbbf24; font-weight: bold; }
        .standard { color: #4ade80; font-weight: bold; }
        .alert { background: #064e3b; color: #6ee7b7; padding: 12px; border-radius: 8px; margin-bottom: 20px; border: 1px solid #059669; }
        .voice-box { background: #0f172a; border: 1px solid #38bdf8; color: #bae6fd; padding: 12px 16px; border-radius: 8px; margin-bottom: 20px; font-size: 14px; }
    </style>
</head>
<body>
    <header>
        <h1>🏥 Tibeb BiniAI v6 — {{ tenant['name'] }} (/hospital)</h1>
        <div style="display:flex; gap:8px; flex-wrap:wrap;">
            <a href="/dashboard" class="nav-link">ERP Dashboard</a>
            <a href="/tv" target="_blank" class="tv">📺 Smart TV Queue</a>
            <a href="/store" target="_blank" class="nav-link">🛍️ Online Store</a>
        </div>
    </header>
    <div class="container">
        {% if msg %}<div class="alert">{{ msg }}</div>{% endif %}
        {% if voice_phrase %}
        <div class="voice-box" id="voiceAnnouncement">
            🔊 <strong>6-Language Voice Call / Queue Alert:</strong> <span id="voiceText">{{ voice_phrase }}</span>
        </div>
        {% endif %}

        <div class="grid">
            <div class="stat">
                <h3>ጠቅላላ ታካሚዎች</h3>
                <p>{{ patients|length }}</p>
            </div>
            <div class="stat">
                <h3>በወረፋ ላይ (Waiting)</h3>
                <p style="color:#fbbf24;">{{ waiting_count }}</p>
            </div>
            <div class="stat">
                <h3>የሐኪም ትዕዛዝ (Prescriptions)</h3>
                <p style="color:#4ade80;">{{ prescriptions|length }}</p>
            </div>
            <div class="stat">
                <h3>የላብራቶሪ ምርመራ (Lab)</h3>
                <p style="color:#38bdf8;">{{ lab_tests|length }}</p>
            </div>
            <div class="stat">
                <h3>Radiology & MCH</h3>
                <p style="color:#c084fc;">{{ radiology|length + mch_records|length }}</p>
            </div>
        </div>

        <div class="panel">
            <h2>🩺 የታካሚ ምዝገባ፣ AI Triage እና ባለ 6 ቋንቋ ጥሪ (Patient Registration & Triage)</h2>
            <form method="POST" action="/hospital/patients" class="inline">
                <input type="text" name="mrn" placeholder="MRN (ለምሳሌ P-201)" required style="width:120px;">
                <input type="text" name="full_name" placeholder="የታካሚ ሙሉ ስም" required>
                <input type="number" name="age" placeholder="ዕድሜ" required style="width:80px;">
                <select name="gender">
                    <option>Male</option>
                    <option>Female</option>
                </select>
                <select name="department">
                    <option>OPD / General</option>
                    <option>MCH (እናቶችና ህጻናት)</option>
                    <option>Radiology & Lab</option>
                    <option>Emergency</option>
                </select>
                <select name="call_lang">
                    <option>Amharic</option>
                    <option>Afaan Oromo</option>
                    <option>Soomaali</option>
                    <option>Tigrigna</option>
                    <option>Afar</option>
                    <option>English</option>
                </select>
                <input type="text" name="symptoms" placeholder="ምልክቶች / ምርመራ (Symptoms / Diagnosis)" style="min-width:220px;">
                <button type="submit">+ ታካሚ መዝግብ</button>
            </form>
            <table>
                <tr>
                    <th>MRN</th>
                    <th>ስም</th>
                    <th>ዕድሜ/ጾታ</th>
                    <th>ክፍል</th>
                    <th>AI Triage</th>
                    <th>ቋንቋ</th>
                    <th>ሁኔታ</th>
                    <th>ጥሪ / Call</th>
                </tr>
                {% for p in patients %}
                <tr>
                    <td>{{ p['mrn'] }}</td>
                    <td>{{ p['full_name'] }}</td>
                    <td>{{ p['age'] }} / {{ p['gender'] }}</td>
                    <td>{{ p['department'] }}</td>
                    <td>
                        {% set t_lvl = p['triage_level'] or 'Standard' %}
                        {% if 'Urgent' in t_lvl %}
                            <span class="urgent">🚨 {{ t_lvl }}</span>
                        {% elif 'Moderate' in t_lvl %}
                            <span class="moderate">⚠️ {{ t_lvl }}</span>
                        {% else %}
                            <span class="standard">✅ {{ t_lvl }}</span>
                        {% endif %}
                    </td>
                    <td>{{ p['call_lang'] or 'Amharic' }}</td>
                    <td>{{ p['status'] }}</td>
                    <td>
                        <form method="POST" action="/hospital/call/{{ p['id'] }}" style="display:inline;">
                            <button type="submit" class="call-btn">🔊 ጥራ (Call)</button>
                        </form>
                    </td>
                </tr>
                {% endfor %}
            </table>
        </div>

        <div class="panel">
            <h2>💊 የሐኪም ትዕዛዝ (E-Prescription)</h2>
            <form method="POST" action="/hospital/prescriptions" class="inline">
                <input type="text" name="patient_mrn" placeholder="Patient MRN" required style="width:120px;">
                <input type="text" name="patient_name" placeholder="የታካሚ ስም" required>
                <input type="text" name="doctor_name" placeholder="የሐኪም ስም" value="Dr. Biniyam" required style="width:140px;">
                <input type="text" name="medication" placeholder="መድኃኒት (Medication)" required>
                <input type="text" name="dosage" placeholder="መጠን (Dosage, e.g. 500mg 2x/day)" required>
                <input type="text" name="instructions" placeholder="መመሪያ (Instructions)">
                <button type="submit">+ ትዕዛዝ መዝግብ</button>
            </form>
            <table>
                <tr><th>MRN</th><th>ታካሚ</th><th>ሐኪም</th><th>መድኃኒት</th><th>መጠን</th><th>መመሪያ</th><th>ቀን</th></tr>
                {% for rx in prescriptions %}
                <tr>
                    <td>{{ rx['patient_mrn'] }}</td>
                    <td>{{ rx['patient_name'] }}</td>
                    <td>{{ rx['doctor_name'] }}</td>
                    <td>{{ rx['medication'] }}</td>
                    <td>{{ rx['dosage'] }}</td>
                    <td>{{ rx['instructions'] }}</td>
                    <td>{{ rx['created_at'] }}</td>
                </tr>
                {% endfor %}
            </table>
        </div>

        <div class="panel">
            <h2>🧪 የላብራቶሪ ምርመራ (Laboratory Tests)</h2>
            <form method="POST" action="/hospital/lab" class="inline">
                <input type="text" name="patient_mrn" placeholder="Patient MRN" required style="width:120px;">
                <input type="text" name="patient_name" placeholder="የታካሚ ስም" required>
                <input type="text" name="test_type" placeholder="የምርመራ አይነት (e.g. CBC, Malaria RDT)" required>
                <input type="text" name="result" placeholder="ውጤት (Result)" value="Pending">
                <label style="display:inline-flex; align-items:center; gap:5px; font-size:13px;">
                    <input type="checkbox" name="is_critical" value="1"> Critical Alert
                </label>
                <button type="submit">+ ላብራቶሪ መዝግብ</button>
            </form>
            <table>
                <tr><th>MRN</th><th>ታካሚ</th><th>ምርመራ</th><th>ውጤት</th><th>Critical</th><th>ቀን</th></tr>
                {% for lt in lab_tests %}
                <tr>
                    <td>{{ lt['patient_mrn'] }}</td>
                    <td>{{ lt['patient_name'] }}</td>
                    <td>{{ lt['test_type'] }}</td>
                    <td>{{ lt['result'] }}</td>
                    <td>{% if lt['is_critical'] %}<span class="urgent">🚨 CRITICAL</span>{% else %}Normal{% endif %}</td>
                    <td>{{ lt['tested_at'] }}</td>
                </tr>
                {% endfor %}
            </table>
        </div>

        <div class="panel">
            <h2>🩻 ራዲዮሎጂ እና እናቶችና ህጻናት ክፍል (Radiology & MCH Records)</h2>
            <form method="POST" action="/hospital/radiology" class="inline">
                <input type="text" name="patient_mrn" placeholder="Patient MRN" required style="width:120px;">
                <input type="text" name="patient_name" placeholder="የታካሚ ስም" required>
                <input type="text" name="scan_type" placeholder="Scan Type (e.g. Chest X-Ray, Ultrasound)" required>
                <input type="text" name="findings" placeholder="Findings / ሪፖርት" required>
                <button type="submit">+ Radiology መዝግብ</button>
            </form>
            <form method="POST" action="/hospital/mch" class="inline">
                <input type="text" name="mother_child_name" placeholder="የእናት / የህጻን ስም" required>
                <input type="text" name="visit_type" placeholder="Visit Type (ANC / PNC / Vaccination)" required>
                <input type="text" name="next_date" placeholder="ቀጣይ ቀጠሮ (YYYY-MM-DD)">
                <input type="text" name="notes" placeholder="ማስታወሻ">
                <button type="submit">+ MCH መዝግብ</button>
            </form>
            <table>
                <tr><th>ክፍል</th><th>MRN / ስም</th><th>አገልግሎት / Visit</th><th>ውጤት / ቀጠሮ</th><th>ቀን</th></tr>
                {% for r in radiology %}
                <tr>
                    <td>Radiology</td>
                    <td>{{ r['patient_mrn'] }} — {{ r['patient_name'] }}</td>
                    <td>{{ r['scan_type'] }}</td>
                    <td>{{ r['findings'] }}</td>
                    <td>{{ r['created_at'] }}</td>
                </tr>
                {% endfor %}
                {% for m in mch_records %}
                <tr>
                    <td>MCH</td>
                    <td>{{ m['mother_child_name'] }}</td>
                    <td>{{ m['visit_type'] }}</td>
                    <td>Next: {{ m['next_date'] or '-' }} ({{ m['notes'] or '' }})</td>
                    <td>{{ m['created_at'] }}</td>
                </tr>
                {% endfor %}
            </table>
        </div>
    </div>
    <script>
        (function() {
            var el = document.getElementById("voiceText");
            if (el && "speechSynthesis" in window) {
                var utter = new SpeechSynthesisUtterance(el.innerText);
                window.speechSynthesis.cancel();
                window.speechSynthesis.speak(utter);
            }
        })();
    </script>
</body>
</html>
"""

RECEIPT_HTML = """
<!DOCTYPE html>
<html lang="am">
<head>
    <meta charset="UTF-8">
    <title>Receipt - {{ sale['receipt_no'] }}</title>
    <style>
        body { font-family: 'Courier New', monospace; background: #f1f5f9; display: flex; justify-content: center; padding: 30px; }
        .ticket { background: #fff; width: 340px; padding: 25px; border: 1px dashed #334155; box-shadow: 0 4px 15px rgba(0,0,0,0.1); color: #0f172a; }
        h2, p { margin: 4px 0; text-align: center; }
        .line { border-top: 1px dashed #64748b; margin: 12px 0; }
        table { width: 100%; font-size: 13px; border-collapse: collapse; }
        td { padding: 4px 0; }
        .right { text-align: right; }
        .total { font-size: 16px; font-weight: bold; }
        .actions { text-align: center; margin-top: 20px; }
        button { padding: 10px 18px; background: #0284c7; color: #fff; border: none; border-radius: 6px; cursor: pointer; font-weight: bold; }
        @media print {
            body { background: #fff; padding: 0; }
            .ticket { box-shadow: none; border: none; width: 100%; }
            .actions { display: none; }
        }
    </style>
</head>
<body>
    <div class="ticket">
        <h2>{{ tenant['name'] }}</h2>
        <p style="font-size:12px;">BINIAI Enterprise v5.2 Official Receipt</p>
        <div class="line"></div>
        <p style="text-align:left; font-size:12px;"><strong>ደረሰኝ ቁጥር:</strong> {{ sale['receipt_no'] }}</p>
        <p style="text-align:left; font-size:12px;"><strong>ደንበኛ:</strong> {{ sale['customer_name'] }}</p>
        <p style="text-align:left; font-size:12px;"><strong>ቀን/ሰዓት:</strong> {{ sale['created_at'] }}</p>
        <p style="text-align:left; font-size:12px;"><strong>መንገድ:</strong> {{ sale['source'] }}</p>
        <div class="line"></div>
        <table>
            <tr><td><strong>እቃ</strong></td><td class="right"><strong>ብዛት</strong></td><td class="right"><strong>ዋጋ (ETB)</strong></td></tr>
            <tr>
                <td>{{ sale['item_name'] }}</td>
                <td class="right">{{ sale['qty'] }}</td>
                <td class="right">{{ "%.2f"|format(sale['total_price']) }}</td>
            </tr>
        </table>
        <div class="line"></div>
        <table>
            <tr class="total"><td>ጠቅላላ ክፍያ (Total)</td><td class="right">{{ "%.2f"|format(sale['total_price']) }} ETB</td></tr>
        </table>
        <div class="line"></div>
        <p style="font-size:12px;">ስለመጡ እናመሰግናለን! / Thank You!</p>
        <div class="actions">
            <button onclick="window.print()">🖨️ ደረሰኝ አትም (Print)</button>
        </div>
    </div>
</body>
</html>
"""

STORE_HTML = """
<!DOCTYPE html>
<html lang="am">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>BINIAI Online Store (E-Commerce)</title>
    <style>
        body { font-family: 'Segoe UI', sans-serif; background: #0b1120; color: #f8fafc; margin: 0; }
        header { background: #1e293b; padding: 18px 30px; display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid #334155; }
        header h1 { margin: 0; font-size: 22px; color: #38bdf8; }
        .container { max-width: 1100px; margin: 30px auto; padding: 0 20px; }
        .products { display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 20px; }
        .card { background: #1e293b; padding: 20px; border-radius: 12px; border: 1px solid #334155; display: flex; flex-direction: column; justify-content: space-between; }
        .badge { display: inline-block; background: #0f172a; color: #38bdf8; padding: 4px 10px; border-radius: 6px; font-size: 12px; margin-bottom: 10px; }
        .price { font-size: 22px; font-weight: bold; color: #4ade80; margin: 10px 0; }
        input { width: 100%; padding: 10px; margin-bottom: 10px; border-radius: 6px; border: 1px solid #475569; background: #0f172a; color: #fff; box-sizing: border-box; }
        button { width: 100%; padding: 11px; background: #059669; color: #fff; border: none; border-radius: 6px; font-weight: bold; cursor: pointer; }
        button:hover { background: #047857; }
        .msg { background: #064e3b; color: #6ee7b7; padding: 14px; border-radius: 8px; margin-bottom: 20px; text-align: center; }
        a.admin-btn { color: #94a3b8; text-decoration: none; font-size: 13px; border: 1px solid #475569; padding: 6px 12px; border-radius: 6px; }
    </style>
</head>
<body>
    <header>
        <h1>🛍️ {{ tenant['name'] }} — Online Store</h1>
        <div style="display:flex; gap:8px;">
            <a href="/hospital" class="admin-btn">Hospital</a>
            <a href="/dashboard" class="admin-btn">Admin Dashboard</a>
        </div>
    </header>
    <div class="container">
        {% if order_msg %}<div class="msg">{{ order_msg }}</div>{% endif %}
        <div class="products">
            {% for item in items %}
            <div class="card">
                <div>
                    <span class="badge">{{ item['category'] }} | SKU: {{ item['sku'] }}</span>
                    <h3 style="margin:5px 0;">{{ item['item_name'] }}</h3>
                    <div class="price">{{ "%.2f"|format(item['unit_price']) }} ETB</div>
                    <p style="color:#94a3b8; font-size:13px;">ቀሪ ክምችት: {{ item['stock_qty'] }} ፍሬ</p>
                </div>
                {% if item['stock_qty'] > 0 %}
                <form method="POST" action="/store/order">
                    <input type="hidden" name="inventory_id" value="{{ item['id'] }}">
                    <input type="text" name="customer_name" placeholder="ሙሉ ስምዎን ያስገቡ" required>
                    <input type="number" name="qty" value="1" min="1" max="{{ item['stock_qty'] }}" required>
                    <button type="submit">🛒 አሁን ይዘዙ (Order Now)</button>
                </form>
                {% else %}
                <button disabled style="background:#475569; cursor:not-allowed;">አልቋል (Out of Stock)</button>
                {% endif %}
            </div>
            {% endfor %}
        </div>
    </div>
</body>
</html>
"""

TV_HTML = """
<!DOCTYPE html>
<html lang="am">
<head>
    <meta charset="UTF-8">
    <meta http-equiv="refresh" content="15">
    <title>Smart TV Queue Display</title>
    <style>
        body { font-family: 'Segoe UI', sans-serif; background: #020617; color: #fff; text-align: center; padding: 30px; }
        h1 { color: #38bdf8; font-size: 36px; }
        table { width: 85%; margin: 30px auto; border-collapse: collapse; font-size: 22px; background: #0f172a; }
        th, td { padding: 16px; border: 1px solid #1e293b; }
        th { background: #1e293b; color: #38bdf8; }
    </style>
</head>
<body>
    <h1>🏥 Tibeb BiniAI Smart TV Queue Display</h1>
    <table>
        <tr><th>MRN</th><th>የታካሚ ስም</th><th>ክፍል</th><th>Triage</th><th>ሁኔታ</th></tr>
        {% for p in patients %}
        <tr>
            <td>{{ p['mrn'] }}</td>
            <td>{{ p['full_name'] }}</td>
            <td>{{ p['department'] }}</td>
            <td>{{ p['triage_level'] or 'Standard' }}</td>
            <td style="color:#4ade80;">{{ p['status'] }}</td>
        </tr>
        {% endfor %}
    </table>
</body>
</html>
"""


@app.route("/", methods=["GET", "POST"])
def login():
    db_mode = "Neon PostgreSQL (Permanent)" if (DATABASE_URL and psycopg2) else "Local SQLite"
    error = None
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()
        pw_hash = hashlib.sha256(password.encode()).hexdigest()

        db = get_db()
        cur = db.execute("SELECT * FROM users WHERE username = ? AND password = ?", (username, pw_hash))
        user = cur.fetchone()
        db.close()

        if user:
            session["pre_2fa_user"] = user["username"]
            session["tenant_id"] = user["tenant_id"]
            session["otp_code"] = str(random.randint(100000, 999999))
            return redirect("/2fa")
        else:
            error = "የተሳሳተ የተጠቃሚ ስም ወይም የይለፍ ቃል!"
    return render_template_string(LOGIN_HTML, error=error, db_mode=db_mode)


@app.route("/2fa", methods=["GET", "POST"])
def verify_2fa():
    if "pre_2fa_user" not in session:
        return redirect("/")
    error = None
    if request.method == "POST":
        entered = request.form.get("otp", "").strip()
        if entered == session.get("otp_code"):
            session["user"] = session.pop("pre_2fa_user")
            log_action(session["user"], "Logged in with 2FA")
            return redirect("/dashboard")
        else:
            error = "የገባው የ2FA ኮድ ትክክል አይደለም!"
    return render_template_string(OTP_HTML, demo_otp=session.get("otp_code"), error=error)


@app.route("/dashboard")
def dashboard():
    if "user" not in session:
        return redirect("/")
    tenant_id = session.get("tenant_id", 1)
    db = get_db()
    t_cur = db.execute("SELECT * FROM tenants WHERE id = ?", (tenant_id,))
    tenant = t_cur.fetchone() or {"name": "Biniyam Unified Enterprise HQ"}
    patients = db.execute("SELECT * FROM patients ORDER BY id DESC LIMIT 20").fetchall()
    inventory = db.execute("SELECT * FROM inventory ORDER BY id DESC").fetchall()
    sales = db.execute("SELECT * FROM pos_sales ORDER BY id DESC LIMIT 30").fetchall()
    ledger = db.execute("SELECT * FROM ifmis_ledger ORDER BY id DESC LIMIT 30").fetchall()

    today_prefix = datetime.now().strftime("%Y-%m-%d")
    daily_sales_total = sum(s["total_price"] for s in sales if str(s["created_at"]).startswith(today_prefix))
    total_income = sum(l["amount"] for l in ledger if "Income" in str(l["tx_type"]))
    total_expense = sum(l["amount"] for l in ledger if "Expense" in str(l["tx_type"]))
    low_stock_count = sum(1 for i in inventory if i["stock_qty"] <= 5)

    db.close()
    msg = session.pop("flash_msg", None)
    err = session.pop("flash_err", None)
    return render_template_string(
        DASHBOARD_HTML,
        tenant=tenant,
        patients=patients,
        inventory=inventory,
        sales=sales,
        ledger=ledger,
        daily_sales_total=daily_sales_total,
        total_income=total_income,
        total_expense=total_expense,
        low_stock_count=low_stock_count,
        msg=msg,
        err=err
    )


@app.route("/hospital")
def hospital_home():
    tenant_id = session.get("tenant_id", 1)
    db = get_db()
    tenant = db.execute("SELECT * FROM tenants WHERE id = ?", (tenant_id,)).fetchone() or {"name": "Tibeb BiniAI v6 Hospital"}
    patients = db.execute("SELECT * FROM patients ORDER BY id DESC LIMIT 30").fetchall()
    prescriptions = db.execute("SELECT * FROM prescriptions ORDER BY id DESC LIMIT 30").fetchall()
    lab_tests = db.execute("SELECT * FROM lab_tests ORDER BY id DESC LIMIT 30").fetchall()
    radiology = db.execute("SELECT * FROM radiology_scans ORDER BY id DESC LIMIT 20").fetchall()
    mch_records = db.execute("SELECT * FROM mch_records ORDER BY id DESC LIMIT 20").fetchall()
    db.close()

    waiting_count = sum(1 for p in patients if str(p["status"]).lower() in ("waiting", "called"))
    msg = session.pop("hosp_msg", None)
    voice_phrase = session.pop("voice_phrase", None)
    return render_template_string(
        HOSPITAL_HTML,
        tenant=tenant,
        patients=patients,
        prescriptions=prescriptions,
        lab_tests=lab_tests,
        radiology=radiology,
        mch_records=mch_records,
        waiting_count=waiting_count,
        msg=msg,
        voice_phrase=voice_phrase
    )


@app.route("/hospital/patients", methods=["POST"])
def hospital_add_patient():
    try:
        age = int(request.form.get("age", 0))
    except ValueError:
        age = 0
    symptoms = request.form.get("symptoms", "").strip()
    triage_level, advice = compute_triage_advice(symptoms, age=age)
    call_lang = request.form.get("call_lang", "Amharic")
    full_name = request.form.get("full_name", "").strip()
    department = request.form.get("department", "OPD / General")
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")

    db = get_db()
    db.execute(
        """INSERT INTO patients
           (tenant_id, mrn, full_name, age, gender, department, diagnosis, triage_level, call_lang, status, created_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            session.get("tenant_id", 1),
            request.form.get("mrn", "").strip(),
            full_name,
            age,
            request.form.get("gender", "Male"),
            department,
            symptoms,
            triage_level,
            call_lang,
            "Waiting",
            now_str
        )
    )
    db.commit()
    db.close()
    session["hosp_msg"] = f"ታካሚ '{full_name}' ተመዝግቧል (AI Triage: {triage_level}) — {advice}"
    log_action(session.get("user", "hospital_desk"), f"Registered patient {full_name} ({triage_level})")
    return redirect("/hospital")


@app.route("/hospital/call/<int:patient_id>", methods=["POST"])
def hospital_call_patient(patient_id):
    db = get_db()
    patient = db.execute("SELECT * FROM patients WHERE id = ?", (patient_id,)).fetchone()
    if patient:
        lang = patient["call_lang"] or "Amharic"
        phrase = get_voice_call_phrase(patient["full_name"], patient["department"], lang)
        db.execute("UPDATE patients SET status = ? WHERE id = ?", ("Called", patient_id))
        db.commit()
        session["voice_phrase"] = phrase
        session["hosp_msg"] = f"🔊 ጥሪ ተላልፏል: {patient['full_name']} -> {patient['department']} ({lang})"
        log_action(session.get("user", "hospital_desk"), f"Called patient {patient['full_name']} in {lang}")
    db.close()
    return redirect("/hospital")


@app.route("/hospital/prescriptions", methods=["POST"])
def hospital_add_prescription():
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
    patient_name = request.form.get("patient_name", "").strip()
    medication = request.form.get("medication", "").strip()
    db = get_db()
    db.execute(
        """INSERT INTO prescriptions
           (tenant_id, patient_mrn, patient_name, doctor_name, medication, dosage, instructions, created_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            session.get("tenant_id", 1),
            request.form.get("patient_mrn", "").strip(),
            patient_name,
            request.form.get("doctor_name", "Dr. Biniyam").strip(),
            medication,
            request.form.get("dosage", "").strip(),
            request.form.get("instructions", "").strip(),
            now_str
        )
    )
    db.commit()
    db.close()
    session["hosp_msg"] = f"የሐኪም ትዕዛዝ '{medication}' ለ '{patient_name}' ተመዝግቧል።"
    log_action(session.get("user", "doctor"), f"Prescription {medication} for {patient_name}")
    return redirect("/hospital")


@app.route("/hospital/lab", methods=["POST"])
def hospital_add_lab():
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
    patient_name = request.form.get("patient_name", "").strip()
    test_type = request.form.get("test_type", "").strip()
    is_critical = 1 if request.form.get("is_critical") else 0
    db = get_db()
    db.execute(
        """INSERT INTO lab_tests
           (tenant_id, patient_mrn, patient_name, test_type, result, is_critical, tested_at)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (
            session.get("tenant_id", 1),
            request.form.get("patient_mrn", "").strip(),
            patient_name,
            test_type,
            request.form.get("result", "Pending").strip(),
            is_critical,
            now_str
        )
    )
    db.commit()
    db.close()
    session["hosp_msg"] = f"የላብራቶሪ ምርመራ '{test_type}' ለ '{patient_name}' ተመዝግቧል።"
    log_action(session.get("user", "lab"), f"Lab test {test_type} for {patient_name}")
    return redirect("/hospital")


@app.route("/hospital/radiology", methods=["POST"])
def hospital_add_radiology():
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
    patient_name = request.form.get("patient_name", "").strip()
    scan_type = request.form.get("scan_type", "").strip()
    db = get_db()
    db.execute(
        """INSERT INTO radiology_scans
           (tenant_id, patient_mrn, patient_name, scan_type, findings, created_at)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (
            session.get("tenant_id", 1),
            request.form.get("patient_mrn", "").strip(),
            patient_name,
            scan_type,
            request.form.get("findings", "").strip(),
            now_str
        )
    )
    db.commit()
    db.close()
    session["hosp_msg"] = f"የራዲዮሎጂ ሪፖርት '{scan_type}' ለ '{patient_name}' ተመዝግቧል።"
    return redirect("/hospital")


@app.route("/hospital/mch", methods=["POST"])
def hospital_add_mch():
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
    mc_name = request.form.get("mother_child_name", "").strip()
    visit_type = request.form.get("visit_type", "").strip()
    db = get_db()
    db.execute(
        """INSERT INTO mch_records
           (tenant_id, mother_child_name, visit_type, next_date, notes, created_at)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (
            session.get("tenant_id", 1),
            mc_name,
            visit_type,
            request.form.get("next_date", "").strip(),
            request.form.get("notes", "").strip(),
            now_str
        )
    )
    db.commit()
    db.close()
    session["hosp_msg"] = f"የ MCH መዝገብ '{visit_type}' ለ '{mc_name}' ተመዝግቧል።"
    return redirect("/hospital")


@app.route("/add_inventory", methods=["POST"])
def add_inventory():
    if "user" not in session:
        return redirect("/")
    try:
        unit_price = float(request.form.get("unit_price", 0))
        stock_qty = int(request.form.get("stock_qty", 0))
    except ValueError:
        session["flash_err"] = "የዋጋ ወይም የብዛት ግብዓት ትክክል አይደለም።"
        return redirect("/dashboard")

    db = get_db()
    db.execute(
        "INSERT INTO inventory (tenant_id, sku, item_name, category, unit_price, stock_qty, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (
            session.get("tenant_id", 1),
            request.form.get("sku", "").strip(),
            request.form.get("item_name", "").strip(),
            request.form.get("category"),
            unit_price,
            stock_qty,
            datetime.now().strftime("%Y-%m-%d %H:%M")
        )
    )
    db.commit()
    db.close()
    session["flash_msg"] = f"'{request.form.get('item_name')}' ወደ ክምችት ገብቷል።"
    log_action(session["user"], f"Added inventory {request.form.get('item_name')}")
    return redirect("/dashboard")


@app.route("/add_sale", methods=["POST"])
def add_sale():
    if "user" not in session:
        return redirect("/")
    try:
        inv_id = int(request.form.get("inventory_id"))
        qty = int(request.form.get("qty", 1))
    except (TypeError, ValueError):
        session["flash_err"] = "የእቃ ምርጫ ወይም ብዛት ትክክል አይደለም።"
        return redirect("/dashboard")

    if qty <= 0:
        session["flash_err"] = "ብዛት ከ 0 በላይ መሆን አለበት።"
        return redirect("/dashboard")

    customer_name = request.form.get("customer_name", "").strip() or "Walk-in Customer"

    db = get_db()
    item = db.execute("SELECT * FROM inventory WHERE id = ?", (inv_id,)).fetchone()
    if not item or item["stock_qty"] < qty:
        db.close()
        session["flash_err"] = "በቂ ክምችት የለም! እባክዎ የእቃውን ብዛት ያረጋግጡ።"
        return redirect("/dashboard")

    total_price = item["unit_price"] * qty
    receipt_no = f"RCP-{random.randint(10000, 99999)}"
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")

    updated = db.execute(
        "UPDATE inventory SET stock_qty = stock_qty - ?, updated_at = ? WHERE id = ? AND stock_qty >= ?",
        (qty, now_str, inv_id, qty)
    )
    if updated.rowcount == 0:
        db.rollback()
        db.close()
        session["flash_err"] = "በቂ ክምችት የለም! እባክዎ የእቃውን ብዛት ያረጋግጡ።"
        return redirect("/dashboard")

    db.execute(
        "INSERT INTO pos_sales (tenant_id, receipt_no, customer_name, item_name, category, qty, total_price, source, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (session.get("tenant_id", 1), receipt_no, customer_name, item["item_name"], item["category"], qty, total_price, "POS", now_str)
    )
    db.execute(
        "INSERT INTO ifmis_ledger (tenant_id, voucher_no, description, tx_type, amount, created_at) VALUES (?, ?, ?, ?, ?, ?)",
        (session.get("tenant_id", 1), receipt_no, f"POS Sale: {item['item_name']} x{qty}", "Income (ገቢ)", total_price, now_str)
    )
    db.commit()
    db.close()
    session["flash_msg"] = f"ሽያጩ ተመዝግቧል ({receipt_no})! ከክምችት {qty} ቀንሷል።"
    log_action(session["user"], f"POS Sale {receipt_no}")
    return redirect("/dashboard")


@app.route("/receipt/<int:sale_id>")
def print_receipt(sale_id):
    db = get_db()
    sale = db.execute("SELECT * FROM pos_sales WHERE id = ?", (sale_id,)).fetchone()
    tenant = db.execute("SELECT * FROM tenants WHERE id = 1").fetchone() or {"name": "Biniyam Unified Enterprise HQ"}
    db.close()
    if not sale:
        return "Receipt not found", 404
    return render_template_string(RECEIPT_HTML, sale=sale, tenant=tenant)


@app.route("/store")
def online_store():
    db = get_db()
    items = db.execute("SELECT * FROM inventory ORDER BY id DESC").fetchall()
    tenant = db.execute("SELECT * FROM tenants WHERE id = 1").fetchone() or {"name": "Biniyam Unified Enterprise HQ"}
    db.close()
    order_msg = session.pop("store_msg", None)
    return render_template_string(STORE_HTML, items=items, tenant=tenant, order_msg=order_msg)


@app.route("/store/order", methods=["POST"])
def store_order():
    try:
        inv_id = int(request.form.get("inventory_id"))
        qty = int(request.form.get("qty", 1))
    except (TypeError, ValueError):
        session["store_msg"] = "⚠️ ትዕዛዝ ማስገባት አልተቻለም፤ የገባው ብዛት ትክክል አይደለም።"
        return redirect("/store")

    if qty <= 0:
        session["store_msg"] = "⚠️ ብዛት ከ 0 በላይ መሆን አለበት።"
        return redirect("/store")

    customer_name = request.form.get("customer_name", "").strip() or "Online Customer"

    db = get_db()
    item = db.execute("SELECT * FROM inventory WHERE id = ?", (inv_id,)).fetchone()
    if item and item["stock_qty"] >= qty:
        total_price = item["unit_price"] * qty
        receipt_no = f"WEB-{random.randint(10000, 99999)}"
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M")

        updated = db.execute(
            "UPDATE inventory SET stock_qty = stock_qty - ?, updated_at = ? WHERE id = ? AND stock_qty >= ?",
            (qty, now_str, inv_id, qty)
        )
        if updated.rowcount > 0:
            db.execute(
                "INSERT INTO pos_sales (tenant_id, receipt_no, customer_name, item_name, category, qty, total_price, source, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (1, receipt_no, customer_name, item["item_name"], item["category"], qty, total_price, "Online Store", now_str)
            )
            db.execute(
                "INSERT INTO ifmis_ledger (tenant_id, voucher_no, description, tx_type, amount, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                (1, receipt_no, f"Online Order: {item['item_name']} x{qty} ({customer_name})", "Income (ገቢ)", total_price, now_str)
            )
            db.commit()
            session["store_msg"] = f"✅ ትዕዛዝዎ በተሳካ ሁኔታ ተመዝግቧል! የትዕዛዝ ቁጥር: {receipt_no} | ጠቅላላ: {total_price:.2f} ETB"
        else:
            db.rollback()
            session["store_msg"] = "⚠️ ይቅርታ፣ የጠየቁት ብዛት በክምችት ውስጥ የለም።"
    else:
        session["store_msg"] = "⚠️ ይቅርታ፣ የጠየቁት ብዛት በክምችት ውስጥ የለም።"
    db.close()
    return redirect("/store")


@app.route("/add_patient", methods=["POST"])
def add_patient():
    if "user" not in session:
        return redirect("/")
    try:
        age = int(request.form.get("age", 0))
    except ValueError:
        age = 0
    symptoms = request.form.get("diagnosis", "")
    triage_level, _ = compute_triage_advice(symptoms, age=age)

    db = get_db()
    db.execute(
        """INSERT INTO patients
           (tenant_id, mrn, full_name, age, gender, department, diagnosis, triage_level, call_lang, status, created_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            session.get("tenant_id", 1),
            request.form.get("mrn"),
            request.form.get("full_name"),
            age,
            request.form.get("gender"),
            request.form.get("department"),
            symptoms,
            triage_level,
            "Amharic",
            "Waiting",
            datetime.now().strftime("%Y-%m-%d %H:%M")
        )
    )
    db.commit()
    db.close()
    log_action(session["user"], f"Added patient {request.form.get('full_name')}")
    return redirect("/dashboard")


@app.route("/add_ledger", methods=["POST"])
def add_ledger():
    if "user" not in session:
        return redirect("/")
    try:
        amount = float(request.form.get("amount", 0))
    except ValueError:
        session["flash_err"] = "የመጠን ግብዓት ትክክል አይደለም።"
        return redirect("/dashboard")

    db = get_db()
    db.execute(
        "INSERT INTO ifmis_ledger (tenant_id, voucher_no, description, tx_type, amount, created_at) VALUES (?, ?, ?, ?, ?, ?)",
        (
            session.get("tenant_id", 1),
            request.form.get("voucher_no"),
            request.form.get("description"),
            request.form.get("tx_type"),
            amount,
            datetime.now().strftime("%Y-%m-%d %H:%M")
        )
    )
    db.commit()
    db.close()
    log_action(session["user"], f"Added IFMIS voucher {request.form.get('voucher_no')}")
    return redirect("/dashboard")


@app.route("/tv")
def tv_display():
    db = get_db()
    patients = db.execute("SELECT * FROM patients ORDER BY id DESC LIMIT 10").fetchall()
    db.close()
    return render_template_string(TV_HTML, patients=patients)


@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=True)
