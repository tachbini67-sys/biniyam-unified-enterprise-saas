import sqlite3
import uuid
from datetime import datetime
from flask import Flask, request, redirect, url_for, render_template_string, jsonify

app = Flask(__name__)
DB_NAME = "bini_enterprise_65.db"

def get_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    c = conn.cursor()

    # 1. Shop & POS Products
    c.execute("""
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            price REAL NOT NULL,
            stock INTEGER NOT NULL DEFAULT 10,
            category TEXT DEFAULT 'አጠቃላይ'
        )
    """)

    # 2. Tibeb BiniAI Hospital Records
    c.execute("""
        CREATE TABLE IF NOT EXISTS patients (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            phone TEXT NOT NULL,
            symptoms TEXT NOT NULL,
            ai_triage TEXT NOT NULL,
            fee REAL DEFAULT 300,
            status TEXT DEFAULT 'በመጠባበቅ ላይ',
            created_at TEXT NOT NULL
        )
    """)

    # 3. EthioQueue Tickets
    c.execute("""
        CREATE TABLE IF NOT EXISTS queue_tickets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ticket_no TEXT NOT NULL,
            customer_name TEXT NOT NULL,
            service_type TEXT NOT NULL,
            status TEXT DEFAULT 'በመጠባበቅ ላይ',
            created_at TEXT NOT NULL
        )
    """)

    # 4. Unified Payments & Receipts (Telebirr / Bank)
    c.execute("""
        CREATE TABLE IF NOT EXISTS payments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            receipt_no TEXT UNIQUE NOT NULL,
            customer_name TEXT NOT NULL,
            phone TEXT NOT NULL,
            service_item TEXT NOT NULL,
            amount REAL NOT NULL,
            payment_method TEXT NOT NULL,
            tx_ref TEXT UNIQUE NOT NULL,
            status TEXT DEFAULT 'ተረጋግጧል',
            created_at TEXT NOT NULL
        )
    """)

    # Seed sample products if empty
    c.execute("SELECT COUNT(*) FROM products")
    if c.fetchone()[0] == 0:
        sample_products = [
            ("BINIAI SaaS ወርሃዊ ክፍያ", 1500.0, 999, "ሶፍትዌር"),
            ("POS ፕሪንተር (Thermal)", 4500.0, 15, "ሃርድዌር"),
            ("የህክምና ምርመራ ካርድ", 300.0, 999, "ሆስፒታል"),
            ("ስማርት ስልክ ቻርጀር", 850.0, 40, "ኤሌክትሮኒክስ"),
        ]
        c.executemany(
            "INSERT INTO products (name, price, stock, category) VALUES (?, ?, ?, ?)",
            sample_products
        )

    conn.commit()
    conn.close()

# Shared Base Layout with Navigation
BASE_HTML = """
<!DOCTYPE html>
<html lang="am">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>BINIAI Unified Enterprise SaaS</title>
    <style>
        * { box-sizing: border-box; font-family: 'Segoe UI', Tahoma, sans-serif; }
        body { margin: 0; background: #f4f7fb; color: #1e293b; }
        header {
            background: #0d47a1;
            color: #fff;
            padding: 14px 24px;
            display: flex;
            flex-wrap: wrap;
            justify-content: space-between;
            align-items: center;
        }
        header h1 { margin: 0; font-size: 1.3rem; }
        nav { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 6px; }
        nav a {
            color: #fff;
            text-decoration: none;
            background: rgba(255,255,255,0.16);
            padding: 7px 14px;
            border-radius: 6px;
            font-size: 0.92rem;
            transition: 0.2s;
        }
        nav a:hover, nav a.active { background: #1976d2; }
        .container { max-width: 1120px; margin: 22px auto; padding: 0 16px; }
        .card {
            background: #fff;
            border-radius: 10px;
            padding: 20px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.06);
            margin-bottom: 20px;
        }
        .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(230px, 1fr)); gap: 16px; }
        .stat-box {
            background: linear-gradient(135deg, #1565c0, #0d47a1);
            color: #fff;
            padding: 18px;
            border-radius: 10px;
        }
        .stat-box h3 { margin: 0 0 6px; font-size: 0.95rem; opacity: 0.9; }
        .stat-box .num { font-size: 1.8rem; font-weight: bold; }
        label { display: block; font-weight: 600; margin: 10px 0 4px; font-size: 0.92rem; }
        input, select, textarea {
            width: 100%;
            padding: 10px 12px;
            border: 1px solid #cbd5e1;
            border-radius: 6px;
            font-size: 0.95rem;
        }
        button, .btn {
            display: inline-block;
            background: #0d6efd;
            color: #fff;
            border: none;
            padding: 10px 16px;
            border-radius: 6px;
            font-size: 0.95rem;
            cursor: pointer;
            text-decoration: none;
            margin-top: 10px;
        }
        button:hover, .btn:hover { background: #0b5ed7; }
        .btn-success { background: #198754; }
        .btn-danger { background: #dc3545; }
        .btn-sm { padding: 5px 10px; font-size: 0.85rem; margin-top: 0; }
        table { width: 100%; border-collapse: collapse; margin-top: 12px; }
        th, td { padding: 10px 12px; border-bottom: 1px solid #e2e8f0; text-align: left; font-size: 0.92rem; }
        th { background: #0d6efd; color: #fff; }
        .badge {
            display: inline-block;
            padding: 3px 8px;
            border-radius: 12px;
            font-size: 0.8rem;
            font-weight: 600;
            background: #d1e7dd;
            color: #0f5132;
        }
        .badge-warn { background: #fff3cd; color: #664d03; }
        .msg {
            background: #d1e7dd;
            color: #0f5132;
            padding: 10px 14px;
            border-radius: 6px;
            margin-bottom: 16px;
        }
        .err { background: #f8d7da; color: #842029; }
        @media print {
            header, .no-print { display: none !important; }
            body { background: #fff; }
            .card { box-shadow: none; border: 1px solid #ccc; }
        }
    </style>
</head>
<body>
<header>
    <h1>BINIAI Unified Enterprise SaaS</h1>
    <nav>
        <a href="{{ url_for('dashboard') }}">ዋና ዳሽቦርድ</a>
        <a href="{{ url_for('shop') }}">ሱቅ (Shop & POS)</a>
        <a href="{{ url_for('hospital') }}">ጥበብ ቢኒ ኤአይ ሆስፒታል</a>
        <a href="{{ url_for('queue_page') }}">EthioQueue (ተራ)</a>
        <a href="{{ url_for('payments') }}">ክፍያና ደረሰኝ</a>
    </nav>
</header>
<div class="container">
    {% if msg %}
        <div class="msg {{ 'err' if is_err else '' }}">{{ msg }}</div>
    {% endif %}
    {{ content | safe }}
</div>
</body>
</html>
"""

def render_page(content, msg=None, is_err=False):
    return render_template_string(BASE_HTML, content=content, msg=msg, is_err=is_err)

# ---------------- 1. DASHBOARD ----------------
@app.route("/")
def dashboard():
    conn = get_db()
    total_sales = conn.execute("SELECT COALESCE(SUM(amount), 0) FROM payments").fetchone()[0]
    total_products = conn.execute("SELECT COUNT(*) FROM products").fetchone()[0]
    waiting_patients = conn.execute("SELECT COUNT(*) FROM patients WHERE status='በመጠባበቅ ላይ'").fetchone()[0]
    waiting_queue = conn.execute("SELECT COUNT(*) FROM queue_tickets WHERE status='በመጠባበቅ ላይ'").fetchone()[0]
    recent_payments = conn.execute("SELECT * FROM payments ORDER BY id DESC LIMIT 5").fetchall()
    conn.close()

    rows = "".join([
        f"<tr><td>{p['receipt_no']}</td><td>{p['customer_name']}</td><td>{p['service_item']}</td>"
        f"<td>{p['amount']:,.2f} ብር</td><td>{p['payment_method']}</td>"
        f"<td><a class='btn btn-sm' href='/receipt/{p['receipt_no']}'>ደረሰኝ እይ</a></td></tr>"
        for p in recent_payments
    ]) or "<tr><td colspan='6'>ምንም ክፍያ አልተመዘገበም።</td></tr>"

    content = f"""
    <div class="grid">
        <div class="stat-box"><h3>ጠቅላላ የተረጋገጠ ገቢ</h3><div class="num">{total_sales:,.2f} ብር</div></div>
        <div class="stat-box"><h3>በሱቅ ያሉ እቃዎች</h3><div class="num">{total_products}</div></div>
        <div class="stat-box"><h3>ሆስፒታል በመጠባበቅ ላይ</h3><div class="num">{waiting_patients}</div></div>
        <div class="stat-box"><h3>EthioQueue ተራ</h3><div class="num">{waiting_queue}</div></div>
    </div>
    <div class="card" style="margin-top:20px;">
        <h2>ፈጣን መዳረሻ (Quick Actions)</h2>
        <a class="btn" href="/shop">ወደ ሱቅ & POS ግባ</a>
        <a class="btn btn-success" href="/hospital">ታካሚ መዝግብ (Tibeb BiniAI)</a>
        <a class="btn" href="/queue">የተራ ቁጥር አውጣ (EthioQueue)</a>
        <a class="btn" href="/payments">አዲስ ክፍያ አረጋግጥ</a>
    </div>
    <div class="card">
        <h2>የቅርብ ጊዜ ክፍያዎች</h2>
        <table>
            <tr><th>ደረሰኝ ቁ.</th><th>ደንበኛ</th><th>አገልግሎት</th><th>መጠን</th><th>ዘዴ</th><th>ደረሰኝ</th></tr>
            {rows}
        </table>
    </div>
    """
    return render_page(content)

# ---------------- 2. SHOP & POS ----------------
@app.route("/shop", methods=["GET", "POST"])
def shop():
    conn = get_db()
    msg = None
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        price = float(request.form.get("price", 0))
        stock = int(request.form.get("stock", 0))
        category = request.form.get("category", "አጠቃላይ").strip()
        if name and price > 0:
            conn.execute(
                "INSERT INTO products (name, price, stock, category) VALUES (?, ?, ?, ?)",
                (name, price, stock, category)
            )
            conn.commit()
            msg = f"'{name}' ወደ ሱቅ በተሳካ ሁኔታ ተጨምሯል።"

    products = conn.execute("SELECT * FROM products ORDER BY id DESC").fetchall()
    conn.close()

    rows = "".join([
        f"<tr><td>{p['id']}</td><td>{p['name']}</td><td>{p['category']}</td>"
        f"<td>{p['price']:,.2f} ብር</td><td>{p['stock']}</td>"
        f"<td><a class='btn btn-sm btn-success' href='/payments?item={p['name']}&amount={p['price']}'>ሽያጭና ክፍያ ፈጽም</a></td></tr>"
        for p in products
    ])

    content = f"""
    <div class="card">
        <h2>ዋናው ሱቅ (Shop & POS) - አዲስ እቃ መመዝገብ</h2>
        <form method="POST">
            <div class="grid">
                <div><label>የእቃው/አገልግሎቱ ስም</label><input name="name" required placeholder="ምሳሌ፡ ላፕቶፕ"></div>
                <div><label>ዋጋ (በብር)</label><input name="price" type="number" step="0.01" required placeholder="1500"></div>
                <div><label>ብዛት (Stock)</label><input name="stock" type="number" required value="10"></div>
                <div><label>ምድብ</label><input name="category" value="አጠቃላይ"></div>
            </div>
            <button type="submit">እቃ መዝግብ</button>
        </form>
    </div>
    <div class="card">
        <h2>የሱቅ እቃዎች ዝርዝር (POS)</h2>
        <table>
            <tr><th>ID</th><th>ስም</th><th>ምድብ</th><th>ዋጋ</th><th>ብዛት</th><th>ተግባር</th></tr>
            {rows}
        </table>
    </div>
    """
    return render_page(content, msg=msg)

# ---------------- 3. TIBEB BINIAI HOSPITAL ----------------
def simple_ai_triage(symptoms):
    s = symptoms.lower()
    if any(k in s for k in ["ደም", "መተንፈስ", "ልብ", "ራስ ምታት", "emergency", "bleeding", "chest", "breath"]):
        return "ከፍተኛ ትኩረት (Urgent) - ወደ ድንገተኛ ክፍል ይላክ"
    if any(k in s for k in ["ትኩሳት", "ሳል", "fever", "cough", "ሆድ"]):
        return "መካከለኛ (Moderate) - ወደ ጠቅላላ ሐኪም ይላክ"
    return "መደበኛ (Routine) - ወደ መደበኛ ምርመራ ክፍል ይላክ"

@app.route("/hospital", methods=["GET", "POST"])
def hospital():
    conn = get_db()
    msg = None
    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        phone = request.form.get("phone", "").strip()
        symptoms = request.form.get("symptoms", "").strip()
        fee = float(request.form.get("fee", 300))
        if full_name and symptoms:
            ai_triage = simple_ai_triage(symptoms)
            now = datetime.now().strftime("%Y-%m-%d %H:%M")
            conn.execute(
                "INSERT INTO patients (full_name, phone, symptoms, ai_triage, fee, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                (full_name, phone, symptoms, ai_triage, fee, now)
            )
            conn.commit()
            msg = f"ታካሚ '{full_name}' ተመዝግቧል። AI ግምገማ: {ai_triage}"

    patients = conn.execute("SELECT * FROM patients ORDER BY id DESC").fetchall()
    conn.close()

    rows = "".join([
        f"<tr><td>{pt['id']}</td><td>{pt['full_name']}</td><td>{pt['phone']}</td>"
        f"<td>{pt['symptoms']}</td><td><span class='badge badge-warn'>{pt['ai_triage']}</span></td>"
        f"<td>{pt['fee']:,.2f} ብር</td>"
        f"<td><a class='btn btn-sm btn-success' href='/payments?name={pt['full_name']}&phone={pt['phone']}&item=የህክምና ምርመራ&amount={pt['fee']}'>ክፍያ ፈጽም</a></td></tr>"
        for pt in patients
    ]) or "<tr><td colspan='7'>ምንም ታካሚ አልተመዘገበም።</td></tr>"

    content = f"""
    <div class="card">
        <h2>ጥበብ ቢኒ ኤአይ ሆስፒታል (Tibeb BiniAI Hospital)</h2>
        <form method="POST">
            <div class="grid">
                <div><label>የታካሚ ሙሉ ስም</label><input name="full_name" required placeholder="ምሳሌ፡ ሃና ታደሰ"></div>
                <div><label>ስልክ ቁጥር</label><input name="phone" required placeholder="09xxxxxxxx"></div>
                <div><label>የምርመራ ክፍያ (ብር)</label><input name="fee" type="number" value="300"></div>
            </div>
            <label>የህመም ምልክቶች (AI Triage ለመስራት)</label>
            <textarea name="symptoms" rows="2" required placeholder="ምሳሌ፡ ትኩሳት፣ ሳል ወይም መተንፈስ መቸገር..."></textarea>
            <button type="submit" class="btn-success">ታካሚ መዝግብ እና AI ግምገማ አውጣ</button>
        </form>
    </div>
    <div class="card">
        <h2>የተመዘገቡ ታካሚዎች</h2>
        <table>
            <tr><th>ID</th><th>ስም</th><th>ስልክ</th><th>ምልክቶች</th><th>AI Triage</th><th>ክፍያ</th><th>ተግባር</th></tr>
            {rows}
        </table>
    </div>
    """
    return render_page(content, msg=msg)

# ---------------- 4. ETHIOQUEUE ----------------
@app.route("/queue", methods=["GET", "POST"])
def queue_page():
    conn = get_db()
    msg = None
    if request.method == "POST":
        action = request.form.get("action")
        if action == "add":
            customer_name = request.form.get("customer_name", "").strip()
            service_type = request.form.get("service_type", "አጠቃላይ አገልግሎት")
            count = conn.execute("SELECT COUNT(*) FROM queue_tickets").fetchone()[0] + 1
            ticket_no = f"EQ-{count:03d}"
            now = datetime.now().strftime("%H:%M:%S")
            conn.execute(
                "INSERT INTO queue_tickets (ticket_no, customer_name, service_type, created_at) VALUES (?, ?, ?, ?)",
                (ticket_no, customer_name, service_type, now)
            )
            conn.commit()
            msg = f"የተራ ቁጥር {ticket_no} ለ {customer_name} ተሰጥቷል።"
        elif action == "call_next":
            nxt = conn.execute(
                "SELECT * FROM queue_tickets WHERE status='በመጠባበቅ ላይ' ORDER BY id ASC LIMIT 1"
            ).fetchone()
            if nxt:
                conn.execute("UPDATE queue_tickets SET status='እየተስተናገደ ነው' WHERE id=?", (nxt["id"],))
                conn.commit()
                msg = f"ቀጣይ ተራ ተጠርቷል: {nxt['ticket_no']} ({nxt['customer_name']})"
            else:
                msg = "በመጠባበቅ ላይ ያለ ተራ የለም።"

    tickets = conn.execute("SELECT * FROM queue_tickets ORDER BY id DESC LIMIT 20").fetchall()
    conn.close()

    rows = "".join([
        f"<tr><td><strong>{t['ticket_no']}</strong></td><td>{t['customer_name']}</td>"
        f"<td>{t['service_type']}</td><td>{t['created_at']}</td>"
        f"<td><span class='badge {'badge-warn' if t['status']=='በመጠባበቅ ላይ' else ''}'>{t['status']}</span></td></tr>"
        for t in tickets
    ]) or "<tr><td colspan='5'>ምንም ተራ የለም።</td></tr>"

    content = f"""
    <div class="card">
        <h2>EthioQueue - የተራ ማስተዳደሪያ ስርዓት</h2>
        <form method="POST">
            <input type="hidden" name="action" value="add">
            <div class="grid">
                <div><label>የደንበኛ ስም</label><input name="customer_name" required placeholder="ምሳሌ፡ አበበ ከበደ"></div>
                <div>
                    <label>የአገልግሎት ክፍል</label>
                    <select name="service_type">
                        <option>ሱቅ / POS</option>
                        <option>ሆስፒታል / ህክምና</option>
                        <option>ክፍያና ደረሰኝ</option>
                        <option>አጠቃላይ አገልግሎት</option>
                    </select>
                </div>
            </div>
            <button type="submit">አዲስ የተራ ቁጥር አውጣ</button>
        </form>
        <form method="POST" style="margin-top:10px;">
            <input type="hidden" name="action" value="call_next">
            <button type="submit" class="btn-success">ቀጣይ ደንበኛ ጥራ (Call Next)</button>
        </form>
    </div>
    <div class="card">
        <h2>የተራ ዝርዝር</h2>
        <table>
            <tr><th>ተራ ቁ.</th><th>ደንበኛ</th><th>አገልግሎት</th><th>ሰዓት</th><th>ሁኔታ</th></tr>
            {rows}
        </table>
    </div>
    """
    return render_page(content, msg=msg)

# ---------------- 5. PAYMENTS & RECEIPTS ----------------
@app.route("/payments", methods=["GET", "POST"])
def payments():
    conn = get_db()
    msg = None
    is_err = False

    prefill_name = request.args.get("name", "")
    prefill_phone = request.args.get("phone", "")
    prefill_item = request.args.get("item", "")
    prefill_amount = request.args.get("amount", "1500")

    if request.method == "POST":
        customer_name = request.form.get("customer_name", "").strip()
        phone = request.form.get("phone", "").strip()
        service_item = request.form.get("service_item", "").strip()
        amount = float(request.form.get("amount", 0))
        payment_method = request.form.get("payment_method", "ቴሌብር (Telebirr)")
        tx_ref = request.form.get("tx_ref", "").strip().upper()

        # Check duplicate TX reference
        existing = conn.execute("SELECT id FROM payments WHERE tx_ref=?", (tx_ref,)).fetchone()
        if existing:
            msg = f"ስህተት፡ የክፍያ ማረጋገጫ ቁጥር ({tx_ref}) ቀደም ብሎ ጥቅም ላይ ውሏል!"
            is_err = True
        else:
            receipt_no = f"BINI-{uuid.uuid4().hex[:6].upper()}"
            now = datetime.now().strftime("%Y-%m-%d %H:%M")
            conn.execute("""
                INSERT INTO payments (receipt_no, customer_name, phone, service_item, amount, payment_method, tx_ref, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (receipt_no, customer_name, phone, service_item, amount, payment_method, tx_ref, now))
            conn.commit()
            conn.close()
            return redirect(url_for("receipt", receipt_no=receipt_no))

    all_payments = conn.execute("SELECT * FROM payments ORDER BY id DESC").fetchall()
    conn.close()

    rows = "".join([
        f"<tr><td>{p['receipt_no']}</td><td>{p['customer_name']}</td><td>{p['amount']:,.2f} ብር</td>"
        f"<td>{p['payment_method']}</td><td>{p['tx_ref']}</td>"
        f"<td><span class='badge'>{p['status']}</span></td>"
        f"<td><a class='btn btn-sm' href='/receipt/{p['receipt_no']}'>አትም / እይ</a></td></tr>"
        for p in all_payments
    ]) or "<tr><td colspan='7'>ምንም ክፍያ አልተመዘገበም።</td></tr>"

    content = f"""
    <div class="card">
        <h2>አዲስ ክፍያ መመዝገብ እና ማረጋገጥ</h2>
        <form method="POST">
            <label>የደንበኛ ሙሉ ስም</label>
            <input name="customer_name" required value="{prefill_name}" placeholder="ምሳሌ፡ አበበ ከበደ">

            <label>ስልክ ቁጥር</label>
            <input name="phone" required value="{prefill_phone}" placeholder="09xxxxxxxx">

            <label>የአገልግሎት አይነት / እቃ</label>
            <input name="service_item" required value="{prefill_item}" placeholder="ምሳሌ፡ SaaS ወርሃዊ ክፍያ">

            <label>የገንዘብ መጠን (በብር)</label>
            <input name="amount" type="number" step="0.01" required value="{prefill_amount}">

            <label>የክፍያ ዘዴ</label>
            <select name="payment_method">
                <option>ቴሌብር (Telebirr)</option>
                <option>የኢትዮጵያ ንግድ ባንክ (CBE)</option>
                <option>አዋሽ ባንክ</option>
                <option>ዳሽን ባንክ</option>
                <option>አቢሲኒያ ባንክ</option>
            </select>

            <label>የክፍያ ማረጋገጫ ቁጥር (Transaction Reference / ID)</label>
            <input name="tx_ref" required placeholder="ምሳሌ፡ TX123456789">

            <button type="submit" style="width:100%;">ክፍያ አረጋግጥ እና ደረሰኝ አውጣ</button>
        </form>
    </div>

    <div class="card">
        <h2>የቅርብ ጊዜ ክፍያዎች</h2>
        <table>
            <tr><th>ደረሰኝ ቁ.</th><th>ደንበኛ</th><th>መጠን (ብር)</th><th>ዘዴ</th><th>ማረጋገጫ ቁ.</th><th>ሁኔታ</th><th>ደረሰኝ</th></tr>
            {rows}
        </table>
    </div>
    """
    return render_page(content, msg=msg, is_err=is_err)

@app.route("/receipt/<receipt_no>")
def receipt(receipt_no):
    conn = get_db()
    p = conn.execute("SELECT * FROM payments WHERE receipt_no=?", (receipt_no,)).fetchone()
    conn.close()
    if not p:
        return render_page("<div class='card'><h2>ደረሰኙ አልተገኘም።</h2></div>", is_err=True)

    content = f"""
    <div class="card" style="max-width:520px; margin:auto; border:2px dashed #0d47a1;">
        <h2 style="text-align:center; color:#0d47a1; margin-top:0;">BINIAI Unified Enterprise SaaS</h2>
        <p style="text-align:center; margin-top:-8px;">ኦፊሴላዊ የክፍያ ደረሰኝ (Official Receipt)</p>
        <hr>
        <p><strong>የደረሰኝ ቁጥር:</strong> {p['receipt_no']}</p>
        <p><strong>ቀንና ሰዓት:</strong> {p['created_at']}</p>
        <p><strong>የደንበኛ ስም:</strong> {p['customer_name']}</p>
        <p><strong>ስልክ ቁጥር:</strong> {p['phone']}</p>
        <p><strong>አገልግሎት / እቃ:</strong> {p['service_item']}</p>
        <p><strong>የክፍያ ዘዴ:</strong> {p['payment_method']}</p>
        <p><strong>ማረጋገጫ ቁጥር (TX ID):</strong> {p['tx_ref']}</p>
        <p style="font-size:1.25rem; color:#198754;"><strong>ጠቅላላ ክፍያ: {p['amount']:,.2f} ብር</strong></p>
        <p><strong>ሁኔታ:</strong> <span class="badge">{p['status']}</span></p>
        <hr>
        <div class="no-print" style="text-align:center;">
            <button onclick="window.print()" class="btn-success">ደረሰኝ አትም (Print)</button>
            <a class="btn" href="/payments">ወደ ክፍያዎች ተመለስ</a>
        </div>
    </div>
    """
    return render_page(content)

if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=5000, debug=True)
