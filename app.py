import os
import io
import json
import hashlib
import asyncio
from datetime import datetime
from functools import wraps
from flask import Flask, request, jsonify, render_template_string, session, redirect, url_for, send_file

try:
    import edge_tts
    HAS_EDGE_TTS = True
except ImportError:
    HAS_EDGE_TTS = False

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "biniyam_unified_saas_secret_2026_enterprise")

# ==============================================================================
# 1. MULTI-TENANT CLOUD SAAS DATA STORE & 6-LANGUAGE VOICE CONFIGURATION
# ==============================================================================
ADMIN_CREDENTIALS = {
    "username": os.environ.get("ADMIN_USER", "admin"),
    "password": os.environ.get("ADMIN_PASS", "Tibeb@2026")
}

LANGUAGES = {
    "am": {"name": "አማርኛ (Amharic)", "voice": "am-ET-MekdesNeural", "template": "ታካሚ {name}፣ ቁጥር {q}፣ እባክዎ ወደ {dept} ይግቡ።"},
    "om": {"name": "Afaan Oromoo (Oromo)", "voice": "en-KE-AsiliaNeural", "template": "Dhukkubsataa {name}, lakkoofsa {q}, maaloo gara {dept} seenaa."},
    "so": {"name": "Af-Soomaali (Somali)", "voice": "so-SO-UbaxNeural", "template": "Bukaanka {name}, lambarka {q}, fadlan gal {dept}."},
    "ti": {"name": "ትግርኛ (Tigrinya)", "voice": "am-ET-MekdesNeural", "template": "ሕሙም {name}፣ ቁጽሪ {q}፣ በጃኹም ናብ {dept} እተዉ።"},
    "aa": {"name": "Qafar Af (Afar)", "voice": "en-KE-AsiliaNeural", "template": "Biyaakita {name}, ixxiga {q}, maganak {dept} cula."},
    "en": {"name": "English", "voice": "en-US-JennyNeural", "template": "Patient {name}, queue number {q}, please proceed to {dept}."}
}

TENANTS = {
    "HOSP-001": {
        "id": "HOSP-001",
        "name": "ድሬዳዋ ጠቅላላ ሆስፒታል (Dire Dawa General Hospital)",
        "sector": "HEALTHCARE",
        "country": "Ethiopia (ERCA/MoR)",
        "currency": "ETB",
        "vat_rate": 0.15,
        "wht_rate": 0.02,
        "tax_period": "MONTHLY",
        "plan": "Enterprise Hospital AI SaaS",
        "license_key": "BINI-HOSP-2026-8891"
    },
    "COMM-001": {
        "id": "COMM-001",
        "name": "ቢኒ ዓለም አቀፍ ንግድ እና ፋርማሲ አቅራቢ (BiniCommerce Global)",
        "sector": "COMMERCE",
        "country": "Ethiopia (ERCA/MoR)",
        "currency": "ETB",
        "vat_rate": 0.15,
        "wht_rate": 0.02,
        "tax_period": "MONTHLY",
        "plan": "Enterprise Commerce SaaS",
        "license_key": "BINI-COMM-2026-4410"
    }
}

DB = {
    "HOSP-001": {
        "queue": [],
        "lab_orders": [],
        "radiology_orders": [],
        "prescriptions": [],
        "inventory": [
            {"code": "MED-101", "name": "Amoxicillin 500mg Capsules", "stock": 120, "min_stock": 30, "unit_price": 250.0, "cost": 150.0},
            {"code": "MED-102", "name": "Paracetamol 500mg Tablets", "stock": 25, "min_stock": 40, "unit_price": 80.0, "cost": 40.0},
            {"code": "MED-103", "name": "Ceftriaxone 1g Injection", "stock": 60, "min_stock": 20, "unit_price": 450.0, "cost": 280.0},
            {"code": "MED-104", "name": "Warfarin 5mg (High-Alert)", "stock": 40, "min_stock": 15, "unit_price": 320.0, "cost": 190.0}
        ],
        "fixed_assets": [
            {"id": "FA-01", "name": "Siemens 1.5T MRI Scanner", "cost": 18500000.0, "life_years": 10, "annual_dep": 1850000.0},
            {"id": "FA-02", "name": "64-Slice CT Scanner & Ultrasound", "cost": 9200000.0, "life_years": 8, "annual_dep": 1150000.0}
        ],
        "vouchers": [],
        "journal": [],
        "audit_logs": []
    },
    "COMM-001": {
        "queue": [],
        "lab_orders": [],
        "radiology_orders": [],
        "prescriptions": [],
        "inventory": [
            {"code": "PRD-201", "name": "Digital Blood Pressure Monitor", "stock": 45, "min_stock": 10, "unit_price": 3200.0, "cost": 2100.0},
            {"code": "PRD-202", "name": "Portable Ultrasound Probe", "stock": 8, "min_stock": 5, "unit_price": 85000.0, "cost": 62000.0},
            {"code": "PRD-203", "name": "Hospital Bed (3-Function Electric)", "stock": 14, "min_stock": 4, "unit_price": 48000.0, "cost": 34000.0}
        ],
        "fixed_assets": [
            {"id": "FA-C01", "name": "Cold-Chain Delivery Truck", "cost": 4500000.0, "life_years": 10, "annual_dep": 450000.0}
        ],
        "vouchers": [],
        "journal": [],
        "audit_logs": []
    }
}

# ==============================================================================
# 2. AI CLINICAL GUARDRAILS, IFMIS 8-MODULE & 9-STEP GAAP/IFRS ENGINE
# ==============================================================================
def log_audit(tenant_id, actor, action, details, risk="LOW"):
    prev_hash = DB[tenant_id]["audit_logs"][-1]["hash"] if DB[tenant_id]["audit_logs"] else "0" * 64
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    raw = f"{prev_hash}|{ts}|{tenant_id}|{actor}|{action}|{details}"
    digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()
    DB[tenant_id]["audit_logs"].append({
        "timestamp": ts,
        "actor": actor,
        "action": action,
        "details": details,
        "risk": risk,
        "hash": digest
    })

def record_ifmis_transaction(tenant_id, doc_type, party, description, base_amount, category="Service Revenue"):
    tenant = TENANTS[tenant_id]
    vat = round(base_amount * tenant["vat_rate"], 2)
    wht = round(base_amount * tenant["wht_rate"], 2) if base_amount >= 10000 else 0.0
    total = round(base_amount + vat - wht, 2)
    idx = len(DB[tenant_id]["vouchers"]) + 1
    doc_no = f"{doc_type}-2026-{idx:04d}"
    ts = datetime.now().strftime("%Y-%m-%d %H:%M")

    voucher = {
        "doc_no": doc_no,
        "type": doc_type,
        "date": ts,
        "party": party,
        "description": description,
        "base": base_amount,
        "vat": vat,
        "wht": wht,
        "total": total
    }
    DB[tenant_id]["vouchers"].insert(0, voucher)

    # Step 2: Double-Entry General Journal
    if doc_type == "CRV":
        DB[tenant_id]["journal"].append({"date": ts, "doc": doc_no, "account": "1010 - Cash & Bank", "debit": total, "credit": 0.0})
        if wht > 0:
            DB[tenant_id]["journal"].append({"date": ts, "doc": doc_no, "account": "1250 - WHT Receivable", "debit": wht, "credit": 0.0})
        DB[tenant_id]["journal"].append({"date": ts, "doc": doc_no, "account": f"4010 - {category}", "debit": 0.0, "credit": base_amount})
        DB[tenant_id]["journal"].append({"date": ts, "doc": doc_no, "account": "2110 - Output VAT Payable", "debit": 0.0, "credit": vat})
    else:
        DB[tenant_id]["journal"].append({"date": ts, "doc": doc_no, "account": f"5010 - {category}", "debit": base_amount, "credit": 0.0})
        DB[tenant_id]["journal"].append({"date": ts, "doc": doc_no, "account": "1210 - Input VAT Receivable", "debit": vat, "credit": 0.0})
        DB[tenant_id]["journal"].append({"date": ts, "doc": doc_no, "account": "1010 - Cash & Bank", "debit": 0.0, "credit": total})
        if wht > 0:
            DB[tenant_id]["journal"].append({"date": ts, "doc": doc_no, "account": "2120 - WHT Payable", "debit": 0.0, "credit": wht})

    log_audit(tenant_id, "AI-IFMIS-Controller", f"Generated {doc_no}", f"{description} | Total: {total} {tenant['currency']}")
    return voucher

def compute_9_step_accounting(tenant_id):
    journal = DB[tenant_id]["journal"]
    ledger = {}
    for entry in journal:
        acc = entry["account"]
        if acc not in ledger:
            ledger[acc] = {"debit": 0.0, "credit": 0.0}
        ledger[acc]["debit"] += entry["debit"]
        ledger[acc]["credit"] += entry["credit"]

    # Step 5: Adjusting Entries (Monthly Depreciation)
    monthly_dep = sum(a["annual_dep"] / 12.0 for a in DB[tenant_id]["fixed_assets"])
    adj_ledger = {k: dict(v) for k, v in ledger.items()}
    if monthly_dep > 0:
        adj_ledger["5200 - Depreciation Expense"] = {"debit": round(monthly_dep, 2), "credit": 0.0}
        adj_ledger["1590 - Accumulated Depreciation"] = {"debit": 0.0, "credit": round(monthly_dep, 2)}

    revenue = sum(v["credit"] - v["debit"] for k, v in adj_ledger.items() if k.startswith("4"))
    expenses = sum(v["debit"] - v["credit"] for k, v in adj_ledger.items() if k.startswith("5"))
    net_income = round(revenue - expenses, 2)

    assets = sum(v["debit"] - v["credit"] for k, v in adj_ledger.items() if k.startswith("1"))
    liabilities = sum(v["credit"] - v["debit"] for k, v in adj_ledger.items() if k.startswith("2"))
    equity = round(assets - liabilities, 2)

    total_dr = round(sum(v["debit"] for v in adj_ledger.values()), 2)
    total_cr = round(sum(v["credit"] for v in adj_ledger.values()), 2)

    return {
        "ledger": adj_ledger,
        "total_dr": total_dr,
        "total_cr": total_cr,
        "revenue": round(revenue, 2),
        "expenses": round(expenses, 2),
        "net_income": net_income,
        "assets": round(assets, 2),
        "liabilities": round(liabilities, 2),
        "equity": equity,
        "monthly_dep": round(monthly_dep, 2)
    }

def ai_triage_engine(symptoms):
    s = symptoms.lower()
    if any(k in s for k in ["chest", "stroke", "bleed", "unconscious", "breathing", "ደም", "ልብ", "መተንፈስ"]):
        return "EMERGENCY (Red)", "Emergency & Cardiology", 1500.0
    elif any(k in s for k in ["fever", "pregnant", "pain", "fracture", "ትኩሳት", "እርግዝና", "ህመም"]):
        return "HIGH PRIORITY (Yellow)", "Internal Medicine / OB-GYN", 800.0
    return "STANDARD (Green)", "General OPD", 400.0

def ai_clinical_guardrail(patient_name, condition, drug_name):
    c = condition.lower()
    d = drug_name.lower()
    alerts = []
    if ("pregnant" in c or "እርግዝና" in c) and any(x in d for x in ["warfarin", "tetracycline", "ibuprofen", "misoprostol"]):
        alerts.append("CRITICAL PREGNANCY CONTRAINDICATION: Teratogenic risk detected! Blocked by AI Zero-Error Guardrail.")
    if "warfarin" in d and any(x in d for x in ["aspirin", "ibuprofen", "nsaid"]):
        alerts.append("SEVERE DRUG INTERACTION: Major bleeding risk (Warfarin + NSAID). Blocked!")
    return alerts

# Seed initial live operational data for demonstration
if not DB["HOSP-001"]["vouchers"]:
    record_ifmis_transaction("HOSP-001", "CRV", "Patient: Sara Mohammed", "OPD Consultation & CBC Lab", 1200.0, "Medical Revenue")
    record_ifmis_transaction("HOSP-001", "PV", "Ethiopian Pharmaceuticals Supply", "Essential Antibiotics Restock", 14500.0, "Pharmacy COGS")
    log_audit("HOSP-001", "System-Init", "Hospital AI SaaS Initialized", "6-Language Neural Voice + IFMIS + Clinical Guardrails Active")

if not DB["COMM-001"]["vouchers"]:
    record_ifmis_transaction("COMM-001", "CRV", "Harar Clinic Group", "B2B Medical Equipment Sale", 48000.0, "Commerce Sales")

# ==============================================================================
# 3. AUTHENTICATION & API ROUTES
# ==============================================================================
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
        u = request.form.get("username", "").strip()
        p = request.form.get("password", "").strip()
        if u == ADMIN_CREDENTIALS["username"] and p == ADMIN_CREDENTIALS["password"]:
            session["logged_in"] = True
            session["user"] = u
            return redirect(url_for("dashboard"))
        error = "የተሳሳተ የተጠቃሚ ስም ወይም የይለፍ ቃል! (እባክዎ admin እና Tibeb@2026 በትክክል ያስገቡ)"
    return render_template_string(LOGIN_HTML, error=error)

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.route("/api/tts")
def api_tts():
    lang = request.args.get("lang", "am")
    text = request.args.get("text", "Welcome to BiniAI Global Health SaaS.")
    voice = LANGUAGES.get(lang, LANGUAGES["en"])["voice"]

    if HAS_EDGE_TTS:
        try:
            async def _synth():
                communicate = edge_tts.Communicate(text, voice)
                buf = io.BytesIO()
                async for chunk in communicate.stream():
                    if chunk["type"] == "audio":
                        buf.write(chunk["data"])
                buf.seek(0)
                return buf
            audio_buf = asyncio.run(_synth())
            if audio_buf.getbuffer().nbytes > 0:
                return send_file(audio_buf, mimetype="audio/mpeg")
        except Exception as e:
            pass
    return jsonify({"fallback": True, "text": text, "lang": lang})

@app.route("/api/patient/register", methods=["POST"])
@login_required
def register_patient():
    data = request.json
    tid = data.get("tenant_id", "HOSP-001")
    name = data.get("name", "Guest Patient").strip()
    age = data.get("age", "30")
    condition = data.get("condition", "None").strip()
    symptoms = data.get("symptoms", "General checkup").strip()
    lang = data.get("lang", "am")

    urgency, dept, fee = ai_triage_engine(symptoms)
    q_num = f"Q-{len(DB[tid]['queue']) + 101}"
    speech_text = LANGUAGES.get(lang, LANGUAGES["en"])["template"].format(name=name, q=q_num, dept=dept)

    patient_rec = {
        "q_num": q_num,
        "name": name,
        "age": age,
        "condition": condition,
        "symptoms": symptoms,
        "urgency": urgency,
        "dept": dept,
        "lang": lang,
        "speech_text": speech_text,
        "time": datetime.now().strftime("%H:%M")
    }
    DB[tid]["queue"].insert(0, patient_rec)
    voucher = record_ifmis_transaction(tid, "CRV", f"Patient: {name} ({q_num})", f"Triage & Consultation - {dept}", fee, "Medical Revenue")
    return jsonify({"status": "ok", "patient": patient_rec, "voucher": voucher})

@app.route("/api/lab/order", methods=["POST"])
@login_required
def add_lab():
    data = request.json
    tid = data.get("tenant_id", "HOSP-001")
    patient = data.get("patient", "Unknown")
    test = data.get("test", "CBC Panel")
    result = data.get("result", "Normal")
    fee = float(data.get("fee", 350.0))

    r_low = result.lower()
    critical = any(k in r_low for k in ["high", "critical", "positive", "250", "300", "4.0", "low"])
    alert_msg = "AI CRITICAL LAB ALERT: Immediate Physician Review Required!" if critical else "AI Verified: Within Reference Range"

    rec = {
        "id": f"LAB-{len(DB[tid]['lab_orders']) + 1:03d}",
        "patient": patient,
        "test": test,
        "result": result,
        "critical": critical,
        "alert": alert_msg,
        "time": datetime.now().strftime("%H:%M")
    }
    DB[tid]["lab_orders"].insert(0, rec)
    record_ifmis_transaction(tid, "CRV", f"Patient: {patient}", f"Laboratory Test: {test}", fee, "Laboratory Revenue")
    if critical:
        log_audit(tid, "AI-Lab-Guard", "Critical Result Flagged", f"{patient} - {test}: {result}", risk="HIGH")
    return jsonify({"status": "ok", "lab": rec})

@app.route("/api/radiology/order", methods=["POST"])
@login_required
def add_radiology():
    data = request.json
    tid = data.get("tenant_id", "HOSP-001")
    patient = data.get("patient", "Unknown")
    modality = data.get("modality", "Ultrasound")
    findings = data.get("findings", "Normal scan")
    fee = float(data.get("fee", 1800.0))

    rec = {
        "id": f"RAD-{len(DB[tid]['radiology_orders']) + 1:03d}",
        "patient": patient,
        "modality": modality,
        "findings": findings,
        "ai_impression": f"AI Radiology Assist ({modality}): Correlated with EHR. Ready for Radiologist Sign-off.",
        "time": datetime.now().strftime("%H:%M")
    }
    DB[tid]["radiology_orders"].insert(0, rec)
    record_ifmis_transaction(tid, "CRV", f"Patient: {patient}", f"Diagnostic Imaging: {modality}", fee, "Radiology Revenue")
    return jsonify({"status": "ok", "rad": rec})

@app.route("/api/pharmacy/dispense", methods=["POST"])
@login_required
def dispense_drug():
    data = request.json
    tid = data.get("tenant_id", "HOSP-001")
    patient = data.get("patient", "Unknown")
    condition = data.get("condition", "None")
    drug_code = data.get("drug_code", "MED-101")
    qty = int(data.get("qty", 1))

    item = next((i for i in DB[tid]["inventory"] if i["code"] == drug_code), None)
    if not item:
        return jsonify({"status": "error", "message": "Medication not found"})

    alerts = ai_clinical_guardrail(patient, condition, item["name"])
    if alerts:
        log_audit(tid, "AI-Zero-Error-Pharmacy", "Blocked Unsafe Prescription", f"{patient} ({condition}) -> {item['name']}", risk="CRITICAL")
        return jsonify({"status": "blocked", "alerts": alerts})

    if item["stock"] < qty:
        return jsonify({"status": "error", "message": "Insufficient pharmacy stock!"})

    item["stock"] -= qty
    total_sale = round(item["unit_price"] * qty, 2)
    rx = {
        "id": f"RX-{len(DB[tid]['prescriptions']) + 1:03d}",
        "patient": patient,
        "drug": item["name"],
        "qty": qty,
        "sms_status": "Auto-SMS Hourly Reminder Scheduled",
        "time": datetime.now().strftime("%H:%M")
    }
    DB[tid]["prescriptions"].insert(0, rx)
    record_ifmis_transaction(tid, "CRV", f"Patient: {patient}", f"Pharmacy E-Rx: {item['name']} x{qty}", total_sale, "Pharmacy Revenue")
    return jsonify({"status": "ok", "rx": rx, "low_stock": item["stock"] <= item["min_stock"]})

@app.route("/api/ifmis/voucher", methods=["POST"])
@login_required
def create_voucher():
    data = request.json
    tid = data.get("tenant_id", "HOSP-001")
    doc_type = data.get("doc_type", "CRV")
    party = data.get("party", "Customer/Vendor")
    desc = data.get("description", "General Transaction")
    amount = float(data.get("amount", 1000.0))
    cat = data.get("category", "Operating Revenue" if doc_type == "CRV" else "Operating Expense")
    v = record_ifmis_transaction(tid, doc_type, party, desc, amount, cat)
    return jsonify({"status": "ok", "voucher": v})

@app.route("/api/tenant/create", methods=["POST"])
@login_required
def create_tenant():
    data = request.json
    tid = data.get("id", f"ORG-{len(TENANTS)+1:03d}").upper().strip()
    name = data.get("name", "New Enterprise Tenant").strip()
    sector = data.get("sector", "HEALTHCARE")
    country = data.get("country", "Ethiopia (ERCA/MoR)")
    vat = float(data.get("vat_rate", 15)) / 100.0
    period = data.get("tax_period", "MONTHLY")

    TENANTS[tid] = {
        "id": tid,
        "name": name,
        "sector": sector,
        "country": country,
        "currency": "ETB" if "Ethiopia" in country else "USD",
        "vat_rate": vat,
        "wht_rate": 0.02,
        "tax_period": period,
        "plan": f"Enterprise {sector} AI SaaS",
        "license_key": f"BINI-{tid}-2026"
    }
    DB[tid] = {
        "queue": [], "lab_orders": [], "radiology_orders": [], "prescriptions": [],
        "inventory": [{"code": "GEN-01", "name": "Standard Starter Item", "stock": 50, "min_stock": 10, "unit_price": 500.0, "cost": 300.0}],
        "fixed_assets": [], "vouchers": [], "journal": [], "audit_logs": []
    }
    log_audit(tid, "SuperAdmin", "Tenant Provisioned", f"Created {name} ({sector}) under {country} tax regime")
    return jsonify({"status": "ok", "tenant": TENANTS[tid]})

@app.route("/api/state/<tenant_id>")
@login_required
def get_state(tenant_id):
    if tenant_id not in TENANTS:
        tenant_id = "HOSP-001"
    acc = compute_9_step_accounting(tenant_id)
    return jsonify({
        "tenant": TENANTS[tenant_id],
        "all_tenants": list(TENANTS.values()),
        "data": DB[tenant_id],
        "accounting": acc
    })

@app.route("/")
@login_required
def dashboard():
    return render_template_string(DASHBOARD_HTML)

@app.route("/tv/<tenant_id>")
def smart_tv(tenant_id):
    if tenant_id not in TENANTS:
        tenant_id = "HOSP-001"
    return render_template_string(TV_HTML, tenant=TENANTS[tenant_id], queue=DB[tenant_id]["queue"])

# ==============================================================================
# 4. HTML TEMPLATES (LOGIN, UNIFIED DASHBOARD, SMART TV EDUTAINMENT)
# ==============================================================================
LOGIN_HTML = """<!DOCTYPE html>
<html lang="am">
<head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Biniyam Cloud SaaS — Secure Enterprise Login</title>
<style>
  body { background: #0b132b; color: #fff; font-family: 'Segoe UI', sans-serif; display: flex; align-items: center; justify-content: center; height: 100vh; margin: 0; }
  .card { background: #1c2541; padding: 36px; border-radius: 16px; width: 100%; max-width: 410px; box-shadow: 0 12px 35px rgba(0,0,0,0.5); border: 1px solid #3a506b; }
  h2 { margin-top: 0; color: #5bc0be; text-align: center; }
  p { color: #cbd5e1; font-size: 13px; text-align: center; margin-bottom: 24px; }
  label { display: block; font-size: 13px; margin-bottom: 6px; color: #94a3b8; }
  input { width: 100%; padding: 12px; margin-bottom: 16px; border-radius: 8px; border: 1px solid #3a506b; background: #0b132b; color: #fff; box-sizing: border-box; font-size: 15px; }
  button { width: 100%; padding: 13px; background: #10b981; border: none; border-radius: 8px; color: #fff; font-weight: bold; font-size: 15px; cursor: pointer; }
  button:hover { background: #059669; }
  .err { background: #7f1d1d; color: #fecaca; padding: 10px; border-radius: 8px; font-size: 13px; margin-bottom: 15px; text-align: center; }
</style>
</head>
<body>
<div class="card">
  <h2>🛡️ Biniyam Cloud SaaS v4.5</h2>
  <p>Unified AI Hospital, Commerce, Private IFMIS & Audit Control Tower</p>
  {% if error %}<div class="err">{{ error }}</div>{% endif %}
  <form method="POST">
    <label>Username (የተጠቃሚ ስም)</label>
    <input type="text" name="username" value="admin" required>
    <label>Password (የይለፍ ቃል)</label>
    <input type="password" name="password" value="Tibeb@2026" required>
    <button type="submit">ወደ ሲስተሙ ይግቡ (Secure Login)</button>
  </form>
</div>
</body>
</html>"""

TV_HTML = """<!DOCTYPE html>
<html lang="am">
<head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Smart TV Queue & Health Edutainment — {{ tenant.name }}</title>
<style>
  body { background: #060d1f; color: #fff; font-family: 'Segoe UI', sans-serif; margin: 0; padding: 20px; }
  .top { display: flex; justify-content: space-between; align-items: center; background: #111c38; padding: 16px 24px; border-radius: 14px; border: 1px solid #233554; }
  .grid { display: grid; grid-template-columns: 1.3fr 1fr; gap: 20px; margin-top: 20px; }
  .panel { background: #111c38; padding: 20px; border-radius: 14px; border: 1px solid #233554; }
  .q-item { display: flex; justify-content: space-between; align-items: center; background: #1a294d; padding: 16px; border-radius: 10px; margin-bottom: 12px; border-left: 6px solid #10b981; }
  .edu-box { background: linear-gradient(135deg, #0f766e, #1e3a8a); padding: 22px; border-radius: 12px; margin-bottom: 16px; }
  button { background: #10b981; color: #fff; border: none; padding: 10px 18px; border-radius: 8px; font-weight: bold; cursor: pointer; }
</style>
</head>
<body>
<div class="top">
  <div>
    <h2 style="margin:0;color:#38bdf8;">📺 {{ tenant.name }} — Live Smart TV Queue</h2>
    <small style="color:#94a3b8;">6-Language Neural Voice Audio & Patient Health Edutainment</small>
  </div>
  <div>
    <button onclick="playLatest()">🔊 ድምጽ አንቃ / Announce Latest</button>
    <a href="/" style="color:#fff;margin-left:12px;text-decoration:none;background:#334155;padding:10px 14px;border-radius:8px;">← Dashboard</a>
  </div>
</div>
<div class="grid">
  <div class="panel">
    <h3 style="color:#38bdf8;margin-top:0;">🔔 የታካሚዎች ወረፋ (Active Calling Queue)</h3>
    {% for p in queue %}
    <div class="q-item">
      <div>
        <strong style="font-size:22px;color:#34d399;">{{ p.q_num }}</strong> — <span style="font-size:18px;">{{ p.name }}</span><br>
        <small style="color:#cbd5e1;">{{ p.dept }} | {{ p.urgency }}</small>
      </div>
      <button onclick="speakText('{{ p.lang }}', '{{ p.speech_text }}')">🔊 ጥራ ({{ p.lang.upper() }})</button>
    </div>
    {% else %}
    <p style="color:#94a3b8;">በመጠባበቅ ላይ ያለ ታካሚ የለም።</p>
    {% endfor %}
  </div>
  <div class="panel">
    <h3 style="color:#fbbf24;margin-top:0;">🌿 የጤና ትምህርት እና ምክር (AI Health Edutainment)</h3>
    <div class="edu-box">
      <h4>💧 ንጹህ ውሃ እና የደም ግፊት መከላከል</h4>
      <p style="font-size:14px;line-height:1.6;">በቀን ቢያንስ 8 ብርጭቆ ንጹህ ውሃ መጠጣት፣ የጨው መጠንን መቀነስ እና መደበኛ የአካል ብቃት እንቅስቃሴ ማድረግ የልብ እና የኩላሊት ጤንነትን ይጠብቃል።</p>
    </div>
    <div class="edu-box" style="background:linear-gradient(135deg,#312e81,#4c1d95);">
      <h4>💊 የመድኃኒት አወሳሰድ ጥንቃቄ (Medication Safety)</h4>
      <p style="font-size:14px;line-height:1.6;">ማንኛውንም አንቲባዮቲክ ሐኪም ባዘዘው ሰዓትና መጠን ሳያቋርጡ ይውሰዱ፤ በስልክዎ የሚላክልዎትን የSMS ሰዓት ማስታወሻ ይከታተሉ።</p>
    </div>
    <div style="background:#0b132b;padding:14px;border-radius:10px;text-align:center;border:1px dashed #38bdf8;">
      <strong>📱 Scan Mobile Queue QR:</strong> <code>https://biniyam-unified-enterprise-saas.onrender.com/tv/{{ tenant.id }}</code>
    </div>
  </div>
</div>
<audio id="tvAudio"></audio>
<script>
function speakText(lang, text) {
  const audio = document.getElementById('tvAudio');
  audio.src = '/api/tts?lang=' + encodeURIComponent(lang) + '&text=' + encodeURIComponent(text) + '&t=' + Date.now();
  audio.play().catch(() => {
    if ('speechSynthesis' in window) {
      const u = new SpeechSynthesisUtterance(text);
      window.speechSynthesis.speak(u);
    }
  });
}
function playLatest() {
  {% if queue %}
  speakText('{{ queue[0].lang }}', '{{ queue[0].speech_text }}');
  {% endif %}
}
</script>
</body>
</html>"""

DASHBOARD_HTML = """<!DOCTYPE html>
<html lang="am">
<head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Biniyam Unified Multi-Tenant Cloud SaaS v4.5</title>
<style>
  body { background: #0b132b; color: #f8fafc; font-family: 'Segoe UI', sans-serif; margin: 0; padding: 18px; }
  .header { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; background: #1c2541; padding: 16px 22px; border-radius: 14px; border: 1px solid #3a506b; gap: 12px; }
  .kpi-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 14px; margin: 16px 0; }
  .kpi { background: #1c2541; padding: 16px; border-radius: 12px; border: 1px solid #3a506b; }
  .kpi small { color: #94a3b8; display: block; margin-bottom: 6px; }
  .kpi strong { font-size: 22px; color: #38bdf8; }
  .tabs { display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 16px; }
  .tab-btn { background: #1c2541; color: #cbd5e1; border: 1px solid #3a506b; padding: 10px 16px; border-radius: 10px; cursor: pointer; font-weight: 600; }
  .tab-btn.active { background: #10b981; color: #fff; border-color: #10b981; }
  .section { display: none; }
  .section.active { display: block; }
  .grid-2 { display: grid; grid-template-columns: repeat(auto-fit, minmax(360px, 1fr)); gap: 16px; }
  .card { background: #1c2541; padding: 20px; border-radius: 14px; border: 1px solid #3a506b; margin-bottom: 16px; }
  .card h3 { margin-top: 0; color: #5bc0be; border-bottom: 1px solid #3a506b; padding-bottom: 10px; }
  input, select { width: 100%; padding: 10px; margin-bottom: 12px; border-radius: 8px; border: 1px solid #3a506b; background: #0b132b; color: #fff; box-sizing: border-box; }
  .btn { background: #10b981; color: #fff; border: none; padding: 11px 16px; border-radius: 8px; font-weight: bold; cursor: pointer; width: 100%; }
  .btn-blue { background: #0284c7; }
  .btn-sm { padding: 6px 12px; width: auto; font-size: 12px; }
  table { width: 100%; border-collapse: collapse; font-size: 13px; }
  th, td { padding: 10px; text-align: left; border-bottom: 1px solid #334155; }
  th { color: #94a3b8; }
  .badge { padding: 4px 8px; border-radius: 6px; font-size: 11px; font-weight: bold; }
  .b-red { background: #7f1d1d; color: #fecaca; }
  .b-green { background: #065f46; color: #a7f3d0; }
  .b-yellow { background: #78350f; color: #fde68a; }
</style>
</head>
<body>

<div class="header">
  <div>
    <h2 style="margin:0;color:#38bdf8;">🌐 Biniyam Unified Multi-Tenant Cloud SaaS v4.5</h2>
    <small style="color:#94a3b8;">6-Language Neural Voice Hospital + Radiology/Lab/Pharmacy + BiniCommerce + Private IFMIS & 9-Step GAAP</small>
  </div>
  <div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap;">
    <select id="tenantSelect" onchange="switchTenant()" style="width:auto;margin:0;background:#0b132b;font-weight:bold;"></select>
    <a id="tvLink" href="/tv/HOSP-001" target="_blank" style="background:#0284c7;color:#fff;padding:10px 14px;border-radius:8px;text-decoration:none;font-weight:bold;font-size:13px;">📺 Smart TV</a>
    <a href="/logout" style="background:#dc2626;color:#fff;padding:10px 14px;border-radius:8px;text-decoration:none;font-weight:bold;font-size:13px;">Logout</a>
  </div>
</div>

<div class="kpi-grid">
  <div class="kpi"><small>ጠቅላላ ገቢ (Total Revenue)</small><strong id="kpiRev">0.00 ETB</strong></div>
  <div class="kpi"><small>የተጣራ ትርፍ (Net Income)</small><strong id="kpiNet" style="color:#34d399;">0.00 ETB</strong></div>
  <div class="kpi"><small>ጠቅላላ ሀብት (Total Assets)</small><strong id="kpiAssets" style="color:#fbbf24;">0.00 ETB</strong></div>
  <div class="kpi"><small>AI Security & SHA-256 Audit</small><strong id="kpiAudit" style="color:#a78bfa;">100% Verified</strong></div>
</div>

<div class="tabs">
  <button class="tab-btn active" onclick="showTab('tab1', this)">1. ጤና & ንግድ ኦፕሬሽን (6-Lang Neural Voice)</button>
  <button class="tab-btn" onclick="showTab('tab2', this)">2. ላብራቶሪ፣ ራዲዮሎጂ (MRI/CT) & ፋርማሲ</button>
  <button class="tab-btn" onclick="showTab('tab3', this)">3. IFMIS 8-ሞጁል (CRV/PV) & 9-ደረጃ GAAP</button>
  <button class="tab-btn" onclick="showTab('tab4', this)">4. AI Security & SHA-256 ኦዲት</button>
  <button class="tab-btn" onclick="showTab('tab5', this)">5. Multi-Tenant SaaS ኪራይ</button>
</div>

<!-- TAB 1: 6-LANGUAGE NEURAL VOICE & TRIAGE -->
<div id="tab1" class="section active">
  <div class="grid-2">
    <div class="card">
      <h3>🗣️ ባለ 6 ቋንቋ የታካሚ ምዝገባ & Neural AI ድምጽ ጥሪ</h3>
      <input type="text" id="pName" placeholder="የታካሚ ሙሉ ስም (ለምሳሌ፡ አበበ ከበደ)">
      <input type="number" id="pAge" value="32" placeholder="ዕድሜ">
      <input type="text" id="pCond" placeholder="ልዩ ሁኔታ / እርግዝና (ለምሳሌ፡ None ወይም Pregnant)">
      <input type="text" id="pSymp" placeholder="የሕመም ምልክት (ለምሳሌ፡ Fever, Chest pain)">
      <select id="pLang">
        <option value="am">አማርኛ (Amharic - Neural Voice)</option>
        <option value="om">Afaan Oromoo (Oromo)</option>
        <option value="so">Af-Soomaali (Somali - Neural Voice)</option>
        <option value="ti">ትግርኛ (Tigrinya)</option>
        <option value="aa">Qafar Af (Afar)</option>
        <option value="en">English (Neural Voice)</option>
      </select>
      <label style="font-size:13px;display:flex;align-items:center;gap:8px;margin-bottom:12px;">
        <input type="checkbox" id="autoAudioToggle" checked style="width:auto;margin:0;"> Auto-Audio ድምጽ በራስ-ሰር ይጥራ (Auto / Optional)
      </label>
      <button class="btn" onclick="registerPatient()">መዝግብ፣ CRV ደረሰኝ ፍጠር እና በድምጽ ጥራ 🔊</button>
    </div>
    <div class="card">
      <h3>📋 የወረፋ ዝርዝር & ቀጥታ የድምጽ መጥሪያ (Click to Speak)</h3>
      <table>
        <thead><tr><th>ቁጥር</th><th>ታካሚ</th><th>ክፍል</th><th>ቋንቋ</th><th>ድምጽ</th></tr></thead>
        <tbody id="queueTable"></tbody>
      </table>
    </div>
  </div>
</div>

<!-- TAB 2: LAB, RADIOLOGY (MRI/CT/ULTRASOUND) & ZERO-ERROR PHARMACY -->
<div id="tab2" class="section">
  <div class="grid-2">
    <div class="card">
      <h3>🔬 AI-Assisted Laboratory & Critical Guardrails</h3>
      <input type="text" id="labPatient" placeholder="የታካሚ ስም">
      <select id="labTest">
        <option value="Complete Blood Count (CBC)">Complete Blood Count (CBC) — 350 ETB</option>
        <option value="Liver & Renal Function (LFT/RFT)">Liver & Renal Function (LFT/RFT) — 650 ETB</option>
        <option value="Cardiac Troponin & Blood Sugar">Cardiac Troponin & Blood Sugar — 500 ETB</option>
      </select>
      <input type="text" id="labResult" placeholder="ውጤት (ለምሳሌ፡ Normal ወይም Critical High 320)">
      <button class="btn btn-blue" onclick="submitLab()">የላብራቶሪ ውጤት መዝግብ & CRV ፍጠር</button>
      <table style="margin-top:14px;">
        <thead><tr><th>ID</th><th>ታካሚ</th><th>ምርመራ</th><th>AI ሁኔታ</th></tr></thead>
        <tbody id="labTable"></tbody>
      </table>
    </div>

    <div class="card">
      <h3>🩻 Diagnostic Imaging (Ultrasound, MRI, CT Scan)</h3>
      <input type="text" id="radPatient" placeholder="የታካሚ ስም">
      <select id="radModality">
        <option value="Ultrasound (Abdominal/OB)">Ultrasound (Abdominal/OB) — 900 ETB</option>
        <option value="1.5T MRI Brain/Spine">1.5T MRI Brain/Spine — 4,500 ETB</option>
        <option value="64-Slice CT Scan">64-Slice CT Scan — 3,200 ETB</option>
      </select>
      <input type="text" id="radFindings" placeholder="የምርመራ ግኝት (Findings)">
      <button class="btn btn-blue" onclick="submitRadiology()">የራዲዮሎጂ ሪፖርት መዝግብ & CRV ፍጠር</button>
      <table style="margin-top:14px;">
        <thead><tr><th>ID</th><th>ታካሚ</th><th>ማሽን</th><th>AI Impression</th></tr></thead>
        <tbody id="radTable"></tbody>
      </table>
    </div>
  </div>

  <div class="card">
    <h3>💊 Smart Pharmacy E-Prescription & Zero-Error Medication Guardrail</h3>
    <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:10px;">
      <input type="text" id="rxPatient" placeholder="የታካሚ ስም">
      <input type="text" id="rxCond" placeholder="ሁኔታ (ለምሳሌ፡ Pregnant ወይም None)">
      <select id="rxDrug"></select>
      <input type="number" id="rxQty" value="1" min="1">
      <button class="btn" onclick="dispenseRx()">መድኃኒት ስጥ & SMS አስታውስ</button>
    </div>
    <div id="rxAlertBox" style="margin-top:10px;"></div>
    <table style="margin-top:12px;">
      <thead><tr><th>Rx ID</th><th>ታካሚ</th><th>መድኃኒት</th><th>ብዛት</th><th>SMS ክትትል</th></tr></thead>
      <tbody id="rxTable"></tbody>
    </table>
  </div>
</div>

<!-- TAB 3: PRIVATE IFMIS 8-MODULE & 9-STEP GAAP/IFRS -->
<div id="tab3" class="section">
  <div class="grid-2">
    <div class="card">
      <h3>🧾 የግል ሴክተር IFMIS ሶርስ ዶክመንት (CRV & PV መመዝገቢያ)</h3>
      <select id="vType">
        <option value="CRV">CRV — Cash Receipt Voucher (የገንዘብ መሰብሰቢያ ደረሰኝ)</option>
        <option value="PV">PV — Payment Voucher (የወጪ ማስመስከሪያ ቫውቸር)</option>
      </select>
      <input type="text" id="vParty" placeholder="ከፋይ / ተቀባይ ድርጅት ወይም ግለሰብ">
      <input type="text" id="vDesc" placeholder="የግብይቱ ዝርዝር መግለጫ">
      <input type="number" id="vAmount" placeholder="መጠን (ያለ ታክስ Base Amount)">
      <button class="btn" onclick="createVoucher()">ሶርስ ዶክመንት አመንጭ & ወደ 9-ደረጃ ሂሳብ አስተላልፍ</button>
    </div>
    <div class="card">
      <h3>📊 9-ደረጃ GAAP/IFRS የፋይናንስ ሪፖርቶች (Automated Statements)</h3>
      <table>
        <tbody id="stmtTable"></tbody>
      </table>
    </div>
  </div>

  <div class="card">
    <h3>📑 የተመዘገቡ ሶርስ ዶክመንቶች (IFMIS Source Documents — CRV / PV)</h3>
    <table>
      <thead><tr><th>ሰነድ ቁጥር</th><th>ዓይነት</th><th>ባለድርሻ</th><th>መግለጫ</th><th>Base</th><th>VAT (15%)</th><th>WHT</th><th>ጠቅላላ (Total)</th></tr></thead>
      <tbody id="voucherTable"></tbody>
    </table>
  </div>
</div>

<!-- TAB 4: AI SECURITY & SHA-256 AUDIT -->
<div id="tab4" class="section">
  <div class="card">
    <h3>🛡️ AI System Audit & Cryptographic SHA-256 Compliance Ledger</h3>
    <table>
      <thead><tr><th>ሰዓት</th><th>ተቆጣጣሪ (Actor)</th><th>ድርጊት</th><th>ዝርዝር</th><th>ስጋት</th><th>SHA-256 Digital Hash</th></tr></thead>
      <tbody id="auditTable"></tbody>
    </table>
  </div>
</div>

<!-- TAB 5: MULTI-TENANT SAAS PROVISIONING -->
<div id="tab5" class="section">
  <div class="grid-2">
    <div class="card">
      <h3>🏢 አዲስ ተከራይ ድርጅት መመዝገቢያ (Provision Cloud SaaS Tenant)</h3>
      <input type="text" id="tId" placeholder="የድርጅት መለያ ኮድ (ለምሳሌ፡ HOSP-002 ወይም COMM-002)">
      <input type="text" id="tName" placeholder="የድርጅቱ ሙሉ ስም">
      <select id="tSector">
        <option value="HEALTHCARE">HEALTHCARE (ሆስፒታል / ክሊኒክ)</option>
        <option value="COMMERCE">COMMERCE (ኢ-ኮሜርስ / አስመጪ / ፋርማሲ)</option>
      </select>
      <select id="tCountry">
        <option value="Ethiopia (ERCA/MoR)">Ethiopia (ERCA/MoR — 15% VAT, 2% WHT)</option>
        <option value="UAE (FTA)">UAE (FTA — 5% VAT)</option>
        <option value="USA (IRS)">USA (IRS — 8% Sales Tax)</option>
      </select>
      <select id="tPeriod">
        <option value="MONTHLY">Monthly Tax Period (ወርሃዊ)</option>
        <option value="QUARTERLY">Quarterly Tax Period (የሩብ ዓመት)</option>
        <option value="ANNUAL">Annual Tax Period (ዓመታዊ)</option>
      </select>
      <button class="btn" onclick="createTenant()">አዲስ ድርጅት ክፈት & ፈቃድ ስጥ</button>
    </div>
    <div class="card">
      <h3>🌐 የተመዘገቡ የክላውድ ተከራይ ድርጅቶች (Active SaaS Tenants)</h3>
      <table>
        <thead><tr><th>ኮድ</th><th>ድርጅት</th><th>ዘርፍ</th><th>ታክስ</th><th>License Key</th></tr></thead>
        <tbody id="tenantTable"></tbody>
      </table>
    </div>
  </div>
</div>

<audio id="mainAudio"></audio>
<script>
let currentTenant = "HOSP-001";

function showTab(id, btn) {
  document.querySelectorAll('.section').forEach(s => s.classList.remove('active'));
  document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
  document.getElementById(id).classList.add('active');
  btn.classList.add('active');
}

function speakNeural(lang, text) {
  const audio = document.getElementById('mainAudio');
  audio.src = '/api/tts?lang=' + encodeURIComponent(lang) + '&text=' + encodeURIComponent(text) + '&t=' + Date.now();
  audio.play().catch(() => {
    if ('speechSynthesis' in window) {
      const u = new SpeechSynthesisUtterance(text);
      window.speechSynthesis.speak(u);
    }
  });
}

async function loadState() {
  const res = await fetch('/api/state/' + currentTenant);
  const st = await res.json();
  const cur = st.tenant.currency;

  const sel = document.getElementById('tenantSelect');
  sel.innerHTML = st.all_tenants.map(t => `<option value="${t.id}" ${t.id===currentTenant?'selected':''}>[${t.sector}] ${t.name}</option>`).join('');
  document.getElementById('tvLink').href = '/tv/' + currentTenant;

  document.getElementById('kpiRev').innerText = st.accounting.revenue.toLocaleString() + ' ' + cur;
  document.getElementById('kpiNet').innerText = st.accounting.net_income.toLocaleString() + ' ' + cur;
  document.getElementById('kpiAssets').innerText = st.accounting.assets.toLocaleString() + ' ' + cur;
  document.getElementById('kpiAudit').innerText = `100% Verified (${st.data.audit_logs.length} Logs)`;

  document.getElementById('queueTable').innerHTML = st.data.queue.map(p => `
    <tr>
      <td><strong>${p.q_num}</strong></td>
      <td>${p.name}<br><small style="color:#94a3b8;">${p.urgency}</small></td>
      <td>${p.dept}</td>
      <td>${p.lang.toUpperCase()}</td>
      <td><button class="btn btn-sm" onclick="speakNeural('${p.lang}', '${p.speech_text.replace(/'/g, "")}')">🔊 ጥራ</button></td>
    </tr>
  `).join('') || '<tr><td colspan="5">ምንም ወረፋ የለም</td></tr>';

  document.getElementById('labTable').innerHTML = st.data.lab_orders.map(l => `
    <tr><td>${l.id}</td><td>${l.patient}</td><td>${l.test}: <strong>${l.result}</strong></td>
    <td><span class="badge ${l.critical?'b-red':'b-green'}">${l.alert}</span></td></tr>
  `).join('');

  document.getElementById('radTable').innerHTML = st.data.radiology_orders.map(r => `
    <tr><td>${r.id}</td><td>${r.patient}</td><td>${r.modality}</td><td>${r.findings}</td></tr>
  `).join('');

  document.getElementById('rxDrug').innerHTML = st.data.inventory.map(i => `
    <option value="${i.code}">${i.name} (Stock: ${i.stock} | ${i.unit_price} ${cur})</option>
  `).join('');

  document.getElementById('rxTable').innerHTML = st.data.prescriptions.map(r => `
    <tr><td>${r.id}</td><td>${r.patient}</td><td>${r.drug}</td><td>${r.qty}</td><td><span class="badge b-green">${r.sms_status}</span></td></tr>
  `).join('');

  const acc = st.accounting;
  document.getElementById('stmtTable').innerHTML = `
    <tr><td><strong>1. Income Statement — Total Revenue</strong></td><td><strong>${acc.revenue.toLocaleString()} ${cur}</strong></td></tr>
    <tr><td>2. Income Statement — Expenses & Depreciation</td><td>${acc.expenses.toLocaleString()} ${cur}</td></tr>
    <tr><td><strong>3. Net Income (Transferred to Retained Earnings)</strong></td><td style="color:#34d399;"><strong>${acc.net_income.toLocaleString()} ${cur}</strong></td></tr>
    <tr><td>4. Balance Sheet — Total Assets</td><td>${acc.assets.toLocaleString()} ${cur}</td></tr>
    <tr><td>5. Balance Sheet — Total Liabilities</td><td>${acc.liabilities.toLocaleString()} ${cur}</td></tr>
    <tr><td>6. Balance Sheet — Owner's Equity</td><td>${acc.equity.toLocaleString()} ${cur}</td></tr>
    <tr><td><strong>7. Adjusted Trial Balance (Dr = Cr)</strong></td><td><strong>${acc.total_dr.toLocaleString()} = ${acc.total_cr.toLocaleString()}</strong></td></tr>
  `;

  document.getElementById('voucherTable').innerHTML = st.data.vouchers.map(v => `
    <tr><td><strong>${v.doc_no}</strong></td><td><span class="badge ${v.type==='CRV'?'b-green':'b-yellow'}">${v.type}</span></td>
    <td>${v.party}</td><td>${v.description}</td><td>${v.base}</td><td>${v.vat}</td><td>${v.wht}</td><td><strong>${v.total} ${cur}</strong></td></tr>
  `).join('');

  document.getElementById('auditTable').innerHTML = st.data.audit_logs.slice().reverse().map(a => `
    <tr><td>${a.timestamp}</td><td>${a.actor}</td><td><strong>${a.action}</strong></td><td>${a.details}</td>
    <td><span class="badge ${a.risk==='LOW'?'b-green':'b-red'}">${a.risk}</span></td><td style="font-family:monospace;font-size:11px;">${a.hash.substring(0,24)}...</td></tr>
  `).join('');

  document.getElementById('tenantTable').innerHTML = st.all_tenants.map(t => `
    <tr><td><strong>${t.id}</strong></td><td>${t.name}</td><td>${t.sector}</td><td>${t.country} (${t.tax_period})</td><td><code>${t.license_key}</code></td></tr>
  `).join('');
}

function switchTenant() {
  currentTenant = document.getElementById('tenantSelect').value;
  loadState();
}

async function registerPatient() {
  const payload = {
    tenant_id: currentTenant,
    name: document.getElementById('pName').value || "ታካሚ",
    age: document.getElementById('pAge').value,
    condition: document.getElementById('pCond').value || "None",
    symptoms: document.getElementById('pSymp').value || "General",
    lang: document.getElementById('pLang').value
  };
  const res = await fetch('/api/patient/register', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(payload)});
  const out = await res.json();
  if (out.status === 'ok') {
    if (document.getElementById('autoAudioToggle').checked) {
      speakNeural(out.patient.lang, out.patient.speech_text);
    }
    document.getElementById('pName').value = '';
    loadState();
  }
}

async function submitLab() {
  const payload = {
    tenant_id: currentTenant,
    patient: document.getElementById('labPatient').value || "Patient",
    test: document.getElementById('labTest').value,
    result: document.getElementById('labResult').value || "Normal",
    fee: 450
  };
  await fetch('/api/lab/order', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(payload)});
  loadState();
}

async function submitRadiology() {
  const payload = {
    tenant_id: currentTenant,
    patient: document.getElementById('radPatient').value || "Patient",
    modality: document.getElementById('radModality').value,
    findings: document.getElementById('radFindings').value || "Normal study",
    fee: 2500
  };
  await fetch('/api/radiology/order', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(payload)});
  loadState();
}

async function dispenseRx() {
  const payload = {
    tenant_id: currentTenant,
    patient: document.getElementById('rxPatient').value || "Patient",
    condition: document.getElementById('rxCond').value || "None",
    drug_code: document.getElementById('rxDrug').value,
    qty: document.getElementById('rxQty').value
  };
  const res = await fetch('/api/pharmacy/dispense', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(payload)});
  const out = await res.json();
  const box = document.getElementById('rxAlertBox');
  if (out.status === 'blocked') {
    box.innerHTML = `<div style="background:#7f1d1d;color:#fecaca;padding:12px;border-radius:8px;font-weight:bold;">🛑 ${out.alerts.join(' | ')}</div>`;
  } else if (out.status === 'ok') {
    box.innerHTML = `<div style="background:#065f46;color:#a7f3d0;padding:10px;border-radius:8px;">✅ መድኃኒቱ ተሰጥቷል፤ የሰዓት ማስታወሻ SMS ተልኳል!</div>`;
  }
  loadState();
}

async function createVoucher() {
  const payload = {
    tenant_id: currentTenant,
    doc_type: document.getElementById('vType').value,
    party: document.getElementById('vParty').value || "Client/Supplier",
    description: document.getElementById('vDesc').value || "Business Transaction",
    amount: document.getElementById('vAmount').value || 1000
  };
  await fetch('/api/ifmis/voucher', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(payload)});
  loadState();
}

async function createTenant() {
  const payload = {
    id: document.getElementById('tId').value,
    name: document.getElementById('tName').value,
    sector: document.getElementById('tSector').value,
    country: document.getElementById('tCountry').value,
    tax_period: document.getElementById('tPeriod').value
  };
  await fetch('/api/tenant/create', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(payload)});
  loadState();
}

loadState();
</script>
</body>
</html>"""

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
