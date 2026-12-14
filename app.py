from flask import Flask, request, render_template_string, redirect, url_for, session
import sqlite3
from datetime import datetime, timedelta
import uuid

app = Flask(__name__)
app.secret_key = "biniyam_super_secret_key_change_in_prod"
DB_NAME = "biniyam_saas.db"

def init_db():
    with sqlite3.connect(DB_NAME) as conn:
        c = conn.cursor()
        # 1. Tenants (Rented Shops & Hospitals)
        c.execute("""CREATE TABLE IF NOT EXISTS tenants (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        business_name TEXT NOT NULL,
                        business_type TEXT NOT NULL, -- 'shop' or 'hospital'
                        username TEXT UNIQUE NOT NULL,
                        password TEXT NOT NULL,
                        plan_days INTEGER DEFAULT 30,
                        expires_at TEXT NOT NULL,
                        is_active INTEGER DEFAULT 1)""")
        
        # 2. Subscription Payments (Chapa / Telebirr Simulation & Records)
        c.execute("""CREATE TABLE IF NOT EXISTS subscription_payments (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        tenant_id INTEGER NOT NULL,
                        provider TEXT NOT NULL, -- 'Telebirr' or 'Chapa'
                        tx_ref TEXT UNIQUE NOT NULL,
                        amount REAL NOT NULL,
                        days_added INTEGER NOT NULL,
                        paid_at TEXT NOT NULL,
                        FOREIGN KEY(tenant_id) REFERENCES tenants(id))""")

        # 3. Shop Inventory & Sales
        c.execute("""CREATE TABLE IF NOT EXISTS shop_items (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        tenant_id INTEGER NOT NULL,
                        item_name TEXT NOT NULL,
                        price REAL NOT NULL,
                        stock INTEGER NOT NULL,
                        FOREIGN KEY(tenant_id) REFERENCES tenants(id))""")

        c.execute("""CREATE TABLE IF NOT EXISTS shop_sales (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        tenant_id INTEGER NOT NULL,
                        item_name TEXT NOT NULL,
                        quantity INTEGER NOT NULL,
                        total_price REAL NOT NULL,
                        sold_at TEXT NOT NULL,
                        FOREIGN KEY(tenant_id) REFERENCES tenants(id))""")

        # 4. Hospital Module: Patients
        c.execute("""CREATE TABLE IF NOT EXISTS patients (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        tenant_id INTEGER NOT NULL,
                        full_name TEXT NOT NULL,
                        age INTEGER,
                        phone TEXT,
                        diagnosis TEXT,
                        created_at TEXT NOT NULL,
                        FOREIGN KEY(tenant_id) REFERENCES tenants(id))""")

        # 5. Hospital Module: Laboratory Tests
        c.execute("""CREATE TABLE IF NOT EXISTS lab_tests (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        tenant_id INTEGER NOT NULL,
                        patient_id INTEGER NOT NULL,
                        test_name TEXT NOT NULL,
                        result TEXT DEFAULT 'በመጠበቅ ላይ (Pending)',
                        tested_at TEXT NOT NULL,
                        FOREIGN KEY(tenant_id) REFERENCES tenants(id),
                        FOREIGN KEY(patient_id) REFERENCES patients(id))""")

        # 6. Hospital Module: Pharmacy Stock & Dispensing
        c.execute("""CREATE TABLE IF NOT EXISTS pharmacy_meds (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        tenant_id INTEGER NOT NULL,
                        med_name TEXT NOT NULL,
                        price REAL NOT NULL,
                        stock INTEGER NOT NULL,
                        FOREIGN KEY(tenant_id) REFERENCES tenants(id))""")

        c.execute("""CREATE TABLE IF NOT EXISTS pharmacy_sales (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        tenant_id INTEGER NOT NULL,
                        patient_id INTEGER NOT NULL,
                        med_name TEXT NOT NULL,
                        quantity INTEGER NOT NULL,
                        total_price REAL NOT NULL,
                        dispensed_at TEXT NOT NULL,
                        FOREIGN KEY(tenant_id) REFERENCES tenants(id),
                        FOREIGN KEY(patient_id) REFERENCES patients(id))""")
        conn.commit()

# --- HTML STYLING ---
BASE_STYLE = """
<style>
    body { font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background: #f1f5f9; margin: 0; padding: 0; color: #1e293b; }
    .navbar { background: #0f172a; color: white; padding: 15px 30px; display: flex; justify-content: space-between; align-items: center; }
    .navbar a { color: #38bdf8; text-decoration: none; margin-left: 15px; font-weight: bold; }
    .container { max-width: 1100px; margin: 25px auto; background: white; padding: 25px; border-radius: 8px; box-shadow: 0 2px 10px rgba(0,0,0,0.06); }
    h2, h3 { color: #0f172a; border-bottom: 2px solid #e2e8f0; padding-bottom: 8px; margin-top: 25px; }
    input, select, button { padding: 10px; margin: 5px 0; border-radius: 5px; border: 1px solid #cbd5e1; width: 100%; box-sizing: border-box; }
    button { background: #0284c7; color: white; border: none; font-weight: bold; cursor: pointer; }
    button:hover { background: #0369a1; }
    .btn-success { background: #16a34a; }
    .btn-success:hover { background: #15803d; }
    .btn-purple { background: #7c3aed; }
    .btn-purple:hover { background: #6d28d9; }
    .btn-warning { background: #d97706; }
    .btn-warning:hover { background: #b45309; }
    table { width: 100%; border-collapse: collapse; margin-top: 12px; font-size: 14px; }
    th, td { padding: 10px 12px; border-bottom: 1px solid #e2e8f0; text-align: left; }
    th { background: #f8fafc; color: #475569; }
    .badge { padding: 4px 8px; border-radius: 4px; font-size: 12px; font-weight: bold; }
    .badge-shop { background: #fef08a; color: #854d0e; }
    .badge-hospital { background: #bbf7d0; color: #166534; }
    .badge-pending { background: #fed7aa; color: #9a3412; }
    .badge-done { background: #bbf7d0; color: #166534; }
    .grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 20px; }
    .card-box { background: #f8fafc; padding: 15px; border-radius: 6px; border: 1px solid #e2e8f0; }
    .alert { padding: 12px; background: #fee2e2; color: #991b1b; border-radius: 5px; margin-bottom: 15px; }
    .success-msg { padding: 12px; background: #dcfce7; color: #166534; border-radius: 5px; margin-bottom: 15px; }
    .tabs { display: flex; gap: 10px; margin-bottom: 20px; border-bottom: 2px solid #cbd5e1; padding-bottom: 10px; }
    .tab-btn { background: #e2e8f0; color: #334155; padding: 10px 18px; border-radius: 5px; text-decoration: none; font-weight: bold; }
    .tab-btn.active { background: #0284c7; color: white; }
    .print-link { background: #475569; color: white; padding: 4px 10px; border-radius: 4px; text-decoration: none; font-size: 12px; }
    .print-link:hover { background: #1e293b; }
</style>
"""

@app.route("/", methods=["GET", "POST"])
def login():
    error = None
    expired_tenant_id = None
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]
        
        if username == "admin" and password == "admin123":
            session["role"] = "superadmin"
            return redirect(url_for("superadmin_dashboard"))
            
        with sqlite3.connect(DB_NAME) as conn:
            c = conn.cursor()
            c.execute("SELECT id, business_name, business_type, expires_at, is_active FROM tenants WHERE username=? AND password=?", (username, password))
            tenant = c.fetchone()
            
            if tenant:
                t_id, b_name, b_type, expires_at, is_active = tenant
                if not is_active or datetime.strptime(expires_at, "%Y-%m-%d") < datetime.now():
                    error = "የኪራይ ጊዜዎ አልቋል! አካውንትዎን ለማደስ ከታች ባለው ቁልፍ በTelebirr ወይም በChapa ይክፈሉ።"
                    expired_tenant_id = t_id
                else:
                    session["role"] = "tenant"
                    session["tenant_id"] = t_id
                    session["business_name"] = b_name
                    session["business_type"] = b_type
                    return redirect(url_for("tenant_dashboard"))
            else:
                error = "የተሳሳተ የተጠቃሚ ስም ወይም የይለፍ ቃል!"
                
    return render_template_string(BASE_STYLE + """
    <div class="navbar"><div><b>Biniyam Digital Market SaaS</b></div></div>
    <div class="container" style="max-width: 440px;">
        <h2 style="margin-top:0;">ወደ ሲስተም ይግቡ (Login)</h2>
        {% if error %}
            <div class="alert">{{ error }}</div>
            {% if expired_tenant_id %}
                <a href="/pay/{{ expired_tenant_id }}"><button type="button" class="btn-warning" style="margin-bottom:15px;">ኪራይ አድስ (Pay with Telebirr / Chapa)</button></a>
            {% endif %}
        {% endif %}
        <form method="POST">
            <label>የተጠቃሚ ስም (Username)</label>
            <input type="text" name="username" placeholder="admin ወይም የተከራይ ስም" required>
            <label>የይለፍ ቃል (Password)</label>
            <input type="password" name="password" placeholder="••••••••" required>
            <button type="submit">ግባ (Login)</button>
        </form>
        <p style="font-size: 13px; color: #64748b; margin-top: 15px;">
            <b>ለባለቤት (Super Admin):</b> Username: <code>admin</code> | Password: <code>admin123</code>
        </p>
    </div>
    """, error=error, expired_tenant_id=expired_tenant_id)

# --- TELEBIRR / CHAPA PAYMENT CHECKOUT PAGE ---
@app.route("/pay/<int:t_id>", methods=["GET", "POST"])
def pay_subscription(t_id):
    with sqlite3.connect(DB_NAME) as conn:
        c = conn.cursor()
        c.execute("SELECT business_name, business_type, expires_at FROM tenants WHERE id = ?", (t_id,))
        tenant = c.fetchone()
        if not tenant:
            return "Tenant not found", 404
            
        if request.method == "POST":
            provider = request.form["provider"] # Telebirr or Chapa
            days = int(request.form["days"])
            # Pricing: Shop = 500 ETB/month, Hospital = 1500 ETB/month
            rate = 500 if tenant[1] == "shop" else 1500
            amount = rate * (days / 30)
            tx_ref = f"BNM-{uuid.uuid4().hex[:8].upper()}"
            
            current_exp = datetime.strptime(tenant[2], "%Y-%m-%d")
            base_date = current_exp if current_exp > datetime.now() else datetime.now()
            new_expiry = (base_date + timedelta(days=days)).strftime("%Y-%m-%d")
            
            c.execute("UPDATE tenants SET expires_at = ?, is_active = 1 WHERE id = ?", (new_expiry, t_id))
            c.execute("INSERT INTO subscription_payments (tenant_id, provider, tx_ref, amount, days_added, paid_at) VALUES (?, ?, ?, ?, ?, ?)",
                      (t_id, provider, tx_ref, amount, days, datetime.now().strftime("%Y-%m-%d %H:%M")))
            conn.commit()
            
            return render_template_string(BASE_STYLE + """
            <div class="container" style="max-width: 480px; text-align: center;">
                <div class="success-msg"><h3>ክፍያዎ በተሳካ ሁኔታ ተፈጽሟል!</h3></div>
                <p><b>ድርጅት:</b> {{ b_name }}</p>
                <p><b>የክፍያ መንገድ:</b> {{ provider }}</p>
                <p><b>የተከፈለ ብር:</b> {{ amount }} ETB</p>
                <p><b>የደረሰኝ ቁጥር (Tx Ref):</b> <code>{{ tx_ref }}</code></p>
                <p><b>አዲስ የማብቂያ ቀን:</b> {{ new_expiry }}</p>
                <a href="/"><button type="button" class="btn-success">ወደ ሲስተም ተመልሰህ ግባ</button></a>
            </div>
            """, b_name=tenant[0], provider=provider, amount=amount, tx_ref=tx_ref, new_expiry=new_expiry)

    rate = 500 if tenant[1] == "shop" else 1500
    return render_template_string(BASE_STYLE + """
    <div class="navbar"><div><b>Biniyam Digital Market - የክፍያ ገጽ (Checkout)</b></div></div>
    <div class="container" style="max-width: 480px;">
        <h3 style="margin-top:0;">የኪራይ ክፍያ መፈጸሚያ ({{ tenant[0] }})</h3>
        <p>ወርሃዊ ታሪፍ: <b>{{ rate }} ብር (ETB)</b></p>
        <form method="POST">
            <label>የክፍያ ጊዜ ይምረጡ (Plan)</label>
            <select name="days">
                <option value="30">1 ወር (30 ቀን) - {{ rate }} ብር</option>
                <option value="90">3 ወር (90 ቀን) - {{ rate * 3 }} ብር</option>
                <option value="365">1 ዓመት (365 ቀን) - {{ rate * 12 }} ብር</option>
            </select>
            <label>የክፍያ መንገድ ይምረጡ (Payment Gateway)</label>
            <select name="provider">
                <option value="Telebirr">ቴሌብር (Telebirr SuperApp)</option>
                <option value="Chapa">ቻፓ (Chapa - CBE / Awash / Telebirr)</option>
            </select>
            <button type="submit" class="btn-success" style="margin-top:15px;">ክፍያ ፈጽም (Pay Now)</button>
        </form>
        <p style="font-size:12px; color:#64748b; margin-top:15px;">
            * ማሳሰቢያ: ይህ ለሙከራ (Sandbox Simulation) የተዘጋጀ የክፍያ ፍሰት ነው፤ የChapa/Telebirr API Key ሲገባለት በቀጥታ ብር ይቆርጣል።
        </p>
    </div>
    """, tenant=tenant, rate=rate)

# --- SUPER ADMIN DASHBOARD ---
@app.route("/admin", methods=["GET", "POST"])
def superadmin_dashboard():
    if session.get("role") != "superadmin":
        return redirect(url_for("login"))
        
    with sqlite3.connect(DB_NAME) as conn:
        c = conn.cursor()
        if request.method == "POST":
            b_name = request.form["business_name"]
            b_type = request.form["business_type"]
            uname = request.form["username"]
            pwd = request.form["password"]
            days = int(request.form["days"])
            expires = (datetime.now() + timedelta(days=days)).strftime("%Y-%m-%d")
            try:
                c.execute("INSERT INTO tenants (business_name, business_type, username, password, plan_days, expires_at) VALUES (?, ?, ?, ?, ?, ?)",
                          (b_name, b_type, uname, pwd, days, expires))
                conn.commit()
            except sqlite3.IntegrityError:
                pass
                
        c.execute("SELECT id, business_name, business_type, username, expires_at, is_active FROM tenants ORDER BY id DESC")
        tenants = c.fetchall()
        
        c.execute("""SELECT sp.tx_ref, t.business_name, sp.provider, sp.amount, sp.days_added, sp.paid_at 
                     FROM subscription_payments sp JOIN tenants t ON sp.tenant_id = t.id ORDER BY sp.id DESC LIMIT 10""")
        payments = c.fetchall()
        
    return render_template_string(BASE_STYLE + """
    <div class="navbar">
        <div><b>Super Admin Panel (የባለቤት መቆጣጠሪያ)</b></div>
        <div><a href="/logout">ውጣ (Logout)</a></div>
    </div>
    <div class="container">
        <h3 style="margin-top:0;">አዲስ ሱቅ ወይም ሆስፒታል አከራይ (Register New Tenant)</h3>
        <form method="POST" class="grid-2">
            <div>
                <label>የድርጅቱ ስም (Business Name)</label>
                <input type="text" name="business_name" placeholder="ለምሳሌ፡ ሰላም ሱቅ / ቅዱስ ገብርኤል ሆስፒታል" required>
                <label>የድርጅቱ ዓይነት (Module)</label>
                <select name="business_type">
                    <option value="shop">ሱቅ (Shop & Inventory - 500 ብር/ወር)</option>
                    <option value="hospital">ሆስፒታል / ክሊኒክ (Full HMS - 1500 ብር/ወር)</option>
                </select>
                <label>የኪራይ ጊዜ (በቀናት)</label>
                <select name="days">
                    <option value="30">30 ቀን (1 ወር)</option>
                    <option value="90">90 ቀን (3 ወር)</option>
                    <option value="365">365 ቀን (1 ዓመት)</option>
                </select>
            </div>
            <div>
                <label>መግቢያ ስም (Tenant Username)</label>
                <input type="text" name="username" placeholder="ለምሳሌ፡ hospital1" required>
                <label>የይለፍ ቃል (Password)</label>
                <input type="text" name="password" placeholder="ለምሳሌ፡ 123456" required>
                <label>&nbsp;</label>
                <button type="submit" class="btn-success">+ አካውንት ፍጠርና አከራይ</button>
            </div>
        </form>

        <h3>የተከራዩ ድርጅቶች ዝርዝር (Active Rentals)</h3>
        <table>
            <tr>
                <th>ID</th><th>የድርጅት ስም</th><th>ዓይነት</th><th>Username</th><th>የሚያበቃበት ቀን</th><th>ሁኔታ</th><th>እርምጃ</th>
            </tr>
            {% for t in tenants %}
            <tr>
                <td>{{ t[0] }}</td>
                <td><b>{{ t[1] }}</b></td>
                <td>
                    {% if t[2] == 'shop' %}<span class="badge badge-shop">ሱቅ (Shop)</span>
                    {% else %}<span class="badge badge-hospital">ሆስፒታል (Full HMS)</span>{% endif %}
                </td>
                <td>{{ t[3] }}</td>
                <td>{{ t[4] }}</td>
                <td>{{ 'ክፍት (Active)' if t[5] == 1 else 'የታገደ (Locked)' }}</td>
                <td>
                    <a href="/admin/toggle/{{ t[0] }}" style="color: #0284c7; font-weight: bold;">አግድ/ክፈት</a> | 
                    <a href="/pay/{{ t[0] }}" style="color: #16a34a; font-weight: bold;">ክፍያ/አድስ</a>
                </td>
            </tr>
            {% endfor %}
        </table>

        <h3>የተፈጸሙ የኪራይ ክፍያዎች (Telebirr / Chapa Revenue)</h3>
        <table>
            <tr><th>ደረሰኝ (Tx Ref)</th><th>ድርጅት</th><th>መንገድ</th><th>ብር (ETB)</th><th>ቀናት</th><th>ቀን</th></tr>
            {% for p in payments %}
            <tr><td><code>{{ p[0] }}</code></td><td>{{ p[1] }}</td><td><b>{{ p[2] }}</b></td><td>{{ p[3] }}</td><td>+{{ p[4] }} ቀን</td><td>{{ p[5] }}</td></tr>
            {% endfor %}
        </table>
    </div>
    """, tenants=tenants, payments=payments)

@app.route("/admin/toggle/<int:t_id>")
def toggle_tenant(t_id):
    if session.get("role") == "superadmin":
        with sqlite3.connect(DB_NAME) as conn:
            c = conn.cursor()
            c.execute("UPDATE tenants SET is_active = CASE WHEN is_active = 1 THEN 0 ELSE 1 END WHERE id = ?", (t_id,))
            conn.commit()
    return redirect(url_for("superadmin_dashboard"))

# --- TENANT DASHBOARD (SHOP OR HOSPITAL) ---
@app.route("/dashboard")
def tenant_dashboard():
    if session.get("role") != "tenant":
        return redirect(url_for("login"))
        
    t_id = session["tenant_id"]
    b_type = session["business_type"]
    b_name = session["business_name"]
    tab = request.args.get("tab", "patients")
    
    with sqlite3.connect(DB_NAME) as conn:
        c = conn.cursor()
        c.execute("SELECT expires_at FROM tenants WHERE id = ?", (t_id,))
        expires_at = c.fetchone()[0]

        if b_type == "shop":
            c.execute("SELECT id, item_name, price, stock FROM shop_items WHERE tenant_id = ?", (t_id,))
            items = c.fetchall()
            c.execute("SELECT id, item_name, quantity, total_price, sold_at FROM shop_sales WHERE tenant_id = ? ORDER BY id DESC LIMIT 15", (t_id,))
            sales = c.fetchall()
            return render_template_string(BASE_STYLE + """
            <div class="navbar">
                <div><b>{{ b_name }}</b> (የሱቅ ሲስተም) | <small>የሚያበቃበት: {{ expires_at }}</small></div>
                <div>
                    <a href="/pay/{{ t_id }}" style="color:#fbbf24;">ኪራይ አድስ (Pay)</a>
                    <a href="/logout">ውጣ (Logout)</a>
                </div>
            </div>
            <div class="container">
                <div class="grid-2">
                    <div class="card-box">
                        <h3 style="margin-top:0;">አዲስ ዕቃ መዝግብ (Add Item)</h3>
                        <form action="/shop/add" method="POST">
                            <input type="text" name="item_name" placeholder="የዕቃው ስም" required>
                            <input type="number" step="0.01" name="price" placeholder="የአንዱ ዋጋ (በብር)" required>
                            <input type="number" name="stock" placeholder="ብዛት (Stock)" required>
                            <button type="submit">ዕቃ ጨምር</button>
                        </form>
                    </div>
                    <div class="card-box">
                        <h3 style="margin-top:0;">ዕቃ ሽጥ (Sell Item)</h3>
                        <form action="/shop/sell" method="POST">
                            <select name="item_id" required>
                                {% for item in items %}
                                <option value="{{ item[0] }}">{{ item[1] }} (ዋጋ: {{ item[2] }} ብር | ቀሪ: {{ item[3] }})</option>
                                {% endfor %}
                            </select>
                            <input type="number" name="quantity" placeholder="የሚሸጥ ብዛት" min="1" required>
                            <button type="submit" class="btn-success">ሽያጭ ፈጽም</button>
                        </form>
                    </div>
                </div>
                <h3>ያሉ ዕቃዎች ዝርዝር (Inventory)</h3>
                <table>
                    <tr><th>ዕቃ</th><th>ዋጋ (ብር)</th><th>ቀሪ ብዛት</th></tr>
                    {% for item in items %}
                    <tr><td>{{ item[1] }}</td><td>{{ item[2] }}</td><td>{{ item[3] }}</td></tr>
                    {% endfor %}
                </table>
                <h3>የቅርብ ጊዜ ሽያጮች እና ደረሰኝ (Sales & Receipts)</h3>
                <table>
                    <tr><th>ደረሰኝ ቁ.</th><th>ዕቃ</th><th>ብዛት</th><th>ጠቅላላ ዋጋ (ብር)</th><th>ሰዓት</th><th>ህትመት</th></tr>
                    {% for s in sales %}
                    <tr>
                        <td>#SH-{{ s[0] }}</td>
                        <td>{{ s[1] }}</td>
                        <td>{{ s[2] }}</td>
                        <td><b>{{ s[3] }}</b></td>
                        <td>{{ s[4] }}</td>
                        <td><a href="/receipt/shop/{{ s[0] }}" target="_blank" class="print-link">🖨️ ደረሰኝ አትም</a></td>
                    </tr>
                    {% endfor %}
                </table>
            </div>
            """, b_name=b_name, t_id=t_id, expires_at=expires_at, items=items, sales=sales)
            
        else:
            c.execute("SELECT id, full_name, age, phone, diagnosis, created_at FROM patients WHERE tenant_id = ? ORDER BY id DESC", (t_id,))
            patients = c.fetchall()
            
            c.execute("""SELECT l.id, p.full_name, l.test_name, l.result, l.tested_at 
                         FROM lab_tests l JOIN patients p ON l.patient_id = p.id 
                         WHERE l.tenant_id = ? ORDER BY l.id DESC""", (t_id,))
            labs = c.fetchall()
            
            c.execute("SELECT id, med_name, price, stock FROM pharmacy_meds WHERE tenant_id = ?", (t_id,))
            meds = c.fetchall()
            
            c.execute("""SELECT ps.id, p.full_name, ps.med_name, ps.quantity, ps.total_price, ps.dispensed_at 
                         FROM pharmacy_sales ps JOIN patients p ON ps.patient_id = p.id 
                         WHERE ps.tenant_id = ? ORDER BY ps.id DESC LIMIT 15""", (t_id,))
            pharma_sales = c.fetchall()
            
            return render_template_string(BASE_STYLE + """
            <div class="navbar">
                <div><b>{{ b_name }}</b> (የሆስፒታል ሲስተም) | <small>የሚያበቃበት: {{ expires_at }}</small></div>
                <div>
                    <a href="/pay/{{ t_id }}" style="color:#fbbf24;">ኪራይ አድስ (Pay)</a>
                    <a href="/logout">ውጣ (Logout)</a>
                </div>
            </div>
            <div class="container">
                <div class="tabs">
                    <a href="/dashboard?tab=patients" class="tab-btn {{ 'active' if tab == 'patients' else '' }}">1. የታካሚ ካርድ (Patients)</a>
                    <a href="/dashboard?tab=lab" class="tab-btn {{ 'active' if tab == 'lab' else '' }}">2. ላብራቶሪ (Laboratory)</a>
                    <a href="/dashboard?tab=pharmacy" class="tab-btn {{ 'active' if tab == 'pharmacy' else '' }}">3. ፋርማሲ (Pharmacy)</a>
                </div>

                {% if tab == 'patients' %}
                <div class="card-box">
                    <h3 style="margin-top:0;">አዲስ ታካሚ መዝግብ (Register Patient)</h3>
                    <form action="/hospital/add_patient" method="POST" class="grid-2">
                        <div>
                            <input type="text" name="full_name" placeholder="የታካሚው ሙሉ ስም" required>
                            <input type="number" name="age" placeholder="ዕድሜ" required>
                        </div>
                        <div>
                            <input type="text" name="phone" placeholder="ስልክ ቁጥር" required>
                            <input type="text" name="diagnosis" placeholder="የሐኪም ምርመራ / ማስታወሻ" required>
                        </div>
                        <button type="submit" class="btn-success">ታካሚ መዝግብ</button>
                    </form>
                </div>
                <h3>የታካሚዎች መዝገብ (Patient Records)</h3>
                <table>
                    <tr><th>ካርድ ቁ.</th><th>ሙሉ ስም</th><th>ዕድሜ</th><th>ስልክ</th><th>ምርመራ</th><th>ቀን</th></tr>
                    {% for p in patients %}
                    <tr><td><b>#{{ p[0] }}</b></td><td>{{ p[1] }}</td><td>{{ p[2] }}</td><td>{{ p[3] }}</td><td>{{ p[4] }}</td><td>{{ p[5] }}</td></tr>
                    {% endfor %}
                </table>

                {% elif tab == 'lab' %}
                <div class="grid-2">
                    <div class="card-box">
                        <h3 style="margin-top:0;">የላብራቶሪ ምርመራ እዘዝ (Order Lab Test)</h3>
                        <form action="/hospital/order_lab" method="POST">
                            <label>ታካሚ ይምረጡ</label>
                            <select name="patient_id" required>
                                {% for p in patients %}
                                <option value="{{ p[0] }}">#{{ p[0] }} - {{ p[1] }}</option>
                                {% endfor %}
                            </select>
                            <label>የምርመራ ዓይነት (ለምሳሌ፡ CBC, Urinalysis, H. Pylori)</label>
                            <input type="text" name="test_name" placeholder="የምርመራ ስም ያስገቡ" required>
                            <button type="submit" class="btn-purple">ወደ ላብራቶሪ ላክ</button>
                        </form>
                    </div>
                    <div class="card-box">
                        <h3 style="margin-top:0;">የላብራቶሪ ውጤት መዝግብ (Enter Result)</h3>
                        <form action="/hospital/update_lab" method="POST">
                            <label>ምርመራ ይምረጡ</label>
                            <select name="lab_id" required>
                                {% for l in labs %}
                                <option value="{{ l[0] }}">Lab #{{ l[0] }} - {{ l[1] }} ({{ l[2] }})</option>
                                {% endfor %}
                            </select>
                            <label>ውጤት (Result)</label>
                            <input type="text" name="result" placeholder="ለምሳሌ፡ Positive / Negative / Normal" required>
                            <button type="submit" class="btn-success">ውጤት አስቀምጥ</button>
                        </form>
                    </div>
                </div>
                <h3>የላብራቶሪ ምርመራዎች ዝርዝር (Lab Requests & Results)</h3>
                <table>
                    <tr><th>Lab ID</th><th>ታካሚ</th><th>የምርመራ ዓይነት</th><th>ውጤት</th><th>ቀን</th><th>ውጤት ህትመት</th></tr>
                    {% for l in labs %}
                    <tr>
                        <td>#{{ l[0] }}</td>
                        <td>{{ l[1] }}</td>
                        <td><b>{{ l[2] }}</b></td>
                        <td>
                            {% if 'Pending' in l[3] %}<span class="badge badge-pending">{{ l[3] }}</span>
                            {% else %}<span class="badge badge-done">{{ l[3] }}</span>{% endif %}
                        </td>
                        <td>{{ l[4] }}</td>
                        <td><a href="/receipt/lab/{{ l[0] }}" target="_blank" class="print-link">🖨️ ውጤት አትም</a></td>
                    </tr>
                    {% endfor %}
                </table>

                {% elif tab == 'pharmacy' %}
                <div class="grid-2">
                    <div class="card-box">
                        <h3 style="margin-top:0;">ወደ ፋርማሲ መድኃኒት ጨምር (Add Medicine)</h3>
                        <form action="/hospital/add_med" method="POST">
                            <input type="text" name="med_name" placeholder="የመድኃኒቱ ስም (ለምሳሌ፡ Amoxicillin 500mg)" required>
                            <input type="number" step="0.01" name="price" placeholder="የአንዱ ዋጋ (በብር)" required>
                            <input type="number" name="stock" placeholder="ብዛት (Stock)" required>
                            <button type="submit">መድኃኒት መዝግብ</button>
                        </form>
                    </div>
                    <div class="card-box">
                        <h3 style="margin-top:0;">ለታካሚ መድኃኒት ሽጥ / ስጥ (Dispense Med)</h3>
                        <form action="/hospital/dispense_med" method="POST">
                            <label>ታካሚ ይምረጡ</label>
                            <select name="patient_id" required>
                                {% for p in patients %}
                                <option value="{{ p[0] }}">#{{ p[0] }} - {{ p[1] }}</option>
                                {% endfor %}
                            </select>
                            <label>መድኃኒት ይምረጡ</label>
                            <select name="med_id" required>
                                {% for m in meds %}
                                <option value="{{ m[0] }}">{{ m[1] }} (ዋጋ: {{ m[2] }} ብር | ቀሪ: {{ m[3] }})</option>
                                {% endfor %}
                            </select>
                            <input type="number" name="quantity" placeholder="ብዛት" min="1" required>
                            <button type="submit" class="btn-success">መድኃኒት ስጥና ሂሳብ መዝግብ</button>
                        </form>
                    </div>
                </div>
                <h3>በፋርማሲ ያሉ መድኃኒቶች (Pharmacy Inventory)</h3>
                <table>
                    <tr><th>መድኃኒት</th><th>ዋጋ (ብር)</th><th>ቀሪ ብዛት</th></tr>
                    {% for m in meds %}
                    <tr><td>{{ m[1] }}</td><td>{{ m[2] }}</td><td>{{ m[3] }}</td></tr>
                    {% endfor %}
                </table>
                <h3>ለታካሚዎች የተሰጡ መድኃኒቶች እና ደረሰኝ (Dispensed History)</h3>
                <table>
                    <tr><th>ደረሰኝ</th><th>ታካሚ</th><th>መድኃኒት</th><th>ብዛት</th><th>ጠቅላላ ዋጋ (ብር)</th><th>ቀን</th><th>ህትመት</th></tr>
                    {% for ps in pharma_sales %}
                    <tr>
                        <td>#PH-{{ ps[0] }}</td>
                        <td>{{ ps[1] }}</td>
                        <td>{{ ps[2] }}</td>
                        <td>{{ ps[3] }}</td>
                        <td><b>{{ ps[4] }}</b></td>
                        <td>{{ ps[5] }}</td>
                        <td><a href="/receipt/pharmacy/{{ ps[0] }}" target="_blank" class="print-link">🖨️ ደረሰኝ አትም</a></td>
                    </tr>
                    {% endfor %}
                </table>
                {% endif %}
            </div>
            """, b_name=b_name, t_id=t_id, expires_at=expires_at, tab=tab, patients=patients, labs=labs, meds=meds, pharma_sales=pharma_sales)

# --- PRINTABLE RECEIPTS (SHOP, PHARMACY, LAB REPORT) ---
@app.route("/receipt/<string:rtype>/<int:rid>")
def print_receipt(rtype, rid):
    if session.get("role") != "tenant":
        return redirect(url_for("login"))
    t_id = session["tenant_id"]
    b_name = session["business_name"]
    
    with sqlite3.connect(DB_NAME) as conn:
        c = conn.cursor()
        if rtype == "shop":
            c.execute("SELECT id, item_name, quantity, total_price, sold_at FROM shop_sales WHERE id = ? AND tenant_id = ?", (rid, t_id))
            row = c.fetchone()
            if not row: return "Receipt not found", 404
            title = "የሽያጭ ደረሰኝ (SALES RECEIPT)"
            details = [
                ("የደረሰኝ ቁጥር", f"#SH-{row[0]}"),
                ("የዕቃው ስም", row[1]),
                ("ብዛት", str(row[2])),
                ("ጠቅላላ የተከፈለ", f"{row[3]} ብር (ETB)"),
                ("ቀን እና ሰዓት", row[4])
            ]
        elif rtype == "pharmacy":
            c.execute("""SELECT ps.id, p.full_name, ps.med_name, ps.quantity, ps.total_price, ps.dispensed_at 
                         FROM pharmacy_sales ps JOIN patients p ON ps.patient_id = p.id 
                         WHERE ps.id = ? AND ps.tenant_id = ?""", (rid, t_id))
            row = c.fetchone()
            if not row: return "Receipt not found", 404
            title = "የፋርማሲ ደረሰኝ (PHARMACY RECEIPT)"
            details = [
                ("የደረሰኝ ቁጥር", f"#PH-{row[0]}"),
                ("የታካሚ ስም", row[1]),
                ("መድኃኒት", row[2]),
                ("ብዛት", str(row[3])),
                ("ጠቅላላ የተከፈለ", f"{row[4]} ብር (ETB)"),
                ("ቀን እና ሰዓት", row[5])
            ]
        elif rtype == "lab":
            c.execute("""SELECT l.id, p.full_name, p.age, l.test_name, l.result, l.tested_at 
                         FROM lab_tests l JOIN patients p ON l.patient_id = p.id 
                         WHERE l.id = ? AND l.tenant_id = ?""", (rid, t_id))
            row = c.fetchone()
            if not row: return "Report not found", 404
            title = "የላብራቶሪ ምርመራ ውጤት (LABORATORY REPORT)"
            details = [
                ("የምርመራ ቁጥር", f"#LAB-{row[0]}"),
                ("የታካሚ ስም", f"{row[1]} (ዕድሜ: {row[2]})"),
                ("የምርመራ ዓይነት", row[3]),
                ("ውጤት (Result)", row[4]),
                ("ቀን እና ሰዓት", row[5])
            ]
        else:
            return "Invalid receipt type", 400

    return render_template_string("""
    <!DOCTYPE html>
    <html>
    <head>
        <title>{{ title }}</title>
        <style>
            body { font-family: 'Courier New', Courier, monospace; background: #e2e8f0; padding: 20px; }
            .receipt-box { max-width: 380px; margin: auto; background: white; padding: 25px; border: 1px dashed #334155; box-shadow: 0 4px 10px rgba(0,0,0,0.1); }
            .header { text-align: center; border-bottom: 2px dashed #334155; padding-bottom: 10px; margin-bottom: 15px; }
            .row { display: flex; justify-content: space-between; margin: 8px 0; font-size: 14px; }
            .footer { text-align: center; border-top: 2px dashed #334155; padding-top: 10px; margin-top: 15px; font-size: 12px; }
            .print-btn { display: block; width: 100%; padding: 10px; background: #0284c7; color: white; border: none; font-weight: bold; cursor: pointer; margin-top: 20px; font-family: sans-serif; }
            @media print { .print-btn { display: none; } body { background: white; } .receipt-box { box-shadow: none; border: none; } }
        </style>
    </head>
    <body>
        <div class="receipt-box">
            <div class="header">
                <h2 style="margin:0;">{{ b_name }}</h2>
                <p style="margin:5px 0 0 0; font-weight:bold;">{{ title }}</p>
            </div>
            {% for label, val in details %}
            <div class="row"><span>{{ label }}:</span> <b>{{ val }}</b></div>
            {% endfor %}
            <div class="footer">
                <p>እናመሰግናለን! / Thank You!</p>
                <p style="font-size:10px;">Powered by Biniyam Digital Market</p>
            </div>
            <button class="print-btn" onclick="window.print()">🖨️ አትም (Print Receipt)</button>
        </div>
    </body>
    </html>
    """, b_name=b_name, title=title, details=details)

# --- SHOP & HOSPITAL DATA ROUTES ---
@app.route("/shop/add", methods=["POST"])
def shop_add():
    if session.get("role") == "tenant" and session.get("business_type") == "shop":
        with sqlite3.connect(DB_NAME) as conn:
            c = conn.cursor()
            c.execute("INSERT INTO shop_items (tenant_id, item_name, price, stock) VALUES (?, ?, ?, ?)",
                      (session["tenant_id"], request.form["item_name"], float(request.form["price"]), int(request.form["stock"])))
            conn.commit()
    return redirect(url_for("tenant_dashboard"))

@app.route("/shop/sell", methods=["POST"])
def shop_sell():
    if session.get("role") == "tenant" and session.get("business_type") == "shop":
        item_id = int(request.form["item_id"])
        qty = int(request.form["quantity"])
        t_id = session["tenant_id"]
        with sqlite3.connect(DB_NAME) as conn:
            c = conn.cursor()
            c.execute("SELECT item_name, price, stock FROM shop_items WHERE id = ? AND tenant_id = ?", (item_id, t_id))
            item = c.fetchone()
            if item and item[2] >= qty:
                total = item[1] * qty
                c.execute("UPDATE shop_items SET stock = stock - ? WHERE id = ?", (qty, item_id))
                c.execute("INSERT INTO shop_sales (tenant_id, item_name, quantity, total_price, sold_at) VALUES (?, ?, ?, ?, ?)",
                          (t_id, item[0], qty, total, datetime.now().strftime("%Y-%m-%d %H:%M")))
                conn.commit()
    return redirect(url_for("tenant_dashboard"))

@app.route("/hospital/add_patient", methods=["POST"])
def add_patient():
    if session.get("role") == "tenant" and session.get("business_type") == "hospital":
        with sqlite3.connect(DB_NAME) as conn:
            c = conn.cursor()
            c.execute("INSERT INTO patients (tenant_id, full_name, age, phone, diagnosis, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                      (session["tenant_id"], request.form["full_name"], int(request.form["age"]), request.form["phone"],
                       request.form["diagnosis"], datetime.now().strftime("%Y-%m-%d")))
            conn.commit()
    return redirect(url_for("tenant_dashboard", tab="patients"))

@app.route("/hospital/order_lab", methods=["POST"])
def order_lab():
    if session.get("role") == "tenant" and session.get("business_type") == "hospital":
        with sqlite3.connect(DB_NAME) as conn:
            c = conn.cursor()
            c.execute("INSERT INTO lab_tests (tenant_id, patient_id, test_name, tested_at) VALUES (?, ?, ?, ?)",
                      (session["tenant_id"], int(request.form["patient_id"]), request.form["test_name"], datetime.now().strftime("%Y-%m-%d %H:%M")))
            conn.commit()
    return redirect(url_for("tenant_dashboard", tab="lab"))

@app.route("/hospital/update_lab", methods=["POST"])
def update_lab():
    if session.get("role") == "tenant" and session.get("business_type") == "hospital":
        with sqlite3.connect(DB_NAME) as conn:
            c = conn.cursor()
            c.execute("UPDATE lab_tests SET result = ? WHERE id = ? AND tenant_id = ?",
                      (request.form["result"], int(request.form["lab_id"]), session["tenant_id"]))
            conn.commit()
    return redirect(url_for("tenant_dashboard", tab="lab"))

@app.route("/hospital/add_med", methods=["POST"])
def add_med():
    if session.get("role") == "tenant" and session.get("business_type") == "hospital":
        with sqlite3.connect(DB_NAME) as conn:
            c = conn.cursor()
            c.execute("INSERT INTO pharmacy_meds (tenant_id, med_name, price, stock) VALUES (?, ?, ?, ?)",
                      (session["tenant_id"], request.form["med_name"], float(request.form["price"]), int(request.form["stock"])))
            conn.commit()
    return redirect(url_for("tenant_dashboard", tab="pharmacy"))

@app.route("/hospital/dispense_med", methods=["POST"])
def dispense_med():
    if session.get("role") == "tenant" and session.get("business_type") == "hospital":
        patient_id = int(request.form["patient_id"])
        med_id = int(request.form["med_id"])
        qty = int(request.form["quantity"])
        t_id = session["tenant_id"]
        with sqlite3.connect(DB_NAME) as conn:
            c = conn.cursor()
            c.execute("SELECT med_name, price, stock FROM pharmacy_meds WHERE id = ? AND tenant_id = ?", (med_id, t_id))
            med = c.fetchone()
            if med and med[2] >= qty:
                total = med[1] * qty
                c.execute("UPDATE pharmacy_meds SET stock = stock - ? WHERE id = ?", (qty, med_id))
                c.execute("INSERT INTO pharmacy_sales (tenant_id, patient_id, med_name, quantity, total_price, dispensed_at) VALUES (?, ?, ?, ?, ?, ?)",
                          (t_id, patient_id, med[0], qty, total, datetime.now().strftime("%Y-%m-%d %H:%M")))
                conn.commit()
    return redirect(url_for("tenant_dashboard", tab="pharmacy"))

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

if __name__ == "__main__":
    init_db()
    app.run(debug=True, port=8000)
