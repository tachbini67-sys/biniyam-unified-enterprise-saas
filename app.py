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
app.secret_key = os.environ.get("SECRET_KEY", "biniai_enterprise_v51_super_secret_2026")

DATABASE_URL = os.environ.get("DATABASE_URL")
DB_NAME = "biniyam_enterprise_v51.db"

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
            status TEXT DEFAULT 'Waiting',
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

    db.commit()
    db.close()

# Run at module level so Gunicorn initializes Neon PostgreSQL tables automatically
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

LOGIN_HTML = """
<!DOCTYPE html>
<html lang="am">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>BINIAI Enterprise v5.1 - Login</title>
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
    </style>
</head>
<body>
    <div class="card">
        <h2>BINIAI Enterprise v5.1</h2>
        <p class="sub">Unified Cloud ERP, EHR & Queue Platform</p>
        {% if error %}<div class="err">{{ error }}</div>{% endif %}
        <form method="POST">
            <input type="text" name="username" placeholder="Username (admin)" required>
            <input type="password" name="password" placeholder="Password" required>
            <button type="submit">ግባ (Next -> 2FA)</button>
        </form>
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
    <title>BINIAI Enterprise v5.1 - Command Center</title>
    <style>
        body { font-family: 'Segoe UI', sans-serif; background: #0b1120; color: #f8fafc; margin: 0; }
        header { background: #1e293b; padding: 15px 25px; display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid #334155; }
        header h1 { margin: 0; font-size: 20px; color: #38bdf8; }
        .container { max-width: 1200px; margin: 25px auto; padding: 0 20px; }
        .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 15px; margin-bottom: 25px; }
        .stat { background: #1e293b; padding: 20px; border-radius: 12px; border: 1px solid #334155; }
        .stat h3 { margin: 0; font-size: 13px; color: #94a3b8; }
        .stat p { margin: 8px 0 0; font-size: 26px; font-weight: bold; color: #38bdf8; }
        .panel { background: #1e293b; padding: 20px; border-radius: 12px; border: 1px solid #334155; margin-bottom: 20px; }
        .panel h2 { margin-top: 0; font-size: 17px; color: #e2e8f0; border-bottom: 1px solid #334155; padding-bottom: 10px; }
        form.inline { display: flex; flex-wrap: wrap; gap: 10px; margin-bottom: 15px; }
        input, select { padding: 10px; border-radius: 6px; border: 1px solid #475569; background: #0f172a; color: #fff; }
        button { padding: 10px 18px; background: #0284c7; color: #fff; border: none; border-radius: 6px; cursor: pointer; font-weight: bold; }
        table { width: 100%; border-collapse: collapse; font-size: 14px; }
        th, td { padding: 10px; text-align: left; border-bottom: 1px solid #334155; }
        th { color: #94a3b8; }
        a.btn { background: #dc2626; color: #fff; padding: 8px 14px; border-radius: 6px; text-decoration: none; font-size: 13px; }
        a.tv { background: #7c3aed; color: #fff; padding: 8px 14px; border-radius: 6px; text-decoration: none; font-size: 13px; margin-right: 10px; }
    </style>
</head>
<body>
    <header>
        <h1>BINIAI Enterprise v5.1 — {{ tenant['name'] }}</h1>
        <div>
            <a href="/tv" target="_blank" class="tv">Smart TV Queue</a>
            <a href="/logout" class="btn">ውጣ (Logout)</a>
        </div>
    </header>
    <div class="container">
        <div class="grid">
            <div class="stat"><h3>ጠቅላላ ታካሚዎች (EHR)</h3><p>{{ patients|length }}</p></div>
            <div class="stat"><h3>የPOS ሽያጭ ብዛት</h3><p>{{ sales|length }}</p></div>
            <div class="stat"><h3>የIFMIS መዝገቦች</h3><p>{{ ledger|length }}</p></div>
            <div class="stat"><h3>የዳታቤዝ ሁኔታ</h3><p style="font-size:18px;color:#4ade80;">{{ db_mode }}</p></div>
        </div>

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
            <h2>🛒 ፋርማሲ እና ሱቅ ሽያጭ (Pharmacy & Shop POS)</h2>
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
                <tr><td>{{ s['item_name'] }}</td><td>{{ s['category'] }}</td><td>{{ s['qty'] }}</td><td>{{ s['total_price'] }}</td><td>{{ s['created_at'] }}</td></tr>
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
                <tr><td>{{ l['voucher_no'] }}</td><td>{{ l['description'] }}</td><td>{{ l['tx_type'] }}</td><td>{{ l['amount'] }}</td><td>{{ l['created_at'] }}</td></tr>
                {% endfor %}
            </table>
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
    db_mode = "Neon PostgreSQL (Permanent)" if (DATABASE_URL and psycopg2) else "Local SQLite"
    tenant_id = session.get("tenant_id", 1)
    db = get_db()
    t_cur = db.execute("SELECT * FROM tenants WHERE id = ?", (tenant_id,))
    tenant = t_cur.fetchone() or {"name": "Biniyam Unified Enterprise HQ"}
    patients = db.execute("SELECT * FROM patients ORDER BY id DESC LIMIT 20").fetchall()
    sales = db.execute("SELECT * FROM pos_sales ORDER BY id DESC LIMIT 20").fetchall()
    ledger = db.execute("SELECT * FROM ifmis_ledger ORDER BY id DESC LIMIT 20").fetchall()
    db.close()
    return render_template_string(DASHBOARD_HTML, tenant=tenant, patients=patients, sales=sales, ledger=ledger, db_mode=db_mode)

@app.route("/add_patient", methods=["POST"])
def add_patient():
    if "user" not in session:
        return redirect("/")
    db = get_db()
    db.execute(
        "INSERT INTO patients (tenant_id, mrn, full_name, age, gender, department, diagnosis, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (
            session.get("tenant_id", 1),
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
    log_action(session["user"], f"Added patient {request.form.get('full_name')}")
    return redirect("/dashboard")

@app.route("/add_sale", methods=["POST"])
def add_sale():
    if "user" not in session:
        return redirect("/")
    db = get_db()
    db.execute(
        "INSERT INTO pos_sales (tenant_id, item_name, category, qty, total_price, created_at) VALUES (?, ?, ?, ?, ?, ?)",
        (
            session.get("tenant_id", 1),
            request.form.get("item_name"),
            request.form.get("category"),
            int(request.form.get("qty", 1)),
            float(request.form.get("total_price", 0)),
            datetime.now().strftime("%Y-%m-%d %H:%M")
        )
    )
    db.commit()
    db.close()
    log_action(session["user"], f"Recorded sale {request.form.get('item_name')}")
    return redirect("/dashboard")

@app.route("/add_ledger", methods=["POST"])
def add_ledger():
    if "user" not in session:
        return redirect("/")
    db = get_db()
    db.execute(
        "INSERT INTO ifmis_ledger (tenant_id, voucher_no, description, tx_type, amount, created_at) VALUES (?, ?, ?, ?, ?, ?)",
        (
            session.get("tenant_id", 1),
            request.form.get("voucher_no"),
            request.form.get("description"),
            request.form.get("tx_type"),
            float(request.form.get("amount", 0)),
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
