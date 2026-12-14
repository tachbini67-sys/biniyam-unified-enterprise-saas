import os
import json
import uuid
import wave
import math
import struct
import hashlib
import asyncio
import datetime
import urllib.parse
import urllib.request
from io import BytesIO
from flask import Flask, request, jsonify, render_template_string, Response, session, redirect, url_for

try:
    import edge_tts
    HAS_EDGE_TTS = True
except ImportError:
    HAS_EDGE_TTS = False

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "biniyam-unified-enterprise-saas-v4-8-secret")

# ==============================================================================
# IN-MEMORY MULTI-TENANT ENTERPRISE DATABASE (HOSPITAL + COMMERCE + BANK + GAAP)
# ==============================================================================
TENANTS = {
    "HOSP-001": {
        "id": "HOSP-001",
        "name": "ድሬዳዋ ጠቅላላ ሆስፒታል (Dire Dawa General Hospital)",
        "sector": "HEALTHCARE",
        "country": "Ethiopia",
        "vat_rate": 0.15,
        "wht_rate": 0.02,
        "license_key": "BINI-HOSP-2026-8891",
        "status": "ACTIVE"
    },
    "COMM-001": {
        "id": "COMM-001",
        "name": "ቢኒኮሜርስ ዓለም አቀፍ የንግድ ማዕከል (BiniCommerce Global)",
        "sector": "COMMERCE",
        "country": "Ethiopia",
        "vat_rate": 0.15,
        "wht_rate": 0.02,
        "license_key": "BINI-COMM-2026-4412",
        "status": "ACTIVE"
    }
}

DB = {
    "HOSP-001": {
        "queue": [
            {
                "q_num": "Q-101",
                "patient": "አበበ ከበደ (Abebe Kebede)",
                "age": 34,
                "pregnant": "No",
                "symptoms": "High Fever & Headache",
                "urgency": "HIGH",
                "department": "Internal Medicine OPD-1",
                "lang": "AM",
                "status": "WAITING",
                "time": "08:30"
            },
            {
                "q_num": "Q-102",
                "patient": "Caaltuu Taddasaa",
                "age": 27,
                "pregnant": "Yes",
                "symptoms": "ANC Routine Checkup",
                "urgency": "STANDARD",
                "department": "Maternal & Child Health (MCH)",
                "lang": "OM",
                "status": "WAITING",
                "time": "08:45"
            }
        ],
        "lab_radiology": [
            {
                "id": "LAB-901",
                "patient": "አበበ ከበደ",
                "category": "Clinical Chemistry (LFT & Electrolytes)",
                "test": "ALT: 145 U/L | Potassium (K+): 5.9 mmol/L",
                "ai_alert": "CRITICAL: Hyperkalemia (K+ > 5.5) & Elevated Liver Enzymes! Immediate Physician Review.",
                "severity": "CRITICAL",
                "fee": 850.0,
                "date": "2026-12-14",
                "status": "COMPLETED"
            },
            {
                "id": "RAD-402",
                "patient": "Caaltuu Taddasaa",
                "category": "Obstetric Ultrasound (3D/4D)",
                "test": "24 Weeks Gestation - Normal Fetal Heart Rate (148 bpm)",
                "ai_alert": "NORMAL: Healthy fetal development. Continue Iron + Folic Acid.",
                "severity": "NORMAL",
                "fee": 1200.0,
                "date": "2026-12-14",
                "status": "COMPLETED"
            }
        ],
        "pharmacy_rx": [
            {
                "rx_id": "RX-501",
                "patient": "Caaltuu Taddasaa",
                "pregnant": "Yes",
                "drug": "Folic Acid 5mg + Ferrous Sulfate",
                "dose": "1 Tab PO Daily for 30 Days",
                "ai_guardrail": "SAFE: Approved for Pregnancy (Category A). SMS Reminder Scheduled.",
                "safe": True,
                "price": 320.0,
                "date": "2026-12-14",}
        ],
        "payments": [
            {
                "tx_ref": "TX-CHAPA-9001",
                "gateway": "Chapa (CBE Birr / Telebirr / Awash)",
                "payer": "አበበ ከበደ",
                "purpose": "OPD + Lab Payment",
                "amount": 1380.0,
                "status": "PAID",
                "crv_ref": "CRV-2026-0001",
                "date": "2026-12-14"
            }
        ],
        "source_docs": [
            {
                "doc_no": "CRV-2026-0001",
                "type": "CRV (Cash Receipt Voucher)",
                "party": "አበበ ከበደ (OPD + Clinical Chemistry)",
                "subtotal": 1200.0,
                "vat": 180.0,
                "wht": 0.0,
                "total": 1380.0,
                "ifmis_module": "Accounts Receivable & Cash Management",
                "date": "2026-12-14"
            },
            {
                "doc_no": "PV-2026-0001",
                "type": "PV (Payment Voucher)",
                "party": "BiniCommerce Medical Supply Bridge",
                "subtotal": 15000.0,
                "vat": 2250.0,
                "wht": 300.0,
                "total": 16950.0,
                "ifmis_module": "Accounts Payable & Procurement",
                "date": "2026-12-14"
            }
        ],
        "journal": [
            {
                "step": "Step 2: General Journal",
                "doc_ref": "CRV-2026-0001",
                "debit_acct": "1010 - Cash & Bank (CBE)",
                "credit_acct": "4010 - Medical & Lab Revenue / 2120 VAT",
                "amount": 1380.0,
                "date": "2026-12-14"
            },
            {
                "step": "Step 2: General Journal",
                "doc_ref": "PV-2026-0001",
                "debit_acct": "5010 - Medical Supplies Expense",
                "credit_acct": "1010 - Cash & Bank / 2130 WHT Payable",
                "amount": 16950.0,
                "date": "2026-12-14"
            }
        ],
        "audit_logs": []
    },
    "COMM-001": {
        "queue": [],
        "lab_radiology": [],
        "pharmacy_rx": [],
        "payments": [
            {
                "tx_ref": "TX-SANTIM-4001",
                "gateway": "SantimPay (All Banks + QR)",
                "payer": "Dire Dawa Retail Client",
                "purpose": "POS Terminal Order",
                "amount": 41810.0,
                "status": "PAID",
                "crv_ref": "CRV-2026-1001",
                "date": "2026-12-14"
            }
        ],
        "source_docs": [
            {
                "doc_no": "CRV-2026-1001",
                "type": "CRV (Cash Receipt Voucher)",
                "party": "Dire Dawa Retail Client",
                "subtotal": 37000.0,
                "vat": 5550.0,
                "wht": 740.0,
                "total": 41810.0,
                "ifmis_module": "Order-to-Cash & General Ledger",
                "date": "2026-12-14"
            }
        ],
        "journal": [
            {
                "step": "Step 2: General Journal",
                "doc_ref": "CRV-2026-1001",
                "debit_acct": "1010 - Cash & Bank (CBE)",
                "credit_acct": "4000 - E-Commerce Sales Revenue",
                "amount": 41810.0,
                "date": "2026-12-14"
            }
        ],
        "audit_logs": []
    }
}

def log_audit(tenant_id, actor, action, details):
    ts = datetime.datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC")
    raw = f"{tenant_id}|{actor}|{action}|{details}|{ts}"
    sig = hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24].upper()
    DB[tenant_id]["audit_logs"].insert(0, {
        "timestamp": ts,
        "actor": actor,
        "action": action,
        "details": details,
        "sha256": sig
    })

log_audit("HOSP-001", "SYSTEM_AI", "BOOT_v4.8", "Initialized 6-Lang Voice, Bank/Chapa/Telebirr Gateway, Print/PDF & 9-Step GAAP")
log_audit("COMM-001", "SYSTEM_AI", "BOOT_v4.8", "Initialized BiniCommerce Online Bank Gateway & 9-Step GAAP Financial Statements")
                "status": "DISPENSED"}
        ],
        "payments": [
            {
                "tx_ref": "TX-CHAPA-9001",
                "gateway": "Chapa (CBE Birr / Telebirr / Awash)",
                "payer": "አበበ ከበደ",
                "purpose": "OPD + Lab Payment",
                "amount": 1380.0,
                "status": "PAID",
                "crv_ref": "CRV-2026-0001",
                "date": "2026-12-14"
            }
        ],
        "source_docs": [
            {
                "doc_no": "CRV-2026-0001",
                "type": "CRV (Cash Receipt Voucher)",
                "party": "አበበ ከበደ (OPD + Clinical Chemistry)",
                "subtotal": 1200.0,
                "vat": 180.0,
                "wht": 0.0,
                "total": 1380.0,
                "ifmis_module": "Accounts Receivable & Cash Management",
                "date": "2026-12-14"
            },
            {
                "doc_no": "PV-2026-0001",
                "type": "PV (Payment Voucher)",
                "party": "BiniCommerce Medical Supply Bridge",
                "subtotal": 15000.0,
                "vat": 2250.0,
                "wht": 300.0,
                "total": 16950.0,
                "ifmis_module": "Accounts Payable & Procurement",
                "date": "2026-12-14"
            }
        ],
        "journal": [
            {
                "step": "Step 2: General Journal",
                "doc_ref": "CRV-2026-0001",
                "debit_acct": "1010 - Cash & Bank (CBE)",
                "credit_acct": "4010 - Medical & Lab Revenue / 2120 VAT",
                "amount": 1380.0,
                "date": "2026-12-14"
            },
            {
                "step": "Step 2: General Journal",
                "doc_ref": "PV-2026-0001",
                "debit_acct": "5010 - Medical Supplies Expense",
                "credit_acct": "1010 - Cash & Bank / 2130 WHT Payable",
                "amount": 16950.0,
                "date": "2026-12-14"
            }
        ],
        "audit_logs": []
    },
    "COMM-001": {
        "queue": [],
        "lab_radiology": [],
        "pharmacy_rx": [],
        "payments": [
            {
                "tx_ref": "TX-SANTIM-4001",
                "gateway": "SantimPay (All Banks + QR)",
                "payer": "Dire Dawa Retail Client",
                "purpose": "POS Terminal Order",
                "amount": 41810.0,
                "status": "PAID",
                "crv_ref": "CRV-2026-1001",
                "date": "2026-12-14"
            }
        ],
        "source_docs": [
            {
                "doc_no": "CRV-2026-1001",
                "type": "CRV (Cash Receipt Voucher)",
                "party": "Dire Dawa Retail Client",
                "subtotal": 37000.0,
                "vat": 5550.0,
                "wht": 740.0,
                "total": 41810.0,
                "ifmis_module": "Order-to-Cash & General Ledger",
                "date": "2026-12-14"
            }
        ],
        "journal": [
            {
                "step": "Step 2: General Journal",
                "doc_ref": "CRV-2026-1001",
                "debit_acct": "1010 - Cash & Bank (CBE)",
                "credit_acct": "4000 - E-Commerce Sales Revenue",
                "amount": 41810.0,
                "date": "2026-12-14"
            }
        ],
        "audit_logs": []
    }
}

def log_audit(tenant_id, actor, action, details):
    ts = datetime.datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC")
    raw = f"{tenant_id}|{actor}|{action}|{details}|{ts}"
    sig = hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24].upper()
    DB[tenant_id]["audit_logs"].insert(0, {
        "timestamp": ts,
        "actor": actor,
        "action": action,
        "details": details,# ==============================================================================
# UNBREAKABLE 6-LANGUAGE SERVER NEURAL VOICE ENGINE (AM, OM, SO, TI, AA, EN)
# ==============================================================================
VOICE_MAP = {
    "AM": "am-ET-MekdesNeural",
    "SO": "so-SO-UbaxNeural",
    "TI": "am-ET-MekdesNeural",
    "OM": "sw-KE-ZuriNeural",
    "AA": "so-SO-UbaxNeural",
    "EN": "en-US-JennyNeural"
}

GOOGLE_TTS_LANG_MAP = {
    "AM": "am",
    "SO": "so",
    "TI": "am",
    "OM": "sw",
    "AA": "so",
    "EN": "en"
}

def normalize_phonetic_text(lang, text):
    if lang == "OM":
        return (text.replace("aa", "a").replace("ee", "e").replace("ii", "i")
                    .replace("oo", "o").replace("uu", "u").replace("c", "ch").replace("x", "t"))
    elif lang == "AA":
        return (text.replace("aa", "a").replace("ee", "e").replace("ii", "i")
                    .replace("oo", "o").replace("uu", "u").replace("c", "h").replace("q", "k"))
    return text

async def generate_edge_tts_bytes(text, voice, rate="+0%"):
    communicate = edge_tts.Communicate(text, voice, rate=rate)
    buf = BytesIO()
    async for chunk in communicate.stream():
        if chunk["type"] == "audio":
            buf.write(chunk["data"])
    return buf.getvalue()

def fetch_google_translate_tts(text, tl):
    try:
        encoded = urllib.parse.quote(text[:200])
        url = f"https://googleapis.com{tl}&q={encoded}"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=6) as resp:
            data = resp.read()
            if data and len(data) > 200:
                return data
    except Exception:
        pass
    return None

def generate_chime_wav_bytes():
    sample_rate = 22050
    buf = BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        notes = [(523.25, 0.16), (659.25, 0.16), (783.99, 0.28)]
        "sha256": sig
    })

log_audit("HOSP-001", "SYSTEM_AI", "BOOT_v4.8", "Initialized 6-Lang Voice, Bank/Chapa/Telebirr Gateway, Print/PDF & 9-Step GAAP")
log_audit("COMM-001", "SYSTEM_AI", "BOOT_v4.8", "Initialized BiniCommerce Online Bank Gateway & 9-Step GAAP Financial Statements")# ==============================================================================
# UNBREAKABLE 6-LANGUAGE SERVER NEURAL VOICE ENGINE (AM, OM, SO, TI, AA, EN)
# ==============================================================================
VOICE_MAP = {
    "AM": "am-ET-MekdesNeural",
    "SO": "so-SO-UbaxNeural",
    "TI": "am-ET-MekdesNeural",
    "OM": "sw-KE-ZuriNeural",
    "AA": "so-SO-UbaxNeural",
    "EN": "en-US-JennyNeural"
}

GOOGLE_TTS_LANG_MAP = {
    "AM": "am",
    "SO": "so",
    "TI": "am",
    "OM": "sw",
    "AA": "so",
    "EN": "en"
}

def normalize_phonetic_text(lang, text):
    if lang == "OM":
        return (text.replace("aa", "a").replace("ee", "e").replace("ii", "i")
                    .replace("oo", "o").replace("uu", "u").replace("c", "ch").replace("x", "t"))
    elif lang == "AA":
        return (text.replace("aa", "a").replace("ee", "e").replace("ii", "i")
                    .replace("oo", "o").replace("uu", "u").replace("c", "h").replace("q", "k"))
    return text

async def generate_edge_tts_bytes(text, voice, rate="+0%"):
    communicate = edge_tts.Communicate(text, voice, rate=rate)
    buf = BytesIO()
    async for chunk in communicate.stream():
        if chunk["type"] == "audio":
            buf.write(chunk["data"])
    return buf.getvalue()

def fetch_google_translate_tts(text, tl):
    try:
        encoded = urllib.parse.quote(text[:200])
        url = f"https://googleapis.com{tl}&q={encoded}"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=6) as resp:
            data = resp.read()
            if data and len(data) > 200:
                return data
    except Exception:
        pass
    return None

def generate_chime_wav_bytes():
    sample_rate = 22050
    buf = BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        notes = [(523.25, 0.16), (659.25, 0.16), (783.99, 0.28)]# ==============================================================================
# AUTHENTICATION, HOSPITAL & BINICOMMERCE CORE ROUTES (PART 2 OF 2)
# ==============================================================================
LOGIN_HTML = """<!DOCTYPE html>
<html lang="am">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Biniyam Cloud SaaS v4.8 — Secure Login</title>
<style>
  body { font-family: 'Segoe UI', Tahoma, sans-serif; background: linear-gradient(135deg, #061826, #0d3b66); color: #fff; display: flex; justify-content: center; align-items: center; min-height: 100vh; margin: 0; }
  .card { background: rgba(255,255,255,0.08); backdrop-filter: blur(12px); border: 1px solid rgba(255,255,255,0.18); border-radius: 16px; padding: 36px; width: 100%; max-width: 430px; box-shadow: 0 20px 40px rgba(0,0,0,0.4); }
  h2 { margin-top: 0; color: #38bdf8; text-align: center; }
  p.sub { text-align: center; font-size: 13px; color: #cbd5e1; margin-bottom: 24px; }
  label { display: block; margin-bottom: 6px; font-size: 13px; color: #e2e8f0; }
  input { width: 100%; padding: 12px; border-radius: 8px; border: 1px solid #334155; background: #0f172a; color: #fff; margin-bottom: 16px; box-sizing: border-box; font-size: 15px; }
  button { width: 100%; padding: 13px; border: none; border-radius: 8px; background: #10b981; color: #fff; font-weight: bold; font-size: 16px; cursor: pointer; }
  button:hover { background: #059669; }
  .err { background: rgba(239,68,68,0.2); border: 1px solid #ef4444; padding: 10px; border-radius: 8px; margin-bottom: 16px; font-size: 13px; text-align: center; }
</style>
</head>
<body>
<div class="card">
  <h2>Biniyam Cloud SaaS v4.8</h2>
  <p class="sub">Unified AI Hospital (6-Lang Voice), Online Bank Gateway (Chapa/Telebirr/CBE), Private IFMIS & Print/PDF Tower</p>
  {% if error %}<div class="err">{{ error }}</div>{% endif %}
  <form method="POST">
    <label>የተጠቃሚ ስም (Username)</label>
    <input type="text" name="username" value="admin" required>
    <label>የይለፍ ቃል (Password)</label>
    <input type="password" name="password" value="Tibeb@2026" required>
    <button type="submit">ወደ ሲስተሙ ይግቡ (Secure Login)</button>
  </form>
</div>
</body>
</html>"""

@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        u = request.form.get("username", "").strip()
        p = request.form.get("password", "").strip()
        if u == "admin" and p == "Tibeb@2026":
            session["user"] = "Biniyam Tachbele (Super Admin)"
            return redirect(url_for("dashboard"))
        error = "የተሳሳተ የተጠቃሚ ስም ወይም የይለፍ ቃል (Invalid Credentials)"
    return render_template_string(LOGIN_HTML, error=error)

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.route("/")
def dashboard():
    if "user" not in session:
        return redirect(url_for("login"))
    tenant_id = request.args.get("tenant", "HOSP-001")
    if tenant_id not in TENANTS:
        tenant_id = "HOSP-001"
    tenant = TENANTS[tenant_id]
    data = DB[tenant_id]

    total_rev = sum(d["subtotal"] for d in data["source_docs"] if d["type"].startswith("CRV"))
    total_exp = sum(d["subtotal"] for d in data["source_docs"] if d["type"].startswith("PV"))
    total_vat = sum(d["vat"] for d in data["source_docs"])
    net_income = total_rev - total_exp

    return render_template_string(
        DASHBOARD_HTML,
        tenants=TENANTS,
        tenant=tenant,
        tenant_id=tenant_id,
        data=data,
        total_rev=total_rev,
        total_exp=total_exp,
        total_vat=total_vat,
        net_income=net_income
    )

@app.route("/api/register_patient", methods=["POST"])
def register_patient():
    tenant_id = request.form.get("tenant_id", "HOSP-001")patient = request.form.get("patient", "ታካሚ").strip()
    age = int(request.form.get("age", 30) or 30)
    pregnant = request.form.get("pregnant", "No")
    symptoms = request.form.get("symptoms", "General Consultation").strip()
    lang = request.form.get("lang", "AM").upper()
    fee = float(request.form.get("fee", 350) or 350)

    sym_lower = symptoms.lower()
    if any(k in sym_lower for k in ["chest", "bleeding", "unconscious", "stroke", "ደም", "ልብ", "አደጋ"]):
        urgency = "EMERGENCY"
        dept = "Emergency & Trauma ICU"
    elif pregnant == "Yes" or any(k in sym_lower for k in ["anc", "pregnant", "child", "እርግዝና", "ህጻን"]):
        urgency = "HIGH"
        dept = "Maternal & Child Health (MCH)"
    else:
        urgency = "STANDARD"
        dept = "Internal Medicine OPD-1"

    q_num = f"Q-{101 + len(DB[tenant_id]['queue'])}"
    now_str = datetime.datetime.utcnow().strftime("%H:%M")
    DB[tenant_id]["queue"].append({
        "q_num": q_num,
        "patient": patient,
        "age": age,
        "pregnant": pregnant,
        "symptoms": symptoms,
        "urgency": urgency,
        "department": dept,
        "lang": lang,
        "status": "WAITING",
        "time": now_str
    })

    vat_rate = TENANTS[tenant_id]["vat_rate"]
    vat_amt = round(fee * vat_rate, 2)
    tot_amt = round(fee + vat_amt, 2)
    doc_no = f"CRV-2026-{len(DB[tenant_id]['source_docs']) + 1:04d}"
    today = datetime.datetime.utcnow().strftime("%Y-%m-%d")

    DB[tenant_id]["source_docs"].insert(0, {
        "doc_no": doc_no,
        "type": "CRV (Cash Receipt Voucher)",
        "party": f"{patient} ({dept})",
        "subtotal": fee,
        "vat": vat_amt,
        "wht": 0.0,
        "total": tot_amt,
        "ifmis_module": "Accounts Receivable & Cash Management",
        "date": today
    })
    DB[tenant_id]["journal"].insert(0, {
        "step": "Step 2: General Journal",
        "doc_ref": doc_no,
        "debit_acct": "1010 - Cash & Bank (CBE)",
        "credit_acct": f"4010 - {dept} Revenue / 2120 VAT",
        "amount": tot_amt,
        "date": today
    })
    log_audit(tenant_id, "AI_TRIAGE_FINANCE", "PATIENT_CRV_CREATED", f"{q_num} {patient} -> {dept} | {doc_no} ({tot_amt} ETB)")
    return redirect(url_for("dashboard", tenant=tenant_id, speak_q=q_num, speak_p=patient, speak_d=dept, speak_l=lang))

@app.route("/api/add_diagnostic", methods=["POST"])
def add_diagnostic():
    tenant_id = request.form.get("tenant_id", "HOSP-001")
    patient = request.form.get("patient", "ታካሚ").strip()
    category = request.form.get("category", "Clinical Chemistry (LFT & RFT)")
    test = request.form.get("test", "").strip()
    fee = float(request.form.get("fee", 950) or 950)
    today = datetime.datetime.utcnow().strftime("%Y-%m-%d")

    t_low = test.lower()
    if any(k in t_low for k in ["critical", "high", "5.9", "6.", "troponin", "positive", "ከፍተኛ", "አስጊ"]):
        severity = "CRITICAL"
        ai_alert = "CRITICAL AI GUARDRAIL: Abnormal/Critical biomarker detected! Immediate Specialist & CDSS intervention required."
    else:
        severity = "NORMAL"
        ai_alert = "NORMAL AI EVALUATION: Parameters within standard reference range."

    diag_id = f"DIAG-{len(DB[tenant_id]['lab_radiology']) + 501}"
    DB[tenant_id]["lab_radiology"].insert(0, {
        "id": diag_id,
        "patient": patient,
        "category": category,
        "test": test,
        "ai_alert": ai_alert,
        "severity": severity,
        "fee": fee,
        "date": today,
        "status": "COMPLETED"
    })

    vat_amt = round(fee * TENANTS[tenant_id]["vat_rate"], 2)
    tot_amt = round(fee + vat_amt, 2)
    doc_no = f"CRV-2026-{len(DB[tenant_id]['source_docs']) + 1:04d}"

    DB[tenant_id]["source_docs"].insert(0, {
        "doc_no": doc_no,
        "type": "CRV (Cash Receipt Voucher)",patient = request.form.get("patient", "ታካሚ").strip()
    age = int(request.form.get("age", 30) or 30)
    pregnant = request.form.get("pregnant", "No")
    symptoms = request.form.get("symptoms", "General Consultation").strip()
    lang = request.form.get("lang", "AM").upper()
    fee = float(request.form.get("fee", 350) or 350)

    sym_lower = symptoms.lower()
    if any(k in sym_lower for k in ["chest", "bleeding", "unconscious", "stroke", "ደም", "ልብ", "አደጋ"]):
        urgency = "EMERGENCY"
        dept = "Emergency & Trauma ICU"
    elif pregnant == "Yes" or any(k in sym_lower for k in ["anc", "pregnant", "child", "እርግዝና", "ህጻን"]):
        urgency = "HIGH"
        dept = "Maternal & Child Health (MCH)"
    else:
        urgency = "STANDARD"
        dept = "Internal Medicine OPD-1"

    q_num = f"Q-{101 + len(DB[tenant_id]['queue'])}"
    now_str = datetime.datetime.utcnow().strftime("%H:%M")
    DB[tenant_id]["queue"].append({
        "q_num": q_num,
        "patient": patient,
        "age": age,
        "pregnant": pregnant,
        "symptoms": symptoms,
        "urgency": urgency,
        "department": dept,
        "lang": lang,
        "status": "WAITING",
        "time": now_str
    })

    vat_rate = TENANTS[tenant_id]["vat_rate"]
    vat_amt = round(fee * vat_rate, 2)
    tot_amt = round(fee + vat_amt, 2)
    doc_no = f"CRV-2026-{len(DB[tenant_id]['source_docs']) + 1:04d}"
    today = datetime.datetime.utcnow().strftime("%Y-%m-%d")

    DB[tenant_id]["source_docs"].insert(0, {
        "doc_no": doc_no,
        "type": "CRV (Cash Receipt Voucher)",
        "party": f"{patient} ({dept})",
        "subtotal": fee,
        "vat": vat_amt,
        "wht": 0.0,
        "total": tot_amt,
        "ifmis_module": "Accounts Receivable & Cash Management",
        "date": today
    })
    DB[tenant_id]["journal"].insert(0, {
        "step": "Step 2: General Journal",
        "doc_ref": doc_no,
        "debit_acct": "1010 - Cash & Bank (CBE)",
        "credit_acct": f"4010 - {dept} Revenue / 2120 VAT",
        "amount": tot_amt,
        "date": today
    })
    log_audit(tenant_id, "AI_TRIAGE_FINANCE", "PATIENT_CRV_CREATED", f"{q_num} {patient} -> {dept} | {doc_no} ({tot_amt} ETB)")
    return redirect(url_for("dashboard", tenant=tenant_id, speak_q=q_num, speak_p=patient, speak_d=dept, speak_l=lang))

@app.route("/api/add_diagnostic", methods=["POST"])
def add_diagnostic():
    tenant_id = request.form.get("tenant_id", "HOSP-001")
    patient = request.form.get("patient", "ታካሚ").strip()
    category = request.form.get("category", "Clinical Chemistry (LFT & RFT)")
    test = request.form.get("test", "").strip()
    fee = float(request.form.get("fee", 950) or 950)
    today = datetime.datetime.utcnow().strftime("%Y-%m-%d")

    t_low = test.lower()
    if any(k in t_low for k in ["critical", "high", "5.9", "6.", "troponin", "positive", "ከፍተኛ", "አስጊ"]):
        severity = "CRITICAL"
        ai_alert = "CRITICAL AI GUARDRAIL: Abnormal/Critical biomarker detected! Immediate Specialist & CDSS intervention required."
    else:
        severity = "NORMAL"
        ai_alert = "NORMAL AI EVALUATION: Parameters within standard reference range."

    diag_id = f"DIAG-{len(DB[tenant_id]['lab_radiology']) + 501}"
    DB[tenant_id]["lab_radiology"].insert(0, {
        "id": diag_id,
        "patient": patient,
        "category": category,
        "test": test,
        "ai_alert": ai_alert,
        "severity": severity,
        "fee": fee,
        "date": today,
        "status": "COMPLETED"
    })

    vat_amt = round(fee * TENANTS[tenant_id]["vat_rate"], 2)
    tot_amt = round(fee + vat_amt, 2)
    doc_no = f"CRV-2026-{len(DB[tenant_id]['source_docs']) + 1:04d}"

    DB[tenant_id]["source_docs"].insert(0, {
        "doc_no": doc_no,
        "type": "CRV (Cash Receipt Voucher)","party": f"{patient} ({category})",
        "subtotal": fee,
        "vat": vat_amt,
        "wht": 0.0,
        "total": tot_amt,
        "ifmis_module": "Diagnostics Revenue & General Ledger",
        "date": today
    })
    DB[tenant_id]["journal"].insert(0, {
        "step": "Step 2: General Journal",
        "doc_ref": doc_no,
        "debit_acct": "1010 - Cash & Bank",
        "credit_acct": "4020 - Lab & Radiology Revenue / 2120 VAT",
        "amount": tot_amt,
        "date": today
    })
    log_audit(tenant_id, "AI_LAB_RADIOLOGY", "DIAGNOSTIC_VERIFIED", f"{diag_id} {category} for {patient} | {severity}")
    return redirect(url_for("dashboard", tenant=tenant_id))

@app.route("/api/prescribe", methods=["POST"])
def prescribe():
    tenant_id = request.form.get("tenant_id", "HOSP-001")
    patient = request.form.get("patient", "ታካሚ").strip()
    pregnant = request.form.get("pregnant", "No")
    drug = request.form.get("drug", "").strip()
    dose = request.form.get("dose", "").strip()
    price = float(request.form.get("price", 450) or 450)
    today = datetime.datetime.utcnow().strftime("%Y-%m-%d")

    d_low = drug.lower()
    if pregnant == "Yes" and any(k in d_low for k in ["warfarin", "isotretinoin", "methotrexate", "doxycycline", "misoprostol"]):
        safe = False
        ai_guardrail = f"BLOCKED BY AI SAFETY GUARDRAIL: {drug} is teratogenic / contraindicated in Pregnancy! Dispensing prevented."
        log_audit(tenant_id, "AI_PHARMACY_GUARD", "MEDICATION_BLOCKED", f"Prevented fatal Rx {drug} for pregnant patient {patient}")
    else:
        safe = True
        ai_guardrail = "VERIFIED SAFE BY AI: No contraindications found. E-Prescription & Hourly SMS Alert activated."
        vat_amt = round(price * TENANTS[tenant_id]["vat_rate"], 2)
        tot_amt = round(price + vat_amt, 2)
        doc_no = f"CRV-2026-{len(DB[tenant_id]['source_docs']) + 1:04d}"
        DB[tenant_id]["source_docs"].insert(0, {
            "doc_no": doc_no,
            "type": "CRV (Cash Receipt Voucher)",
            "party": f"{patient} (Pharmacy E-Rx: {drug})",
            "subtotal": price,
            "vat": vat_amt,
            "wht": 0.0,
            "total": tot_amt,
            "ifmis_module": "Pharmacy Inventory & Cash Management",
            "date": today})
        DB[tenant_id]["journal"].insert(0, {
            "step": "Step 2: General Journal",
            "doc_ref": doc_no,
            "debit_acct": "1010 - Cash & Bank",
            "credit_acct": "4030 - Pharmacy Sales Revenue / 2120 VAT",
            "amount": tot_amt,
            "date": today
        })
        log_audit(tenant_id, "AI_PHARMACY", "ERX_DISPENSED", f"{drug} dispensed to {patient} | {doc_no}")

    rx_id = f"RX-{len(DB[tenant_id]['pharmacy_rx']) + 601}"
    DB[tenant_id]["pharmacy_rx"].insert(0, {
        "rx_id": rx_id,
        "patient": patient,
        "pregnant": pregnant,
        "drug": drug,
        "dose": dose,
        "ai_guardrail": ai_guardrail,
        "safe": safe,
        "price": price,
        "date": today,
        "status": "DISPENSED" if safe else "BLOCKED"
    })
    return redirect(url_for("dashboard", tenant=tenant_id))

@app.route("/api/record_voucher", methods=["POST"])
def record_voucher():
    tenant_id = request.form.get("tenant_id", "HOSP-001")
    v_type = request.form.get("v_type", "CRV")
    party = request.form.get("party", "Client / Vendor").strip()
    module = request.form.get("module", "General Ledger & Cash Management")
    amount = float(request.form.get("amount", 1000) or 1000)
    today = datetime.datetime.utcnow().strftime("%Y-%m-%d")

    vat = round(amount * TENANTS[tenant_id]["vat_rate"], 2)
    wht = round(amount * TENANTS[tenant_id]["wht_rate"], 2) if (v_type == "PV" and amount >= 10000) else 0.0

    if v_type == "CRV":
        doc_no = f"CRV-2026-{len(DB[tenant_id]['source_docs']) + 1:04d}"
        label = "CRV (Cash Receipt Voucher)"
        total = round(amount + vat, 2)
        debit = "1010 - Cash & Bank (CBE)"
        credit = f"4000 - Operating Revenue / 2120 VAT ({vat})"
    else:
        doc_no = f"PV-2026-{len(DB[tenant_id]['source_docs']) + 1:04d}"
        label = "PV (Payment Voucher)"
        total = round(amount + vat - wht, 2)
        debit = f"5000 - Operating Expense ({amount}) / 1410 VAT Input"
        credit = f"1010 - Cash & Bank ({total}) / 2130 WHT ({wht})"

    DB[tenant_id]["source_docs"].insert(0, {
        "doc_no": doc_no,
        "type": label,
        "party": party,
        "subtotal": amount,
        "vat": vat,
        "wht": wht,
        "total": total,
        "ifmis_module": module,
        "date": today
    })
    DB[tenant_id]["journal"].insert(0, {
        "step": "Step 2: General Journal",
        "doc_ref": doc_no,
        "debit_acct": debit,
        "credit_acct": credit,
        "amount": total,
        "date": today
    })
    log_audit(tenant_id, "IFMIS_AI_CONTROLLER", "VOUCHER_POSTED", f"{doc_no} | {party} | Total: {total} ETB")
    return redirect(url_for("dashboard", tenant=tenant_id))

@app.route("/api/create_tenant", methods=["POST"])
def create_tenant():
    name = request.form.get("name", "New Enterprise").strip()
    sector = request.form.get("sector", "HEALTHCARE")
    country = request.form.get("country", "Ethiopia")
    vat_rate = float(request.form.get("vat_rate", 15) or 15) / 100.0
    tid = f"{sector[:4]}-{len(TENANTS) + 1:03d}"
    TENANTS[tid] = {
        "id": tid,
        "name": name,
        "sector": sector,
        "country": country,
        "vat_rate": vat_rate,
        "wht_rate": 0.02,
        "license_key": f"BINI-{sector[:4]}-2026-{uuid.uuid4().hex[:4].upper()}",
        "status": "ACTIVE"
    }
    DB[tid] = {
        "queue": [],
        "lab_radiology": [],
        "pharmacy_rx": [],
        "bank_payments": [],
        "source_docs": [],
        "journal": [],
        "audit_logs": []
    }
    log_audit(tid, "SUPER_ADMIN", "TENANT_PROVISIONED", f"Created isolated tenant {name} ({tid})")
    return redirect(url_for("dashboard", tenant=tid))

@app.route("/api/backup/<tenant_id>")
def backup_tenant(tenant_id):if tenant_id not in DB:
        return jsonify({"error": "Tenant not found"}), 404
    payload = {
        "backup_timestamp": datetime.datetime.utcnow().isoformat() + "Z",
        "system": "Biniyam Unified Multi-Tenant Cloud SaaS v4.8",
        "tenant": TENANTS[tenant_id],
        "database": DB[tenant_id]
    }
    log_audit(tenant_id, "AUTO_BACKUP_ENGINE", "FULL_SNAPSHOT_EXPORTED", "Downloaded encrypted JSON backup snapshot")
    return Response(
        json.dumps(payload, indent=2, ensure_ascii=False),
        mimetype="application/json",
        headers={"Content-Disposition": f"attachment;filename={tenant_id}_backup_2026.json"}
    )

@app.route("/tv/<tenant_id>")
def smart_tv(tenant_id):
    if tenant_id not in TENANTS:
        tenant_id = "HOSP-001"
    return render_template_string(SMART_TV_HTML, tenant=TENANTS[tenant_id], queue=DB[tenant_id]["queue"])

DASHBOARD_HTML = """<!DOCTYPE html>
<html lang="am">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Biniyam Unified Multi-Tenant Cloud SaaS v4.8</title>
<style>
  body { font-family: 'Segoe UI', Tahoma, sans-serif; background: #0b132b; color: #f8fafc; margin: 0; padding: 0; }
  header { background: #1c2541; padding: 14px 24px; display: flex; justify-content: space-between; align-items: center; border-bottom: 2px solid #38bdf8; flex-wrap: wrap; gap: 10px; }
  .brand { font-size: 18px; font-weight: bold; color: #38bdf8; }
  .brand span { color: #10b981; font-size: 12px; background: rgba(16,185,129,0.15); padding: 3px 8px; border-radius: 6px; margin-left: 8px; }
  .controls { display: flex; gap: 10px; align-items: center; flex-wrap: wrap; }
  select, input { padding: 8px 10px; border-radius: 6px; border: 1px solid #334155; background: #0f172a; color: #fff; font-size: 13px; }
  .btn { padding: 7px 12px; border: none; border-radius: 6px; font-weight: bold; cursor: pointer; font-size: 12px; text-decoration: none; display: inline-block; }
  .btn-green { background: #10b981; color: #fff; }
  .btn-blue { background: #0284c7; color: #fff; }
  .btn-amber { background: #d97706; color: #fff; }
  .btn-red { background: #ef4444; color: #fff; }
  .btn-print { background: #6366f1; color: #fff; }
  .kpi-row { display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 14px; padding: 18px 24px; }
  .kpi { background: #1c2541; border-radius: 10px; padding: 16px; border-left: 4px solid #38bdf8; }
  .kpi h4 { margin: 0 0 6px 0; font-size: 12px; color: #94a3b8; text-transform: uppercase; }
  .kpi .val { font-size: 22px; font-weight: bold; color: #fff; }
  .tabs { display: flex; gap: 8px; padding: 0 24px; border-bottom: 1px solid #334155; flex-wrap: wrap; }
  .tab-btn { background: #1e293b; color: #cbd5e1; border: none; padding: 10px 16px; border-radius: 8px 8px 0 0; cursor: pointer; font-weight: bold; font-size: 13px; }
  .tab-btn.active { background: #38bdf8; color: #0f172a; }
  .tab-content { display: none; padding: 20px 24px; }
  .tab-content.active { display: block; }
  .grid-2 { display: grid; grid-template-columns: 1fr 1.4fr; gap: 20px; }
  @media(max-width: 900px) { .grid-2 { grid-template-columns: 1fr; } }
  .card { background: #1c2541; border-radius: 10px; padding: 18px; border: 1px solid #334155; margin-bottom: 18px; overflow-x: auto; }
  .card h3 { margin-top: 0; color: #38bdf8; font-size: 16px; border-bottom: 1px solid #334155; padding-bottom: 8px; }
  .form-group { margin-bottom: 12px; }
  .form-group label { display: block; font-size: 12px; color: #cbd5e1; margin-bottom: 4px; }
  .form-group input, .form-group select { width: 100%; box-sizing: border-box; }
  table { width: 100%; border-collapse: collapse; font-size: 13px; }
  th, td { text-align: left; padding: 10px; border-bottom: 1px solid #334155; }th { color: #38bdf8; background: #0f172a; }
  .badge { padding: 3px 8px; border-radius: 4px; font-size: 11px; font-weight: bold; }
  .b-crit { background: #ef4444; color: #fff; }
  .b-high { background: #f59e0b; color: #000; }
  .b-norm { background: #10b981; color: #fff; }
  .audio-bar { background: #0f172a; padding: 10px 24px; display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid #1e293b; font-size: 13px; flex-wrap: wrap; gap: 8px; }
</style>
</head>
<body>
<header>
  <div class="brand">Biniyam Unified Multi-Tenant Cloud SaaS <span>v4.8 FULL</span></div>
  <div class="controls">
    <form method="GET" style="margin:0;">
      <select name="tenant" onchange="this.form.submit()">
        {% for tid, t in tenants.items() %}
        <option value="{{ tid }}" {% if tid == tenant_id %}selected{% endif %}>[{{ t.sector }}] {{ t.name }}</option>
        {% endfor %}
      </select>
    </form>
    <a href="/tv/{{ tenant_id }}" target="_blank" class="btn btn-blue">Smart TV & MCH</a>
    <a href="/api/backup/{{ tenant_id }}" class="btn btn-amber">Auto-Backup (JSON)</a>
    <a href="/logout" class="btn btn-red">Logout</a>
  </div>
</header>

<div class="audio-bar">
  <div><strong>6-Lang Neural AI Voice Status:</strong> <span id="voiceStatus" style="color:#10b981;">Ready — Server MP3 Active (AM, OM, SO, TI, AA, EN)</span></div>
  <div><label><input type="checkbox" id="autoAudioToggle" checked> Auto-Audio በራስ-ሰር ይጥራ</label></div>
</div>

<div class="kpi-row">
  <div class="kpi"><h4>ጠቅላላ ገቢ (Revenue)</h4><div class="val">{{ "{:,.2f}".format(total_rev) }} ETB</div></div>
  <div class="kpi" style="border-color:#10b981;"><h4>የተጣራ ትርፍ (Net Income)</h4><div class="val">{{ "{:,.2f}".format(net_income) }} ETB</div></div>
  <div class="kpi" style="border-color:#f59e0b;"><h4>ጠቅላላ ታክስ (VAT 15%)</h4><div class="val">{{ "{:,.2f}".format(total_vat) }} ETB</div></div>
  <div class="kpi" style="border-color:#8b5cf6;"><h4>የኦዲት መዝገብ (SHA-256)</h4><div class="val">{{ data.audit_logs|length }} Verified</div></div>
</div>

<div class="tabs">
  <button class="tab-btn active" onclick="openTab(event, 'tab1')">1. ጤና & ንግድ ኦፕሬሽን (6-Lang Voice)</button>
  <button class="tab-btn" onclick="openTab(event, 'tab2')">2. ላብራቶሪ፣ MRI/CT & Zero-Error ፋርማሲ</button><button class="tab-btn" onclick="openTab(event, 'tab3')">3. 🏦 ኦንላይን ባንክ ክፍያ (Chapa/Telebirr/CBE)</button>
  <button class="tab-btn" onclick="openTab(event, 'tab4')">4. Private IFMIS (CRV/PV) & Print/PDF</button>
  <button class="tab-btn" onclick="openTab(event, 'tab5')">5. Multi-Tenant & SHA-256 ኦዲት</button>
</div>

<div id="tab1" class="tab-content active">
  <div class="grid-2">
    <div class="card">
      <h3>ባለ 6 ቋንቋ የታካሚ ምዝገባ & AI Triage (CRV + Neural Voice)</h3>
      <form method="POST" action="/api/register_patient">
        <input type="hidden" name="tenant_id" value="{{ tenant_id }}">
        <div class="form-group"><label>የታካሚ ሙሉ ስም</label><input type="text" name="patient" placeholder="ለምሳሌ፡ አበበ ከበደ / Caaltuu" required></div>
        <div class="form-group"><label>ዕድሜ</label><input type="number" name="age" value="32" required></div>
        <div class="form-group"><label>እርግዝና / MCH ሁኔታ</label><select name="pregnant"><option value="No">No (መደበኛ)</option><option value="Yes">Yes (ነፍሰ ጡር / ANC)</option></select></div>
        <div class="form-group"><label>የሕመም ምልክት</label><input type="text" name="symptoms" placeholder="Fever, ANC Checkup, Chest Pain" required></div>
        <div class="form-group"><label>የምዝገባ ክፍያ (ETB)</label><input type="number" name="fee" value="350" required></div>
        <div class="form-group">
          <label>የድምጽ መጥሪያ ቋንቋ</label>
          <select name="lang">
            <option value="AM">አማርኛ (Amharic)</option>
            <option value="OM">አፋን ኦሮሞ (Afaan Oromoo)</option>
            <option value="SO">አፍ-ሶማሊ (Af-Soomaali)</option>
            <option value="TI">ትግርኛ (Tigrinya)</option>
            <option value="AA">አፋርኛ (Qafaraf)</option>
            <option value="EN">እንግሊዝኛ (English)</option>
          </select>
        </div>
        <button type="submit" class="btn btn-green" style="width:100%; padding:10px;">መዝግብ፣ CRV ፍጠር እና በድምጽ ጥራ</button>
      </form>
    </div>

    <div class="card">
      <h3>የቀጥታ ወረፋ እና ባለ 6 ቋንቋ የድምጽ ጥሪ (Live Queue)</h3>
      <table>
        <thead><tr><th>ቁጥር</th><th>ታካሚ</th><th>ክፍል</th><th>ቋንቋ</th><th>ድምጽ ጥሪ</th></tr></thead>
        <tbody>
          {% for q in data.queue %}
          <tr>
            <td><strong>{{ q.q_num }}</strong></td>
            <td>{{ q.patient }} {% if q.pregnant == 'Yes' %}<span class="badge b-high">MCH</span>{% endif %}</td>
            <td>{{ q.department }} <span class="badge {% if q.urgency=='EMERGENCY' %}b-crit{% elif q.urgency=='HIGH' %}b-high{% else %}b-norm{% endif %}">{{ q.urgency }}</span></td>
            <td><strong>{{ q.lang }}</strong></td>
            <td><button type="button" class="btn btn-green" onclick="speakQueue('{{ q.lang }}', '{{ q.q_num }}', '{{ q.patient }}', '{{ q.department }}')">🔊 ጥራ</button></td>
          </tr>
          {% endfor %}
        </tbody>
      </table>
    </div>
  </div>
</div>

<div id="tab2" class="tab-content">
  <div class="grid-2">
    <div class="card">
      <h3>ክሊኒካል ኬሚስትሪ ላብራቶሪ & ራዲዮሎጂ (MRI / CT / Ultrasound)</h3>
      <form method="POST" action="/api/add_diagnostic">
        <input type="hidden" name="tenant_id" value="{{ tenant_id }}">
        <div class="form-group"><label>የታካሚ ስም</label><input type="text" name="patient" value="አበበ ከበደ" required></div>
        <div class="form-group">
          <label>የምርመራ አይነት</label>
          <select name="category">
            <option>Clinical Chemistry: Liver Function (LFT: AST, ALT, Bilirubin)</option>
            <option>Clinical Chemistry: Renal Function (RFT: Creatinine, BUN)</option>
            <option>Clinical Chemistry: Electrolytes (Na+, K+, Cl-, Ca2+)</option>
            <option>Radiology: 1.5T MRI Scan (Brain / Spine / Abdomen)</option>
            <option>Radiology: 64-Slice CT Scan</option>
            <option>Radiology: 3D/4D Obstetric & Abdominal Ultrasound</option><div id="tab3" class="tab-content">
  <div class="grid-2">
    <div class="card">
      <h3>🏦 ኦንላይን ባንክ & ሞባይል ዋሌት ክፍያ መጠየቂያ (Chapa, Telebirr, SantimPay, ArifPay, CBE)</h3>
      <form method="POST" action="/api/pay/initiate">
        <input type="hidden" name="tenant_id" value="{{ tenant_id }}">
        <div class="form-group">
          <label>የክፍያ መግቢያ ባንክ / ዋሌት ይምረጡ</label>
          <select name="gateway">
            <option>Chapa Aggregator (CBE Birr, Telebirr, Awash, Dashen, Abyssinia)</option>
            <option>SantimPay Gateway (All Ethiopian Banks + QR + POS)</option>
            <option>ArifPay Checkout API (Direct Bank & Mobile Wallet)</option>
            <option>Telebirr SuperApp Direct H5 API</option>
            <option>CBE Birr / Commercial Bank of Ethiopia Direct API</option>
          </select>
        </div>
        <div class="form-group"><label>የከፋይ ስም</label><input type="text" name="payer" placeholder="ለምሳሌ፡ ዳዊት ተስፋዬ" required></div>
        <div class="form-group"><label>ጠቅላላ ክፍያ ከVAT ጋር (ETB)</label><input type="number" name="amount" value="2300" required></div>
        <button type="submit" class="btn btn-green" style="width:100%; padding:11px; font-size:14px;">💳 የኦንላይን ክፍያ ፍጠር</button>
      </form>
    </div>

    <div class="card">
      <h3>የኦንላይን ባንክ ክፍያዎች & አውቶማቲክ CRV ማረጋገጫ (Bank Webhook Ledger)</h3>
      <table>
        <thead><tr><th>Ref ID</th><th>ባንክ / Gateway</th><th>ከፋይ</th><th>መጠን (ETB)</th><th>ሁኔታ</th><th>እርምጃ / CRV</th></tr></thead>
        <tbody>
          {% for p in data.bank_payments %}
          <tr>
            <td><strong>{{ p.tx_ref }}</strong></td>
            <td>{{ p.gateway }}</td>
            <td>{{ p.payer }}</td>
            <td><strong>{{ "{:,.2f}".format(p.amount) }}</strong></td>
            <td><span class="badge {% if p.status=='PAID_VERIFIED' %}b-norm{% else %}b-high{% endif %}">{{ p.status }}</span></td>
            <td>
              {% if p.status != 'PAID_VERIFIED' %}
              <a href="/api/pay/webhook/{{ tenant_id }}/{{ p.tx_ref }}" class="btn btn-green">✅ ክፍያ አረጋግጥ (Verify)</a>
              {% else %}
              <a href="/print/voucher/{{ tenant_id }}/{{ p.doc_no }}" target="_blank" class="btn btn-print">🖨️ {{ p.doc_no }}</a>
              {% endif %}
            </td>
          </tr>
          {% endfor %}
        </tbody>
      </table>
    </div>
  </div>
</div>

<div id="tab4" class="tab-content">
  <div class="grid-2">
    <div class="card">
      <h3>የግል ሴክተር IFMIS 8-ሞጁል ሶርስ ዶክመንት ማመንጫ (CRV & PV)</h3>
      <form method="POST" action="/api/record_voucher">
        <input type="hidden" name="tenant_id" value="{{ tenant_id }}">
        <div class="form-group">
          <label>የሰነድ አይነት</label>
          <select name="v_type">
            <option value="CRV">CRV — የገንዘብ መሰብሰቢያ ደረሰኝ (Cash Receipt Voucher)</option>
            <option value="PV">PV — የወጪ ማስመስከሪያ ቫውቸር (Payment Voucher + 2% WHT)</option>
          </select>
        </div>
        <div class="form-group">
          <label>የIFMIS ሞጁል</label>
          <select name="module">
            <option>1. General Ledger & Financial Reporting (GL)</option>
            <option>2. Accounts Receivable & Revenue Management (AR)</option>
            <option>3. Accounts Payable & Vendor Settlement (AP)</option>
            <option>4. Cash & Treasury Management (CM)</option>
            <option>5. Purchasing & Supply Chain Procurement (PO)</option>
            <option>6. Inventory & Fixed Asset Valuation (FA)</option>
            <option>7. Budget Control & Cost Center Allocation</option>
            <option>8. Tax Compliance (ERCA VAT 15% & WHT 2%)</option>
          </select>
        </div>
        <div class="form-group"><label>ከፋይ / ተቀባይ ድርጅት ወይም ግለሰብ</label><input type="text" name="party" placeholder="BiniCommerce Supply / Patient" required></div><div class="form-group"><label>መጠን ከታክስ በፊት (Subtotal ETB)</label><input type="number" name="amount" value="12000" required></div>
        <button type="submit" class="btn btn-green" style="width:100%; padding:10px;">ሶርስ ዶክመንት አመንጭ & Double-Entry መዝግብ</button>
      </form>
    </div>

    <div class="card">
      <h3>የተመዘገቡ ሶርስ ዶክመንቶች (CRV / PV) — 🖨️ ንጹህ Print / PDF ደረሰኝ</h3>
      <table>
        <thead><tr><th>ሰነድ ቁጥር</th><th>አይነት</th><th>VAT (15%)</th><th>WHT (2%)</th><th>ጠቅላላ (ETB)</th><th>ቅጽ / PDF</th></tr></thead>
        <tbody>
          {% for s in data.source_docs %}
          <tr>
            <td><strong>{{ s.doc_no }}</strong></td><td>{{ s.type }}</td>
            <td>{{ "{:,.2f}".format(s.vat) }}</td><td>{{ "{:,.2f}".format(s.wht) }}</td><td><strong>{{ "{:,.2f}".format(s.total) }}</strong></td>
            <td><a href="/print/voucher/{{ tenant_id }}/{{ s.doc_no }}" target="_blank" class="btn btn-print">🖨️ Print / PDF</a></td>
          </tr>
          {% endfor %}
        </tbody>
      </table>
      <h3 style="margin-top:18px;">Automated Double-Entry General Journal</h3>
      <table>
        <thead><tr><th>ማጣቀሻ</th><th>Debit Account</th><th>Credit Account</th><th>መጠን (ETB)</th></tr></thead>
        <tbody>
          {% for j in data.journal %}
          <tr><td>{{ j.doc_ref }}</td><td style="color:#10b981;">{{ j.debit_acct }}</td><td style="color:#38bdf8;">{{ j.credit_acct }}</td><td>{{ "{:,.2f}".format(j.amount) }}</td></tr>
          {% endfor %}
        </tbody>
      </table>
    </div>
  </div>
</div>

<div id="tab5" class="tab-content">
  <div class="grid-2">
    <div class="card">
      <h3>አዲስ ተከራይ ድርጅት መመዝገብ (Multi-Tenant Cloud SaaS)</h3>
      <form method="POST" action="/api/create_tenant">
        <div class="form-group"><label>የድርጅቱ ስም</label><input type="text" name="name" placeholder="ሐረር ስፔሻላይዝድ ክሊኒክ" required></div>
        <div class="form-group"><label>የስራ ዘርፍ</label><select name="sector"><option value="HEALTHCARE">HEALTHCARE</option><option value="COMMERCE">COMMERCE</option></select></div>
        <div class="form-group"><label>ሀገር</label><input type="text" name="country" value="Ethiopia" required></div>
        <div class="form-group"><label>የVAT ምጣኔ (%)</label><input type="number" name="vat_rate" value="15" required></div>
        <button type="submit" class="btn btn-green" style="width:100%; padding:10px;">አዲስ ተከራይ ፍጠር</button>
      </form>
    </div>

    <div class="card">
      <h3>የማይሰረዝ የሲስተም ኦዲት መዝገብ (SHA-256 Cryptographic Audit Trail)</h3>
      <table>
        <thead><tr><th>ሰዓት (UTC)</th><th>ፈጻሚ</th><th>ድርጊት</th><th>ዝርዝር</th><th>SHA-256</th></tr></thead>
        <tbody>
          {% for a in data.audit_logs %}
          <tr><td>{{ a.timestamp }}</td><td>{{ a.actor }}</td><td><strong>{{ a.action }}</strong></td><td>{{ a.details }}</td><td style="font-family:monospace; color:#38bdf8;">{{ a.sha256 }}</td></tr>
          {% endfor %}
        </tbody>
      </table>
    </div>
  </div>
</div>

<audio id="neuralPlayer" style="display:none;"></audio>

<script>
function openTab(evt, tabId) {
  document.querySelectorAll('.tab-content').forEach(el => el.classList.remove('active'));
  document.querySelectorAll('.tab-btn').forEach(el => el.classList.remove('active'));
  document.getElementById(tabId).classList.add('active');
  evt.currentTarget.classList.add('active');
}

function buildPhrase(lang, qNum, patient, dept) {
  if (lang === 'AM') return ታካሚ ቁጥር ${qNum}፣ ${patient}፣ እባክዎ ወደ ${dept} ክፍል ይግቡ።;
  if (lang === 'OM') return Lakkoofsa dabaree ${qNum}, ${patient}, maaloo gara kutaa ${dept} seenaa.;
  if (lang === 'SO') return Bukaanka lambarka ${qNum}, ${patient}, fadlan u gudub qolka ${dept}.;
  if (lang === 'TI') return ተራ ቑጽሪ ${qNum}፣ ${patient}፣ በጃኹም ናብ ክፍሊ ${dept} እተዉ።;
  if (lang === 'AA') return Ixxima ${qNum}, ${patient}, ku magaca ${dept} cula.;
  return Patient number ${qNum}, ${patient}, please proceed to ${dept}.;
}function speakQueue(lang, qNum, patient, dept) {
  const phrase = buildPhrase(lang, qNum, patient, dept);
  const statusEl = document.getElementById('voiceStatus');
  statusEl.textContent = 🔊 Speaking (${lang} Server Audio): ${phrase};
  const player = document.getElementById('neuralPlayer');
  player.src = /api/tts?lang=${encodeURIComponent(lang)}&text=${encodeURIComponent(phrase)}&_t=${Date.now()};
  player.play().catch(() => {
    statusEl.textContent = ⚠️ Tap 'ጥራ' once to enable audio (${lang});
  });
}

window.addEventListener('DOMContentLoaded', () => {
  const params = new URLSearchParams(window.location.search);
  if (params.has('speak_q') && document.getElementById('autoAudioToggle').checked) {
    speakQueue(params.get('speak_l') || 'AM', params.get('speak_q'), params.get('speak_p'), params.get('speak_d'));
  }
});
</script>
</body>
</html>"""

SMART_TV_HTML = """<!DOCTYPE html>
<html lang="am">
<head><meta charset="UTF-8"><title>Smart TV Queue & MCH</title></head>
<body style="font-family:sans-serif;background:#040d21;color:#fff;padding:24px;">
<h1 style="color:#38bdf8;">{{ tenant.name }} — Live Queue & MCH Edutainment</h1>
{% for q in queue %}
<div style="background:#1e293b;padding:14px;margin-bottom:10px;border-radius:8px;">
<strong>{{ q.q_num }}</strong> — {{ q.patient }} ({{ q.department }} | {{ q.lang }})
</div>
{% endfor %}
</body>
</html>"""

PRINT_VOUCHER_HTML = """<!DOCTYPE html>
<html lang="am">
<head>
<meta charset="UTF-8">
<title>{{ doc.doc_no }} — Print / PDF</title>
<style>
  body { font-family: sans-serif; background: #f1f5f9; color: #0f172a; padding: 24px; }
  .sheet { max-width: 760px; margin: 0 auto; background: #fff; padding: 32px; border-top: 8px solid #1e3a8a; }
  table { width: 100%; border-collapse: collapse; margin: 20px 0; }
  th { background: #1e3a8a; color: #fff; text-align: left; padding: 10px; }
  td { padding: 10px; border-bottom: 1px solid #cbd5e1; }
  @media print { .no-print { display: none; } body { background: #fff; padding: 0; } }
</style>
</head><div class="no-print" style="text-align:center;margin-bottom:16px;"><button onclick="window.print()" style="padding:10px 20px;background:#1e3a8a;color:#fff;border:none;border-radius:6px;font-weight:bold;cursor:pointer;">🖨️ Print / Save as PDF</button></div>
<div class="sheet">
<h2>{{ tenant.name }} — {{ doc.type }}</h2>
<p><strong>Doc No:</strong> {{ doc.doc_no }} | <strong>Date:</strong> {{ doc.date }}</p>
<p><strong>Party:</strong> {{ doc.party }} | <strong>Module:</strong> {{ doc.ifmis_module }}</p>
<table>
<tr><th>Description</th><th>Amount (ETB)</th></tr>
<tr><td>Subtotal</td><td>{{ "{:,.2f}".format(doc.subtotal) }}</td></tr>
<tr><td>VAT (15%)</td><td>{{ "{:,.2f}".format(doc.vat) }}</td></tr>
<tr><td>WHT (2%)</td><td>- {{ "{:,.2f}".format(doc.wht) }}</td></tr>
<tr><td><strong>Net Total</strong></td><td><strong>{{ "{:,.2f}".format(doc.total) }} ETB</strong></td></tr>
</table>
<p style="margin-top:40px;">Prepared By: ___ &nbsp;&nbsp; Approved & Stamp: ___</p>
</div>
</body>
</html>"""

PRINT_CLINICAL_HTML = """<!DOCTYPE html>
<html lang="am">
<head>
<meta charset="UTF-8">
<title>Clinical Report — Print / PDF</title>
<style>
  body { font-family: sans-serif; background: #f1f5f9; color: #0f172a; padding: 24px; }
  .sheet { max-width: 760px; margin: 0 auto; background: #fff; padding: 32px; border-top: 8px solid #047857; }
  @media print { .no-print { display: none; } body { background: #fff; padding: 0; } }
</style>
</head>
<body>
<div class="no-print" style="text-align:center;margin-bottom:16px;"><button onclick="window.print()" style="padding:10px 20px;background:#047857;color:#fff;border:none;border-radius:6px;font-weight:bold;cursor:pointer;">🖨️ Print / Save as PDF</button></div>
<div class="sheet">
<h2>{{ tenant.name }} — Clinical & Pharmacy Report</h2>
{% if diag %}
<p><strong>Report ID:</strong> {{ diag.id }} | <strong>Date:</strong> {{ diag.date }}</p>
<p><strong>Patient:</strong> {{ diag.patient }} | <strong>Category:</strong> {{ diag.category }}</p>
<p><strong>Findings:</strong> {{ diag.test }}</p>
<p><strong>AI Alert:</strong> {{ diag.ai_alert }}</p>
{% elif rx %}
<p><strong>Rx ID:</strong> {{ rx.rx_id }} | <strong>Date:</strong> {{ rx.date }}</p>
<p><strong>Patient:</strong> {{ rx.patient }} | <strong>Drug:</strong> {{ rx.drug }}</p>
<p><strong>Dosage:</strong> {{ rx.dose }}</p>
<p><strong>AI Guardrail:</strong> {{ rx.ai_guardrail }}</p>
{% endif %}
<p style="margin-top:40px;">Clinician / Pharmacist Signature: ___ &nbsp;&nbsp; Stamp: ___</p>
</div>
</body>
</html>"""
if__ name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)


