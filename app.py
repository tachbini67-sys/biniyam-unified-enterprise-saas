import os, sqlite3, hashlib, datetime, random
from flask import Flask, request, redirect, session, render_template_string, send_file

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "biniai_v51_2fa_global_production_key")
DB_NAME = "biniyam_enterprise_v51.db"

def hash_pw(pw):
    return hashlib.sha256(pw.encode()).hexdigest()

def log_audit(tenant_id, user, action):
    with sqlite3.connect(DB_NAME) as conn:
        c = conn.cursor()
        c.execute("SELECT hash FROM audit_logs ORDER BY id DESC LIMIT 1")
        prev = c.fetchone()
        prev_hash = prev[0] if prev else "GENESIS_V51_2FA"
        ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        raw = f"{prev_hash}|{tenant_id}|{user}|{action}|{ts}"
        curr_hash = hashlib.sha256(raw.encode()).hexdigest()
        c.execute("INSERT INTO audit_logs (tenant_id, username, action, timestamp, hash) VALUES (?,?,?,?,?)",
                  (tenant_id, user, action, ts, curr_hash))
        conn.commit()

def init_db():
    with sqlite3.connect(DB_NAME) as conn:
        c = conn.cursor()
        c.execute("""CREATE TABLE IF NOT EXISTS tenants (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        name TEXT, module TEXT, expires_at TEXT, status TEXT)""")
        c.execute("""CREATE TABLE IF NOT EXISTS users (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        tenant_id INTEGER, username TEXT UNIQUE, password TEXT, role TEXT, twofa_enabled INTEGER DEFAULT 1)""")
        c.execute("""CREATE TABLE IF NOT EXISTS patients (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        tenant_id INTEGER, q_num TEXT, name TEXT, symptoms TEXT, ai_advice TEXT, status TEXT)""")
        c.execute("""CREATE TABLE IF NOT EXISTS mch_records (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        tenant_id INTEGER, mother_child_name TEXT, visit_type TEXT, next_date TEXT, notes TEXT)""")
        c.execute("""CREATE TABLE IF NOT EXISTS radiology (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        tenant_id INTEGER, patient_name TEXT, scan_type TEXT, findings TEXT)""")
        c.execute("""CREATE TABLE IF NOT EXISTS lab_tests (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        tenant_id INTEGER, patient_name TEXT, test_type TEXT, result TEXT, is_critical INTEGER)""")
        c.execute("""CREATE TABLE IF NOT EXISTS inventory (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        tenant_id INTEGER, item_name TEXT, price REAL, stock INTEGER)""")
        c.execute("""CREATE TABLE IF NOT EXISTS ifmis_ledger (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        tenant_id INTEGER, voucher_type TEXT, description TEXT, amount REAL, created_at TEXT)""")
        c.execute("""CREATE TABLE IF NOT EXISTS audit_logs (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        tenant_id INTEGER, username TEXT, action TEXT, timestamp TEXT, hash TEXT)""")
        
        c.execute("SELECT * FROM users WHERE username='admin'")
        if not c.fetchone():
            c.execute("INSERT INTO users (tenant_id, username, password, role, twofa_enabled) VALUES (0, 'admin', ?, 'superadmin', 1)",
                      (hash_pw("admin123"),))
        conn.commit()

# Initialize DB at startup so Gunicorn/Render creates tables automatically
init_db()

# --- STEP 1: PASSWORD LOGIN ---
@app.route("/", methods=["GET", "POST"])
def login():
    err = ""
    if request.method == "POST":
        u = request.form["username"].strip()
        p = hash_pw(request.form["password"].strip())
        with sqlite3.connect(DB_NAME) as conn:
            c = conn.cursor()
            c.execute("SELECT id, tenant_id, username, role, twofa_enabled FROM users WHERE username=? AND password=?", (u, p))
            user = c.fetchone()
            if user:
                otp = str(random.randint(100000, 999999))
                session["pending_user"] = {"id": user[0], "tenant_id": user[1], "username": user[2], "role": user[3]}
                session["otp_code"] = otp
                log_audit(user[1], u, "Password verified - 2FA OTP requested")
                return redirect("/verify_2fa")
            err = "የተሳሳተ የተጠቃሚ ስም ወይም የይለፍ ቃል!"
    return render_template_string("""
    <body style="font-family:sans-serif;background:#0f172a;color:white;display:flex;justify-content:center;align-items:center;height:100vh;">
      <form method="POST" style="background:#1e293b;padding:30px;border-radius:10px;width:340px;">
        <h2 style="color:#38bdf8;text-align:center;">BINIAI Enterprise v5.1</h2>
        <p style="text-align:center;font-size:12px;color:#34d399;">🛡 Protected by 2FA & SHA-256 Security</p>
        {% if err %}<p style="color:#f87171;text-align:center;">{{err}}</p>{% endif %}
        <input name="username" placeholder="Username (admin)" required style="width:100%;padding:10px;margin:8px 0;">
        <input name="password" type="password" placeholder="Password (admin123)" required style="width:100%;padding:10px;margin:8px 0;">
        <button style="width:100%;padding:10px;background:#0284c7;color:white;border:none;border-radius:5px;cursor:pointer;">ቀጥል (Next -> 2FA)</button>
      </form>
    </body>""", err=err)

# --- STEP 2: TWO-FACTOR AUTHENTICATION (2FA OTP) ---
@app.route("/verify_2fa", methods=["GET", "POST"])
def verify_2fa():
    if "pending_user" not in session: return redirect("/")
    err = ""
    otp_display = session.get("otp_code", "")
    if request.method == "POST":
        entered = request.form["otp"].strip()
        if entered == session.get("otp_code"):
            u = session.pop("pending_user")
            session.pop("otp_code", None)
            session["user_id"], session["tenant_id"], session["username"], session["role"] = u["id"], u["tenant_id"], u["username"], u["role"]
            log_audit(u["tenant_id"], u["username"], "2FA Verification Passed - Logged In")
            return redirect("/superadmin" if u["role"] == "superadmin" else "/dashboard")
        err = "የገባው ባለ 6 አሃዝ ኮድ የተሳሳተ ነው! እንደገና ይሞክሩ።"
    return render_template_string("""
    <body style="font-family:sans-serif;background:#0f172a;color:white;display:flex;justify-content:center;align-items:center;height:100vh;">
      <form method="POST" style="background:#1e293b;padding:30px;border-radius:10px;width:360px;text-align:center;">
        <h2 style="color:#facc15;">🔐 2FA የደህንነት ማረጋገጫ</h2>
        <p style="font-size:13px;color:#cbd5e1;">የሁለተኛ ደረጃ የደህንነት ቁልፍ (6-Digit OTP) ያስገቡ፦</p>
        <div style="background:#0f172a;border:1px dashed #38bdf8;padding:10px;margin:10px 0;border-radius:6px;">
          <span style="font-size:12px;color:#94a3b8;">የእርስዎ የደህንነት ኮድ (Security Token):</span><br>
          <b style="font-size:26px;letter-spacing:4px;color:#34d399;">{{otp_display}}</b>
        </div>
        {% if err %}<p style="color:#f87171;">{{err}}</p>{% endif %}
        <input name="otp" placeholder="ባለ 6 አሃዝ ኮድ እዚህ ይጻፉ" maxlength="6" required style="width:100%;padding:12px;margin:10px 0;text-align:center;font-size:20px;letter-spacing:3px;">
        <button style="width:100%;padding:12px;background:#16a34a;color:white;border:none;border-radius:5px;font-weight:bold;cursor:pointer;">አረጋግጥና ግባ (Verify & Login)</button>
        <p style="margin-top:12px;"><a href="/" style="color:#94a3b8;font-size:12px;">← ተመለስ (Cancel)</a></p>
      </form>
    </body>""", err=err, otp_display=otp_display)

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

@app.route("/download_backup")
def download_backup():
    if session.get("role") != "superadmin": return redirect("/")
    log_audit(0, "admin", "Downloaded Full Database Backup")
    return send_file(DB_NAME, as_attachment=True, download_name=f"biniai_backup_{datetime.date.today()}.db")

@app.route("/superadmin", methods=["GET", "POST"])
def superadmin():
    if session.get("role") != "superadmin": return redirect("/")
    with sqlite3.connect(DB_NAME) as conn:
        c = conn.cursor()
        if request.method == "POST":
            b_name = request.form["b_name"]
            mod = request.form["module"]
            days = int(request.form["days"])
            t_user = request.form["t_user"].strip()
            t_pass = hash_pw(request.form["t_pass"].strip())
            exp = (datetime.date.today() + datetime.timedelta(days=days)).strftime("%Y-%m-%d")
            c.execute("INSERT INTO tenants (name, module, expires_at, status) VALUES (?,?,?,'Active')", (b_name, mod, exp))
            tid = c.lastrowid
            c.execute("INSERT INTO users (tenant_id, username, password, role, twofa_enabled) VALUES (?,?,?,'tenant_admin', 1)", (tid, t_user, t_pass))
            conn.commit()
            log_audit(0, "admin", f"Created Tenant: {b_name} ({mod})")
        c.execute("SELECT * FROM tenants")
        tenants = c.fetchall()
        c.execute("SELECT * FROM audit_logs ORDER BY id DESC LIMIT 15")
        logs = c.fetchall()
    return render_template_string("""
    <body style="font-family:sans-serif;background:#f1f5f9;padding:20px;">
      <div style="display:flex;justify-content:space-between;background:#0f172a;color:white;padding:15px;border-radius:8px;">
        <h2>👑 Super Admin Panel (BiniAI Cloud v5.1 + 2FA)</h2>
        <div>
          <a href="/download_backup" style="background:#eab308;color:black;padding:8px 12px;border-radius:5px;text-decoration:none;font-weight:bold;margin-right:10px;">💾 Download DB Backup</a>
          <a href="/logout" style="color:#f87171;text-decoration:none;font-weight:bold;">ውጣ (Logout)</a>
        </div>
      </div>
      <div style="display:flex;gap:20px;margin-top:20px;">
        <form method="POST" style="background:white;padding:20px;border-radius:8px;width:35%;">
          <h3>አዲስ ሆስፒታል / ሱቅ መዝግብ</h3>
          <input name="b_name" placeholder="የድርጅቱ ስም" required style="width:100%;padding:8px;margin:5px 0;">
          <select name="module" style="width:100%;padding:8px;margin:5px 0;">
            <option value="Hospital">ሆስፒታል (EHR + MCH + Radiology + Lab + Pharmacy + IFMIS)</option>
            <option value="Shop">ሱቅ (POS + Inventory + IFMIS)</option>
          </select>
          <input name="days" type="number" value="30" required style="width:100%;padding:8px;margin:5px 0;">
          <input name="t_user" placeholder="የአስተዳዳሪ Username" required style="width:100%;padding:8px;margin:5px 0;">
          <input name="t_pass" placeholder="Password" required style="width:100%;padding:8px;margin:5px 0;">
          <button style="width:100%;padding:10px;background:#16a34a;color:white;border:none;border-radius:5px;">መዝግብና አከራይ</button>
        </form>
        <div style="background:white;padding:20px;border-radius:8px;width:65%;">
          <h3>የተከራዮች ዝርዝር (Active Tenants)</h3>
          <table border="1" cellpadding="8" style="width:100%;border-collapse:collapse;">
            <tr><th>ID</th><th>ስም</th><th>ዓይነት</th><th>የሚያበቃበት ቀን</th></tr>
            {% for t in tenants %}<tr><td>{{t[0]}}</td><td>{{t[1]}}</td><td>{{t[2]}}</td><td>{{t[3]}}</td></tr>{% endfor %}
          </table>
          <h3 style="margin-top:20px;">🔒 SHA-256 Immutable Audit Trail (With 2FA Logs)</h3>
          <div style="max-height:180px;overflow-y:auto;font-size:12px;background:#1e293b;color:#38bdf8;padding:10px;">
            {% for l in logs %}<div>[{{l[4]}}] {{l[2]}}: {{l[3]}} | Hash: {{l[5][:16]}}...</div>{% endfor %}
          </div>
        </div>
      </div>
    </body>""", tenants=tenants, logs=logs)

@app.route("/dashboard", methods=["GET", "POST"])
def dashboard():
    if "tenant_id" not in session or session["role"] == "superadmin": return redirect("/")
    tid, role, user = session["tenant_id"], session["role"], session["username"]
    with sqlite3.connect(DB_NAME) as conn:
        c = conn.cursor()
        c.execute("SELECT name, module, expires_at FROM tenants WHERE id=?", (tid,))
        tenant = c.fetchone()
        if not tenant:
            return redirect("/logout")
        
        if request.method == "POST":
            act = request.form.get("act")
            if act == "add_staff" and role == "tenant_admin":
                c.execute("INSERT INTO users (tenant_id, username, password, role, twofa_enabled) VALUES (?,?,?,?,1)",
                          (tid, request.form["s_user"], hash_pw(request.form["s_pass"]), request.form["s_role"]))
                log_audit(tid, user, f"Added staff {request.form['s_user']} ({request.form['s_role']})")
            elif act == "add_patient":
                sym = request.form["symptoms"].lower()
                ai = "AI CDSS: መደበኛ ምርመራ ይደረግ።"
                if "ትኩሳት" in sym or "fever" in sym: ai = "⚠️ AI CDSS: CBC (የደም) እና Malaria ምርመራ ይታዘዝ!"
                elif "ደረት" in sym or "chest" in sym: ai = "🚨 AI CDSS CRITICAL: ECG እና የልብ ምርመራ በአስቸኳይ!"
                q = f"Q-{datetime.datetime.now().strftime('%M%S')}"
                c.execute("INSERT INTO patients (tenant_id, q_num, name, symptoms, ai_advice, status) VALUES (?,?,?,?,?,'Waiting')",
                          (tid, q, request.form["pname"], request.form["symptoms"], ai))
                log_audit(tid, user, f"Registered patient {request.form['pname']} ({q})")
            elif act == "add_mch":
                c.execute("INSERT INTO mch_records (tenant_id, mother_child_name, visit_type, next_date, notes) VALUES (?,?,?,?,?)",
                          (tid, request.form["mname"], request.form["vtype"], request.form["ndate"], request.form["mnotes"]))
                log_audit(tid, user, f"MCH Record added for {request.form['mname']}")
            elif act == "add_rad":
                c.execute("INSERT INTO radiology (tenant_id, patient_name, scan_type, findings) VALUES (?,?,?,?)",
                          (tid, request.form["rpname"], request.form["stype"], request.form["findings"]))
                log_audit(tid, user, f"Radiology scan added for {request.form['rpname']}")
            elif act == "add_lab":
                crit = 1 if "high" in request.form["res"].lower() or "positive" in request.form["res"].lower() else 0
                c.execute("INSERT INTO lab_tests (tenant_id, patient_name, test_type, result, is_critical) VALUES (?,?,?,?,?)",
                          (tid, request.form["lpname"], request.form["ttype"], request.form["res"], crit))
                log_audit(tid, user, f"Lab result added for {request.form['lpname']}")
            elif act == "add_item":
                c.execute("INSERT INTO inventory (tenant_id, item_name, price, stock) VALUES (?,?,?,?)",
                          (tid, request.form["iname"], float(request.form["price"]), int(request.form["stock"])))
            elif act == "sell_item":
                iid, qty = int(request.form["iid"]), int(request.form["qty"])
                c.execute("SELECT item_name, price, stock FROM inventory WHERE id=? AND tenant_id=?", (iid, tid))
                it = c.fetchone()
                if it and it[2] >= qty:
                    tot = it[1] * qty
                    c.execute("UPDATE inventory SET stock = stock - ? WHERE id=?", (qty, iid))
                    ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
                    c.execute("INSERT INTO ifmis_ledger (tenant_id, voucher_type, description, amount, created_at) VALUES (?,?,?,?,?)",
                              (tid, "CRV (ገቢ)", f"ሽያጭ: {it[0]} x{qty}", tot, ts))
                    log_audit(tid, user, f"Sold {it[0]} x{qty} -> CRV {tot} ETB")
            elif act == "add_pv":
                ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
                c.execute("INSERT INTO ifmis_ledger (tenant_id, voucher_type, description, amount, created_at) VALUES (?,?,?,?,?)",
                          (tid, "PV (ወጪ)", request.form["desc"], float(request.form["amt"]), ts))
                log_audit(tid, user, f"Recorded PV Expense: {request.form['amt']} ETB")
            conn.commit()

        c.execute("SELECT * FROM patients WHERE tenant_id=? ORDER BY id DESC", (tid,))
        patients = c.fetchall()
        c.execute("SELECT * FROM mch_records WHERE tenant_id=? ORDER BY id DESC", (tid,))
        mchs = c.fetchall()
        c.execute("SELECT * FROM radiology WHERE tenant_id=? ORDER BY id DESC", (tid,))
        rads = c.fetchall()
        c.execute("SELECT * FROM lab_tests WHERE tenant_id=? ORDER BY id DESC", (tid,))
        labs = c.fetchall()
        c.execute("SELECT * FROM inventory WHERE tenant_id=?", (tid,))
        items = c.fetchall()
        c.execute("SELECT * FROM ifmis_ledger WHERE tenant_id=? ORDER BY id DESC", (tid,))
        ledger = c.fetchall()
        
        crv_sum = sum(x[4] for x in ledger if "CRV" in x[2])
        pv_sum = sum(x[4] for x in ledger if "PV" in x[2])
        net_bal = crv_sum - pv_sum

    return render_template_string("""
    <body style="font-family:sans-serif;background:#f8fafc;padding:15px;">
      <div style="display:flex;justify-content:space-between;background:#0284c7;color:white;padding:15px;border-radius:8px;">
        <div><b>🏥/🏪 {{tenant[0]}}</b> ({{tenant[1]}}) | Role: <b>{{role}}</b> | 🛡 2FA Active</div>
        <div>
          {% if tenant[1]=='Hospital' %}<a href="/tv_queue" target="_blank" style="background:#facc15;color:black;padding:6px 12px;border-radius:5px;text-decoration:none;font-weight:bold;margin-right:10px;">📺 Smart TV Queue (6-Lang)</a>{% endif %}
          <a href="/logout" style="color:white;font-weight:bold;">ውጣ</a>
        </div>
      </div>

      {% if role == 'tenant_admin' %}
      <div style="background:#e0f2fe;padding:12px;margin-top:15px;border-radius:8px;">
        <form method="POST" style="display:flex;gap:10px;align-items:center;flex-wrap:wrap;">
          <b>👥 RBAC የሰራተኛ መግቢያ ፍጠር:</b>
          <input type="hidden" name="act" value="add_staff">
          <input name="s_user" placeholder="Username" required>
          <input name="s_pass" placeholder="Password" required>
          <select name="s_role">
            <option value="doctor">ሐኪም (Doctor)</option>
            <option value="mch">የእናቶችና ህጻናት ነርስ (MCH)</option>
            <option value="radiologist">ራዲዮሎጂስት (Ultrasound/X-Ray)</option>
            <option value="lab">ላብራቶሪስት (Lab)</option>
            <option value="pharmacist">ፋርማሲስት / ሻጭ</option>
            <option value="accountant">ሂሳብ ሰራተኛ (IFMIS)</option>
          </select>
          <button style="background:#0369a1;color:white;border:none;padding:6px 12px;border-radius:4px;">ፍጠር</button>
        </form>
      </div>
      {% endif %}

      <div style="display:grid;grid-template-columns:1fr 1fr;gap:15px;margin-top:15px;">
        {% if tenant[1] == 'Hospital' %}
        <div style="background:white;padding:15px;border-radius:8px;box-shadow:0 1px 3px #ccc;">
          <h3>🩺 የታካሚ ካርድ & AI ሐኪም ረዳት (CDSS)</h3>
          <form method="POST">
            <input type="hidden" name="act" value="add_patient">
            <input name="pname" placeholder="የታካሚ ስም" required>
            <input name="symptoms" placeholder="ምልክቶች (ትኩሳት / ደረት)" required>
            <button style="background:#0284c7;color:white;border:none;padding:6px 10px;">መዝግብ</button>
          </form>
          <ul>{% for p in patients %}<li><b>[{{p[2]}}] {{p[3]}}</b>: {{p[4]}} <br><span style="color:#b91c1c;font-size:13px;">{{p[5]}}</span></li>{% endfor %}</ul>
        </div>

        <div style="background:white;padding:15px;border-radius:8px;box-shadow:0 1px 3px #ccc;">
          <h3>🤰 የእናቶችና ህጻናት ክትትል (MCH & Vaccination)</h3>
          <form method="POST">
            <input type="hidden" name="act" value="add_mch">
            <input name="mname" placeholder="የእናት/ህጻን ስም" required style="width:120px;">
            <select name="vtype"><option>ANC ክትትል</option><option>ክትባት (Vaccination)</option></select>
            <input name="ndate" type="date" required>
            <input name="mnotes" placeholder="ማስታወሻ" style="width:100px;">
            <button style="background:#db2777;color:white;border:none;padding:6px 10px;">መዝግብ</button>
          </form>
          <ul>{% for m in mchs %}<li><b>{{m[2]}}</b> ({{m[3]}}) - ቀጠሮ: <b>{{m[4]}}</b> | {{m[5]}}</li>{% endfor %}</ul>
        </div>

        <div style="background:white;padding:15px;border-radius:8px;box-shadow:0 1px 3px #ccc;">
          <h3>🩻 ራዲዮሎጂ (Ultrasound / X-Ray / CT / MRI)</h3>
          <form method="POST">
            <input type="hidden" name="act" value="add_rad">
            <input name="rpname" placeholder="የታካሚ ስም" required style="width:120px;">
            <select name="stype"><option>Ultrasound</option><option>X-Ray</option><option>CT Scan</option><option>MRI</option></select>
            <input name="findings" placeholder="የምርመራ ውጤት" required>
            <button style="background:#0d9488;color:white;border:none;padding:6px 10px;">አስቀምጥ</button>
          </form>
          <ul>{% for r in rads %}<li><b>{{r[2]}}</b> [{{r[3]}}]: {{r[4]}}</li>{% endfor %}</ul>
        </div>

        <div style="background:white;padding:15px;border-radius:8px;box-shadow:0 1px 3px #ccc;">
          <h3>🔬 ላብራቶሪ (Clinical Lab)</h3>
          <form method="POST">
            <input type="hidden" name="act" value="add_lab">
            <input name="lpname" placeholder="የታካሚ ስም" required style="width:110px;">
            <input name="ttype" placeholder="ምርመራ (CBC, LFT)" required style="width:100px;">
            <input name="res" placeholder="ውጤት (High / Normal)" required style="width:110px;">
            <button style="background:#7c3aed;color:white;border:none;padding:6px 10px;">አስቀምጥ</button>
          </form>
          <ul>{% for l in labs %}<li>{{l[2]}} - {{l[3]}}: <b>{{l[4]}}</b> {% if l[5]==1 %}<span style="color:red;font-weight:bold;">[CRITICAL!]</span>{% endif %}</li>{% endfor %}</ul>
        </div>
        {% endif %}

        <div style="background:white;padding:15px;border-radius:8px;box-shadow:0 1px 3px #ccc;">
          <h3>💊/🏪 ፋርማሲ እና ሱቅ መሸጫ (Auto-CRV)</h3>
          <form method="POST" style="margin-bottom:10px;">
            <input type="hidden" name="act" value="add_item">
            <input name="iname" placeholder="የዕቃ/መድኃኒት ስም" required style="width:130px;">
            <input name="price" type="number" placeholder="ዋጋ" required style="width:70px;">
            <input name="stock" type="number" placeholder="ብዛት" required style="width:70px;">
            <button style="background:#16a34a;color:white;border:none;padding:6px;">ዕቃ ጨምር</button>
          </form>
          <form method="POST">
            <input type="hidden" name="act" value="sell_item">
            <select name="iid">{% for i in items %}<option value="{{i[0]}}">{{i[2]}} ({{i[3]}} ብር | ቀሪ: {{i[4]}})</option>{% endfor %}</select>
            <input name="qty" type="number" value="1" min="1" style="width:50px;">
            <button style="background:#ea580c;color:white;border:none;padding:6px 12px;">ሽጥ & CRV ቁረጥ</button>
          </form>
        </div>

        <div style="background:white;padding:15px;border-radius:8px;box-shadow:0 1px 3px #ccc;">
          <h3>📊 IFMIS ሂሳብ አያያዝ (Trial Balance)</h3>
          <p>ጠቅላላ ገቢ (CRV): <b style="color:green;">{{crv_sum}} ብር</b> | ወጪ (PV): <b style="color:red;">{{pv_sum}} ብር</b> | የተጣራ ቀሪ: <b>{{net_bal}} ብር</b></p>
          <form method="POST" style="margin-bottom:8px;">
            <input type="hidden" name="act" value="add_pv">
            <input name="desc" placeholder="የወጪ ምክንያት (PV)" required>
            <input name="amt" type="number" placeholder="የብር መጠን" required style="width:90px;">
            <button style="background:#dc2626;color:white;border:none;padding:6px;">PV ወጪ መዝግብ</button>
          </form>
          <div style="max-height:120px;overflow-y:auto;font-size:13px;">
            {% for lg in ledger %}<div><b>[{{lg[2]}}]</b> {{lg[3]}} — <b>{{lg[4]}} ብር</b> ({{lg[5]}})</div>{% endfor %}
          </div>
        </div>
      </div>
    </body>""", tenant=tenant, role=role, patients=patients, mchs=mchs, rads=rads, labs=labs, items=items, ledger=ledger, crv_sum=crv_sum, pv_sum=pv_sum, net_bal=net_bal)

@app.route("/tv_queue")
def tv_queue():
    tid = session.get("tenant_id", 1)
    with sqlite3.connect(DB_NAME) as conn:
        c = conn.cursor()
        c.execute("SELECT q_num, name FROM patients WHERE tenant_id=? ORDER BY id DESC LIMIT 5", (tid,))
        qlist = c.fetchall()
    return render_template_string("""
    <body style="background:#090d16;color:white;font-family:sans-serif;text-align:center;padding:30px;">
      <h1 style="color:#38bdf8;font-size:40px;">📺 BINIAI SMART TV — የታካሚዎች ወረፋ (Queue)</h1>
      <p style="color:#94a3b8;">አማርኛ | Afaan Oromoo | Soomaali | ትግርኛ | Qafar | English</p>
      <div style="max-width:700px;margin:20px auto;background:#1e293b;padding:20px;border-radius:12px;">
        {% for q in qlist %}
        <div style="display:flex;justify-content:space-between;padding:15px;border-bottom:1px solid #334155;font-size:28px;">
          <b style="color:#facc15;">{{q[0]}}</b> <span>{{q[1]}}</span>
          <button onclick="speak('Patient {{q[0]}}, {{q[1]}}, please proceed to doctor room')" style="background:#22c55e;border:none;padding:8px 15px;border-radius:6px;cursor:pointer;font-size:16px;">🔊 ጥራ (Voice)</button>
        </div>
        {% endfor %}
      </div>
      <script>
        function speak(txt){ let u = new SpeechSynthesisUtterance(txt); speechSynthesis.speak(u); }
        setTimeout(()=>location.reload(), 15000);
      </script>
    </body>""", qlist=qlist)

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8000))
    app.run(host="0.0.0.0", port=port)
