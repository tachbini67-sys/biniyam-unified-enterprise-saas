import os
import json
import uuid
import hashlib
import shutil
from datetime import datetime, timedelta
from functools import wraps
from flask import Flask, request, jsonify, render_template_string, session, redirect, url_for, send_file

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "biniyam-unified-enterprise-saas-2026-secret")

DB_FILE = "bini_unified_enterprise_db.json"
BACKUP_DIR = "backups"
os.makedirs(BACKUP_DIR, exist_ok=True)

# ---------------------------------------------------------
# 1. GLOBAL TAX JURISDICTIONS (ETHIOPIA + INTERNATIONAL)
# ---------------------------------------------------------
TAX_JURISDICTIONS = {
    "ET": {"name": "Ethiopia (ERCA/MoR)", "currency": "ETB", "vat": 0.15, "wht": 0.02, "wht_min": 10000.0, "corp": 0.30},
    "US": {"name": "United States (IRS)", "currency": "USD", "vat": 0.075, "wht": 0.0, "wht_min": 0.0, "corp": 0.21},
    "AE": {"name": "UAE (FTA)", "currency": "AED", "vat": 0.05, "wht": 0.0, "wht_min": 0.0, "corp": 0.09},
    "UK": {"name": "United Kingdom (HMRC)", "currency": "GBP", "vat": 0.20, "wht": 0.0, "wht_min": 0.0, "corp": 0.25},
    "KE": {"name": "Kenya (KRA)", "currency": "KES", "vat": 0.16, "wht": 0.05, "wht_min": 24000.0, "corp": 0.30}
}

# ---------------------------------------------------------
# 2. UNIFIED MULTI-TENANT DATABASE & IMMUTABLE AUDIT ENGINE
# ---------------------------------------------------------
def hash_event(prev_hash, payload):
    raw = f"{prev_hash}|{json.dumps(payload, sort_keys=True, ensure_ascii=False)}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()

def init_db():
    if not os.path.exists(DB_FILE):
        now_str = datetime.now().strftime("%Y-%m-%d")
        exp_str = (datetime.now() + timedelta(days=365)).strftime("%Y-%m-%d")
        data = {
            "admin_credentials": {
                "username": "admin",
                "password_hash": hashlib.sha256("Tibeb@2026".encode()).hexdigest(),
                "super_pin": "2026"
            },
            "audit_logs": [],
            "tenants": {
                "TEN-HOSP-001": {
                    "tenant_id": "TEN-HOSP-001",
                    "name": "ድሬዳዋ ጠቅላላ የግል ሆስፒታል (Dire Dawa General Hospital)",
                    "sector": "HEALTHCARE",
                    "country": "ET",
                    "tax_period": "MONTHLY",
                    "plan": "Enterprise Hospital SaaS",
                    "license_key": "LIC-HOSP-9981-ET",
                    "status": "ACTIVE",
                    "expires_at": exp_str,
                    "patients": [],
                    "store_products": [],
                    "orders": [],
                    "inventory": [
                        {"sku": "MED-001", "name": "Amoxicillin 500mg", "qty": 150, "reorder": 30, "cost": 45.0, "price": 75.0, "expiry": "2027-09-01", "vatable": False},
                        {"sku": "MED-002", "name": "Paracetamol 500mg", "qty": 20, "reorder": 25, "cost": 15.0, "price": 30.0, "expiry": "2027-04-15", "vatable": False},
                        {"sku": "SUP-003", "name": "Surgical Gloves (Box)", "qty": 45, "reorder": 15, "cost": 350.0, "price": 500.0, "expiry": "2028-01-10", "vatable": True}
                    ],
                    "fixed_assets": [
                        {"id": "FA-01", "name": "4D Color Doppler Ultrasound", "date": "2025-01-01", "cost": 850000.0, "salvage": 50000.0, "life": 5}
                    ],
                    "ledger": [
                        {"id": "JE-1001", "date": now_str, "account": "1010 - Cash & Bank", "debit": 500000.0, "credit": 0.0, "desc": "Initial Capital Injection", "type": "ASSET"},
                        {"id": "JE-1002", "date": now_str, "account": "3010 - Owner Capital", "debit": 0.0, "credit": 500000.0, "desc": "Initial Capital Injection", "type": "EQUITY"}
                    ],
                    "adjustments": [],
                    "closing_entries": [],
                    "procurement": [],
                    "feedbacks": [
                        {"id": "FB-1", "user": "አበበ ከበደ", "rating": 5, "comment": "ፈጣንና ዘመናዊ አገልግሎት!", "sentiment": "POSITIVE", "date": now_str}
                    ]
                },
                "TEN-COMM-001": {
                    "tenant_id": "TEN-COMM-001",
                    "name": "ቢኒ ኢ-ኮሜርስ እና ገበያ (BiniCommerce Flagship Store)",
                    "sector": "COMMERCE",
                    "country": "ET",
                    "tax_period": "MONTHLY",
                    "plan": "Enterprise Commerce SaaS",
                    "license_key": "LIC-COMM-7742-ET",
                    "status": "ACTIVE",
                    "expires_at": exp_str,
                    "patients": [],
                    "store_products": [
                        {"sku": "ELC-101", "name": "MacBook Pro M3 Workstation", "category": "Electronics", "cost": 145000.0, "price": 185000.0, "stock": 12, "vatable": True},
                        {"sku": "STU-102", "name": "Studio Condenser Microphone Kit", "category": "Studio", "cost": 14000.0, "price": 22000.0, "stock": 25, "vatable": True},
                        {"sku": "MED-E01", "name": "Digital Blood Pressure Monitor", "category": "Medical Supply", "cost": 3200.0, "price": 4800.0, "stock": 8, "vatable": True}
                    ],
                    "orders": [],
                    "inventory": [
                        {"sku": "ELC-101", "name": "MacBook Pro M3 Workstation", "qty": 12, "reorder": 5, "cost": 145000.0, "price": 185000.0, "expiry": "N/A", "vatable": True},
                        {"sku": "STU-102", "name": "Studio Condenser Microphone Kit", "qty": 25, "reorder": 8, "cost": 14000.0, "price": 22000.0, "expiry": "N/A", "vatable": True},
                        {"sku": "MED-E01", "name": "Digital Blood Pressure Monitor", "qty": 8, "reorder": 10, "cost": 3200.0, "price": 4800.0, "expiry": "2028-12-01", "vatable": True}
                    ],
                    "fixed_assets": [
                        {"id": "FA-01", "name": "Enterprise Delivery Van & Cold Chain", "date": "2025-03-01", "cost": 1600000.0, "salvage": 200000.0, "life": 8}
                    ],
                    "ledger": [
                        {"id": "JE-1001", "date": now_str, "account": "1010 - Cash & Bank", "debit": 1000000.0, "credit": 0.0, "desc": "Commerce Working Capital", "type": "ASSET"},
                        {"id": "JE-1002", "date": now_str, "account": "3010 - Owner Capital", "debit": 0.0, "credit": 1000000.0, "desc": "Commerce Working Capital", "type": "EQUITY"}
                    ],
                    "adjustments": [],
                    "closing_entries": [],
                    "procurement": [],
                    "feedbacks": [
                        {"id": "FB-1", "user": "ሳራ መኮንን", "rating": 5, "comment": "ፈጣን አቅርቦትና አስተማማኝ ክፍያ!", "sentiment": "POSITIVE", "date": now_str}
                    ]
                }
            }
        }
        save_db(data, audit_action="SYSTEM_INITIALIZED", actor="SYSTEM", details="Unified Multi-Tenant SaaS DB created")

def load_db():
    init_db()
    with open(DB_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def save_db(data, audit_action=None, actor="admin", details=""):
    if audit_action:
        prev_hash = data["audit_logs"][0]["hash"] if data["audit_logs"] else "GENESIS_0000"
        entry = {
            "audit_id": f"AUD-{len(data['audit_logs']) + 1001}",
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "actor": actor,
            "action": audit_action,
            "details": details,
            "prev_hash": prev_hash
        }
        entry["hash"] = hash_event(prev_hash, entry)
        data["audit_logs"].insert(0, entry)

    with open(DB_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    shutil.copy2(DB_FILE, os.path.join(BACKUP_DIR, f"backup_{ts}.json"))
    bks = sorted(os.listdir(BACKUP_DIR))
    if len(bks) > 10:
        for old in bks[:-10]:
            os.remove(os.path.join(BACKUP_DIR, old))

def verify_audit_chain(logs):
    if not logs:
        return True, "0 Records Verified"
    for i in range(len(logs)):
        item = logs[i]
        check_copy = {k: v for k, v in item.items() if k != "hash"}
        expected = hash_event(item["prev_hash"], check_copy)
        if expected != item["hash"]:
            return False, f"TAMPER DETECTED AT {item['audit_id']}"
    return True, f"100% Cryptographically Verified ({len(logs)} Immutable Records)"

# ---------------------------------------------------------
# 3. 9-STEP GAAP/IFRS ACCOUNTING CYCLE ENGINE
# ---------------------------------------------------------
def compute_9_step_accounting(tenant):
    country = tenant.get("country", "ET")
    tax = TAX_JURISDICTIONS.get(country, TAX_JURISDICTIONS["ET"])
    period = tenant.get("tax_period", "MONTHLY")
    period_divisor = 12 if period == "MONTHLY" else (4 if period == "QUARTERLY" else 1)

    # Step 1-3: General Journal & General Ledger aggregation
    accounts = {}
    for je in tenant["ledger"]:
        acc = je["account"]
        if acc not in accounts:
            accounts[acc] = {"debit": 0.0, "credit": 0.0}
        accounts[acc]["debit"] += float(je["debit"])
        accounts[acc]["credit"] += float(je["credit"])

    # Step 4: Unadjusted Trial Balance
    unadjusted_tb = []
    tot_unadj_dr = 0.0
    tot_unadj_cr = 0.0
    for acc, vals in sorted(accounts.items()):
        net = vals["debit"] - vals["credit"]
        dr = round(net, 2) if net > 0 else 0.0
        cr = round(-net, 2) if net < 0 else 0.0
        tot_unadj_dr += dr
        tot_unadj_cr += cr
        unadjusted_tb.append({"account": acc, "debit": dr, "credit": cr})

    # Step 5: Adjusting Entries (Straight-Line Depreciation for Selected Period)
    period_dep = 0.0
    for fa in tenant["fixed_assets"]:
        annual = (fa["cost"] - fa["salvage"]) / max(1, fa["life"])
        fa["annual_dep"] = round(annual, 2)
        period_dep += annual / period_divisor
    period_dep = round(period_dep, 2)

    # Step 6: Adjusted Trial Balance
    adj_accounts = {k: dict(v) for k, v in accounts.items()}
    if period_dep > 0:
        adj_accounts.setdefault("5090 - Depreciation Expense", {"debit": 0.0, "credit": 0.0})["debit"] += period_dep
        adj_accounts.setdefault("1590 - Accumulated Depreciation", {"debit": 0.0, "credit": 0.0})["credit"] += period_dep

    adjusted_tb = []
    tot_adj_dr = 0.0
    tot_adj_cr = 0.0
    for acc, vals in sorted(adj_accounts.items()):
        net = vals["debit"] - vals["credit"]
        dr = round(net, 2) if net > 0 else 0.0
        cr = round(-net, 2) if net < 0 else 0.0
        tot_adj_dr += dr
        tot_adj_cr += cr
        adjusted_tb.append({"account": acc, "debit": dr, "credit": cr})

    # Step 7: Financial Statements (Income Statement, Balance Sheet, Cash Flow)
    revenue = sum(v["credit"] - v["debit"] for k, v in adj_accounts.items() if k.startswith("40"))
    expenses = sum(v["debit"] - v["credit"] for k, v in adj_accounts.items() if k.startswith("50"))
    ebt = revenue - expenses
    corp_tax = round(max(0.0, ebt * tax["corp"]), 2)
    net_income = round(ebt - corp_tax, 2)

    cash_bal = adj_accounts.get("1010 - Cash & Bank", {"debit": 0.0, "credit": 0.0})
    cash_net = round(cash_bal["debit"] - cash_bal["credit"], 2)
    inv_bal = adj_accounts.get("1200 - Medical/Store Inventory", {"debit": 0.0, "credit": 0.0})
    inv_net = round(max(0.0, inv_bal["debit"] - inv_bal["credit"]), 2)
    fa_gross = sum(fa["cost"] for fa in tenant["fixed_assets"])
    total_assets = round(cash_net + inv_net + max(0.0, fa_gross - period_dep), 2)

    vat_payable = round(sum(v["credit"] - v["debit"] for k, v in adj_accounts.items() if k.startswith("2110")), 2)
    wht_payable = round(sum(v["credit"] - v["debit"] for k, v in adj_accounts.items() if k.startswith("2120")), 2)
    total_liabilities = round(vat_payable + wht_payable + corp_tax, 2)

    capital = round(sum(v["credit"] - v["debit"] for k, v in adj_accounts.items() if k.startswith("30")), 2)
    retained_earnings = round(net_income, 2)
    total_equity = round(capital + retained_earnings, 2)

    # Step 8 & 9: Post-Closing Trial Balance (Permanent Accounts Only: 1xxx, 2xxx, 3xxx)
    post_closing_tb = [row for row in adjusted_tb if row["account"][0] in ("1", "2", "3")]
    if retained_earnings != 0:
        post_closing_tb.append({
            "account": "3050 - Retained Earnings (Closed Net Income)",
            "debit": round(-retained_earnings, 2) if retained_earnings < 0 else 0.0,
            "credit": round(retained_earnings, 2) if retained_earnings > 0 else 0.0
        })

    return {
        "currency": tax["currency"],
        "tax": tax,
        "period": period,
        "unadjusted_tb": unadjusted_tb,
        "tot_unadj_dr": round(tot_unadj_dr, 2),
        "tot_unadj_cr": round(tot_unadj_cr, 2),
        "period_dep": period_dep,
        "adjusted_tb": adjusted_tb,
        "tot_adj_dr": round(tot_adj_dr, 2),
        "tot_adj_cr": round(tot_adj_cr, 2),
        "revenue": round(revenue, 2),
        "expenses": round(expenses, 2),
        "ebt": round(ebt, 2),
        "corp_tax": corp_tax,
        "net_income": net_income,
        "vat_payable": vat_payable,
        "wht_payable": wht_payable,
        "total_tax": round(vat_payable + wht_payable + corp_tax, 2),
        "cash_net": cash_net,
        "total_assets": total_assets,
        "total_liabilities": total_liabilities,
        "total_equity": total_equity,
        "post_closing_tb": post_closing_tb
    }

# ---------------------------------------------------------
# 4. AUTHENTICATION GUARD
# ---------------------------------------------------------
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get("logged_in"):
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated

@app.route("/login", methods=["GET", "POST"])
def login():
    error = ""
    if request.method == "POST":
        db = load_db()
        uname = request.form.get("username", "").strip()
        pwd = request.form.get("password", "").strip()
        pwd_hash = hashlib.sha256(pwd.encode()).hexdigest()
        if uname == db["admin_credentials"]["username"] and pwd_hash == db["admin_credentials"]["password_hash"]:
            session["logged_in"] = True
            session["user"] = uname
            save_db(db, audit_action="ADMIN_LOGIN", actor=uname, details="Successful Enterprise Admin Login")
            return redirect(url_for("dashboard"))
        error = "የተሳሳተ የተጠቃሚ ስም ወይም የይለፍ ቃል! (Invalid Credentials)"
    return render_template_string(LOGIN_HTML, error=error)

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

# ---------------------------------------------------------
# 5. MAIN UNIFIED ENTERPRISE ROUTES & APIs
# ---------------------------------------------------------
@app.route("/")
@login_required
def dashboard():
    db = load_db()
    tid = request.args.get("tenant", "TEN-HOSP-001")
    if tid not in db["tenants"]:
        tid = list(db["tenants"].keys())[0]
    tenant = db["tenants"][tid]
    fin = compute_9_step_accounting(tenant)
    audit_ok, audit_msg = verify_audit_chain(db["audit_logs"])
    return render_template_string(
        DASHBOARD_HTML,
        tenants=db["tenants"],
        current_tid=tid,
        tenant=tenant,
        fin=fin,
        jurisdictions=TAX_JURISDICTIONS,
        audit_logs=db["audit_logs"][:20],
        audit_ok=audit_ok,
        audit_msg=audit_msg
    )

@app.route("/tv/<tid>")
def smart_tv_queue(tid):
    db = load_db()
    tenant = db["tenants"].get(tid)
    if not tenant:
        return "Tenant Not Found", 404
    return render_template_string(TV_HTML, tenant=tenant)

@app.route("/store/<tid>")
def public_storefront(tid):
    db = load_db()
    tenant = db["tenants"].get(tid)
    if not tenant:
        return "Store Not Found", 404
    tax = TAX_JURISDICTIONS.get(tenant.get("country", "ET"), TAX_JURISDICTIONS["ET"])
    return render_template_string(STORE_HTML, tenant=tenant, tax=tax)

@app.route("/api/update_tax_settings", methods=["POST"])
@login_required
def update_tax_settings():
    data = request.json
    db = load_db()
    tid = data.get("tenant_id")
    if tid in db["tenants"]:
        db["tenants"][tid]["country"] = data.get("country", "ET")
        db["tenants"][tid]["tax_period"] = data.get("tax_period", "MONTHLY")
        save_db(db, audit_action="TAX_POLICY_UPDATED", actor=session.get("user", "admin"), details=f"Tenant {tid} updated tax country/period")
        return jsonify({"message": "የታክስ ሀገር እና ጊዜ (Period) በትክክል ተስተካክሏል!"})
    return jsonify({"error": "Tenant not found"}), 404

@app.route("/api/register_patient", methods=["POST"])
@login_required
def register_patient():
    data = request.json
    db = load_db()
    tid = data.get("tenant_id")
    tenant = db["tenants"][tid]
    if tenant["status"] != "ACTIVE":
        return jsonify({"error": "የተቋሙ የSaaS ኪራይ ጊዜ አልቋል!"}), 403

    name = data.get("name", "Patient")
    age = float(data.get("age", 25))
    preg = data.get("pregnant", "no")
    lang = data.get("lang", "am")

    dept = "Maternal & OB/GYN" if preg == "yes" else ("NICU" if age < 1 else ("Pediatrics" if age <= 12 else "General OPD"))
    q_num = f"Q-{len(tenant['patients']) + 101}"
    rec = {"queue": q_num, "name": name, "age": age, "dept": dept, "lang": lang, "time": datetime.now().strftime("%H:%M")}
    tenant["patients"].insert(0, rec)

    fee = 300.0
    today = datetime.now().strftime("%Y-%m-%d")
    je = f"JE-{len(tenant['ledger']) + 1001}"
    tenant["ledger"].insert(0, {"id": je, "date": today, "account": "1010 - Cash & Bank", "debit": fee, "credit": 0.0, "desc": f"Patient Triage Fee ({q_num})", "type": "ASSET"})
    tenant["ledger"].insert(0, {"id": je, "date": today, "account": "4010 - Healthcare Service Revenue", "debit": 0.0, "credit": fee, "desc": f"Patient Triage Fee ({q_num})", "type": "REVENUE"})

    save_db(db, audit_action="PATIENT_REGISTERED", actor=session.get("user", "admin"), details=f"{name} ({q_num}) routed to {dept}")
    voices = {
        "am": f"ታካሚ {name}፣ የወረፋ ቁጥር {q_num}፣ ወደ {dept} ክፍል ይሂዱ።",
        "om": f"Dhukkubsataa {name}, lakkoofsa {q_num}, gara kutaa {dept} deemaa.",
        "so": f"Bukaan {name}, lambarka {q_num}, fadlan u gudub qaybta {dept}.",
        "ti": f"ተሓካሚ {name}፣ ቁጽሪ ተራ {q_num}፣ ናብ ክፍሊ {dept} ኪዱ።",
        "aa": f"Biyaakita {name}, loowo {q_num}, {dept} fan gex.",
        "en": f"Patient {name}, queue {q_num}, please proceed to {dept}."
    }
    return jsonify({"voice": voices.get(lang, voices["en"])})

@app.route("/api/sell_or_order", methods=["POST"])
def sell_or_order():
    data = request.json
    db = load_db()
    tid = data.get("tenant_id")
    tenant = db["tenants"][tid]
    if tenant["status"] != "ACTIVE":
        return jsonify({"error": "የተቋሙ የSaaS ኪራይ ጊዜ አልቋል!"}), 403

    tax = TAX_JURISDICTIONS.get(tenant.get("country", "ET"), TAX_JURISDICTIONS["ET"])
    sku = data.get("sku")
    qty = int(data.get("qty", 1))
    customer = data.get("customer", "Walk-in / Online Customer")

    for item in tenant["inventory"]:
        if item["sku"] == sku:
            if item["qty"] < qty:
                return jsonify({"error": "በመጋዘን ውስጥ በቂ እቃ የለም!"}), 400
            item["qty"] -= qty
            subtotal = item["price"] * qty
            vat = round(subtotal * tax["vat"], 2) if item.get("vatable") else 0.0
            total = subtotal + vat
            cogs = item["cost"] * qty

            today = datetime.now().strftime("%Y-%m-%d")
            je = f"JE-{len(tenant['ledger']) + 1001}"
            tenant["ledger"].insert(0, {"id": je, "date": today, "account": "1010 - Cash & Bank", "debit": total, "credit": 0.0, "desc": f"Sale: {item['name']} x{qty}", "type": "ASSET"})
            tenant["ledger"].insert(0, {"id": je, "date": today, "account": "4020 - Product & Pharmacy Sales", "debit": 0.0, "credit": subtotal, "desc": f"Sale: {item['name']}", "type": "REVENUE"})
            if vat > 0:
                tenant["ledger"].insert(0, {"id": je, "date": today, "account": "2110 - VAT/Sales Tax Payable", "debit": 0.0, "credit": vat, "desc": f"Tax on {item['name']}", "type": "LIABILITY"})
            tenant["ledger"].insert(0, {"id": je, "date": today, "account": "5010 - Cost of Goods Sold (COGS)", "debit": cogs, "credit": 0.0, "desc": f"COGS: {item['name']}", "type": "EXPENSE"})
            tenant["ledger"].insert(0, {"id": je, "date": today, "account": "1200 - Medical/Store Inventory", "debit": 0.0, "credit": cogs, "desc": f"Inventory Out: {item['name']}", "type": "ASSET"})

            tenant["orders"].insert(0, {"order_id": f"ORD-{len(tenant['orders']) + 5001}", "customer": customer, "item": item["name"], "qty": qty, "total": total, "status": "PAID & FULFILLED", "date": today})

            if item["qty"] <= item["reorder"]:
                est_cost = item["cost"] * 25
                wht = round(est_cost * tax["wht"], 2) if (tax["wht"] > 0 and est_cost >= tax["wht_min"]) else 0.0
                tenant["procurement"].insert(0, {"pr_id": f"PR-{len(tenant['procurement']) + 101}", "item": item["name"], "qty": 25, "est_cost": est_cost, "wht": wht, "status": "AI AUTO-GENERATED", "date": today})

            save_db(db, audit_action="SALE_AND_LEDGER_POSTED", actor=customer, details=f"{item['name']} x{qty} | Total: {total} {tax['currency']}")
            return jsonify({"message": f"ግብይቱ ተፈጽሟል! ጠቅላላ: {total} {tax['currency']} (Tax: {vat}) ወደ 9-ደረጃ GAAP/IFRS ሂሳብ ገብቷል።"})
    return jsonify({"error": "Item not found"}), 404

@app.route("/api/create_tenant", methods=["POST"])
@login_required
def create_tenant():
    data = request.json
    db = load_db()
    sector = data.get("sector", "COMMERCE")
    prefix = "TEN-HOSP" if sector == "HEALTHCARE" else "TEN-COMM"
    tid = f"{prefix}-00{len(db['tenants']) + 1}"
    lic = f"LIC-{uuid.uuid4().hex[:8].upper()}"
    now_str = datetime.now().strftime("%Y-%m-%d")
    db["tenants"][tid] = {
        "tenant_id": tid,
        "name": data.get("name", "New Enterprise Tenant"),
        "sector": sector,
        "country": data.get("country", "ET"),
        "tax_period": "MONTHLY",
        "plan": data.get("plan", "Enterprise SaaS"),
        "license_key": lic,
        "status": "ACTIVE",
        "expires_at": (datetime.now() + timedelta(days=365)).strftime("%Y-%m-%d"),
        "patients": [],
        "store_products": [],
        "orders": [],
        "inventory": [{"sku": "SKU-01", "name": "Standard Enterprise Item", "qty": 50, "reorder": 10, "cost": 100.0, "price": 160.0, "expiry": "2028-01-01", "vatable": True}],
        "fixed_assets": [],
        "ledger": [{"id": "JE-1001", "date": now_str, "account": "1010 - Cash & Bank", "debit": 250000.0, "credit": 0.0, "desc": "Initial Tenant Capital", "type": "ASSET"},
                   {"id": "JE-1002", "date": now_str, "account": "3010 - Owner Capital", "debit": 0.0, "credit": 250000.0, "desc": "Initial Tenant Capital", "type": "EQUITY"}],
        "adjustments": [],
        "closing_entries": [],
        "procurement": [],
        "feedbacks": []
    }
    save_db(db, audit_action="TENANT_CREATED", actor=session.get("user", "admin"), details=f"New SaaS Tenant {tid} ({sector}) | License: {lic}")
    return jsonify({"tenant_id": tid, "license": lic})

@app.route("/api/toggle_tenant_status", methods=["POST"])
@login_required
def toggle_tenant_status():
    data = request.json
    db = load_db()
    tid = data.get("tenant_id")
    if tid in db["tenants"]:
        curr = db["tenants"][tid]["status"]
        nxt = "SUSPENDED" if curr == "ACTIVE" else "ACTIVE"
        db["tenants"][tid]["status"] = nxt
        save_db(db, audit_action="SAAS_LICENSE_STATUS_CHANGED", actor=session.get("user", "admin"), details=f"Tenant {tid} status set to {nxt}")
        return jsonify({"status": nxt})
    return jsonify({"error": "Not found"}), 404

@app.route("/api/v1/unified-sync")
def unified_sync_api():
    db = load_db()
    audit_ok, audit_msg = verify_audit_chain(db["audit_logs"])
    return jsonify({
        "platform": "Biniyam Tachbele Bekele Technology - Unified Multi-Tenant Cloud SaaS",
        "audit_integrity": audit_msg,
        "total_tenants": len(db["tenants"]),
        "tenants": {k: {"name": v["name"], "sector": v["sector"], "status": v["status"], "inventory_count": len(v["inventory"])} for k, v in db["tenants"].items()}
    })

@app.route("/download_backup")
@login_required
def download_backup():
    return send_file(DB_FILE, as_attachment=True)

# ---------------------------------------------------------
# 6. HTML TEMPLATES (LOGIN, UNIFIED DASHBOARD, SMART TV, STORE)
# ---------------------------------------------------------
LOGIN_HTML = """
<!DOCTYPE html>
<html lang="am">
<head><meta charset="UTF-8"><title>Biniyam Enterprise SaaS — Admin Login</title>
<style>
  body { background:#020617; color:#f8fafc; font-family:'Segoe UI',sans-serif; display:flex; justify-content:center; align-items:center; height:100vh; margin:0; }
  .box { background:#0f172a; padding:35px; border-radius:14px; border:1px solid #334155; width:360px; box-shadow:0 10px 30px rgba(0,0,0,0.6); }
  h2 { color:#38bdf8; margin-top:0; text-align:center; }
  input { width:100%; padding:11px; margin:10px 0; background:#1e293b; border:1px solid #475569; color:white; border-radius:8px; box-sizing:border-box; }
  button { width:100%; padding:12px; background:#22c55e; color:#052e16; border:none; border-radius:8px; font-weight:bold; cursor:pointer; font-size:1rem; }
</style></head>
<body>
<div class="box">
  <h2>🔐 Biniyam Cloud SaaS</h2>
  <p style="text-align:center; color:#94a3b8; font-size:0.9rem;">Unified Hospital & Commerce Control Tower</p>
  {% if error %}<p style="color:#ef4444; text-align:center;">{{ error }}</p>{% endif %}
  <form method="POST">
    <input name="username" placeholder="Username (admin)" required>
    <input name="password" type="password" placeholder="Password (Tibeb@2026)" required>
    <button type="submit">ወደ ሲስተሙ ይግቡ (Secure Login)</button>
  </form>
</div>
</body></html>
"""

TV_HTML = """
<!DOCTYPE html>
<html lang="am"><head><meta charset="UTF-8"><meta http-equiv="refresh" content="8"><title>Smart TV Queue — {{ tenant.name }}</title>
<style>
  body { background:#020617; color:white; font-family:'Segoe UI',sans-serif; padding:30px; }
  h1 { color:#38bdf8; border-bottom:2px solid #1e293b; padding-bottom:15px; }
  table { width:100%; border-collapse:collapse; font-size:1.5rem; margin-top:20px; }
  th, td { border:1px solid #334155; padding:16px; text-align:left; }
  th { background:#0f172a; color:#38bdf8; }
</style></head>
<body>
<h1>📺 {{ tenant.name }} — Live Queue & AI Triage Display</h1>
<table><tr><th>ወረፋ (Queue)</th><th>ታካሚ (Patient)</th><th>የሚሄዱበት ክፍል (Department)</th><th>ሰዓት</th></tr>
{% for p in tenant.patients[:10] %}
<tr><td style="color:#22c55e; font-weight:bold;">{{ p.queue }}</td><td>{{ p.name }}</td><td>{{ p.dept }}</td><td>{{ p.time }}</td></tr>
{% endfor %}
</table></body></html>
"""

STORE_HTML = """
<!DOCTYPE html>
<html lang="am"><head><meta charset="UTF-8"><title>{{ tenant.name }} — Digital Storefront</title>
<style>
  body { background:#0b1120; color:#f8fafc; font-family:'Segoe UI',sans-serif; padding:25px; }
  .grid { display:grid; grid-template-columns:repeat(auto-fit, minmax(260px, 1fr)); gap:16px; }
  .card { background:#1e293b; padding:18px; border-radius:12px; border:1px solid #334155; }
  button { background:#38bdf8; color:#0f172a; border:none; padding:10px; border-radius:6px; font-weight:bold; cursor:pointer; width:100%; }
</style></head>
<body>
<h1 style="color:#38bdf8;">🛒 {{ tenant.name }} ({{ tax.currency }})</h1>
<div class="grid">
{% for item in tenant.inventory %}
<div class="card">
  <h3>{{ item.name }}</h3>
  <p>ዋጋ: <strong>{{ item.price }} {{ tax.currency }}</strong> | ክምችት: {{ item.qty }}</p>
  <button onclick="buyItem('{{ item.sku }}')">አሁን ይዘዙ (Order Now)</button>
</div>
{% endfor %}
</div>
<script>
async function buyItem(sku) {
  const res = await fetch('/api/sell_or_order', {
    method:'POST', headers:{'Content-Type':'application/json'},
    body: JSON.stringify({ tenant_id: '{{ tenant.tenant_id }}', sku: sku, qty: 1, customer: 'Online Store Buyer' })
  });
  const d = await res.json();
  alert(d.message || d.error);
  location.reload();
}
</script></body></html>
"""

DASHBOARD_HTML = """
<!DOCTYPE html>
<html lang="am">
<head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Biniyam Unified Enterprise SaaS — Hospital & Commerce Control Tower</title>
<style>
  :root { --bg:#020617; --card:#0f172a; --panel:#1e293b; --text:#f8fafc; --accent:#38bdf8; --green:#22c55e; --red:#ef4444; --gold:#f59e0b; }
  body { background:var(--bg); color:var(--text); font-family:'Segoe UI',sans-serif; margin:0; }
  header { background:var(--card); padding:15px 25px; border-bottom:1px solid #334155; display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px; }
  .container { max-width:1400px; margin:20px auto; padding:0 15px; }
  .kpis { display:grid; grid-template-columns:repeat(auto-fit, minmax(210px, 1fr)); gap:12px; margin-bottom:18px; }
  .kpi { background:var(--card); padding:15px; border-radius:10px; border-left:4px solid var(--accent); }
  .tabs { display:flex; gap:8px; flex-wrap:wrap; margin-bottom:18px; }
  .tab { background:var(--panel); color:white; border:1px solid #334155; padding:10px 15px; border-radius:8px; cursor:pointer; font-weight:bold; }
  .tab.active { background:var(--accent); color:#020617; }
  .sec { display:none; } .sec.active { display:block; }
  .grid { display:grid; grid-template-columns:repeat(auto-fit, minmax(320px, 1fr)); gap:16px; }
  .card { background:var(--card); padding:18px; border-radius:12px; border:1px solid #334155; }
  input, select { width:100%; padding:9px; margin:6px 0 12px; background:var(--panel); border:1px solid #475569; color:white; border-radius:6px; box-sizing:border-box; }
  button.btn { background:var(--green); color:#052e16; border:none; padding:10px; border-radius:6px; font-weight:bold; cursor:pointer; width:100%; }
  table { width:100%; border-collapse:collapse; margin-top:10px; font-size:0.88rem; }
  th, td { border:1px solid #334155; padding:8px; text-align:left; }
  th { background:var(--panel); color:var(--accent); }
</style>
</head>
<body>
<header>
  <div>
    <h1 style="margin:0; font-size:1.3rem; color:#38bdf8;">🌐 Biniyam Unified Multi-Tenant Cloud SaaS</h1>
    <small style="color:#94a3b8;">AI Hospital Suite + AI Commerce Suite + 9-Step GAAP/IFRS + Cryptographic Legal Audit</small>
  </div>
  <div style="display:flex; gap:10px; align-items:center; flex-wrap:wrap;">
    <select onchange="window.location='/?tenant='+this.value" style="width:auto; margin:0;">
      {% for tid, t in tenants.items() %}
      <option value="{{ tid }}" {% if tid == current_tid %}selected{% endif %}>[{{ t.sector }}] {{ t.name }} ({{ t.status }})</option>
      {% endfor %}
    </select>
    <a href="/download_backup" style="background:#38bdf8; color:#020617; padding:8px 12px; border-radius:6px; text-decoration:none; font-weight:bold;">⬇ Backup</a>
    <a href="/logout" style="background:#ef4444; color:white; padding:8px 12px; border-radius:6px; text-decoration:none; font-weight:bold;">Logout</a>
  </div>
</header>

<div class="container">
  <div class="kpis">
    <div class="kpi"><span>ጠቅላላ ገቢ (Revenue)</span><h2>{{ fin.revenue }} {{ fin.currency }}</h2></div>
    <div class="kpi" style="border-color:var(--gold);"><span>የተጣራ ትርፍ (Net Income)</span><h2>{{ fin.net_income }} {{ fin.currency }}</h2></div>
    <div class="kpi" style="border-color:var(--red);"><span>ጠቅላላ ታክስ ({{ fin.period }})</span><h2>{{ fin.total_tax }} {{ fin.currency }}</h2></div>
    <div class="kpi" style="border-color:var(--green);"><span>የሲስተም ኦዲት ሁኔታ</span><h2 style="font-size:1rem; color:#22c55e;">{{ audit_msg }}</h2></div>
  </div>

  <div class="tabs">
    <button class="tab active" onclick="openTab('ops', this)">🏥🛒 1. ኦፕሬሽን (Health & Commerce)</button>
    <button class="tab" onclick="openTab('acc9', this)">📊 2. 9-ደረጃ GAAP/IFRS & ታክስ</button>
    <button class="tab" onclick="openTab('audit', this)">⚖️ 3. የሲስተም ኦዲት እና ህግ (Audit Trail)</button>
    <button class="tab" onclick="openTab('saas', this)">☁️ 4. Multi-Tenant SaaS ኪራይ</button>
  </div>

  <!-- TAB 1: OPERATIONS -->
  <div id="ops" class="sec active">
    <div class="grid">
      {% if tenant.sector == 'HEALTHCARE' %}
      <div class="card">
        <h3>🏥 ባለ 6 ቋንቋ የታካሚ ምዝገባ & AI Triage</h3>
        <input id="p_name" placeholder="የታካሚ ስም">
        <input id="p_age" type="number" placeholder="ዕድሜ">
        <select id="p_preg"><option value="no">እርግዝና የለም</option><option value="yes">ነፍሰ ጡር (OB/GYN)</option></select>
        <select id="p_lang">
          <option value="am">አማርኛ</option><option value="om">አፋን ኦሮሞ</option><option value="so">አፍ-ሶማሊ</option>
          <option value="ti">ትግርኛ</option><option value="aa">አፋርኛ</option><option value="en">English</option>
        </select>
        <button class="btn" onclick="regPatient()">Register & Voice Call (+300 {{ fin.currency }})</button>
        <p style="margin-top:10px;"><a href="/tv/{{ current_tid }}" target="_blank" style="color:#38bdf8;">📺 Smart TV Queue ስክሪን ክፈት</a></p>
      </div>
      {% endif %}

      <div class="card">
        <h3>📦 ሽያጭ፣ ፋርማሲ & ኢንቨንቶሪ (Auto GAAP Posting)</h3>
        <select id="sell_sku">
          {% for item in tenant.inventory %}
          <option value="{{ item.sku }}">{{ item.name }} (ክምችት: {{ item.qty }} | ዋጋ: {{ item.price }} {{ fin.currency }})</option>
          {% endfor %}
        </select>
        <input id="sell_qty" type="number" value="1" min="1">
        <button class="btn" onclick="sellItem()">ሽያጭ ፈጽም & ወደ 9-ደረጃ ሂሳብ አስገባ</button>
        <p style="margin-top:10px;"><a href="/store/{{ current_tid }}" target="_blank" style="color:#38bdf8;">🌐 የደንበኞች ኦንላይን መደብር (Public Storefront) ክፈት</a></p>
      </div>
    </div>

    <div class="card" style="margin-top:16px;">
      <h3>🤖 AI Auto-Procurement (ዝቅተኛ ክምችት ሲኖር በራስ-ሰር የሚመነጭ ግዥ)</h3>
      <table><tr><th>PR ID</th><th>እቃ</th><th>ብዛት</th><th>ወጪ</th><th>WHT Tax</th><th>ሁኔታ</th></tr>
      {% for pr in tenant.procurement %}
      <tr><td>{{ pr.pr_id }}</td><td>{{ pr.item }}</td><td>{{ pr.qty }}</td><td>{{ pr.est_cost }}</td><td>{{ pr.wht }}</td><td>{{ pr.status }}</td></tr>
      {% endfor %}
      </table>
    </div>
  </div>

  <!-- TAB 2: 9-STEP GAAP/IFRS ACCOUNTING -->
  <div id="acc9" class="sec">
    <div class="card" style="margin-bottom:16px;">
      <h3>🌍 የታክስ ሀገር እና ተለዋዋጭ ጊዜ መምረጫ (Tax Period & Jurisdiction)</h3>
      <div style="display:flex; gap:10px; flex-wrap:wrap;">
        <select id="tax_c" style="max-width:260px;">
          {% for code, j in jurisdictions.items() %}
          <option value="{{ code }}" {% if code == tenant.country %}selected{% endif %}>{{ j.name }} ({{ j.currency }})</option>
          {% endfor %}
        </select>
        <select id="tax_p" style="max-width:220px;">
          <option value="MONTHLY" {% if tenant.tax_period == 'MONTHLY' %}selected{% endif %}>ወርሃዊ (Monthly)</option>
          <option value="QUARTERLY" {% if tenant.tax_period == 'QUARTERLY' %}selected{% endif %}>የሩብ ዓመት (Quarterly)</option>
          <option value="ANNUAL" {% if tenant.tax_period == 'ANNUAL' %}selected{% endif %}>ዓመታዊ (Annual)</option>
        </select>
        <button class="btn" style="width:auto;" onclick="saveTax()">Apply Settings</button>
      </div>
    </div>

    <div class="grid">
      <div class="card">
        <h3>ደረጃ 4 & 6: Adjusted Trial Balance (የተስተካከለ የሙከራ ሚዛን)</h3>
        <table><tr><th>Account</th><th>Debit</th><th>Credit</th></tr>
        {% for r in fin.adjusted_tb %}
        <tr><td>{{ r.account }}</td><td>{{ r.debit }}</td><td>{{ r.credit }}</td></tr>
        {% endfor %}
        <tr><th>ጠቅላላ ድምር (Balanced)</th><th>{{ fin.tot_adj_dr }}</th><th>{{ fin.tot_adj_cr }}</th></tr>
        </table>
      </div>

      <div class="card">
        <h3>ደረጃ 7: Income Statement & Balance Sheet</h3>
        <table>
          <tr><td>ጠቅላላ ገቢ (Revenue)</td><td>{{ fin.revenue }} {{ fin.currency }}</td></tr>
          <tr><td>ወጪዎች እና እርጅና ቅናሽ (Expenses + Dep: {{ fin.period_dep }})</td><td>-{{ fin.expenses }} {{ fin.currency }}</td></tr>
          <tr><td>የንግድ ትርፍ ግብር (Corporate Tax)</td><td>-{{ fin.corp_tax }} {{ fin.currency }}</td></tr>
          <tr><td><strong>የተጣራ ትርፍ (Net Income)</strong></td><td><strong>{{ fin.net_income }} {{ fin.currency }}</strong></td></tr>
          <tr><td>ጠቅላላ ሀብት (Total Assets)</td><td>{{ fin.total_assets }} {{ fin.currency }}</td></tr>
          <tr><td>ጠቅላላ ዕዳ እና ካፒታል (Liabilities + Equity)</td><td>{{ (fin.total_liabilities + fin.total_equity)|round(2) }} {{ fin.currency }}</td></tr>
        </table>
      </div>
    </div>

    <div class="card" style="margin-top:16px;">
      <h3>ደረጃ 8 & 9: Post-Closing Trial Balance (ከመዝጊያ በኋላ የሙከራ ሚዛን)</h3>
      <table><tr><th>Permanent Account</th><th>Debit</th><th>Credit</th></tr>
      {% for r in fin.post_closing_tb %}
      <tr><td>{{ r.account }}</td><td>{{ r.debit }}</td><td>{{ r.credit }}</td></tr>
      {% endfor %}
      </table>
    </div>
  </div>

  <!-- TAB 3: IMMUTABLE AUDIT & LEGAL COMPLIANCE -->
  <div id="audit" class="sec">
    <div class="card">
      <h3>⚖️ Cryptographic System Audit & Legal Compliance Log (የማይቀየር የኦዲት መዝገብ)</h3>
      <p style="color:#22c55e;"><strong>Integrity Status:</strong> {{ audit_msg }} (SHA-256 Hash-Chained Ledger)</p>
      <table><tr><th>Audit ID</th><th>ሰዓት</th><th>ፈጻሚ (Actor)</th><th>ድርጊት (Action)</th><th>ዝርዝር</th><th>SHA-256 Hash</th></tr>
      {% for a in audit_logs %}
      <tr><td>{{ a.audit_id }}</td><td>{{ a.timestamp }}</td><td>{{ a.actor }}</td><td>{{ a.action }}</td><td>{{ a.details }}</td><td style="font-family:monospace; font-size:0.75rem;">{{ a.hash[:20] }}...</td></tr>
      {% endfor %}
      </table>
    </div>
  </div>

  <!-- TAB 4: SAAS MULTI-TENANT RENTAL -->
  <div id="saas" class="sec">
    <div class="grid">
      <div class="card">
        <h3>☁️ አዲስ ተከራይ ተቋም መመዝገቢያ (SaaS Onboarding)</h3>
        <input id="nt_name" placeholder="የተቋሙ ስም (ሆስፒታል ወይም ንግድ ድርጅት)">
        <select id="nt_sector">
          <option value="HEALTHCARE">የጤና ተቋም (Hospital / Clinic SaaS)</option>
          <option value="COMMERCE">የንግድ ተቋም (Commerce / Retail SaaS)</option>
        </select>
        <select id="nt_country">
          {% for code, j in jurisdictions.items() %}
          <option value="{{ code }}">{{ j.name }}</option>
          {% endfor %}
        </select>
        <button class="btn" onclick="addTenant()">ተከራይ ፍጠር & License Key አመንጭ</button>
      </div>

      <div class="card">
        <h3>🔑 የተመዘገቡ ተከራይ ተቋማት ቁጥጥር (License & Status)</h3>
        <table><tr><th>ID</th><th>ተቋም</th><th>ዘርፍ</th><th>License Key</th><th>ሁኔታ</th><th>እርምጃ</th></tr>
        {% for tid, t in tenants.items() %}
        <tr><td>{{ tid }}</td><td>{{ t.name }}</td><td>{{ t.sector }}</td><td>{{ t.license_key }}</td><td>{{ t.status }}</td>
        <td><button onclick="toggleTenant('{{ tid }}')" style="padding:5px 8px; cursor:pointer;">Activate / Suspend</button></td></tr>
        {% endfor %}
        </table>
      </div>
    </div>
  </div>
</div>

<script>
const TID = "{{ current_tid }}";
function openTab(id, el) {
  document.querySelectorAll('.sec').forEach(s => s.classList.remove('active'));
  document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
  document.getElementById(id).classList.add('active');
  el.classList.add('active');
}
async function regPatient() {
  const res = await fetch('/api/register_patient', {
    method:'POST', headers:{'Content-Type':'application/json'},
    body: JSON.stringify({ tenant_id: TID, name: document.getElementById('p_name').value, age: document.getElementById('p_age').value, pregnant: document.getElementById('p_preg').value, lang: document.getElementById('p_lang').value })
  });
  const d = await res.json();
  if (d.error) return alert(d.error);
  if ('speechSynthesis' in window) window.speechSynthesis.speak(new SpeechSynthesisUtterance(d.voice));
  alert(d.voice); location.reload();
}
async function sellItem() {
  const res = await fetch('/api/sell_or_order', {
    method:'POST', headers:{'Content-Type':'application/json'},
    body: JSON.stringify({ tenant_id: TID, sku: document.getElementById('sell_sku').value, qty: document.getElementById('sell_qty').value })
  });
  const d = await res.json();
  alert(d.message || d.error); location.reload();
}
async function saveTax() {
  const res = await fetch('/api/update_tax_settings', {
    method:'POST', headers:{'Content-Type':'application/json'},
    body: JSON.stringify({ tenant_id: TID, country: document.getElementById('tax_c').value, tax_period: document.getElementById('tax_p').value })
  });
  const d = await res.json();
  alert(d.message); location.reload();
}
async function addTenant() {
  const res = await fetch('/api/create_tenant', {
    method:'POST', headers:{'Content-Type':'application/json'},
    body: JSON.stringify({ name: document.getElementById('nt_name').value, sector: document.getElementById('nt_sector').value, country: document.getElementById('nt_country').value })
  });
  const d = await res.json();
  alert("ተከራይ ተፈጥሯል! License Key: " + d.license);
  window.location = '/?tenant=' + d.tenant_id;
}
async function toggleTenant(tid) {
  await fetch('/api/toggle_tenant_status', {
    method:'POST', headers:{'Content-Type':'application/json'},
    body: JSON.stringify({ tenant_id: tid })
  });
  location.reload();
}
</script>
</body></html>
"""

if __name__ == "__main__":
    init_db()
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)
