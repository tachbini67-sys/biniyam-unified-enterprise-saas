import os
import sqlite3
import hashlib
import random
import csv
import io
import builtins
from datetime import datetime
from flask import Flask, render_template_string, request, redirect, session, jsonify

try:
    import psycopg2
    from psycopg2.extras import DictCursor
except ImportError:
    psycopg2 = None

app = Flask(__name__)
from tibeb_addons import tts_bp
app.register_blueprint(tts_bp)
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

builtins.get_db = get_db
builtins.log_action = log_action

def init_db():
    db = get_db()
    db.execute("CREATE TABLE IF NOT EXISTS tenants (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, org_type TEXT DEFAULT 'Enterprise', plan TEXT DEFAULT 'Enterprise', status TEXT DEFAULT 'Active', created_at TEXT)")
    db.execute("CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY AUTOINCREMENT, tenant_id INTEGER DEFAULT 1, username TEXT UNIQUE NOT NULL, password TEXT NOT NULL, role TEXT DEFAULT 'Admin', full_name TEXT)")
    db.execute("CREATE TABLE IF NOT EXISTS shop_items (id INTEGER PRIMARY KEY AUTOINCREMENT, tenant_id INTEGER DEFAULT 1, name TEXT NOT NULL, category TEXT, price REAL NOT NULL, stock INTEGER DEFAULT 100, created_at TEXT)")
    db.execute("CREATE TABLE IF NOT EXISTS patients (id INTEGER PRIMARY KEY AUTOINCREMENT, tenant_id INTEGER DEFAULT 1, mrn TEXT, full_name TEXT, age INTEGER, gender TEXT, department TEXT, diagnosis TEXT, status TEXT DEFAULT 'Waiting', created_at TEXT)")
    db.execute("CREATE TABLE IF NOT EXISTS pos_sales (id INTEGER PRIMARY KEY AUTOINCREMENT, tenant_id INTEGER DEFAULT 1, item_name TEXT, category TEXT, qty INTEGER, total_price REAL, created_at TEXT)")
    db.execute("CREATE TABLE IF NOT EXISTS ifmis_ledger (id INTEGER PRIMARY KEY AUTOINCREMENT, tenant_id INTEGER DEFAULT 1, voucher_no TEXT, description TEXT, tx_type TEXT, amount REAL, auth_status TEXT DEFAULT 'Approved', created_at TEXT)")
    db.execute("CREATE TABLE IF NOT EXISTS bank_reconciliation (id INTEGER PRIMARY KEY AUTOINCREMENT, tenant_id INTEGER DEFAULT 1, bank_name TEXT, ft_reference TEXT UNIQUE, account_no TEXT, amount REAL, tx_direction TEXT, signatory_status TEXT DEFAULT 'Authorized', reconciled_status TEXT DEFAULT 'Unmatched', matched_voucher TEXT, created_at TEXT)")
    db.execute("CREATE TABLE IF NOT EXISTS audit_logs (id INTEGER PRIMARY KEY AUTOINCREMENT, tenant_id INTEGER DEFAULT 1, username TEXT, action TEXT, timestamp TEXT)")

    cur = db.execute("SELECT id FROM tenants WHERE id = 1")
    if not cur.fetchone():
        db.execute("INSERT INTO tenants (name, org_type, plan, status, created_at) VALUES (?, ?, ?, ?, ?)", ("Biniyam Unified Enterprise HQ", "Unified Cloud", "Enterprise Unlimited", "Active", datetime.now().strftime("%Y-%m-%d %H:%M")))

    cur = db.execute("SELECT id FROM users WHERE username = ?", ("admin",))
    if not cur.fetchone():
        pw_hash = hashlib.sha256("admin123".encode()).hexdigest()
        db.execute("INSERT INTO users (tenant_id, username, password, role, full_name) VALUES (?, ?, ?, ?, ?)", (1, "admin", pw_hash, "SuperAdmin", "Biniyam Tachbele Bekele"))

    cur = db.execute("SELECT COUNT(*) as c FROM shop_items")
    if cur.fetchone()["c"] == 0:
        now = datetime.now().strftime("%Y-%m-%d %H:%M")
        db.execute("INSERT INTO shop_items (tenant_id, name, category, price, stock, created_at) VALUES (?, ?, ?, ?, ?, ?)", (1, "Digital BP Monitor", "Medical Equipment", 3500.0, 25, now))
        db.execute("INSERT INTO shop_items (tenant_id, name, category, price, stock, created_at) VALUES (?, ?, ?, ?, ?, ?)", (1, "Amoxicillin 500mg", "Pharmacy", 450.0, 100, now))
        db.execute("INSERT INTO shop_items (tenant_id, name, category, price, stock, created_at) VALUES (?, ?, ?, ?, ?, ?)", (1, "POS Barcode Scanner", "Electronics", 6800.0, 15, now))

    db.commit()
    db.close()

init_db()

try:
    from tibeb_addons import tibeb_ai_bp, tibeb_reminder_bp
    app.register_blueprint(tibeb_ai_bp)
    app.register_blueprint(tibeb_reminder_bp)
except Exception as e:
    print("Addons info:", e)

LOGIN_HTML = '''<!DOCTYPE html>
<html lang="am">
<head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0"><title>BINIAI Enterprise v6.0</title>
<style>
body{font-family:'Segoe UI',sans-serif;background:#0b1120;color:#f8fafc;display:flex;justify-content:center;align-items:center;height:100vh;margin:0}
.card{background:#1e293b;padding:35px;border-radius:14px;width:360px;border:1px solid #334155}
h2{margin:0 0 8px;color:#38bdf8;text-align:center}p.sub{text-align:center;color:#94a3b8;font-size:13px;margin-bottom:20px}
input{width:100%;padding:12px;margin-bottom:14px;border-radius:8px;border:1px solid #475569;background:#0f172a;color:#fff;box-sizing:border-box}
button{width:100%;padding:12px;background:#0284c7;color:#fff;border:none;border-radius:8px;font-weight:bold;cursor:pointer}
.err{background:#7f1d1d;color:#fecaca;padding:10px;border-radius:8px;margin-bottom:14px;font-size:13px;text-align:center}
.links{text-align:center;margin-top:15px;font-size:13px}.links a{color:#38bdf8;text-decoration:none}
</style></head>
<body><div class="card">
<h2>BINIAI Enterprise v6.0</h2>
<p class="sub">Hospital EHR, POS, E-Commerce & Bank Reconciliation</p>
{% if error %}<div class="err">{{ error }}</div>{% endif %}
<form method="POST">
<input type="text" name="username" placeholder="Username (admin)" required>
<input type="password" name="password" placeholder="Password (admin123)" required>
<button type="submit">ግባ (Next -> 2FA)</button>
</form>
<div class="links"><a href="/store">🛒 የኦንላይን ሱቅ ይጎብኙ (Public E-Commerce Store)</a></div>
</div></body></html>'''

OTP_HTML = '''<!DOCTYPE html>
<html lang="am">
<head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0"><title>2FA Verification</title>
<style>
body{font-family:'Segoe UI',sans-serif;background:#0b1120;color:#f8fafc;display:flex;justify-content:center;align-items:center;height:100vh;margin:0}
.card{background:#1e293b;padding:35px;border-radius:14px;width:360px;border:1px solid #334155;text-align:center}
.code-box{background:#0f172a;border:1px dashed #38bdf8;padding:12px;font-size:22px;letter-spacing:5px;font-weight:bold;color:#38bdf8;border-radius:8px;margin:15px 0}
input{width:100%;padding:12px;margin-bottom:15px;border-radius:8px;border:1px solid #475569;background:#0f172a;color:#fff;text-align:center;font-size:18px;letter-spacing:4px;box-sizing:border-box}
button{width:100%;padding:12px;background:#16a34a;color:#fff;border:none;border-radius:8px;font-weight:bold;cursor:pointer}
.err{background:#7f1d1d;color:#fecaca;padding:10px;border-radius:8px;margin-bottom:15px;font-size:13px}
</style></head>
<body><div class="card">
<h2 style="color:#38bdf8">2FA ማረጋገጫ</h2>
<div class="code-box">{{ demo_otp }}</div>
{% if error %}<div class="err">{{ error }}</div>{% endif %}
<form method="POST">
<input type="text" name="otp" placeholder="6-Digit OTP" maxlength="6" required>
<button type="submit">አረጋግጥና ግባ</button>
</form></div></body></html>'''

STORE_HTML = '''<!DOCTYPE html>
<html lang="am">
<head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0"><title>Bini E-Commerce Store</title>
<style>
body{font-family:'Segoe UI',sans-serif;background:#0b1120;color:#f8fafc;margin:0}
header{background:#1e293b;padding:15px 25px;display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid #334155}
header h1{margin:0;font-size:20px;color:#38bdf8}
.container{max-width:1100px;margin:25px auto;padding:0 20px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:18px}
.card{background:#1e293b;padding:20px;border-radius:12px;border:1px solid #334155}
.badge{background:#064e3b;color:#6ee7b7;padding:4px 8px;border-radius:5px;font-size:11px}
input{width:100%;padding:9px;margin:8px 0;border-radius:6px;border:1px solid #475569;background:#0f172a;color:#fff;box-sizing:border-box}
button{width:100%;padding:10px;background:#0284c7;color:#fff;border:none;border-radius:6px;font-weight:bold;cursor:pointer}
</style></head>
<body>
<header><h1>🛒 Bini E-Commerce & Pharmacy Store</h1><a href="/dashboard" style="color:#38bdf8;text-decoration:none;font-weight:bold">← ወደ ዳሽቦርድ / Login</a></header>
<div class="container">
<div class="grid">
{% for item in items %}
<div class="card">
<span class="badge">{{ item['category'] }}</span>
<h3 style="margin:10px 0">{{ item['name'] }}</h3>
<p style="color:#38bdf8;font-size:18px;font-weight:bold">{{ "%.2f"|format(item['price']) }} ETB</p>
<p style="color:#94a3b8;font-size:13px">ቀሪ ክምችት (Stock): {{ item['stock'] }}</p>
<form method="POST" action="/buy_item/{{ item['id'] }}">
<input type="text" name="buyer" placeholder="የገዢ ስም" required>
<input type="number" name="qty" value="1" min="1" max="{{ item['stock'] }}" required>
<button type="submit">አሁን ይግዙ (Order -> Auto IFMIS)</button>
</form>
</div>
{% endfor %}
</div></div></body></html>'''

DASHBOARD_HTML = '''<!DOCTYPE html>
<html lang="am">
<head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0"><title>BINIAI Enterprise v6.0</title>
<style>
body{font-family:'Segoe UI',sans-serif;background:#0b1120;color:#f8fafc;margin:0}
header{background:#1e293b;padding:15px 25px;display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;border-bottom:1px solid #334155;gap:10px}
header h1{margin:0;font-size:19px;color:#38bdf8}
.nav-btns a{color:#fff;padding:8px 12px;border-radius:6px;text-decoration:none;font-size:12px;font-weight:bold;margin-left:5px;display:inline-block}
.container{max-width:1240px;margin:25px auto;padding:0 20px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:15px;margin-bottom:25px}
.stat{background:#1e293b;padding:20px;border-radius:12px;border:1px solid #334155}
.stat h3{margin:0;font-size:13px;color:#94a3b8}.stat p{margin:8px 0 0;font-size:22px;font-weight:bold;color:#38bdf8}
.panel{background:#1e293b;padding:20px;border-radius:12px;border:1px solid #334155;margin-bottom:20px}
.panel h2{margin-top:0;font-size:17px;color:#e2e8f0;border-bottom:1px solid #334155;padding-bottom:10px}
form.inline{display:flex;flex-wrap:wrap;gap:10px;margin-bottom:15px}
input,select{padding:10px;border-radius:6px;border:1px solid #475569;background:#0f172a;color:#fff}
button{padding:10px 18px;background:#0284c7;color:#fff;border:none;border-radius:6px;cursor:pointer;font-weight:bold}
table{width:100%;border-collapse:collapse;font-size:13px}
th,td{padding:10px;text-align:left;border-bottom:1px solid #334155}th{color:#94a3b8}
</style></head>
<body>
<header>
<h1>BINIAI Enterprise v6.0 — {{ tenant['name'] }}</h1>
<div class="nav-btns">
<a href="/ai_hospital" style="background:#0284c7">🔬 AI Lab & 6-Lang</a>
<a href="/ai_reminders" style="background:#059669">💊 AI Reminders</a>
<a href="/store" style="background:#0891b2">🛒 E-Commerce</a>
<a href="/reconciliation_report" target="_blank" style="background:#d97706">🖨️ Audit Report</a>
<a href="/tv" target="_blank" style="background:#7c3aed">📺 Smart TV</a>
<a href="/logout" style="background:#dc2626">ውጣ</a>
</div>
</header>
<div class="container">
<div class="grid">
<div class="stat"><h3>ጠቅላላ ታካሚዎች (EHR)</h3><p>{{ patients|length }}</p></div>
<div class="stat"><h3>የPOS / E-Commerce ሽያጭ</h3><p>{{ sales|length }}</p></div>
<div class="stat"><h3>የባንክ ሚዛን (Bank Balance)</h3><p>{{ "%.2f"|format(bank_balance) }} ETB</p><span style="font-size:12px;color:#fbbf24">ልዩነት: {{ "%.2f"|format(variance) }} ETB</span></div>
<div class="stat"><h3>ዳታቤዝ</h3><p style="font-size:16px;color:#4ade80">{{ db_mode }}</p></div>
</div>

{% if role == 'SuperAdmin' %}
<div class="panel">
<h2>🏢 አዲስ ሱቅ / ድርጅት መመዝገቢያ (Multi-Tenant)</h2>
<form method="POST" action="/create_tenant" class="inline">
<input type="text" name="name" placeholder="የድርጅቱ ስም" required>
<select name="org_type"><option>Retail / Shop</option><option>Pharmacy</option><option>Hospital</option></select>
<input type="text" name="username" placeholder="Admin Username" required>
<input type="password" name="password" placeholder="Password" required>
<button type="submit" style="background:#16a34a">+ መዝግብ</button>
</form>
<table><tr><th>ID</th><th>ስም</th><th>ዓይነት</th><th>ሁኔታ</th></tr>
{% for t in all_tenants %}<tr><td>{{ t['id'] }}</td><td>{{ t['name'] }}</td><td>{{ t['org_type'] }}</td><td>{{ t['status'] }}</td></tr>{% endfor %}
</table></div>
{% endif %}

<div class="panel">
<h2>🏥 የሆስፒታል ታካሚ መመዝገቢያ (Hospital EHR & Smart Queue)</h2>
<form method="POST" action="/add_patient" class="inline">
<input type="text" name="mrn" placeholder="MRN (P-101)" required>
<input type="text" name="full_name" placeholder="የታካሚ ስም" required>
<input type="number" name="age" placeholder="ዕድሜ" required style="width:70px">
<select name="gender"><option>Male</option><option>Female</option></select>
<select name="department"><option>OPD / General</option><option>MCH</option><option>Radiology & Lab</option><option>Emergency</option></select>
<input type="text" name="diagnosis" placeholder="ምርመራ">
<button type="submit">+ ታካሚ መዝግብ</button>
</form>
<table><tr><th>MRN</th><th>ስም</th><th>ዕድሜ/ጾታ</th><th>ክፍል</th><th>ሁኔታ</th></tr>
{% for p in patients %}<tr><td>{{ p['mrn'] }}</td><td>{{ p['full_name'] }}</td><td>{{ p['age'] }}/{{ p['gender'] }}</td><td>{{ p['department'] }}</td><td>{{ p['status'] }}</td></tr>{% endfor %}
</table></div>

<div class="panel">
<h2>📦 የሱቅ / ፋርማሲ እቃዎች ክምችት (Inventory & E-Commerce Stock)</h2>
<form method="POST" action="/add_shop_item" class="inline">
<input type="text" name="name" placeholder="የእቃው ስም" required>
<select name="category"><option>Pharmacy</option><option>Medical Equipment</option><option>Electronics</option><option>Retail / Shop</option></select>
<input type="number" step="0.01" name="price" placeholder="ዋጋ (ETB)" required>
<input type="number" name="stock" placeholder="ብዛት (Stock)" required>
<button type="submit">+ እቃ ጨምር</button>
</form>
<table><tr><th>እቃ</th><th>ምድብ</th><th>ዋጋ (ETB)</th><th>ቀሪ ብዛት</th></tr>
{% for i in shop_items %}<tr><td>{{ i['name'] }}</td><td>{{ i['category'] }}</td><td>{{ "%.2f"|format(i['price']) }}</td><td>{{ i['stock'] }}</td></tr>{% endfor %}
</table></div>

<div class="panel">
<h2>🛒 POS ሽያጭ (Auto IFMIS Posting)</h2>
<form method="POST" action="/add_sale" class="inline">
<input type="text" name="item_name" placeholder="የእቃው / መድኃኒቱ ስም" required>
<select name="category"><option>Pharmacy</option><option>Retail / Shop</option></select>
<input type="number" name="qty" value="1" required style="width:70px">
<input type="number" step="0.01" name="total_price" placeholder="ጠቅላላ ዋጋ (ETB)" required>
<button type="submit">+ ሽያጭ መዝግብ</button>
</form>
<table><tr><th>እቃ</th><th>ምድብ</th><th>ብዛት</th><th>ዋጋ</th><th>ጊዜ</th></tr>
{% for s in sales %}<tr><td>{{ s['item_name'] }}</td><td>{{ s['category'] }}</td><td>{{ s['qty'] }}</td><td>{{ "%.2f"|format(s['total_price']) }}</td><td>{{ s['created_at'] }}</td></tr>{% endfor %}
</table></div>

<div class="panel">
<h2>💰 የፋይናንስ መዝገብ (IFMIS Ledger)</h2>
<form method="POST" action="/add_ledger" class="inline">
<input type="text" name="voucher_no" placeholder="Voucher No" required>
<input type="text" name="description" placeholder="መግለጫ" required>
<select name="tx_type"><option>Income (ገቢ)</option><option>Expense (ወጪ)</option></select>
<input type="number" step="0.01" name="amount" placeholder="መጠን (ETB)" required>
<button type="submit">+ መዝግብ</button>
</form>
<table><tr><th>Voucher</th><th>መግለጫ</th><th>አይነት</th><th>መጠን (ETB)</th><th>ጊዜ</th></tr>
{% for l in ledger %}<tr><td>{{ l['voucher_no'] }}</td><td>{{ l['description'] }}</td><td>{{ l['tx_type'] }}</td><td>{{ "%.2f"|format(l['amount']) }}</td><td>{{ l['created_at'] }}</td></tr>{% endfor %}
</table></div>

<div class="panel">
<h2>🏦 ኦንላይን ባንክ ሪኮንስሌሽን (Bank Reconciliation & CSV)</h2>
<form method="POST" action="/reconcile_bank" class="inline">
<select name="bank_name"><option>CBE (ንግድ ባንክ)</option><option>Telebirr</option><option>Awash Bank</option><option>Bank of Abyssinia</option></select>
<input type="text" name="ft_reference" placeholder="FT Reference" required>
<input type="text" name="account_no" placeholder="Account No" required>
<input type="number" step="0.01" name="amount" placeholder="መጠን (ETB)" required>
<select name="tx_direction"><option>Credit (ገቢ)</option><option>Debit (ወጪ)</option></select>
<select name="signatory_status"><option>Authorized</option><option>Minimum Signatory Pending</option></select>
<button type="submit" style="background:#059669">🔄 አስታርቅ</button>
</form>
<form method="POST" action="/upload_bank_csv" enctype="multipart/form-data" class="inline">
<select name="bank_name"><option>CBE CSV</option><option>Telebirr CSV</option></select>
<input type="file" name="csv_file" accept=".csv" required>
<button type="submit">📤 CSV ስቀል</button>
</form>
<table><tr><th>ባንክ</th><th>FT Ref</th><th>ሂሳብ</th><th>መጠን</th><th>ፊርማ</th><th>ሁኔታ</th></tr>
{% for b in bank_txs %}
<tr><td>{{ b['bank_name'] }}</td><td>{{ b['ft_reference'] }}</td><td>{{ b['account_no'] }}</td><td>{{ "%.2f"|format(b['amount']) }}</td><td>{{ b['signatory_status'] }}</td>
<td>{{ b['reconciled_status'] }} {% if b['reconciled_status'] != 'Reconciled (ተስታርቋል)' and b['signatory_status'] == 'Authorized' %}<a href="/post_bank_to_ifmis/{{ b['id'] }}" style="color:#38bdf8">[+IFMIS]</a>{% endif %}</td></tr>
{% endfor %}
</table></div>
</div></body></html>'''

REPORT_HTML = '''<!DOCTYPE html>
<html lang="am"><head><meta charset="UTF-8"><title>Audit Statement</title>
<style>body{font-family:'Segoe UI',sans-serif;padding:30px;max-width:900px;margin:auto}table{width:100%;border-collapse:collapse;margin:20px 0}th,td{border:1px solid #ccc;padding:8px}@media print{.no-print{display:none}}</style></head>
<body><button class="no-print" onclick="window.print()">🖨️ Print</button>
<h2>{{ tenant['name'] }} — Bank Reconciliation Audit Report</h2>
<p>Bank Balance: <b>{{ "%.2f"|format(bank_balance) }} ETB</b> | Book Balance: <b>{{ "%.2f"|format(book_balance) }} ETB</b> | Variance: <b>{{ "%.2f"|format(variance) }} ETB</b></p>
<table><tr><th>Bank</th><th>FT Ref</th><th>Account</th><th>Amount</th><th>Direction</th><th>Status</th></tr>
{% for b in bank_txs %}<tr><td>{{ b['bank_name'] }}</td><td>{{ b['ft_reference'] }}</td><td>{{ b['account_no'] }}</td><td>{{ "%.2f"|format(b['amount']) }}</td><td>{{ b['tx_direction'] }}</td><td>{{ b['reconciled_status'] }}</td></tr>{% endfor %}
</table></body></html>'''

TV_HTML = '''<!DOCTYPE html>
<html lang="am"><head><meta charset="UTF-8"><meta http-equiv="refresh" content="15"><title>Smart TV Queue</title>
<style>body{font-family:'Segoe UI',sans-serif;background:#020617;color:#fff;text-align:center;padding:30px}table{width:80%;margin:auto;border-collapse:collapse;font-size:22px}th,td{padding:15px;border:1px solid #1e293b}</style></head>
<body><h1 style="color:#38bdf8">🏥 BINIAI Smart TV Queue</h1>
<table><tr><th>MRN</th><th>ስም</th><th>ክፍል</th><th>ሁኔታ</th></tr>
{% for p in patients %}<tr><td>{{ p['mrn'] }}</td><td>{{ p['full_name'] }}</td><td>{{ p['department'] }}</td><td style="color:#4ade80">{{ p['status'] }}</td></tr>{% endfor %}
</table></body></html>'''

@app.route("/", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        u = request.form.get("username", "").strip()
        p = hashlib.sha256(request.form.get("password", "").strip().encode()).hexdigest()
        db = get_db()
        user = db.execute("SELECT * FROM users WHERE username = ? AND password = ?", (u, p)).fetchone()
        db.close()
        if user:
            session["pre_2fa_user"] = user["username"]
            session["tenant_id"] = user["tenant_id"]
            session["role"] = user["role"]
            session["otp_code"] = str(random.randint(100000, 999999))
            return redirect("/2fa")
        error = "የተሳሳተ የተጠቃሚ ስም ወይም የይለፍ ቃል!"
    return render_template_string(LOGIN_HTML, error=error)

@app.route("/2fa", methods=["GET", "POST"])
def verify_2fa():
    if "pre_2fa_user" not in session:
        return redirect("/")
    error = None
    if request.method == "POST":
        if request.form.get("otp", "").strip() == session.get("otp_code"):
            session["user"] = session.pop("pre_2fa_user")
            log_action(session["user"], "2FA Login", session.get("tenant_id", 1))
            return redirect("/dashboard")
        error = "የ2FA ኮድ ትክክል አይደለም!"
    return render_template_string(OTP_HTML, demo_otp=session.get("otp_code"), error=error)

@app.route("/store")
def public_store():
    db = get_db()
    items = db.execute("SELECT * FROM shop_items WHERE stock > 0 ORDER BY id DESC").fetchall()
    db.close()
    return render_template_string(STORE_HTML, items=items)

@app.route("/buy_item/<int:item_id>", methods=["POST"])
def buy_item(item_id):
    buyer = request.form.get("buyer", "Customer")
    qty = int(request.form.get("qty", 1))
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    db = get_db()
    item = db.execute("SELECT * FROM shop_items WHERE id = ?", (item_id,)).fetchone()
    if item and item["stock"] >= qty:
        total = item["price"] * qty
        v_no = f"ECOM-{random.randint(10000, 99999)}"
        db.execute("UPDATE shop_items SET stock = stock - ? WHERE id = ?", (qty, item_id))
        db.execute("INSERT INTO pos_sales (tenant_id, item_name, category, qty, total_price, created_at) VALUES (?, ?, ?, ?, ?, ?)", (item["tenant_id"], f"{item['name']} ({buyer})", item["category"], qty, total, now))
        db.execute("INSERT INTO ifmis_ledger (tenant_id, voucher_no, description, tx_type, amount, auth_status, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)", (item["tenant_id"], v_no, f"E-Commerce: {item['name']} x{qty}", "Income (ገቢ)", total, "Approved", now))
        db.commit()
    db.close()
    return redirect("/store")

@app.route("/dashboard")
def dashboard():
    if "user" not in session:
        return redirect("/")
    db_mode = "PostgreSQL" if (DATABASE_URL and psycopg2) else "SQLite"
    tid = session.get("tenant_id", 1)
    role = session.get("role", "Admin")
    db = get_db()
    tenant = db.execute("SELECT * FROM tenants WHERE id = ?", (tid,)).fetchone() or {"name": "Biniyam HQ"}
    patients = db.execute("SELECT * FROM patients WHERE tenant_id = ? ORDER BY id DESC LIMIT 20", (tid,)).fetchall()
    shop_items = db.execute("SELECT * FROM shop_items WHERE tenant_id = ? ORDER BY id DESC LIMIT 20", (tid,)).fetchall()
    sales = db.execute("SELECT * FROM pos_sales WHERE tenant_id = ? ORDER BY id DESC LIMIT 20", (tid,)).fetchall()
    ledger = db.execute("SELECT * FROM ifmis_ledger WHERE tenant_id = ? ORDER BY id DESC LIMIT 20", (tid,)).fetchall()
    bank_txs = db.execute("SELECT * FROM bank_reconciliation WHERE tenant_id = ? ORDER BY id DESC LIMIT 20", (tid,)).fetchall()
    all_tenants = db.execute("SELECT * FROM tenants ORDER BY id ASC").fetchall() if role == "SuperAdmin" else []
    bank_bal = sum(b["amount"] if "Credit" in (b["tx_direction"] or "") else -b["amount"] for b in bank_txs if b["signatory_status"] == "Authorized")
    book_bal = sum(l["amount"] if "Income" in (l["tx_type"] or "") else -l["amount"] for l in ledger)
    db.close()
    return render_template_string(DASHBOARD_HTML, tenant=tenant, patients=patients, shop_items=shop_items, sales=sales, ledger=ledger, bank_txs=bank_txs, bank_balance=bank_bal, variance=bank_bal-book_bal, all_tenants=all_tenants, role=role, db_mode=db_mode)

@app.route("/create_tenant", methods=["POST"])
def create_tenant():
    if session.get("role") != "SuperAdmin":
        return redirect("/dashboard")
    name = request.form.get("name", "").strip()
    org_type = request.form.get("org_type", "Retail / Shop")
    username = request.form.get("username", "").strip()
    pw = hashlib.sha256(request.form.get("password", "").strip().encode()).hexdigest()
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    db = get_db()
    db.execute("INSERT INTO tenants (name, org_type, plan, status, created_at) VALUES (?, ?, ?, ?, ?)", (name, org_type, "Enterprise", "Active", now))
    nt = db.execute("SELECT id FROM tenants WHERE name = ? ORDER BY id DESC LIMIT 1", (name,)).fetchone()
    if nt:
        db.execute("INSERT INTO users (tenant_id, username, password, role, full_name) VALUES (?, ?, ?, ?, ?)", (nt["id"], username, pw, "Admin", f"{name} Admin"))
    db.commit()
    db.close()
    return redirect("/dashboard")

@app.route("/add_shop_item", methods=["POST"])
def add_shop_item():
    if "user" not in session:
        return redirect("/")
    tid = session.get("tenant_id", 1)
    db = get_db()
    db.execute("INSERT INTO shop_items (tenant_id, name, category, price, stock, created_at) VALUES (?, ?, ?, ?, ?, ?)", (tid, request.form.get("name"), request.form.get("category"), float(request.form.get("price", 0)), int(request.form.get("stock", 1)), datetime.now().strftime("%Y-%m-%d %H:%M")))
    db.commit()
    db.close()
    return redirect("/dashboard")

@app.route("/add_patient", methods=["POST"])
def add_patient():
    if "user" not in session:
        return redirect("/")
    tid = session.get("tenant_id", 1)
    db = get_db()
    db.execute("INSERT INTO patients (tenant_id, mrn, full_name, age, gender, department, diagnosis, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (tid, request.form.get("mrn"), request.form.get("full_name"), int(request.form.get("age", 0)), request.form.get("gender"), request.form.get("department"), request.form.get("diagnosis"), datetime.now().strftime("%Y-%m-%d %H:%M")))
    db.commit()
    db.close()
    return redirect("/dashboard")

@app.route("/add_sale", methods=["POST"])
def add_sale():
    if "user" not in session:
        return redirect("/")
    tid = session.get("tenant_id", 1)
    item = request.form.get("item_name")
    cat = request.form.get("category")
    qty = int(request.form.get("qty", 1))
    price = float(request.form.get("total_price", 0))
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    vno = f"POS-{random.randint(10000, 99999)}"
    db = get_db()
    db.execute("INSERT INTO pos_sales (tenant_id, item_name, category, qty, total_price, created_at) VALUES (?, ?, ?, ?, ?, ?)", (tid, item, cat, qty, price, now))
    db.execute("INSERT INTO ifmis_ledger (tenant_id, voucher_no, description, tx_type, amount, auth_status, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)", (tid, vno, f"POS: {item} (x{qty})", "Income (ገቢ)", price, "Approved", now))
    db.commit()
    db.close()
    return redirect("/dashboard")

@app.route("/add_ledger", methods=["POST"])
def add_ledger():
    if "user" not in session:
        return redirect("/")
    tid = session.get("tenant_id", 1)
    db = get_db()
    db.execute("INSERT INTO ifmis_ledger (tenant_id, voucher_no, description, tx_type, amount, auth_status, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)", (tid, request.form.get("voucher_no"), request.form.get("description"), request.form.get("tx_type"), float(request.form.get("amount", 0)), "Approved", datetime.now().strftime("%Y-%m-%d %H:%M")))
    db.commit()
    db.close()
    return redirect("/dashboard")

@app.route("/reconcile_bank", methods=["POST"])
def reconcile_bank():
    if "user" not in session:
        return redirect("/")
    tid = session.get("tenant_id", 1)
    bank = request.form.get("bank_name")
    ft = request.form.get("ft_reference", "").strip()
    acc = request.form.get("account_no", "").strip()
    amt = float(request.form.get("amount", 0))
    drc = request.form.get("tx_direction")
    sig = request.form.get("signatory_status", "Authorized")
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    db = get_db()
    m = db.execute("SELECT voucher_no FROM ifmis_ledger WHERE tenant_id = ? AND (voucher_no = ? OR amount = ?) LIMIT 1", (tid, ft, amt)).fetchone()
    status = "Reconciled (ተስታርቋል)" if (m and sig == "Authorized") else "Unmatched (በIFMIS ያልተገኘ)"
    mv = m["voucher_no"] if m else "-"
    try:
        db.execute("INSERT INTO bank_reconciliation (tenant_id, bank_name, ft_reference, account_no, amount, tx_direction, signatory_status, reconciled_status, matched_voucher, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", (tid, bank, ft, acc, amt, drc, sig, status, mv, now))
        db.commit()
    except Exception:
        pass
    db.close()
    return redirect("/dashboard")

@app.route("/post_bank_to_ifmis/<int:bank_id>")
def post_bank_to_ifmis(bank_id):
    if "user" not in session:
        return redirect("/")
    tid = session.get("tenant_id", 1)
    db = get_db()
    b = db.execute("SELECT * FROM bank_reconciliation WHERE id = ? AND tenant_id = ?", (bank_id, tid)).fetchone()
    if b and b["signatory_status"] == "Authorized":
        tt = "Income (ገቢ)" if "Credit" in (b["tx_direction"] or "") else "Expense (ወጪ)"
        db.execute("INSERT INTO ifmis_ledger (tenant_id, voucher_no, description, tx_type, amount, auth_status, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)", (tid, b["ft_reference"], f"Bank Auto-Post ({b['bank_name']})", tt, b["amount"], "Approved", datetime.now().strftime("%Y-%m-%d %H:%M")))
        db.execute("UPDATE bank_reconciliation SET reconciled_status = 'Reconciled (ተስታርቋል)', matched_voucher = ? WHERE id = ?", (b["ft_reference"], bank_id))
        db.commit()
    db.close()
    return redirect("/dashboard")

@app.route("/upload_bank_csv", methods=["POST"])
def upload_bank_csv():
    if "user" not in session:
        return redirect("/")
    file = request.files.get("csv_file")
    if not file:
        return redirect("/dashboard")
    tid = session.get("tenant_id", 1)
    bank = request.form.get("bank_name", "CBE")
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    stream = io.StringIO(file.stream.read().decode("utf-8-sig"), newline=None)
    reader = csv.reader(stream)
    next(reader, None)
    db = get_db()
    for row in reader:
        if len(row) < 3:
            continue
        ft, acc = row[0].strip(), row[1].strip()
        try:
            amt = float(row[2].replace(",", "").strip())
        except ValueError:
            continue
        drc = row[3].strip() if len(row) > 3 else "Credit (ገቢ)"
        m = db.execute("SELECT voucher_no FROM ifmis_ledger WHERE tenant_id = ? AND (voucher_no = ? OR amount = ?) LIMIT 1", (tid, ft, amt)).fetchone()
        st = "Reconciled (ተስታርቋል)" if m else "Unmatched (በIFMIS ያልተገኘ)"
        mv = m["voucher_no"] if m else "-"
        try:
            db.execute("INSERT INTO bank_reconciliation (tenant_id, bank_name, ft_reference, account_no, amount, tx_direction, signatory_status, reconciled_status, matched_voucher, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", (tid, bank, ft, acc, amt, drc, "Authorized", st, mv, now))
        except Exception:
            pass
    db.commit()
    db.close()
    return redirect("/dashboard")

@app.route("/reconciliation_report")
def reconciliation_report():
    if "user" not in session:
        return redirect("/")
    tid = session.get("tenant_id", 1)
    db = get_db()
    tenant = db.execute("SELECT * FROM tenants WHERE id = ?", (tid,)).fetchone() or {"name": "Biniyam HQ"}
    ledger = db.execute("SELECT * FROM ifmis_ledger WHERE tenant_id = ?", (tid,)).fetchall()
    bank_txs = db.execute("SELECT * FROM bank_reconciliation WHERE tenant_id = ? ORDER BY id DESC", (tid,)).fetchall()
    db.close()
    bank_bal = sum(b["amount"] if "Credit" in (b["tx_direction"] or "") else -b["amount"] for b in bank_txs if b["signatory_status"] == "Authorized")
    book_bal = sum(l["amount"] if "Income" in (l["tx_type"] or "") else -l["amount"] for l in ledger)
    return render_template_string(REPORT_HTML, tenant=tenant, bank_txs=bank_txs, bank_balance=bank_bal, book_balance=book_bal, variance=bank_bal-book_bal)

@app.route("/tv")
def tv_display():
    tid = session.get("tenant_id", 1)
    db = get_db()
    patients = db.execute("SELECT * FROM patients WHERE tenant_id = ? ORDER BY id DESC LIMIT 10", (tid,)).fetchall()
    db.close()
    return render_template_string(TV_HTML, patients=patients)

@app.route("/health")
def health():
    return jsonify({"status": "healthy", "version": "v6.0"})

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

from tibeb_ai_6lang_lab_addon import tibeb_ai_bp
app.register_blueprint(tibeb_ai_bp)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)
