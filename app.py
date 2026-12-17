import os
import sqlite3
import hashlib
import random
import csv
import io
from datetime import datetime
from flask import Flask, render_template_string, request, redirect, session, jsonify
from tibeb_addons import tibeb_ai_bp, tibeb_reminder_bp, tts_bp

try:
    import psycopg2
    from psycopg2.extras import DictCursor
except ImportError:
    psycopg2 = None

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "biniai_enterprise_v60_super_secret_2026")

DATABASE_URL = os.environ.get("DATABASE_URL")
DB_NAME = "biniyam_enterprise_v60.db"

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

    def close(self):
        self.conn.close()

def get_db():
    if DATABASE_URL and psycopg2:
        url = DATABASE_URL
        if url.startswith("postgres://"):
            url = url.replace("postgres://", "postgresql://", 1)
        conn = psycopg2.connect(url)
        return DBWrapper(conn, is_pg=True)
    else:
        conn = sqlite3.connect(DB_NAME)
        conn.row_factory = sqlite3.Row
        return DBWrapper(conn, is_pg=False)

def log_action(username, action, tenant_id=1):
    try:
        db = get_db()
        db.execute(
            "INSERT INTO audit_logs (tenant_id, username, action, timestamp) VALUES (?, ?, ?, ?)",
            (tenant_id, username, action, datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
        )
        db.commit()
        db.close()
    except Exception:
        pass

def init_db():
    db = get_db()
    db.execute("""
        CREATE TABLE IF NOT EXISTS tenants (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            org_type TEXT DEFAULT 'Enterprise',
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
            status TEXT DEFAULT 'Waiting',
            created_at TEXT
        )
    """)
    db.execute("""
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tenant_id INTEGER DEFAULT 1,
            name TEXT NOT NULL,
            category TEXT DEFAULT 'General',
            price REAL NOT NULL,
            stock INTEGER DEFAULT 10,
            created_at TEXT
        )
    """)
    db.execute("""
        CREATE TABLE IF NOT EXISTS pos_sales (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tenant_id INTEGER DEFAULT 1,
            item_name TEXT,
            category TEXT,
            qty INTEGER,
            total_price REAL,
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
            auth_status TEXT DEFAULT 'Approved',
            created_at TEXT
        )
    """)
    db.execute("""
        CREATE TABLE IF NOT EXISTS bank_reconciliation (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tenant_id INTEGER DEFAULT 1,
            bank_name TEXT,
            ft_reference TEXT UNIQUE,
            account_no TEXT,
            amount REAL,
            tx_direction TEXT,
            signatory_status TEXT DEFAULT 'Authorized',
            reconciled_status TEXT DEFAULT 'Unmatched',
            matched_voucher TEXT,
            created_at TEXT
        )
    """)
    db.execute("""
        CREATE TABLE IF NOT EXISTS audit_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tenant_id INTEGER DEFAULT 1,
            username TEXT,
            action TEXT,
            timestamp TEXT
        )
    """)
    db.execute("""
        CREATE TABLE IF NOT EXISTS ai_lab_orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tenant_id INTEGER DEFAULT 1,
            mrn TEXT,
            patient_name TEXT,
            specialty TEXT,
            lab_category TEXT,
            test_name TEXT,
            result_val TEXT,
            ref_range TEXT,
            ai_flag TEXT,
            created_at TEXT
        )
    """)
    db.execute("""
        CREATE TABLE IF NOT EXISTS ai_med_reminders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tenant_id INTEGER DEFAULT 1,
            mrn TEXT,
            patient_name TEXT,
            phone TEXT,
            doctor_name TEXT,
            med_name TEXT,
            schedule TEXT,
            duration_days INTEGER DEFAULT 7,
            patient_msg TEXT,
            doctor_msg TEXT,
            status TEXT DEFAULT 'Active (Sent)',
            created_at TEXT
        )
    """)
    db.execute("""
        CREATE TABLE IF NOT EXISTS ai_appointments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tenant_id INTEGER DEFAULT 1,
            mrn TEXT,
            patient_name TEXT,
            phone TEXT,
            doctor_name TEXT,
            department TEXT,
            appt_date TEXT,
            appt_time TEXT,
            patient_msg TEXT,
            doctor_msg TEXT,
            status TEXT DEFAULT 'Scheduled (Notified)',
            created_at TEXT
        )
    """)

    cur = db.execute("SELECT id FROM tenants WHERE id = 1")
    if not cur.fetchone():
        db.execute(
            "INSERT INTO tenants (name, org_type, plan, status, created_at) VALUES (?, ?, ?, ?, ?)",
            ("Biniyam Unified Enterprise HQ", "Unified Cloud", "Enterprise Unlimited", "Active", datetime.now().strftime("%Y-%m-%d %H:%M"))
        )

    cur = db.execute("SELECT id FROM users WHERE username = ?", ("admin",))
    if not cur.fetchone():
        pw_hash = hashlib.sha256("admin123".encode()).hexdigest()
        db.execute(
            "INSERT INTO users (tenant_id, username, password, role, full_name) VALUES (?, ?, ?, ?, ?)",
            (1, "admin", pw_hash, "SuperAdmin", "Biniyam Tachbele Bekele")
        )

    cur = db.execute("SELECT id FROM products LIMIT 1")
    if not cur.fetchone():
        now = datetime.now().strftime("%Y-%m-%d %H:%M")
        db.execute("INSERT INTO products (tenant_id, name, category, price, stock, created_at) VALUES (?,?,?,?,?,?)", (1, "Amoxicillin 500mg", "Pharmacy", 180.0, 50, now))
        db.execute("INSERT INTO products (tenant_id, name, category, price, stock, created_at) VALUES (?,?,?,?,?,?)", (1, "Digital Blood Pressure Monitor", "Medical Device", 2400.0, 15, now))

    db.commit()
    db.close()

init_db()

app.register_blueprint(tibeb_ai_bp)
app.register_blueprint(tibeb_reminder_bp)
app.register_blueprint(tts_bp)

LOGIN_HTML = """
<!DOCTYPE html>
<html lang="am">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>BINIAI Enterprise v6.0 - Login</title>
    <style>
        body { font-family: 'Segoe UI', sans-serif; background: #0b1120; color: #f8fafc; display: flex; justify-content: center; align-items: center; height: 100vh; margin: 0; }
        .card { background: #1e293b; padding: 35px; border-radius: 14px; width: 360px; box-shadow: 0 10px 30px rgba(0,0,0,0.5); border: 1px solid #334155; }
        h2 { margin: 0 0 8px; color: #38bdf8; text-align: center; }
        p.sub { text-align: center; color: #94a3b8; font-size: 13px; margin-bottom: 24px; }
        input { width: 100%; padding: 12px; margin-bottom: 15px; border-radius: 8px; border: 1px solid #475569; background: #0f172a; color: #fff; box-sizing: border-box; }
        button { width: 100%; padding: 12px; background: #0284c7; color: #fff; border: none; border-radius: 8px; font-weight: bold; cursor: pointer; font-size: 15px; }
        .err { background: #7f1d1d; color: #fecaca; padding: 10px; border-radius: 8px; margin-bottom: 15px; font-size: 13px; text-align: center; }
        .badge { display: inline-block; background: #064e3b; color: #6ee7b7; padding: 3px 8px; border-radius: 6px; font-size: 11px; margin-top: 12px; }
        .store-link { display: block; text-align: center; margin-top: 15px; color: #38bdf8; font-size: 13px; text-decoration: none; }
    </style>
</head>
<body>
    <div class="card">
        <h2>BINIAI Enterprise v6.0</h2>
        <p class="sub">Unified Cloud ERP, AI Hospital & Cash Reconciliation</p>
        {% if error %}<div class="err">{{ error }}</div>{% endif %}
        <form method="POST">
            <input type="text" name="username" placeholder="Username (admin)" required>
            <input type="password" name="password" placeholder="Password" required>
            <button type="submit">ግባ (Next -> 2FA)</button>
        </form>
        <div style="text-align:center;"><span class="badge">DB: {{ db_mode }}</span></div>
        <a href="/store" class="store-link">🛒 ወደ ኦንላይን ሱቅ ይሂዱ (Public Store)</a>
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
    <title>BINIAI Enterprise v6.0 - Command Center</title>
    <style>
        body { font-family: 'Segoe UI', sans-serif; background: #0b1120; color: #f8fafc; margin: 0; }
        header { background: #1e293b; padding: 15px 25px; display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; border-bottom: 1px solid #334155; gap: 10px; }
        header h1 { margin: 0; font-size: 19px; color: #38bdf8; }
        .nav-btns a { color: #fff; padding: 8px 12px; border-radius: 6px; text-decoration: none; font-size: 12px; font-weight: bold; margin-left: 6px; display: inline-block; margin-bottom: 4px; }
        .container { max-width: 1240px; margin: 25px auto; padding: 0 20px; }
        .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 15px; margin-bottom: 25px; }
        .stat { background: #1e293b; padding: 20px; border-radius: 12px; border: 1px solid #334155; }
        .stat h3 { margin: 0; font-size: 13px; color: #94a3b8; }
        .stat p { margin: 8px 0 0; font-size: 24px; font-weight: bold; color: #38bdf8; }
        .panel { background: #1e293b; padding: 20px; border-radius: 12px; border: 1px solid #334155; margin-bottom: 20px; }
        .panel h2 { margin-top: 0; font-size: 17px; color: #e2e8f0; border-bottom: 1px solid #334155; padding-bottom: 10px; }
        form.inline { display: flex; flex-wrap: wrap; gap: 10px; margin-bottom: 15px; }
        input, select { padding: 10px; border-radius: 6px; border: 1px solid #475569; background: #0f172a; color: #fff; }
        button { padding: 10px 18px; background: #0284c7; color: #fff; border: none; border-radius: 6px; cursor: pointer; font-weight: bold; }
        table { width: 100%; border-collapse: collapse; font-size: 14px; }
        th, td { padding: 10px; text-align: left; border-bottom: 1px solid #334155; }
        th { color: #94a3b8; }
    </style>
</head>
<body>
    <header>
        <h1>BINIAI Enterprise v6.0 — {{ tenant['name'] }}</h1>
        <div class="nav-btns">
            <a href="/ai_hospital" style="background:#0284c7;">🔬 AI Lab & 7-Lang</a>
            <a href="/ai_reminders" style="background:#059669;">💊 AI Reminders</a>
            <a href="/store" target="_blank" style="background:#2563eb;">🛒 E-Commerce</a>
            <a href="/reconciliation_report" target="_blank" style="background:#d97706;">🖨️ Audit Report</a>
            <a href="/tv" target="_blank" style="background:#7c3aed;">📺 Smart TV</a>
            <a href="/logout" style="background:#dc2626;">ውጣ</a>
        </div>
    </header>
    <div class="container">
        <div class="grid">
            <div class="stat"><h3>ጠቅላላ ታካሚዎች (EHR)</h3><p>{{ patients|length }}</p></div>
            <div class="stat"><h3>የPOS ሽያጭ ብዛት</h3><p>{{ sales|length }}</p></div>
            <div class="stat">
                <h3>የባንክ vs የመዝገብ ሚዛን</h3>
                <p style="font-size:18px;color:#38bdf8;">ባንክ: {{ "%.2f"|format(bank_balance) }} ETB</p>
                <span style="font-size:12px;color:{{ '#4ade80' if variance == 0 else '#fbbf24' }};">
                    ልዩነት (Variance): {{ "%.2f"|format(variance) }} ETB
                </span>
            </div>
            <div class="stat"><h3>የዳታቤዝ ሁኔታ</h3><p style="font-size:17px;color:#4ade80;">{{ db_mode }}</p></div>
        </div>

        {% if role == 'SuperAdmin' %}
        <div class="panel">
            <h2>🏢 አዲስ ሱቅ / ድርጅት መመዝገቢያ (Register New Shop / Tenant)</h2>
            <form method="POST" action="/create_tenant" class="inline">
                <input type="text" name="name" placeholder="የሱቁ ወይም የድርጅቱ ስም" required>
                <select name="org_type">
                    <option value="Retail / Shop">ሱቅ (Retail / Shop)</option>
                    <option value="Pharmacy">ፋርማሲ (Pharmacy)</option>
                    <option value="Hospital">ሆስፒታል (Hospital)</option>
                </select>
                <input type="text" name="username" placeholder="የአስተዳዳሪ Username" required>
                <input type="password" name="password" placeholder="የይለፍ ቃል (Password)" required>
                <button type="submit" style="background:#16a34a;">+ አዲስ ሱቅ መዝግብ</button>
            </form>
            <table>
                <tr><th>መለያ (ID)</th><th>የሱቅ / ድርጅት ስም</th><th>ዓይነት</th><th>ሁኔታ</th></tr>
                {% for t in all_tenants %}
                <tr><td>{{ t['id'] }}</td><td>{{ t['name'] }}</td><td>{{ t['org_type'] }}</td><td>{{ t['status'] }}</td></tr>
                {% endfor %}
            </table>
        </div>
        {% endif %}

        <div class="panel">
            <h2>🏥 የሆስፒታል ታካሚ መመዝገቢያ (Hospital EHR & Queue)</h2>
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
                <tr><th>MRN</th><th>ስም</th><th>ዕድሜ/ጾታ</th><th>ክፍል</th><th>ሁኔታ</th></tr>
                {% for p in patients %}
                <tr><td>{{ p['mrn'] }}</td><td>{{ p['full_name'] }}</td><td>{{ p['age'] }} / {{ p['gender'] }}</td><td>{{ p['department'] }}</td><td>{{ p['status'] }}</td></tr>
                {% endfor %}
            </table>
        </div>

        <div class="panel">
            <h2>📦 የዕቃዎች እና የመድኃኒት ክምችት (Inventory & E-Commerce Stock)</h2>
            <form method="POST" action="/add_product" class="inline">
                <input type="text" name="name" placeholder="የእቃው / መድኃኒቱ ስም" required>
                <select name="category"><option>Pharmacy</option><option>Medical Device</option><option>Retail / Shop</option></select>
                <input type="number" step="0.01" name="price" placeholder="የአንዱ ዋጋ (ETB)" required>
                <input type="number" name="stock" placeholder="የክምችት ብዛት" value="20" required style="width:110px;">
                <button type="submit" style="background:#059669;">+ ወደ ክምችት ጨምር</button>
            </form>
            <table>
                <tr><th>እቃ</th><th>ምድብ</th><th>ዋጋ (ETB)</th><th>የቀረ ክምችት</th></tr>
                {% for pr in products %}
                <tr><td>{{ pr['name'] }}</td><td>{{ pr['category'] }}</td><td>{{ "%.2f"|format(pr['price']) }}</td><td><strong>{{ pr['stock'] }}</strong></td></tr>
                {% endfor %}
            </table>
        </div>

        <div class="panel">
            <h2>🛒 ፋርማሲ እና ሱቅ ሽያጭ (Pharmacy & Shop POS -> Auto IFMIS)</h2>
            <form method="POST" action="/add_sale" class="inline">
                <input type="text" name="item_name" placeholder="የእቃው / መድኃኒቱ ስም" required>
                <select name="category"><option>Pharmacy</option><option>Retail / Shop</option></select>
                <input type="number" name="qty" placeholder="ብዛት" value="1" required style="width:80px;">
                <input type="number" step="0.01" name="total_price" placeholder="ጠቅላላ ዋጋ (ETB)" required>
                <button type="submit">+ ሽያጭ መዝግብ</button>
            </form>
            <table>
                <tr><th>እቃ</th><th>ምድብ</th><th>ብዛት</th><th>ዋጋ (ETB)</th><th>ጊዜ</th></tr>
                {% for s in sales %}
                <tr><td>{{ s['item_name'] }}</td><td>{{ s['category'] }}</td><td>{{ s['qty'] }}</td><td>{{ "%.2f"|format(s['total_price']) }}</td><td>{{ s['created_at'] }}</td></tr>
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

        <div class="panel">
            <h2>🏦 የኢንተርኔት ባንኪንግ ካሽ ማናጅመንት እና ኦንላይን ባንክ ሪኮንስሌሽን (Bank Reconciliation)</h2>
            <form method="POST" action="/reconcile_bank" class="inline">
                <select name="bank_name">
                    <option value="CBE (ንግድ ባንክ)">CBE (የኢትዮጵያ ንግድ ባንክ)</option>
                    <option value="Telebirr">Telebirr (ቴሌብር)</option>
                    <option value="Awash Bank">Awash Bank (አዋሽ ባንክ)</option>
                    <option value="Bank of Abyssinia">Bank of Abyssinia (አቢሲኒያ ባንክ)</option>
                </select>
                <input type="text" name="ft_reference" placeholder="FT Reference (ለምሳሌ FT/26350/7DBBZ)" required>
                <input type="text" name="account_no" placeholder="የባንክ ሂሳብ ቁጥር (Account No)" required>
                <input type="number" step="0.01" name="amount" placeholder="የገንዘብ መጠን (ETB)" required>
                <select name="tx_direction">
                    <option value="Credit (ገቢ)">Credit (ወደ ባንክ የገባ)</option>
                    <option value="Debit (ወጪ)">Debit (ከባንክ የወጣ)</option>
                </select>
                <select name="signatory_status">
                    <option value="Authorized">Authorized (የጸደቀ)</option>
                    <option value="Minimum Signatory Pending">Minimum Signatory Pending (ፊርማ የሚጠብቅ)</option>
                </select>
                <button type="submit" style="background:#059669;">🔄 አስታርቅና መዝግብ</button>
            </form>

            <form method="POST" action="/upload_bank_csv" enctype="multipart/form-data" class="inline" style="background:#0f172a;padding:12px;border-radius:8px;border:1px dashed #334155;">
                <span style="font-size:13px;color:#94a3b8;align-self:center;">📂 የባንክ መግለጫ (CSV Statement) በጅምላ አስታርቅ፦</span>
                <select name="bank_name">
                    <option value="CBE (ንግድ ባንክ)">CBE CSV</option>
                    <option value="Telebirr">Telebirr CSV</option>
                    <option value="Awash Bank">Awash Bank CSV</option>
                </select>
                <input type="file" name="csv_file" accept=".csv" required style="border:none;padding:4px;">
                <button type="submit" style="background:#0284c7;">📤 CSV ስቀልና አስታርቅ</button>
            </form>

            <table>
                <tr>
                    <th>ባንክ</th>
                    <th>FT Reference</th>
                    <th>ሂሳብ ቁጥር</th>
                    <th>መጠን (ETB)</th>
                    <th>የባንክ ፊርማ</th>
                    <th>የሪኮንስሌሽን ሁኔታ (Status)</th>
                </tr>
                {% for b in bank_txs %}
                <tr>
                    <td>{{ b['bank_name'] }}</td>
                    <td><strong>{{ b['ft_reference'] }}</strong></td>
                    <td>{{ b['account_no'] }}</td>
                    <td>{{ "%.2f"|format(b['amount']) }}</td>
                    <td>{{ b['signatory_status'] }}</td>
                    <td>
                        {% if b['reconciled_status'] == 'Reconciled (ተስታርቋል)' %}
                        <span style="background:#064e3b;color:#6ee7b7;padding:3px 8px;border-radius:5px;font-size:12px;">✓ {{ b['reconciled_status'] }} ({{ b['matched_voucher'] }})</span>
                        {% elif b['signatory_status'] == 'Authorized' %}
                        <span style="background:#78350f;color:#fde68a;padding:3px 8px;border-radius:5px;font-size:12px;">⚠ {{ b['reconciled_status'] }}</span>
                        <a href="/post_bank_to_ifmis/{{ b['id'] }}" style="background:#0284c7;color:#fff;padding:3px 8px;border-radius:5px;text-decoration:none;font-size:11px;margin-left:5px;">+ ወደ IFMIS አስገባ</a>
                        {% else %}
                        <span style="background:#7f1d1d;color:#fecaca;padding:3px 8px;border-radius:5px;font-size:12px;">⏳ {{ b['reconciled_status'] }}</span>
                        {% endif %}
                    </td>
                </tr>
                {% endfor %}
            </table>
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
    <title>Bini E-Commerce v1 - Online Store</title>
    <style>
        body { font-family: 'Segoe UI', sans-serif; background: #0f172a; color: #f8fafc; margin: 0; }
        header { background: #1e293b; padding: 18px 25px; display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid #334155; }
        .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 20px; max-width: 1100px; margin: 30px auto; padding: 0 20px; }
        .card { background: #1e293b; padding: 20px; border-radius: 12px; border: 1px solid #334155; }
        .price { font-size: 20px; color: #38bdf8; font-weight: bold; margin: 10px 0; }
        button { width: 100%; padding: 10px; background: #16a34a; color: #fff; border: none; border-radius: 6px; font-weight: bold; cursor: pointer; }
    </style>
</head>
<body>
    <header>
        <h2 style="margin:0;color:#38bdf8;">🛒 Bini E-Commerce v1 — የህክምና እና ቴክኖሎጂ መደብር</h2>
        <a href="/dashboard" style="color:#fff;text-decoration:none;background:#0284c7;padding:8px 14px;border-radius:6px;font-size:13px;">ወደ ዳሽቦርድ</a>
    </header>
    <div class="grid">
        {% for p in products %}
        <div class="card">
            <span style="font-size:12px;color:#94a3b8;">{{ p['category'] }}</span>
            <h3 style="margin:6px 0;">{{ p['name'] }}</h3>
            <div class="price">{{ "%.2f"|format(p['price']) }} ETB</div>
            <p style="font-size:13px;color:#94a3b8;">ቀሪ ክምችት: {{ p['stock'] }}</p>
            {% if p['stock'] > 0 %}
            <form method="POST" action="/buy_product/{{ p['id'] }}">
                <button type="submit">አሁን ይዘዙ (Order Now)</button>
            </form>
            {% else %}
            <button disabled style="background:#475569;">አልቋል (Out of Stock)</button>
            {% endif %}
        </div>
        {% endfor %}
    </div>
</body>
</html>
"""

REPORT_HTML = """
<!DOCTYPE html>
<html lang="am">
<head>
    <meta charset="UTF-8">
    <title>Bank Reconciliation Audit Statement</title>
    <style>
        body { font-family: 'Segoe UI', sans-serif; background: #fff; color: #0f172a; padding: 30px; max-width: 900px; margin: auto; }
        .header { text-align: center; border-bottom: 2px solid #0f172a; padding-bottom: 12px; margin-bottom: 20px; }
        .summary { display: flex; justify-content: space-between; background: #f1f5f9; padding: 15px; border-radius: 8px; margin-bottom: 20px; }
        table { width: 100%; border-collapse: collapse; font-size: 13px; margin-bottom: 30px; }
        th, td { border: 1px solid #cbd5e1; padding: 8px; text-align: left; }
        th { background: #e2e8f0; }
        .sigs { display: flex; justify-content: space-between; margin-top: 50px; }
        .sig-box { width: 30%; border-top: 1px solid #0f172a; padding-top: 6px; text-align: center; font-size: 13px; }
        @media print { .no-print { display: none; } }
    </style>
</head>
<body>
    <button class="no-print" onclick="window.print()" style="padding:10px 18px;background:#0284c7;color:#fff;border:none;border-radius:6px;cursor:pointer;margin-bottom:15px;">🖨️ አትም (Print Report)</button>
    <div class="header">
        <h2>{{ tenant['name'] }}</h2>
        <h3>የባንክ እና የካሽ ማስታረቂያ የኦዲት ሪፖርት (Bank Reconciliation Audit Statement)</h3>
        <p style="font-size:12px;color:#475569;">ቀን (Generated): {{ now }}</p>
    </div>
    <div class="summary">
        <div><strong>የባንክ ሚዛን (Bank Balance):</strong><br>{{ "%.2f"|format(bank_balance) }} ETB</div>
        <div><strong>የመዝገብ ሚዛን (IFMIS Book Balance):</strong><br>{{ "%.2f"|format(book_balance) }} ETB</div>
        <div><strong>ልዩነት (Variance):</strong><br>{{ "%.2f"|format(variance) }} ETB</div>
    </div>
    <table>
        <tr><th>ባንክ</th><th>FT Reference</th><th>ሂሳብ ቁጥር</th><th>መጠን (ETB)</th><th>አቅጣጫ</th><th>ሁኔታ</th><th>IFMIS Voucher</th></tr>
        {% for b in bank_txs %}
        <tr>
            <td>{{ b['bank_name'] }}</td>
            <td>{{ b['ft_reference'] }}</td>
            <td>{{ b['account_no'] }}</td>
            <td>{{ "%.2f"|format(b['amount']) }}</td>
            <td>{{ b['tx_direction'] }}</td>
            <td>{{ b['reconciled_status'] }}</td>
            <td>{{ b['matched_voucher'] }}</td>
        </tr>
        {% endfor %}
    </table>
    <div class="sigs">
        <div class="sig-box">ያዘጋጀው የሂሳብ ባለሙያ<br>(Prepared By)</div>
        <div class="sig-box">ያረጋገጠው የፋይናንስ ኃላፊ<br>(Approved By)</div>
        <div class="sig-box">የውስጥ / የውጭ ኦዲተር<br>(Audited By)</div>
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
        table { width: 80%; margin: 30px auto; border-collapse: collapse; font-size: 24px; background: #0f172a; }
        th, td { padding: 18px; border: 1px solid #1e293b; }
        th { background: #1e293b; color: #38bdf8; }
    </style>
</head>
<body>
    <h1>🏥 BINIAI Smart TV Queue Display</h1>
    <table>
        <tr><th>MRN</th><th>የታካሚ ስም</th><th>ክፍል</th><th>ሁኔታ</th></tr>
        {% for p in patients %}
        <tr><td>{{ p['mrn'] }}</td><td>{{ p['full_name'] }}</td><td>{{ p['department'] }}</td><td style="color:#4ade80;">{{ p['status'] }}</td></tr>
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
            session["role"] = user["role"]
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
            log_action(session["user"], "Logged in with 2FA", session.get("tenant_id", 1))
            return redirect("/dashboard")
        else:
            error = "የገባው የ2FA ኮድ ትክክል አይደለም!"
    return render_template_string(OTP_HTML, demo_otp=session.get("otp_code"), error=error)

@app.route("/dashboard")
def dashboard():
    if "user" not in session:
        return redirect("/")
    db_mode = "Neon PostgreSQL (Permanent)" if (DATABASE_URL and psycopg2) else "Local SQLite"
    tenant_id = session.get("tenant_id", 1)
    role = session.get("role", "Admin")

    db = get_db()
    t_cur = db.execute("SELECT * FROM tenants WHERE id = ?", (tenant_id,))
    tenant = t_cur.fetchone() or {"name": "Biniyam Unified Enterprise HQ"}

    patients = db.execute("SELECT * FROM patients WHERE tenant_id = ? ORDER BY id DESC LIMIT 20", (tenant_id,)).fetchall()
    products = db.execute("SELECT * FROM products WHERE tenant_id = ? ORDER BY id DESC LIMIT 20", (tenant_id,)).fetchall()
    sales = db.execute("SELECT * FROM pos_sales WHERE tenant_id = ? ORDER BY id DESC LIMIT 20", (tenant_id,)).fetchall()
    ledger = db.execute("SELECT * FROM ifmis_ledger WHERE tenant_id = ? ORDER BY id DESC LIMIT 20", (tenant_id,)).fetchall()
    bank_txs = db.execute("SELECT * FROM bank_reconciliation WHERE tenant_id = ? ORDER BY id DESC LIMIT 20", (tenant_id,)).fetchall()
    all_tenants = db.execute("SELECT * FROM tenants ORDER BY id ASC").fetchall() if role == "SuperAdmin" else []

    bank_balance = sum(
        b["amount"] if "Credit" in (b["tx_direction"] or "") else -b["amount"]
        for b in bank_txs if b["signatory_status"] == "Authorized"
    )
    book_balance = sum(
        l["amount"] if "Income" in (l["tx_type"] or "") else -l["amount"]
        for l in ledger if ("auth_status" not in l.keys() or l["auth_status"] == "Approved")
    )
    variance = bank_balance - book_balance

    db.close()
    return render_template_string(
        DASHBOARD_HTML,
        tenant=tenant,
        patients=patients,
        products=products,
        sales=sales,
        ledger=ledger,
        bank_txs=bank_txs,
        bank_balance=bank_balance,
        variance=variance,
        all_tenants=all_tenants,
        role=role,
        db_mode=db_mode
    )

@app.route("/create_tenant", methods=["POST"])
def create_tenant():
    if session.get("role") != "SuperAdmin":
        return redirect("/dashboard")
    name = request.form.get("name", "").strip()
    org_type = request.form.get("org_type", "Retail / Shop")
    username = request.form.get("username", "").strip()
    pw_hash = hashlib.sha256(request.form.get("password", "").strip().encode()).hexdigest()
    now = datetime.now().strftime("%Y-%m-%d %H:%M")

    db = get_db()
    db.execute(
        "INSERT INTO tenants (name, org_type, plan, status, created_at) VALUES (?, ?, ?, ?, ?)",
        (name, org_type, "Enterprise", "Active", now)
    )
    new_t = db.execute("SELECT id FROM tenants WHERE name = ? ORDER BY id DESC LIMIT 1", (name,)).fetchone()
    if new_t:
        db.execute(
            "INSERT INTO users (tenant_id, username, password, role, full_name) VALUES (?, ?, ?, ?, ?)",
            (new_t["id"], username, pw_hash, "Admin", f"{name} Admin")
        )
    db.commit()
    db.close()
    log_action(session["user"], f"Registered new shop/org: {name}", 1)
    return redirect("/dashboard")

@app.route("/add_patient", methods=["POST"])
def add_patient():
    if "user" not in session:
        return redirect("/")
    tenant_id = session.get("tenant_id", 1)
    db = get_db()
    db.execute(
        "INSERT INTO patients (tenant_id, mrn, full_name, age, gender, department, diagnosis, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (
            tenant_id,
            request.form.get("mrn"),
            request.form.get("full_name"),
            int(request.form.get("age", 0)),
            request.form.get("gender"),
            request.form.get("department"),
            request.form.get("diagnosis"),
            datetime.now().strftime("%Y-%m-%d %H:%M")
        )
    )
    db.commit()
    db.close()
    log_action(session["user"], f"Added patient {request.form.get('full_name')}", tenant_id)
    return redirect("/dashboard")

@app.route("/add_product", methods=["POST"])
def add_product():
    if "user" not in session:
        return redirect("/")
    tenant_id = session.get("tenant_id", 1)
    db = get_db()
    db.execute(
        "INSERT INTO products (tenant_id, name, category, price, stock, created_at) VALUES (?, ?, ?, ?, ?, ?)",
        (tenant_id, request.form.get("name"), request.form.get("category"), float(request.form.get("price", 0)), int(request.form.get("stock", 1)), datetime.now().strftime("%Y-%m-%d %H:%M"))
    )
    db.commit()
    db.close()
    return redirect("/dashboard")

@app.route("/store")
def store_page():
    db = get_db()
    products = db.execute("SELECT * FROM products ORDER BY id DESC").fetchall()
    db.close()
    return render_template_string(STORE_HTML, products=products)

@app.route("/buy_product/<int:pid>", methods=["POST"])
def buy_product(pid):
    db = get_db()
    p = db.execute("SELECT * FROM products WHERE id = ?", (pid,)).fetchone()
    if p and p["stock"] > 0:
        now = datetime.now().strftime("%Y-%m-%d %H:%M")
        voucher_no = f"WEB-{random.randint(10000, 99999)}"
        db.execute("UPDATE products SET stock = stock - 1 WHERE id = ?", (pid,))
        db.execute("INSERT INTO pos_sales (tenant_id, item_name, category, qty, total_price, created_at) VALUES (?, ?, ?, ?, ?, ?)", (p["tenant_id"], p["name"], p["category"], 1, p["price"], now))
        db.execute("INSERT INTO ifmis_ledger (tenant_id, voucher_no, description, tx_type, amount, auth_status, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)", (p["tenant_id"], voucher_no, f"Online Order: {p['name']}", "Income (ገቢ)", p["price"], "Approved", now))
        db.commit()
    db.close()
    return redirect("/store")

@app.route("/add_sale", methods=["POST"])
def add_sale():
    if "user" not in session:
        return redirect("/")
    tenant_id = session.get("tenant_id", 1)
    item_name = request.form.get("item_name")
    category = request.form.get("category")
    qty = int(request.form.get("qty", 1))
    total_price = float(request.form.get("total_price", 0))
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    voucher_no = f"POS-{random.randint(10000, 99999)}"

    db = get_db()
    db.execute(
        "INSERT INTO pos_sales (tenant_id, item_name, category, qty, total_price, created_at) VALUES (?, ?, ?, ?, ?, ?)",
        (tenant_id, item_name, category, qty, total_price, now)
    )
    db.execute(
        "INSERT INTO ifmis_ledger (tenant_id, voucher_no, description, tx_type, amount, auth_status, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (tenant_id, voucher_no, f"POS: {item_name} (x{qty})", "Income (ገቢ)", total_price, "Approved", now)
    )
    db.commit()
    db.close()
    log_action(session["user"], f"Sale {item_name} -> IFMIS {voucher_no}", tenant_id)
    return redirect("/dashboard")

@app.route("/add_ledger", methods=["POST"])
def add_ledger():
    if "user" not in session:
        return redirect("/")
    tenant_id = session.get("tenant_id", 1)
    db = get_db()
    db.execute(
        "INSERT INTO ifmis_ledger (tenant_id, voucher_no, description, tx_type, amount, auth_status, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (
            tenant_id,
            request.form.get("voucher_no"),
            request.form.get("description"),
            request.form.get("tx_type"),
            float(request.form.get("amount", 0)),
            "Approved",
            datetime.now().strftime("%Y-%m-%d %H:%M")
        )
    )
    db.commit()
    db.close()
    log_action(session["user"], f"Added IFMIS voucher {request.form.get('voucher_no')}", tenant_id)
    return redirect("/dashboard")

@app.route("/reconcile_bank", methods=["POST"])
def reconcile_bank():
    if "user" not in session:
        return redirect("/")
    tenant_id = session.get("tenant_id", 1)
    bank_name = request.form.get("bank_name")
    ft_ref = request.form.get("ft_reference", "").strip()
    acc_no = request.form.get("account_no", "").strip()
    amount = float(request.form.get("amount", 0))
    direction = request.form.get("tx_direction")
    sig_status = request.form.get("signatory_status", "Authorized")
    now = datetime.now().strftime("%Y-%m-%d %H:%M")

    db = get_db()
    match = db.execute(
        "SELECT voucher_no FROM ifmis_ledger WHERE tenant_id = ? AND (voucher_no = ? OR amount = ?) LIMIT 1",
        (tenant_id, ft_ref, amount)
    ).fetchone()

    if match and sig_status == "Authorized":
        rec_status = "Reconciled (ተስታርቋል)"
        matched_v = match["voucher_no"]
    elif match:
        rec_status = "Pending Bank Signatory"
        matched_v = match["voucher_no"]
    else:
        rec_status = "Unmatched (በIFMIS ያልተገኘ)"
        matched_v = "-"

    try:
        db.execute(
            """INSERT INTO bank_reconciliation 
               (tenant_id, bank_name, ft_reference, account_no, amount, tx_direction, signatory_status, reconciled_status, matched_voucher, created_at) 
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (tenant_id, bank_name, ft_ref, acc_no, amount, direction, sig_status, rec_status, matched_v, now)
        )
        db.commit()
        log_action(session["user"], f"Bank Reconcile {ft_ref} ({amount} ETB) -> {rec_status}", tenant_id)
    except Exception:
        pass

    db.close()
    return redirect("/dashboard")

@app.route("/post_bank_to_ifmis/<int:bank_id>")
def post_bank_to_ifmis(bank_id):
    if "user" not in session:
        return redirect("/")
    tenant_id = session.get("tenant_id", 1)
    now = datetime.now().strftime("%Y-%m-%d %H:%M")

    db = get_db()
    b = db.execute("SELECT * FROM bank_reconciliation WHERE id = ? AND tenant_id = ?", (bank_id, tenant_id)).fetchone()
    if b and b["signatory_status"] == "Authorized":
        tx_type = "Income (ገቢ)" if "Credit" in (b["tx_direction"] or "") else "Expense (ወጪ)"
        db.execute(
            "INSERT INTO ifmis_ledger (tenant_id, voucher_no, description, tx_type, amount, auth_status, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (tenant_id, b["ft_reference"], f"Bank Auto-Post ({b['bank_name']} - {b['account_no']})", tx_type, b["amount"], "Approved", now)
        )
        db.execute(
            "UPDATE bank_reconciliation SET reconciled_status = 'Reconciled (ተስታርቋል)', matched_voucher = ? WHERE id = ?",
            (b["ft_reference"], bank_id)
        )
        db.commit()
        log_action(session["user"], f"One-click posted {b['ft_reference']} to IFMIS", tenant_id)
    db.close()
    return redirect("/dashboard")

@app.route("/upload_bank_csv", methods=["POST"])
def upload_bank_csv():
    if "user" not in session:
        return redirect("/")
    file = request.files.get("csv_file")
    if not file:
        return redirect("/dashboard")

    tenant_id = session.get("tenant_id", 1)
    bank_name = request.form.get("bank_name", "CBE (ንግድ ባንክ)")
    now = datetime.now().strftime("%Y-%m-%d %H:%M")

    stream = io.StringIO(file.stream.read().decode("utf-8-sig"), newline=None)
    reader = csv.reader(stream)
    next(reader, None)

    db = get_db()
    matched_count = 0
    for row in reader:
        if len(row) < 3:
            continue
        ft_ref = row[0].strip()
        acc_no = row[1].strip()
        try:
            amount = float(row[2].replace(",", "").strip())
        except ValueError:
            continue
        direction = row[3].strip() if len(row) > 3 else "Credit (ገቢ)"

        match = db.execute(
            "SELECT voucher_no FROM ifmis_ledger WHERE tenant_id = ? AND (voucher_no = ? OR amount = ?) LIMIT 1",
            (tenant_id, ft_ref, amount)
        ).fetchone()

        rec_status = "Reconciled (ተስታርቋል)" if match else "Unmatched (በIFMIS ያልተገኘ)"
        matched_v = match["voucher_no"] if match else "-"
        if match:
            matched_count += 1

        try:
            db.execute(
                """INSERT INTO bank_reconciliation 
                   (tenant_id, bank_name, ft_reference, account_no, amount, tx_direction, signatory_status, reconciled_status, matched_voucher, created_at) 
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (tenant_id, bank_name, ft_ref, acc_no, amount, direction, "Authorized", rec_status, matched_v, now)
            )
        except Exception:
            pass

    db.commit()
    db.close()
    log_action(session["user"], f"Uploaded Bank CSV ({bank_name}) - {matched_count} matched", tenant_id)
    return redirect("/dashboard")

@app.route("/reconciliation_report")
def reconciliation_report():
    if "user" not in session:
        return redirect("/")
    tenant_id = session.get("tenant_id", 1)
    db = get_db()
    tenant = db.execute("SELECT * FROM tenants WHERE id = ?", (tenant_id,)).fetchone() or {"name": "Biniyam Unified Enterprise HQ"}
    ledger = db.execute("SELECT * FROM ifmis_ledger WHERE tenant_id = ?", (tenant_id,)).fetchall()
    bank_txs = db.execute("SELECT * FROM bank_reconciliation WHERE tenant_id = ? ORDER BY id DESC", (tenant_id,)).fetchall()
    db.close()

    bank_balance = sum(
        b["amount"] if "Credit" in (b["tx_direction"] or "") else -b["amount"]
        for b in bank_txs if b["signatory_status"] == "Authorized"
    )
    book_balance = sum(
        l["amount"] if "Income" in (l["tx_type"] or "") else -l["amount"]
        for l in ledger if ("auth_status" not in l.keys() or l["auth_status"] == "Approved")
    )
    return render_template_string(
        REPORT_HTML,
        tenant=tenant,
        bank_txs=bank_txs,
        bank_balance=bank_balance,
        book_balance=book_balance,
        variance=bank_balance - book_balance,
        now=datetime.now().strftime("%Y-%m-%d %H:%M")
    )

@app.route("/tv")
def tv_display():
    tenant_id = session.get("tenant_id", 1)
    db = get_db()
    patients = db.execute("SELECT * FROM patients WHERE tenant_id = ? ORDER BY id DESC LIMIT 10", (tenant_id,)).fetchall()
    db.close()
    return render_template_string(TV_HTML, patients=patients)

@app.route("/health")
def health():
    return jsonify({
        "status": "healthy",
        "version": "v6.0",
        "system": "BINIAI Unified Enterprise SaaS"
    })

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)
