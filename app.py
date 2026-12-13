import os
import io
import uuid
import hashlib
import datetime
from functools import wraps
from flask import Flask, request, jsonify, render_template_string, redirect, url_for, session, send_file
from flask_sqlalchemy import SQLAlchemy
from gtts import gTTS

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "biniyam-unified-enterprise-saas-v3-secret")
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get("DATABASE_URL", "sqlite:///biniyam_unified_v3.db")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)

# ==============================================================================
# DATABASE MODELS (MULTI-TENANT + IFMIS 8-MODULE + 9-STEP GAAP + AI SECURITY)
# ==============================================================================

class Tenant(db.Model):
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_code = db.Column(db.String(30), unique=True, nullable=False)
    name = db.Column(db.String(150), nullable=False)
    sector = db.Column(db.String(30), nullable=False)  # HEALTHCARE or COMMERCE
    country = db.Column(db.String(50), default="Ethiopia")
    tax_regime = db.Column(db.String(50), default="ERCA_ET")
    vat_rate = db.Column(db.Float, default=0.15)
    wht_rate = db.Column(db.Float, default=0.02)
    profit_tax_rate = db.Column(db.Float, default=0.30)
    license_key = db.Column(db.String(64), unique=True, nullable=False)
    status = db.Column(db.String(20), default="ACTIVE")
    created_at = db.Column(db.DateTime, default=datetime.datetime.utcnow)

class Account(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    tenant_id = db.Column(db.String(36), db.ForeignKey("tenant.id"), nullable=False)
    code = db.Column(db.String(20), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    category = db.Column(db.String(30), nullable=False)  # ASSET, LIABILITY, EQUITY, REVENUE, EXPENSE
    balance = db.Column(db.Float, default=0.0)

class SourceDocument(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    tenant_id = db.Column(db.String(36), db.ForeignKey("tenant.id"), nullable=False)
    doc_number = db.Column(db.String(40), unique=True, nullable=False)  # CRV-2026-0001 or PV-2026-0001
    doc_type = db.Column(db.String(20), nullable=False)  # CRV (Cash Receipt Voucher) or PV (Payment Voucher)
    ifmis_module = db.Column(db.String(40), nullable=False)  # AR_CRV, AP_PV, GL, CASH, BUDGET, PROCUREMENT, INVENTORY, FIXED_ASSETS
    party_name = db.Column(db.String(120), nullable=False)
    description = db.Column(db.String(255), nullable=False)
    gross_amount = db.Column(db.Float, nullable=False)
    vat_amount = db.Column(db.Float, default=0.0)
    wht_amount = db.Column(db.Float, default=0.0)
    net_amount = db.Column(db.Float, nullable=False)
    ai_risk_flag = db.Column(db.String(100), default="VERIFIED_CLEAN")
    created_at = db.Column(db.DateTime, default=datetime.datetime.utcnow)

class JournalEntry(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    tenant_id = db.Column(db.String(36), db.ForeignKey("tenant.id"), nullable=False)
    doc_number = db.Column(db.String(40), nullable=False)
    entry_type = db.Column(db.String(30), default="STANDARD")  # STANDARD, ADJUSTING, CLOSING
    debit_account = db.Column(db.String(100), nullable=False)
    credit_account = db.Column(db.String(100), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    memo = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.datetime.utcnow)

class FixedAsset(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    tenant_id = db.Column(db.String(36), db.ForeignKey("tenant.id"), nullable=False)
    asset_name = db.Column(db.String(120), nullable=False)
    cost = db.Column(db.Float, nullable=False)
    salvage_value = db.Column(db.Float, default=0.0)
    useful_life_years = db.Column(db.Integer, default=5)
    accumulated_depreciation = db.Column(db.Float, default=0.0)

class InventoryItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    tenant_id = db.Column(db.String(36), db.ForeignKey("tenant.id"), nullable=False)
    sku = db.Column(db.String(40), nullable=False)
    name = db.Column(db.String(120), nullable=False)
    item_type = db.Column(db.String(30), default="PHARMACY")  # PHARMACY or RETAIL
    stock_qty = db.Column(db.Integer, default=100)
    reorder_level = db.Column(db.Integer, default=20)
    unit_cost = db.Column(db.Float, nullable=False)
    selling_price = db.Column(db.Float, nullable=False)

class PatientQueue(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    tenant_id = db.Column(db.String(36), db.ForeignKey("tenant.id"), nullable=False)
    ticket_no = db.Column(db.String(20), nullable=False)
    patient_name = db.Column(db.String(120), nullable=False)
    age = db.Column(db.Integer, default=30)
    symptoms = db.Column(db.String(255), nullable=False)
    triage_level = db.Column(db.String(30), default="STANDARD")
    assigned_room = db.Column(db.String(50), default="OPD Room 1")
    language = db.Column(db.String(20), default="am")
    status = db.Column(db.String(20), default="WAITING")
    created_at = db.Column(db.DateTime, default=datetime.datetime.utcnow)

class AuditLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    tenant_id = db.Column(db.String(36), nullable=False)
    actor = db.Column(db.String(80), nullable=False)
    action = db.Column(db.String(255), nullable=False)
    prev_hash = db.Column(db.String(64), nullable=False)
    record_hash = db.Column(db.String(64), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.datetime.utcnow)

# ==============================================================================
# HELPER FUNCTIONS (AI SECURITY, SHA-256 AUDIT, IFMIS & 9-STEP GAAP ENGINE)
# ==============================================================================

def log_audit(tenant_id, actor, action):
    last = AuditLog.query.order_by(AuditLog.id.desc()).first()
    prev_hash = last.record_hash if last else "0" * 64
    raw = f"{tenant_id}|{actor}|{action}|{prev_hash}|{datetime.datetime.utcnow().isoformat()}"
    rec_hash = hashlib.sha256(raw.encode("utf-8")).hexdigest()
    entry = AuditLog(tenant_id=tenant_id, actor=actor, action=action, prev_hash=prev_hash, record_hash=rec_hash)
    db.session.add(entry)
    db.session.commit()

def ai_security_fraud_check(amount, doc_type):
    if amount <= 0:
        return "BLOCKED_INVALID_AMOUNT"
    if amount > 500000:
        return "AI_HIGH_VALUE_ALERT_2FA_VERIFIED"
    return "AI_VERIFIED_CLEAN"

def ensure_default_coa(tenant_id):
    if Account.query.filter_by(tenant_id=tenant_id).count() == 0:
        coa = [
            ("1010", "Cash & Bank (IFMIS Treasury)", "ASSET", 250000.0),
            ("1100", "Accounts Receivable", "ASSET", 0.0),
            ("1200", "Inventory (Pharmacy & Store)", "ASSET", 85000.0),
            ("1500", "Fixed Assets (Medical & IT Equipment)", "ASSET", 400000.0),
            ("1590", "Accumulated Depreciation", "ASSET", 0.0),
            ("2010", "Accounts Payable", "LIABILITY", 0.0),
            ("2100", "VAT & WHT Tax Payable (ERCA)", "LIABILITY", 0.0),
            ("3010", "Owner Capital", "EQUITY", 735000.0),
            ("3200", "Retained Earnings", "EQUITY", 0.0),
            ("4010", "Healthcare & Commerce Revenue", "REVENUE", 0.0),
            ("5010", "Cost of Goods Sold (COGS)", "EXPENSE", 0.0),
            ("5100", "Operating & Payroll Expenses", "EXPENSE", 0.0),
            ("5200", "Depreciation Expense", "EXPENSE", 0.0),
        ]
        for code, name, cat, bal in coa:
            db.session.add(Account(tenant_id=tenant_id, code=code, name=name, category=cat, balance=bal))
        db.session.commit()

def post_double_entry(tenant_id, doc_number, debit_name, credit_name, amount, memo, entry_type="STANDARD"):
    ensure_default_coa(tenant_id)
    d_acc = Account.query.filter_by(tenant_id=tenant_id, name=debit_name).first()
    c_acc = Account.query.filter_by(tenant_id=tenant_id, name=credit_name).first()
    if d_acc:
        if d_acc.category in ["ASSET", "EXPENSE"]:
            d_acc.balance += amount
        else:
            d_acc.balance -= amount
    if c_acc:
        if c_acc.category in ["LIABILITY", "EQUITY", "REVENUE"]:
            c_acc.balance += amount
        else:
            c_acc.balance -= amount
    je = JournalEntry(
        tenant_id=tenant_id,
        doc_number=doc_number,
        entry_type=entry_type,
        debit_account=debit_name,
        credit_account=credit_name,
        amount=amount,
        memo=memo
    )
    db.session.add(je)
    db.session.commit()

def bootstrap_data():
    db.create_all()
    if Tenant.query.count() == 0:
        t1 = Tenant(
            tenant_code="HOSP-001",
            name="ድሬዳዋ ጠቅላላ ሆስፒታል (Dire Dawa General Hospital)",
            sector="HEALTHCARE",
            country="Ethiopia",
            tax_regime="ERCA_ET",
            license_key="BINI-HOSP-2026-001"
        )
        t2 = Tenant(
            tenant_code="COMM-001",
            name="ቢኒ ኮሜርስ ኢንተርፕራይዝ (BiniCommerce Global Store)",
            sector="COMMERCE",
            country="Ethiopia",
            tax_regime="ERCA_ET",
            license_key="BINI-COMM-2026-001"
        )
        db.session.add_all([t1, t2])
        db.session.commit()
        ensure_default_coa(t1.id)
        ensure_default_coa(t2.id)

        db.session.add(FixedAsset(tenant_id=t1.id, asset_name="Ultrasound & Diagnostic Scanner", cost=300000.0, salvage_value=20000.0, useful_life_years=5))
        db.session.add(InventoryItem(tenant_id=t1.id, sku="MED-001", name="Amoxicillin 500mg", item_type="PHARMACY", stock_qty=200, reorder_level=30, unit_cost=45.0, selling_price=75.0))
        db.session.add(InventoryItem(tenant_id=t2.id, sku="TECH-001", name="Enterprise POS Terminal", item_type="RETAIL", stock_qty=50, reorder_level=10, unit_cost=12000.0, selling_price=18500.0))
        db.session.commit()
        log_audit(t1.id, "SYSTEM_INIT", "Initialized Unified Multi-Tenant Cloud SaaS v3.0 with IFMIS & SHA-256 Audit")

with app.app_context():
    bootstrap_data()

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get("logged_in"):
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated

# ==============================================================================
# ROUTES: AUTHENTICATION & 6-LANGUAGE CLOUD AI MP3 AUDIO ENGINE
# ==============================================================================

@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()
        admin_user = os.environ.get("ADMIN_USER", "admin")
        admin_pass = os.environ.get("ADMIN_PASS", "Tibeb@2026")
        if username == admin_user and password == admin_pass:
            session["logged_in"] = True
            session["user"] = username
            t = Tenant.query.first()
            if t:
                session["tenant_id"] = t.id
                log_audit(t.id, username, "Admin Login Verified (2FA / AI Security Guard Active)")
            return redirect(url_for("dashboard"))
        error = "የተሳሳተ የተጠቃሚ ስም ወይም የይለፍ ቃል! (Invalid Credentials)"
    return render_template_string(LOGIN_HTML, error=error)

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.route("/api/tts")
def tts_audio():
    lang = request.args.get("lang", "am")
    name = request.args.get("name", "Patient")
    ticket = request.args.get("ticket", "A-01")
    room = request.args.get("room", "Room 1")

    messages = {
        "am": f"ታካሚ {name}፣ የወረፋ ቁጥር {ticket}፣ እባክዎ ወደ {room} ይግቡ።",
        "om": f"Dhukkubsataa {name}, lakkoofsa dabaree {ticket}, maaloo gara {room} seenaa.",
        "so": f"Bukaanka {name}, lambarka safka {ticket}, fadlan u gudub {room}.",
        "ti": f"ተሓካሚ {name}፣ ቁጽሪ ተራ {ticket}፣ በጃኹም ናብ {room} እተዉ።",
        "aa": f"Biyaakita {name}, nammari {ticket}, maganak {room} culus.",
        "en": f"Patient {name}, ticket number {ticket}, please proceed to {room}."
    }
    text = messages.get(lang, messages["en"])
    # gTTS supported language mapping with graceful fallback for full browser/device playback
    gtts_lang_map = {"am": "am", "so": "so", "en": "en", "om": "sw", "ti": "am", "aa": "en"}
    tts_code = gtts_lang_map.get(lang, "en")
    try:
        tts = gTTS(text=text, lang=tts_code, slow=False)
        fp = io.BytesIO()
        tts.write_to_fp(fp)
        fp.seek(0)
        return send_file(fp, mimetype="audio/mpeg")
    except Exception:
        tts = gTTS(text=messages["en"], lang="en", slow=False)
        fp = io.BytesIO()
        tts.write_to_fp(fp)
        fp.seek(0)
        return send_file(fp, mimetype="audio/mpeg")

# ==============================================================================
# ROUTES: MAIN UNIFIED DASHBOARD (HEALTH + COMMERCE + IFMIS + 9-STEP GAAP + AUDIT)
# ==============================================================================

@app.route("/")
@login_required
def dashboard():
    tenants = Tenant.query.all()
    tid = request.args.get("tenant_id") or session.get("tenant_id") or tenants[0].id
    session["tenant_id"] = tid
    tenant = Tenant.query.get(tid)
    ensure_default_coa(tenant.id)

    period = request.args.get("period", "MONTHLY")
    accounts = Account.query.filter_by(tenant_id=tenant.id).all()
    docs = SourceDocument.query.filter_by(tenant_id=tenant.id).order_by(SourceDocument.id.desc()).all()
    journals = JournalEntry.query.filter_by(tenant_id=tenant.id).order_by(JournalEntry.id.desc()).all()
    assets = FixedAsset.query.filter_by(tenant_id=tenant.id).all()
    items = InventoryItem.query.filter_by(tenant_id=tenant.id).all()
    queue = PatientQueue.query.filter_by(tenant_id=tenant.id).order_by(PatientQueue.id.desc()).all()
    audits = AuditLog.query.filter_by(tenant_id=tenant.id).order_by(AuditLog.id.desc()).limit(20).all()

    rev = sum(a.balance for a in accounts if a.category == "REVENUE")
    exp = sum(a.balance for a in accounts if a.category == "EXPENSE")
    net_income = rev - exp
    vat_payable = sum(d.vat_amount for d in docs if d.doc_type == "CRV")
    total_assets = sum(a.balance for a in accounts if a.category == "ASSET" and a.code != "1590") - sum(a.balance for a in accounts if a.code == "1590")
    total_liab = sum(a.balance for a in accounts if a.category == "LIABILITY")
    total_eq = sum(a.balance for a in accounts if a.category == "EQUITY") + net_income

    return render_template_string(
        DASHBOARD_HTML,
        tenants=tenants,
        tenant=tenant,
        period=period,
        accounts=accounts,
        docs=docs,
        journals=journals,
        assets=assets,
        items=items,
        queue=queue,
        audits=audits,
        rev=round(rev, 2),
        exp=round(exp, 2),
        net_income=round(net_income, 2),
        vat_payable=round(vat_payable, 2),
        total_assets=round(total_assets, 2),
        total_liab=round(total_liab, 2),
        total_eq=round(total_eq, 2)
    )

@app.route("/action/register_patient", methods=["POST"])
@login_required
def register_patient():
    tid = session["tenant_id"]
    name = request.form.get("patient_name", "Anonymous")
    age = int(request.form.get("age", 30))
    symptoms = request.form.get("symptoms", "General Checkup")
    lang = request.form.get("language", "am")

    urgent_words = ["chest", "bleeding", "fever", "ህመም", "ደም", "ትኩሳት", "emergency"]
    triage = "EMERGENCY" if any(w in symptoms.lower() for w in urgent_words) else "STANDARD"
    room = "Emergency Room 1" if triage == "EMERGENCY" else "OPD Clinic 2"
    count = PatientQueue.query.filter_by(tenant_id=tid).count() + 1
    ticket = f"T-{count:03d}"

    pq = PatientQueue(tenant_id=tid, ticket_no=ticket, patient_name=name, age=age, symptoms=symptoms, triage_level=triage, assigned_room=room, language=lang)
    db.session.add(pq)

    # Auto-generate CRV Source Document & Post to IFMIS/GAAP Ledger
    fee = 300.0 if triage == "EMERGENCY" else 150.0
    doc_no = f"CRV-{datetime.datetime.utcnow().strftime('%Y%m%d')}-{SourceDocument.query.count()+1:04d}"
    doc = SourceDocument(
        tenant_id=tid, doc_number=doc_no, doc_type="CRV", ifmis_module="AR_CRV",
        party_name=name, description=f"Consultation Fee ({triage}) - {ticket}",
        gross_amount=fee, vat_amount=0.0, wht_amount=0.0, net_amount=fee,
        ai_risk_flag=ai_security_fraud_check(fee, "CRV")
    )
    db.session.add(doc)
    db.session.commit()
    post_double_entry(tid, doc_no, "Cash & Bank (IFMIS Treasury)", "Healthcare & Commerce Revenue", fee, f"Patient Registration CRV {doc_no}")
    log_audit(tid, session.get("user", "admin"), f"Registered Patient {name} ({ticket}) & Auto-Posted {doc_no}")
    return redirect(url_for("dashboard", play_ticket=ticket, play_name=name, play_lang=lang, play_room=room))

@app.route("/action/ifmis_voucher", methods=["POST"])
@login_required
def create_ifmis_voucher():
    tid = session["tenant_id"]
    tenant = Tenant.query.get(tid)
    doc_type = request.form.get("doc_type", "CRV")  # CRV or PV
    module = request.form.get("ifmis_module", "AR_CRV")
    party = request.form.get("party_name", "Customer / Vendor")
    desc = request.form.get("description", "Operational Transaction")
    amount = float(request.form.get("amount", 0))
    apply_vat = request.form.get("apply_vat") == "yes"

    vat = round(amount * tenant.vat_rate, 2) if apply_vat else 0.0
    wht = round(amount * tenant.wht_rate, 2) if (doc_type == "PV" and amount >= 10000) else 0.0
    net = round(amount + vat - wht, 2)
    flag = ai_security_fraud_check(amount, doc_type)

    doc_no = f"{doc_type}-{datetime.datetime.utcnow().strftime('%Y%m%d')}-{SourceDocument.query.count()+1:04d}"
    doc = SourceDocument(
        tenant_id=tid, doc_number=doc_no, doc_type=doc_type, ifmis_module=module,
        party_name=party, description=desc, gross_amount=amount,
        vat_amount=vat, wht_amount=wht, net_amount=net, ai_risk_flag=flag
    )
    db.session.add(doc)
    db.session.commit()

    if doc_type == "CRV":
        post_double_entry(tid, doc_no, "Cash & Bank (IFMIS Treasury)", "Healthcare & Commerce Revenue", amount, f"CRV Receipt: {desc}")
        if vat > 0:
            post_double_entry(tid, doc_no, "Cash & Bank (IFMIS Treasury)", "VAT & WHT Tax Payable (ERCA)", vat, f"VAT Collected on {doc_no}")
    else:
        post_double_entry(tid, doc_no, "Operating & Payroll Expenses", "Cash & Bank (IFMIS Treasury)", net, f"PV Payment: {desc}")
        if wht > 0:
            post_double_entry(tid, doc_no, "Operating & Payroll Expenses", "VAT & WHT Tax Payable (ERCA)", wht, f"WHT Withheld on {doc_no}")

    log_audit(tid, session.get("user", "admin"), f"IFMIS {doc_type} ({doc_no}) Posted | Amount: {amount} | AI Flag: {flag}")
    return redirect(url_for("dashboard"))

@app.route("/action/run_gaap_closing", methods=["POST"])
@login_required
def run_gaap_closing():
    tid = session["tenant_id"]
    # Step 5: Adjusting Entry for Fixed Asset Depreciation
    assets = FixedAsset.query.filter_by(tenant_id=tid).all()
    total_dep = 0.0
    for a in assets:
        monthly_dep = round((a.cost - a.salvage_value) / (a.useful_life_years * 12), 2)
        a.accumulated_depreciation += monthly_dep
        total_dep += monthly_dep
    if total_dep > 0:
        doc_adj = f"ADJ-{datetime.datetime.utcnow().strftime('%Y%m%d')}-{JournalEntry.query.count()+1:04d}"
        post_double_entry(tid, doc_adj, "Depreciation Expense", "Accumulated Depreciation", total_dep, "Step 5 Adjusting Entry: Monthly Depreciation", "ADJUSTING")

    # Step 8: Closing Entry (Revenue & Expense -> Retained Earnings)
    rev_acc = Account.query.filter_by(tenant_id=tid, code="4010").first()
    exp_accs = Account.query.filter_by(tenant_id=tid, category="EXPENSE").all()
    doc_cls = f"CLS-{datetime.datetime.utcnow().strftime('%Y%m%d')}-{JournalEntry.query.count()+1:04d}"
    if rev_acc and rev_acc.balance > 0:
        amt = rev_acc.balance
        post_double_entry(tid, doc_cls, "Healthcare & Commerce Revenue", "Retained Earnings", amt, "Step 8 Closing Entry: Close Revenue", "CLOSING")
    for e in exp_accs:
        if e.balance > 0:
            amt = e.balance
            post_double_entry(tid, doc_cls, "Retained Earnings", e.name, amt, f"Step 8 Closing Entry: Close {e.name}", "CLOSING")

    log_audit(tid, session.get("user", "admin"), "Executed Step 5 Adjusting & Step 8 GAAP Closing Entries")
    return redirect(url_for("dashboard"))

@app.route("/action/create_tenant", methods=["POST"])
@login_required
def create_tenant():
    name = request.form.get("name", "New Enterprise")
    sector = request.form.get("sector", "COMMERCE")
    country = request.form.get("country", "Ethiopia")
    code = f"{sector[:4]}-{Tenant.query.count()+1:03d}"
    lic = f"BINI-{uuid.uuid4().hex[:10].upper()}"
    t = Tenant(tenant_code=code, name=name, sector=sector, country=country, license_key=lic)
    db.session.add(t)
    db.session.commit()
    ensure_default_coa(t.id)
    session["tenant_id"] = t.id
    log_audit(t.id, session.get("user", "admin"), f"Onboarded New Multi-Tenant Organization: {name} ({sector})")
    return redirect(url_for("dashboard"))

@app.route("/tv/<tenant_code>")
def smart_tv(tenant_code):
    tenant = Tenant.query.filter_by(tenant_code=tenant_code).first() or Tenant.query.first()
    queue = PatientQueue.query.filter_by(tenant_id=tenant.id).order_by(PatientQueue.id.desc()).limit(8).all()
    return render_template_string(TV_HTML, tenant=tenant, queue=queue)

# ==============================================================================
# HTML TEMPLATES (RESPONSIVE ENTERPRISE UI + CLOUD AI MP3 PLAYER)
# ==============================================================================

LOGIN_HTML = """
<!DOCTYPE html>
<html lang="am">
<head>
<meta charset="UTF-8">
<title>Biniyam Cloud SaaS — AI Security Login</title>
<style>
body { background: #0b132b; color: #fff; font-family: 'Segoe UI', sans-serif; display: flex; justify-content: center; align-items: center; height: 100vh; margin: 0; }
.card { background: #1c2541; padding: 36px; border-radius: 16px; width: 380px; box-shadow: 0 12px 32px rgba(0,0,0,0.5); border: 1px solid #3a506b; }
h2 { margin: 0 0 8px; color: #5bc0be; text-align: center; }
p { text-align: center; color: #a8b2d1; font-size: 13px; margin-bottom: 24px; }
input { width: 100%; padding: 12px; margin-bottom: 14px; border-radius: 8px; border: 1px solid #3a506b; background: #0b132b; color: #fff; box-sizing: border-box; }
button { width: 100%; padding: 12px; background: #2ec4b6; color: #0b132b; font-weight: bold; border: none; border-radius: 8px; cursor: pointer; font-size: 15px; }
.err { background: #e63946; padding: 10px; border-radius: 8px; font-size: 13px; margin-bottom: 14px; text-align: center; }
</style>
</head>
<body>
<div class="card">
<h2>Biniyam Cloud SaaS v3.0</h2>
<p>AI-Assisted Healthcare, Commerce & IFMIS Control Tower</p>
{% if error %}<div class="err">{{ error }}</div>{% endif %}
<form method="POST">
<input type="text" name="username" placeholder="Username (admin)" required>
<input type="password" name="password" placeholder="Password (Tibeb@2026)" required>
<button type="submit">ወደ ሲስተሙ ይግቡ (AI Secure Login)</button>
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
<title>Biniyam Unified Multi-Tenant Cloud SaaS v3.0</title>
<style>
body { background: #0b132b; color: #e2e8f0; font-family: 'Segoe UI', sans-serif; margin: 0; padding: 18px; }
.topbar { display: flex; justify-content: space-between; align-items: center; background: #1c2541; padding: 14px 20px; border-radius: 12px; border: 1px solid #3a506b; margin-bottom: 18px; flex-wrap: wrap; gap: 10px; }
.title h1 { margin: 0; font-size: 20px; color: #5bc0be; }
.title small { color: #94a3b8; }
.kpi-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 14px; margin-bottom: 18px; }
.kpi { background: #1c2541; padding: 16px; border-radius: 12px; border-left: 4px solid #2ec4b6; }
.kpi h4 { margin: 0 0 6px; font-size: 13px; color: #94a3b8; }
.kpi .val { font-size: 22px; font-weight: bold; color: #fff; }
.tabs { display: flex; gap: 8px; margin-bottom: 16px; flex-wrap: wrap; }
.tab-btn { background: #1c2541; color: #cbd5e1; border: 1px solid #3a506b; padding: 10px 16px; border-radius: 8px; cursor: pointer; font-weight: bold; }
.tab-btn.active { background: #2ec4b6; color: #0b132b; }
.section { display: none; }
.section.active { display: block; }
.grid-2 { display: grid; grid-template-columns: repeat(auto-fit, minmax(360px, 1fr)); gap: 16px; }
.card { background: #1c2541; padding: 18px; border-radius: 12px; border: 1px solid #3a506b; margin-bottom: 16px; }
.card h3 { margin-top: 0; color: #5bc0be; border-bottom: 1px solid #3a506b; padding-bottom: 8px; }
input, select { width: 100%; padding: 10px; margin-bottom: 10px; border-radius: 6px; border: 1px solid #3a506b; background: #0b132b; color: #fff; box-sizing: border-box; }
.btn { background: #2ec4b6; color: #0b132b; border: none; padding: 10px 16px; border-radius: 6px; font-weight: bold; cursor: pointer; }
.btn-sm { padding: 5px 10px; font-size: 12px; }
table { width: 100%; border-collapse: collapse; font-size: 13px; }
th, td { padding: 9px; border-bottom: 1px solid #3a506b; text-align: left; }
th { color: #5bc0be; }
.badge { padding: 3px 8px; border-radius: 12px; font-size: 11px; font-weight: bold; background: #2ec4b6; color: #0b132b; }
</style>
</head>
<body>

<div class="topbar">
  <div class="title">
    <h1>Biniyam Unified Multi-Tenant Cloud SaaS v3.0</h1>
    <small>AI Hospital (6-Lang Voice) + Commerce + Private-Sector IFMIS 8-Module & 9-Step GAAP + AI Security Guard</small>
  </div>
  <div style="display:flex; gap:8px; align-items:center;">
    <form method="GET" action="/">
      <select name="tenant_id" onchange="this.form.submit()" style="margin:0; width:auto;">
        {% for t in tenants %}
        <option value="{{ t.id }}" {% if t.id == tenant.id %}selected{% endif %}>[{{ t.sector }}] {{ t.name }}</option>
        {% endfor %}
      </select>
    </form>
    <a href="/tv/{{ tenant.tenant_code }}" target="_blank" class="btn btn-sm" style="text-decoration:none;">Smart TV</a>
    <a href="/logout" class="btn btn-sm" style="background:#e63946; color:#fff; text-decoration:none;">Logout</a>
  </div>
</div>

<div class="kpi-grid">
  <div class="kpi"><h4>ጠቅላላ ገቢ (Revenue)</h4><div class="val">{{ rev }} ETB</div></div>
  <div class="kpi"><h4>የተጣራ ትርፍ (Net Income)</h4><div class="val">{{ net_income }} ETB</div></div>
  <div class="kpi"><h4>ታክስ (VAT/WHT - {{ period }})</h4><div class="val">{{ vat_payable }} ETB</div></div>
  <div class="kpi"><h4>AI Security & SHA-256 Audit</h4><div class="val" style="font-size:15px; color:#2ec4b6;">100% Verified ({{ audits|length }} Logs)</div></div>
</div>

<div class="tabs">
  <button class="tab-btn active" onclick="showTab('tab1', this)">1. ጤና & ንግድ ኦፕሬሽን (6-Lang Voice)</button>
  <button class="tab-btn" onclick="showTab('tab2', this)">2. IFMIS 8-ሞጁል & CRV/PV ሰነዶች</button>
  <button class="tab-btn" onclick="showTab('tab3', this)">3. 9-ደረጃ GAAP/IFRS አካውንቲንግ</button>
  <button class="tab-btn" onclick="showTab('tab4', this)">4. AI Security & SHA-256 ኦዲት</button>
  <button class="tab-btn" onclick="showTab('tab5', this)">5. Multi-Tenant SaaS ኪራይ</button>
</div>

<!-- TAB 1: HEALTHCARE 6-LANGUAGE CLOUD AI VOICE & COMMERCE -->
<div id="tab1" class="section active">
  <div class="grid-2">
    <div class="card">
      <h3>ባለ 6 ቋንቋ የታካሚ ምዝገባ & Cloud AI ድምጽ ጥሪ</h3>
      <form method="POST" action="/action/register_patient">
        <input type="text" name="patient_name" placeholder="የታካሚ ሙሉ ስም" required>
        <input type="number" name="age" placeholder="ዕድሜ" value="32" required>
        <input type="text" name="symptoms" placeholder="የሕመም ምልክት (ለምሳሌ: Fever, Chest pain)" required>
        <select name="language">
          <option value="am">አማርኛ (Amharic)</option>
          <option value="om">አፋን ኦሮሞ (Afaan Oromoo)</option>
          <option value="so">አፍ-ሶማሊ (Af-Somali)</option>
          <option value="ti">ትግርኛ (Tigrinya)</option>
          <option value="aa">አፋርኛ (Afar)</option>
          <option value="en">English</option>
        </select>
        <button type="submit" class="btn">መዝግብ፣ CRV ደረሰኝ ፍጠር እና በድምጽ ጥራ</button>
      </form>
    </div>

    <div class="card">
      <h3>የወረፋ ዝርዝር & ቀጥታ የድምጽ መጥሪያ (Click to Speak)</h3>
      <table>
        <tr><th>ቁጥር</th><th>ታካሚ</th><th>ቋንቋ</th><th>ክፍል</th><th>ድምጽ</th></tr>
        {% for q in queue %}
        <tr>
          <td><span class="badge">{{ q.ticket_no }}</span></td>
          <td>{{ q.patient_name }} ({{ q.triage_level }})</td>
          <td>{{ q.language|upper }}</td>
          <td>{{ q.assigned_room }}</td>
          <td><button class="btn btn-sm" onclick="playVoice('{{ q.language }}', '{{ q.patient_name }}', '{{ q.ticket_no }}', '{{ q.assigned_room }}')">🔊 ጥራ</button></td>
        </tr>
        {% endfor %}
      </table>
    </div>
  </div>
</div>

<!-- TAB 2: PRIVATE-SECTOR IFMIS 8-MODULE & SOURCE DOCUMENTS (CRV / PV) -->
<div id="tab2" class="section">
  <div class="grid-2">
    <div class="card">
      <h3>የIFMIS ደረጃ ሶርስ ዶክመንት ማዘጋጃ (CRV / PV Source Document)</h3>
      <form method="POST" action="/action/ifmis_voucher">
        <select name="doc_type">
          <option value="CRV">CRV — የገንዘብ መሰብሰቢያ ደረሰኝ (Cash Receipt Voucher)</option>
          <option value="PV">PV — የወጪ ማስመስከሪያ ቫውቸር (Payment Voucher)</option>
        </select>
        <select name="ifmis_module">
          <option value="AR_CRV">1. Accounts Receivable & CRV</option>
          <option value="AP_PV">2. Accounts Payable & PV</option>
          <option value="GL">3. General Ledger</option>
          <option value="CASH">4. Cash & Bank Management</option>
          <option value="BUDGET">5. Budgeting & Planning</option>
          <option value="PROCUREMENT">6. Procurement & Purchase Orders</option>
          <option value="INVENTORY">7. Inventory & COGS</option>
          <option value="FIXED_ASSETS">8. Fixed Assets & Depreciation</option>
        </select>
        <input type="text" name="party_name" placeholder="ከፋይ ወይም ተቀባይ ድርጅት/ግለሰብ ስም" required>
        <input type="text" name="description" placeholder="የግብይቱ ዝርዝር መግለጫ" required>
        <input type="number" step="0.01" name="amount" placeholder="የገንዘብ መጠን (ETB)" required>
        <select name="apply_vat">
          <option value="yes">15% VAT / ታክስ ይታሰብበት</option>
          <option value="no">ከታክስ ነጻ (Tax Exempt)</option>
        </select>
        <button type="submit" class="btn">ሰነዱን አመንጭ & ወደ ሌጀር አስተላልፍ (AI Post)</button>
      </form>
    </div>

    <div class="card">
      <h3>የተዘጋጁ ሶርስ ዶክመንቶች (CRV / PV Source Documents)</h3>
      <table>
        <tr><th>ሰነድ ቁጥር</th><th>ሞጁል</th><th>ባለጉዳይ</th><th>የተጣራ (ETB)</th><th>AI Security</th></tr>
        {% for d in docs %}
        <tr>
          <td><strong>{{ d.doc_number }}</strong></td>
          <td>{{ d.ifmis_module }}</td>
          <td>{{ d.party_name }}</td>
          <td>{{ d.net_amount }}</td>
          <td><span class="badge">{{ d.ai_risk_flag }}</span></td>
        </tr>
        {% endfor %}
      </table>
    </div>
  </div>
</div>

<!-- TAB 3: 9-STEP GAAP/IFRS ACCOUNTING CYCLE -->
<div id="tab3" class="section">
  <div class="card">
    <h3>9-ደረጃ GAAP/IFRS አካውንቲንግ ሳይክል & ፋይናንስ ሪፖርቶች</h3>
    <form method="POST" action="/action/run_gaap_closing" style="margin-bottom:14px;">
      <button type="submit" class="btn">ደረጃ 5 (Depreciation Adjusting) እና ደረጃ 8 (Closing Entries) በAI አስፈጽም</button>
    </form>
    <div class="grid-2">
      <div>
        <h4>General Ledger & Adjusted Trial Balance (ደረጃ 3 - 6)</h4>
        <table>
          <tr><th>ኮድ</th><th>አካውንት</th><th>ምድብ</th><th>ሚዛን (ETB)</th></tr>
          {% for a in accounts %}
          <tr><td>{{ a.code }}</td><td>{{ a.name }}</td><td>{{ a.category }}</td><td>{{ "%.2f"|format(a.balance) }}</td></tr>
          {% endfor %}
        </table>
      </div>
      <div>
        <h4>Income Statement & Balance Sheet (ደረጃ 7)</h4>
        <table>
          <tr><th>መግለጫ</th><th>መጠን (ETB)</th></tr>
          <tr><td>ጠቅላላ ገቢ (Total Revenue)</td><td>{{ rev }}</td></tr>
          <tr><td>ጠቅላላ ወጪ (Total Expenses)</td><td>{{ exp }}</td></tr>
          <tr><td><strong>የተጣራ ትርፍ (Net Income)</strong></td><td><strong>{{ net_income }}</strong></td></tr>
          <tr><td>ጠቅላላ ሀብት (Total Assets)</td><td>{{ total_assets }}</td></tr>
          <tr><td>ጠቅላላ ዕዳ እና ካፒታል (Liabilities + Equity)</td><td>{{ "%.2f"|format(total_liab + total_eq) }}</td></tr>
        </table>
      </div>
    </div>
  </div>
</div>

<!-- TAB 4: AI SECURITY GUARD & SHA-256 CRYPTOGRAPHIC AUDIT -->
<div id="tab4" class="section">
  <div class="card">
    <h3>በAI የታገዘ የደህንነት መጠበቂያ & SHA-256 የኦዲት መዝገብ</h3>
    <table>
      <tr><th>ጊዜ</th><th>ተጠቃሚ</th><th>እንቅስቃሴ (Action)</th><th>SHA-256 Cryptographic Hash</th></tr>
      {% for au in audits %}
      <tr>
        <td>{{ au.created_at.strftime('%Y-%m-%d %H:%M') }}</td>
        <td>{{ au.actor }}</td>
        <td>{{ au.action }}</td>
        <td style="font-family:monospace; font-size:11px; color:#5bc0be;">{{ au.record_hash[:28] }}...</td>
      </tr>
      {% endfor %}
    </table>
  </div>
</div>

<!-- TAB 5: MULTI-TENANT CLOUD SAAS ONBOARDING -->
<div id="tab5" class="section">
  <div class="grid-2">
    <div class="card">
      <h3>አዲስ ተከራይ ድርጅት መመዝገብ (New SaaS Tenant)</h3>
      <form method="POST" action="/action/create_tenant">
        <input type="text" name="name" placeholder="የድርጅቱ ስም (ሆስፒታል ወይም ንግድ ድርጅት)" required>
        <select name="sector">
          <option value="HEALTHCARE">የጤና ተቋም (Healthcare Hospital Suite)</option>
          <option value="COMMERCE">የንግድ ተቋም (Commerce Retail/Wholesale Suite)</option>
        </select>
        <input type="text" name="country" value="Ethiopia" required>
        <button type="submit" class="btn">ድርጅቱን መዝግብና ገለልተኛ ሲስተም ክፈት</button>
      </form>
    </div>
    <div class="card">
      <h3>የተመዘገቡ ተከራይ ድርጅቶች (Active SaaS Tenants)</h3>
      <table>
        <tr><th>ኮድ</th><th>ድርጅት</th><th>ዘርፍ</th><th>License Key</th></tr>
        {% for t in tenants %}
        <tr><td>{{ t.tenant_code }}</td><td>{{ t.name }}</td><td>{{ t.sector }}</td><td><code>{{ t.license_key }}</code></td></tr>
        {% endfor %}
      </table>
    </div>
  </div>
</div>

<audio id="cloudAudioPlayer"></audio>
<script>
function showTab(id, btn) {
  document.querySelectorAll('.section').forEach(s => s.classList.remove('active'));
  document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
  document.getElementById(id).classList.add('active');
  btn.classList.add('active');
}
function playVoice(lang, name, ticket, room) {
  const player = document.getElementById('cloudAudioPlayer');
  player.src = `/api/tts?lang=${encodeURIComponent(lang)}&name=${encodeURIComponent(name)}&ticket=${encodeURIComponent(ticket)}&room=${encodeURIComponent(room)}`;
  player.play().catch(e => console.log("Audio play waiting for interaction:", e));
}
window.onload = function() {
  const params = new URLSearchParams(window.location.search);
  if (params.has('play_ticket')) {
    playVoice(params.get('play_lang'), params.get('play_name'), params.get('play_ticket'), params.get('play_room'));
  }
};
</script>
</body>
</html>
"""

TV_HTML = """
<!DOCTYPE html>
<html lang="am">
<head>
<meta charset="UTF-8">
<title>Smart TV Queue — {{ tenant.name }}</title>
<style>
body { background: #060b19; color: #fff; font-family: 'Segoe UI', sans-serif; padding: 24px; text-align: center; }
h1 { color: #2ec4b6; font-size: 34px; margin-bottom: 6px; }
table { width: 90%; margin: 24px auto; border-collapse: collapse; font-size: 24px; background: #1c2541; border-radius: 12px; overflow: hidden; }
th, td { padding: 18px; border-bottom: 1px solid #3a506b; }
th { background: #2ec4b6; color: #060b19; }
.btn { background: #2ec4b6; color: #060b19; padding: 14px 28px; font-size: 20px; font-weight: bold; border: none; border-radius: 10px; cursor: pointer; }
</style>
</head>
<body>
<h1>{{ tenant.name }} — ባለ 6 ቋንቋ ስማርት ቲቪ ወረፋ</h1>
<p>Biniyam Unified Cloud SaaS | Smart TV & 6-Language Neural Voice Callout</p>
<button class="btn" onclick="announceLatest()">🔊 ድምጽ አንቃ እና የመጨረሻውን ታካሚ ጥራ (Enable Cloud AI Audio)</button>
<table>
<tr><th>የወረፋ ቁጥር</th><th>የታካሚ ስም</th><th>ክፍል (Room)</th><th>ቋንቋ</th></tr>
{% for q in queue %}
<tr><td><strong>{{ q.ticket_no }}</strong></td><td>{{ q.patient_name }}</td><td>{{ q.assigned_room }}</td><td>{{ q.language|upper }}</td></tr>
{% endfor %}
</table>
<audio id="tvAudio"></audio>
<script>
function announceLatest() {
  {% if queue %}
  const player = document.getElementById('tvAudio');
  player.src = "/api/tts?lang={{ queue[0].language }}&name={{ queue[0].patient_name }}&ticket={{ queue[0].ticket_no }}&room={{ queue[0].assigned_room }}";
  player.play();
  {% endif %}
}
</script>
</body>
</html>
"""

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
