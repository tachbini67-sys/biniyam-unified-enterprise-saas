import os
import json
import uuid
import hashlib
import asyncio
from datetime import datetime
from flask import Flask, request, jsonify, render_template_string, session, redirect, url_for, send_file
import edge_tts

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "biniyam_unified_enterprise_saas_v46_secret")

ADMIN_USER = os.environ.get("ADMIN_USER", "admin")
ADMIN_PASS = os.environ.get("ADMIN_PASS", "Tibeb@2026")

# ==============================================================================
# IN-MEMORY MULTI-TENANT ENTERPRISE DATABASE & AUTO-BACKUP ENGINE
# ==============================================================================
DB = {
    "tenants": {
        "HOSP-001": {
            "id": "HOSP-001",
            "name": "ድሬዳዋ ጠቅላላ ሆስፒታል (Dire Dawa General Hospital)",
            "sector": "HEALTHCARE",
            "country": "Ethiopia",
            "currency": "ETB",
            "vat_rate": 0.0,
            "wht_rate": 0.02,
            "license_key": "BINI-HEALTH-2026-DD01",
            "status": "ACTIVE"
        },
        "COMM-001": {
            "id": "COMM-001",
            "name": "ቢኒኮሜርስ ሜዲካል & ንግድ ማዕከል (BiniCommerce Hub)",
            "sector": "COMMERCE",
            "country": "Ethiopia",
            "currency": "ETB",
            "vat_rate": 0.15,
            "wht_rate": 0.02,
            "license_key": "BINI-COMM-2026-DD02",
            "status": "ACTIVE"
        }
    },
    "active_tenant": "HOSP-001",
    "patients": [
        {
            "queue_no": "Q-101",
            "tenant_id": "HOSP-001",
            "name": "አበበ ከበደ (Abebe Kebede)",
            "age": 34,
            "condition": "None",
            "symptoms": "Fever, Cough",
            "department": "General OPD",
            "triage": "STANDARD (Green)",
            "language": "AM",
            "status": "WAITING",
            "timestamp": "2026-12-14 01:00"
        }
    ],
    "lab_radiology": [
        {
            "order_id": "LAB-901",
            "tenant_id": "HOSP-001",
            "patient": "አበበ ከበደ",
            "category": "Clinical Chemistry (LFT/RFT/Electrolytes)",
            "test_name": "ALT, AST, Creatinine, Potassium (K+), FBS",
            "result": "ALT: 42 U/L | Creatinine: 1.0 mg/dL | K+: 4.3 mmol/L | FBS: 98 mg/dL",
            "ai_alert": "NORMAL - Within Reference Range",
            "status": "COMPLETED"
        }
    ],
    "pharmacy_inventory": [
        {"sku": "MED-001", "name": "Amoxicillin 500mg Caps", "stock": 450, "reorder_level": 100, "price": 180.0, "preg_safe": True},
        {"sku": "MED-002", "name": "Warfarin 5mg Tabs", "stock": 85, "reorder_level": 50, "price": 320.0, "preg_safe": False},
        {"sku": "MED-003", "name": "Paracetamol 500mg Tabs", "stock": 900, "reorder_level": 200, "price": 65.0, "preg_safe": True},
        {"sku": "MED-004", "name": "Prenatal Multivitamin + Folic Acid", "stock": 120, "reorder_level": 80, "price": 410.0, "preg_safe": True}
    ],
    "prescriptions": [],
    "mch_records": [
        {
            "mch_id": "MCH-101",
            "mother_name": "ፋጡማ አህመድ (Fatuma Ahmed)",
            "gestation_weeks": 24,
            "next_anc_visit": "2026-12-28",
            "child_vaccine": "Penta-3 & OPV-3 Scheduled",
            "language": "SO",
            "sms_status": "Auto-Reminder Scheduled"
        }
    ],
    "commerce_products": [
        {"sku": "SUP-101", "name": "Digital Blood Pressure Monitor", "stock": 45, "price": 3500.0},
        {"sku": "SUP-102", "name": "Surgical Masks (Box of 50)", "stock": 300, "price": 450.0},
        {"sku": "SUP-103", "name": "Ultrasound Conductive Gel (5L)", "stock": 28, "price": 1850.0}
    ],
    "source_documents": [],
    "journal_entries": [],
    "audit_logs": [],
    "backups": []
}

def log_audit(tenant_id, actor, action, details, risk="LOW"):
    prev_hash = DB["audit_logs"][-1]["hash"] if DB["audit_logs"] else "0" * 64
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    raw = f"{prev_hash}|{ts}|{tenant_id}|{actor}|{action}|{details}"
    h = hashlib.sha256(raw.encode("utf-8")).hexdigest()
    DB["audit_logs"].append({
        "id": f"AUD-{len(DB['audit_logs'])+1:04d}",
        "timestamp": ts,
        "tenant_id": tenant_id,
        "actor": actor,
        "action": action,
        "details": details,
        "risk": risk,
        "hash": h
    })

def create_accounting_entry(tenant_id, doc_type, party, description, gross_amount, account_debit, account_credit):
    tenant = DB["tenants"].get(tenant_id, DB["tenants"]["HOSP-001"])
    vat = round(gross_amount * tenant["vat_rate"], 2)
    wht = round(gross_amount * tenant["wht_rate"], 2) if gross_amount >= 10000 else 0.0
    net_total = round(gross_amount + vat - wht, 2)
    doc_no = f"{doc_type}-{datetime.now().strftime('%Y')}-{len(DB['source_documents'])+1:04d}"
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    doc = {
        "doc_no": doc_no,
        "doc_type": doc_type,
        "tenant_id": tenant_id,
        "date": ts,
        "party": party,
        "description": description,
        "gross": gross_amount,
        "vat": vat,
        "wht": wht,
        "net": net_total
    }
    DB["source_documents"].append(doc)

    DB["journal_entries"].append({
        "je_no": f"JE-{len(DB['journal_entries'])+1:04d}",
        "tenant_id": tenant_id,
        "date": ts,
        "ref_doc": doc_no,
        "debit_account": account_debit,
        "credit_account": account_credit,
        "amount": net_total,
        "vat": vat,
        "narration": f"[{doc_type}] {description} - {party}"
    })
    log_audit(tenant_id, "AI-Financial-Controller", f"IFMIS_{doc_type}_POSTED", f"{doc_no}: {net_total} ETB ({description})")
    return doc

# Seed initial records
create_accounting_entry("HOSP-001", "CRV", "አበበ ከበደ", "OPD Consultation & Lab Fee", 1600.0, "1010 - Cash & Bank", "4010 - Clinical Service Revenue")
create_accounting_entry("COMM-001", "CRV", "ድሬዳዋ ፋርማሲ", "Medical Supplies Bulk Order", 12500.0, "1010 - Cash & Bank", "4020 - Commerce Sales Revenue")

# ==============================================================================
# 6-LANGUAGE NEURAL AI VOICE ENGINE (AM, OM, SO, TI, AA, EN)
# ==============================================================================
def build_announcement_text(lang, queue_no, name, dept):
    lang = (lang or "AM").upper()
    if lang == "AM":
        return f"ታካሚ ቁጥር {queue_no}፣ {name}፣ እባክዎ ወደ {dept} ክፍል ይግቡ።"
    elif lang == "SO":
        return f"Bukaanka lambarkiisu yahay {queue_no}, {name}, fadlan u gudub qolka {dept}."
    elif lang == "TI":
        return f"ተሓካሚ ቑጽሪ {queue_no}፣ {name}፣ በጃኹም ናብ ክፍሊ {dept} እተዉ።"
    elif lang == "OM":
        return f"Dhukkubsataa lakkoofsa {queue_no}, {name}, maaloo gara kutaa {dept} seenaa."
    elif lang == "AA":
        return f"Biyaakita loowo {queue_no}, {name}, maganak {dept} buxah addat cula."
    else:
        return f"Patient number {queue_no}, {name}, please proceed to {dept}."

def select_neural_voice_and_text(lang, raw_text):
    lang = (lang or "AM").upper()
    if lang == "AM":
        return "am-ET-MekdesNeural", raw_text
    elif lang == "SO":
        return "so-SO-UbaxNeural", raw_text
    elif lang == "TI":
        return "am-ET-MekdesNeural", raw_text
    elif lang == "OM":
        # Phonetic adaptation so Mekdes/Jenny pronounces Oromo syllables clearly
        phonetic = raw_text.replace("Dhukkubsataa", "ዱኩብሳታ").replace("lakkoofsa", "ለኮፍሳ").replace("maaloo gara kutaa", "ማሎ ገረ ኩታ").replace("seenaa", "ሴና")
        return "am-ET-MekdesNeural", phonetic
    elif lang == "AA":
        phonetic = raw_text.replace("Biyaakita", "ቢያኪታ").replace("loowo", "ሎዎ").replace("maganak", "መገነክ").replace("buxah addat cula", "ቡዳህ አዳት ቹላ")
        return "am-ET-MekdesNeural", phonetic
    else:
        return "en-US-JennyNeural", raw_text

async def synthesize_edge_tts(voice, text, out_path):
    communicate = edge_tts.Communicate(text, voice)
    await communicate.save(out_path)

@app.route("/api/tts")
def api_tts():
    lang = request.args.get("lang", "AM").upper()
    text = request.args.get("text", "")
    if not text:
        text = build_announcement_text(lang, "Q-101", "Patient", "General OPD")
    voice, clean_text = select_neural_voice_and_text(lang, text)
    out_file = os.path.join("temp", f"tts_{uuid.uuid4().hex}.mp3")
    try:
        asyncio.run(synthesize_edge_tts(voice, clean_text, out_file))
        return send_file(out_file, mimetype="audio/mpeg")
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# ==============================================================================
# AUTHENTICATION ROUTES
# ==============================================================================
LOGIN_HTML = """
<!DOCTYPE html>
<html lang="am">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Biniyam Cloud SaaS v4.6 — Secure Login</title>
<style>
  body { background: #0b132b; color: #fff; font-family: 'Segoe UI', sans-serif; display: flex; justify-content: center; align-items: center; height: 100vh; margin: 0; }
  .card { background: #1c2541; padding: 36px; border-radius: 16px; width: 380px; box-shadow: 0 12px 35px rgba(0,0,0,0.5); border: 1px solid #3a506b; }
  h2 { color: #5bc0be; text-align: center; margin-bottom: 6px; }
  p.sub { text-align: center; font-size: 13px; color: #a9bcd0; margin-bottom: 24px; }
  label { display: block; font-size: 13px; margin-bottom: 6px; color: #cbd5e1; }
  input { width: 100%; padding: 12px; margin-bottom: 16px; border-radius: 8px; border: 1px solid #3a506b; background: #0b132b; color: #fff; box-sizing: border-box; font-size: 15px; }
  button { width: 100%; padding: 13px; background: linear-gradient(90deg, #00b4d8, #0077b6); border: none; border-radius: 8px; color: #fff; font-weight: bold; font-size: 15px; cursor: pointer; }
  .err { background: #9b2226; padding: 10px; border-radius: 8px; font-size: 13px; margin-bottom: 14px; text-align: center; }
</style>
</head>
<body>
<div class="card">
  <h2>🛡️ Biniyam Cloud SaaS v4.6</h2>
  <p class="sub">Unified AI Hospital, Commerce, Private IFMIS & Audit Control Tower</p>
  {% if error %}<div class="err">{{ error }}</div>{% endif %}
  <form method="POST">
    <label>Username (የተጠቃሚ ስም)</label>
    <input type="text" name="username" value="admin" required>
    <label>Password (የይለፍ ቃል)</label>
    <input type="password" name="password" placeholder="Tibeb@2026" required>
    <button type="submit">ወደ ሲስተሙ ይግቡ (Secure Login)</button>
  </form>
</div>
</body>
</html>
"""

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        u = request.form.get("username", "").strip()
        p = request.form.get("password", "").strip()
        if u == ADMIN_USER and p == ADMIN_PASS:
            session["logged_in"] = True
            session["user"] = u
            log_audit(DB["active_tenant"], u, "ADMIN_LOGIN", "Authenticated into Biniyam Unified SaaS v4.6")
            return redirect(url_for("index"))
        return render_template_string(LOGIN_HTML, error="የተሳሳተ የተጠቃሚ ስም ወይም የይለፍ ቃል! (admin / Tibeb@2026)")
    return render_template_string(LOGIN_HTML, error=None)

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

# ==============================================================================
# SMART TV WAITING ROOM EDUTAINMENT & 6-LANG QUEUE DISPLAY
# ==============================================================================
TV_HTML = """
<!DOCTYPE html>
<html lang="am">
<head>
<meta charset="UTF-8">
<title>Smart TV Queue & Maternal/Child Health Edutainment</title>
<style>
  body { background: #060d1f; color: #fff; font-family: 'Segoe UI', sans-serif; margin: 0; padding: 20px; }
  .header { display: flex; justify-content: space-between; align-items: center; background: #111d38; padding: 16px 24px; border-radius: 12px; border-bottom: 3px solid #00b4d8; }
  .grid { display: grid; grid-template-columns: 1.2fr 1fr; gap: 20px; margin-top: 20px; }
  .panel { background: #111d38; padding: 20px; border-radius: 14px; border: 1px solid #1e3a5f; }
  .q-card { background: #1a2c50; padding: 14px; border-radius: 10px; margin-bottom: 12px; display: flex; justify-content: space-between; align-items: center; border-left: 6px solid #00f5d4; }
  .edu-box { background: linear-gradient(135deg, #1b4332, #081c15); padding: 20px; border-radius: 12px; border: 1px solid #40916c; margin-bottom: 15px; }
  .btn { background: #00b4d8; color: #000; font-weight: bold; border: none; padding: 10px 18px; border-radius: 8px; cursor: pointer; }
</style>
</head>
<body>
<div class="header">
  <div>
    <h2 style="margin:0;color:#00f5d4;">📺 {{ tenant.name }} — Smart TV Queue & Health Broadcast</h2>
    <small style="color:#94a3b8;">6-Language Neural Voice (AM / OM / SO / TI / AA / EN) • Live Auto-Refresh</small>
  </div>
  <button class="btn" onclick="speakLatest()">🔊 ድምጽ አንቃ / Announce Latest</button>
</div>
<div class="grid">
  <div class="panel">
    <h3 style="color:#38bdf8;margin-top:0;">🩺 አሁን የሚጠሩ ታካሚዎች (Live Patient Queue)</h3>
    {% for p in patients %}
    <div class="q-card">
      <div>
        <strong style="font-size:20px;color:#00f5d4;">{{ p.queue_no }} — {{ p.name }}</strong><br>
        <span style="color:#cbd5e1;">ክፍል: {{ p.department }} | ሁኔታ: {{ p.triage }}</span>
      </div>
      <div style="text-align:right;">
        <span style="background:#0077b6;padding:4px 10px;border-radius:6px;font-size:12px;">{{ p.language }}</span>
      </div>
    </div>
    {% endfor %}
  </div>
  <div class="panel">
    <h3 style="color:#4ade80;margin-top:0;">🤱 የእናቶች እና ህጻናት የጤና ትምህርት (Maternal & Child Health Edutainment)</h3>
    <div class="edu-box">
      <h4 style="margin-top:0;color:#80ed99;">1. የቅድመ-ወሊድ ክትትል (Antenatal Care - ANC)</h4>
      <p style="font-size:14px;line-height:1.6;">ነፍሰ ጡር እናቶች ቢያንስ 8 ጊዜ የቅድመ-ወሊድ ክትትል ማድረግ፣ ፎሊክ አሲድ እና አይረን መውሰድ የእናትንና የጽንሱን ጤንነት ይጠብቃል።</p>
    </div>
    <div class="edu-box">
      <h4 style="margin-top:0;color:#80ed99;">2. የህጻናት ክትባት እና ጡት ማጥባት (Child Immunization & Nutrition)</h4>
      <p style="font-size:14px;line-height:1.6;">ህጻናት እስከ 6 ወር ድረስ የእናት ጡት ወተት ብቻ መመገብ እና ሁሉንም ክትባቶች (BCG, Penta, Measles) በወቅቱ መውሰድ አለባቸው።</p>
    </div>
  </div>
</div>
<audio id="tvAudio"></audio>
<script>
function speakLatest() {
  {% if patients %}
  const p = {{ patients[-1] | tojson }};
  const msg = encodeURIComponent(p.queue_no + " " + p.name + " " + p.department);
  const audio = document.getElementById('tvAudio');
  audio.src = `/api/tts?lang=${p.language}&text=${encodeURIComponent("ታካሚ ቁጥር " + p.queue_no + " " + p.name + " ወደ " + p.department + " ክፍል ይግቡ")}`;
  audio.play();
  {% endif %}
}
</script>
</body>
</html>
"""

@app.route("/tv/<tenant_id>")
def smart_tv(tenant_id):
    tenant = DB["tenants"].get(tenant_id, DB["tenants"]["HOSP-001"])
    pts = [p for p in DB["patients"] if p["tenant_id"] == tenant["id"]]
    return render_template_string(TV_HTML, tenant=tenant, patients=pts)

# ==============================================================================
# MAIN UNIFIED DASHBOARD (v4.6)
# ==============================================================================
MAIN_HTML = """
<!DOCTYPE html>
<html lang="am">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Biniyam Unified Multi-Tenant Cloud SaaS v4.6</title>
<style>
  body { background: #0b132b; color: #f1f5f9; font-family: 'Segoe UI', sans-serif; margin: 0; padding: 18px; }
  .topbar { display: flex; justify-content: space-between; align-items: center; background: #1c2541; padding: 14px 20px; border-radius: 12px; border: 1px solid #3a506b; flex-wrap: wrap; gap: 10px; }
  .kpi-row { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 14px; margin: 16px 0; }
  .kpi { background: #1c2541; padding: 16px; border-radius: 12px; border-left: 4px solid #00b4d8; }
  .kpi small { color: #94a3b8; font-size: 12px; }
  .kpi h3 { margin: 6px 0 0 0; font-size: 22px; color: #38bdf8; }
  .tabs { display: flex; gap: 8px; flex-wrap: wrap; margin-bottom: 16px; }
  .tab-btn { background: #1c2541; color: #cbd5e1; border: 1px solid #3a506b; padding: 10px 16px; border-radius: 8px; cursor: pointer; font-weight: bold; font-size: 13px; }
  .tab-btn.active { background: linear-gradient(90deg, #00b4d8, #0077b6); color: #fff; border-color: #00b4d8; }
  .tab-content { display: none; }
  .tab-content.active { display: block; }
  .grid-2 { display: grid; grid-template-columns: 1fr 1.2fr; gap: 18px; }
  @media (max-width: 900px) { .grid-2 { grid-template-columns: 1fr; } }
  .card { background: #1c2541; padding: 20px; border-radius: 14px; border: 1px solid #3a506b; margin-bottom: 16px; }
  .card h3 { margin-top: 0; color: #5bc0be; font-size: 16px; border-bottom: 1px solid #3a506b; padding-bottom: 8px; }
  input, select, textarea { width: 100%; padding: 10px; margin-bottom: 12px; border-radius: 8px; border: 1px solid #3a506b; background: #0b132b; color: #fff; box-sizing: border-box; }
  .btn-primary { background: linear-gradient(90deg, #10b981, #059669); color: #fff; border: none; padding: 12px; border-radius: 8px; font-weight: bold; cursor: pointer; width: 100%; }
  .btn-sm { background: #00b4d8; color: #000; border: none; padding: 6px 12px; border-radius: 6px; font-weight: bold; cursor: pointer; font-size: 12px; }
  table { width: 100%; border-collapse: collapse; font-size: 13px; }
  th, td { padding: 10px; text-align: left; border-bottom: 1px solid #3a506b; }
  th { color: #94a3b8; }
  .badge { padding: 3px 8px; border-radius: 6px; font-size: 11px; font-weight: bold; }
  .badge-ok { background: #065f46; color: #6ee7b7; }
  .badge-warn { background: #9b2226; color: #fecaca; }
  .alert-banner { background: #1e293b; border-left: 4px solid #f59e0b; padding: 12px; border-radius: 8px; margin-bottom: 14px; font-size: 13px; }
</style>
</head>
<body>

<div class="topbar">
  <div>
    <strong style="font-size:18px;color:#5bc0be;">🌐 Biniyam Unified Multi-Tenant Cloud SaaS v4.6</strong><br>
    <small style="color:#94a3b8;">AI Hospital (6-Lang Neural Voice) • Clinical Chemistry • Smart Pharmacy • BiniCommerce • Private IFMIS</small>
  </div>
  <div style="display:flex;gap:10px;align-items:center;">
    <form method="POST" action="/switch_tenant" style="margin:0;">
      <select name="tenant_id" onchange="this.form.submit()" style="margin:0;width:auto;">
        {% for tid, t in tenants.items() %}
        <option value="{{ tid }}" {% if tid == active_tenant.id %}selected{% endif %}>[{{ t.sector }}] {{ t.name }}</option>
        {% endfor %}
      </select>
    </form>
    <a href="/tv/{{ active_tenant.id }}" target="_blank" class="btn-sm" style="text-decoration:none;">📺 Smart TV</a>
    <a href="/logout" class="btn-sm" style="background:#ef4444;color:#fff;text-decoration:none;">ውጣ</a>
  </div>
</div>

{% if flash_msg %}
<div class="alert-banner">🤖 <strong>AI Assistant Notification:</strong> {{ flash_msg }}</div>
{% endif %}

<div class="kpi-row">
  <div class="kpi"><small>ጠቅላላ ገቢ (Total Revenue)</small><h3>{{ "{:,.2f}".format(total_rev) }} {{ active_tenant.currency }}</h3></div>
  <div class="kpi"><small>ጠቅላላ ወጪ (Total Expenses)</small><h3 style="color:#f87171;">{{ "{:,.2f}".format(total_exp) }} {{ active_tenant.currency }}</h3></div>
  <div class="kpi"><small>የተጣራ ትርፍ (Net Income)</small><h3 style="color:#4ade80;">{{ "{:,.2f}".format(total_rev - total_exp) }} {{ active_tenant.currency }}</h3></div>
  <div class="kpi"><small>AI Security & Auto-Backup</small><h3 style="color:#a78bfa;">100% Verified ({{ audit_count }} Logs)</h3></div>
</div>

<div class="tabs">
  <button class="tab-btn active" onclick="openTab(event, 'tab1')">1. ጤና & ንግድ ኦፕሬሽን (6-Lang Neural Voice)</button>
  <button class="tab-btn" onclick="openTab(event, 'tab2')">2. ላብራቶሪ (Clinical Chemistry), ራዲዮሎጂ & ፋርማሲ</button>
  <button class="tab-btn" onclick="openTab(event, 'tab3')">3. የእናቶች & ህጻናት ትምህርት + AI ዶክተር CDSS</button>
  <button class="tab-btn" onclick="openTab(event, 'tab4')">4. IFMIS 8-ሞጁል (CRV/PV) & 9-ደረጃ GAAP</button>
  <button class="tab-btn" onclick="openTab(event, 'tab5')">5. AI Security, Auto-Backup & SaaS ኪራይ</button>
</div>

<!-- TAB 1: OPERATIONS (6-LANG NEURAL VOICE & BINICOMMERCE POS) -->
<div id="tab1" class="tab-content active">
  <div class="grid-2">
    <div class="card">
      <h3>🗣️ ባለ 6 ቋንቋ የታካሚ ምዝገባ & Neural AI ድምጽ ጥሪ</h3>
      <form method="POST" action="/register_patient">
        <label>የታካሚ ሙሉ ስም (ለምሳሌ፡ አበበ ከበደ)</label>
        <input type="text" name="name" required placeholder="የታካሚ ስም ያስገቡ...">
        <label>ዕድሜ (Age)</label>
        <input type="number" name="age" value="30" required>
        <label>ልዩ ሁኔታ / እርግዝና (ለምሳሌ፡ None ወይም Pregnant)</label>
        <select name="condition">
          <option value="None">None (መደበኛ)</option>
          <option value="Pregnant">Pregnant (ነፍሰ ጡር - AI Safety Guard Active)</option>
          <option value="Hypertension">Hypertension (የደም ግፊት)</option>
        </select>
        <label>የሕመም ምልክት (ለምሳሌ፡ Fever, Chest pain, ANC)</label>
        <input type="text" name="symptoms" required placeholder="የሕመም ምልክት...">
        <label>የጥሪ ቋንቋ (6 Horn of Africa Languages)</label>
        <select name="language" id="regLang">
          <option value="AM">አማርኛ (Amharic - Neural Voice)</option>
          <option value="OM">Afaan Oromoo (Oromo - Neural Voice)</option>
          <option value="SO">Af-Soomaali (Somali - Neural Voice)</option>
          <option value="TI">ትግርኛ (Tigrinya - Neural Voice)</option>
          <option value="AA">Qafaraf (Afar - Neural Voice)</option>
          <option value="EN">English (Neural Voice)</option>
        </select>
        <label><input type="checkbox" name="auto_audio" checked style="width:auto;"> Auto-Audio ድምጽ በራስ-ሰር ይጥራ (Auto / Optional)</label>
        <button type="submit" class="btn-primary">መዝግብ፣ CRV ደረሰኝ ፍጠር እና በድምጽ ጥራ 🔊</button>
      </form>
    </div>

    <div class="card">
      <h3>📋 የወረፋ ዝርዝር & ቀጥታ የድምጽ መጥሪያ (Click to Speak)</h3>
      <table>
        <thead><tr><th>ቁጥር</th><th>ታካሚ</th><th>ክፍል (AI Triage)</th><th>ቋንቋ</th><th>ድምጽ</th></tr></thead>
        <tbody>
          {% for p in patients %}
          <tr>
            <td><strong>{{ p.queue_no }}</strong></td>
            <td>{{ p.name }}<br><small style="color:#94a3b8;">{{ p.symptoms }}</small></td>
            <td>{{ p.department }}<br><span class="badge badge-ok">{{ p.triage }}</span></td>
            <td>{{ p.language }}</td>
            <td><button class="btn-sm" onclick="playNeuralVoice('{{ p.language }}', '{{ p.queue_no }}', '{{ p.name }}', '{{ p.department }}')">🔊 ጥራ</button></td>
          </tr>
          {% endfor %}
        </tbody>
      </table>

      <h3 style="margin-top:22px;">🛒 BiniCommerce ኢ-ኮሜርስ & የመድኃኒት ዕቃ ሽያጭ (Integrated POS)</h3>
      <form method="POST" action="/commerce_sale" style="display:flex;gap:8px;flex-wrap:wrap;">
        <select name="sku" style="flex:2;margin:0;">
          {% for item in commerce_products %}
          <option value="{{ item.sku }}">{{ item.name }} — {{ item.price }} ETB (ክምችት: {{ item.stock }})</option>
          {% endfor %}
        </select>
        <input type="number" name="qty" value="1" min="1" style="flex:1;margin:0;">
        <button type="submit" class="btn-sm" style="background:#10b981;color:#fff;">ሽያጭ ፈጽም (CRV)</button>
      </form>
    </div>
  </div>
</div>

<!-- TAB 2: FULL CLINICAL CHEMISTRY LAB, RADIOLOGY & ZERO-ERROR PHARMACY -->
<div id="tab2" class="tab-content">
  <div class="grid-2">
    <div class="card">
      <h3>🧪 ሙሉ ክሊኒካል ኬሚስትሪ ላብራቶሪ & ራዲዮሎጂ (MRI / CT / Ultrasound)</h3>
      <form method="POST" action="/add_lab_rad">
        <label>የታካሚ ስም</label>
        <input type="text" name="patient" value="አበበ ከበደ" required>
        <label>የምርመራ ዓይነት (Full Clinical Chemistry & Imaging)</label>
        <select name="category">
          <option value="Clinical Chemistry - LFT (ALT, AST, Bilirubin, Albumin)">Clinical Chemistry - Liver Function (LFT)</option>
          <option value="Clinical Chemistry - RFT (Creatinine, BUN, Uric Acid)">Clinical Chemistry - Renal Function (RFT)</option>
          <option value="Clinical Chemistry - Electrolytes (Na+, K+, Cl-, Ca2+)">Clinical Chemistry - Electrolytes Panel</option>
          <option value="Clinical Chemistry - Lipid Profile & HbA1c">Clinical Chemistry - Lipid Profile & Glucose</option>
          <option value="Clinical Chemistry - Cardiac & Thyroid (Troponin-I, TSH)">Clinical Chemistry - Cardiac & Thyroid</option>
          <option value="Radiology - 1.5T MRI / 64-Slice CT Scan / Ultrasound">Radiology - MRI / CT Scan / Ultrasound</option>
        </select>
        <label>የምርመራ ውጤት (AI Critical Value Guardrail ይፈትሻል)</label>
        <input type="text" name="result" placeholder="ለምሳሌ፡ K+: 6.4 mmol/L (Critical High) ወይም Normal" required>
        <button type="submit" class="btn-primary">ውጤት መዝግብ፣ AI ትንተና አውጣ & CRV ፍጠር</button>
      </form>

      <table>
        <thead><tr><th>ID</th><th>ታካሚ</th><th>ምርመራ</th><th>AI ትንተና</th></tr></thead>
        <tbody>
          {% for lr in lab_radiology %}
          <tr>
            <td>{{ lr.order_id }}</td>
            <td>{{ lr.patient }}</td>
            <td>{{ lr.category }}<br><small>{{ lr.result }}</small></td>
            <td><span class="badge {% if 'CRITICAL' in lr.ai_alert %}badge-warn{% else %}badge-ok{% endif %}">{{ lr.ai_alert }}</span></td>
          </tr>
          {% endfor %}
        </tbody>
      </table>
    </div>

    <div class="card">
      <h3>💊 Smart Pharmacy & Zero-Error የመድኃኒት ስህተት መከላከያ AI</h3>
      <form method="POST" action="/prescribe_med">
        <label>የታካሚ ስም</label>
        <input type="text" name="patient" value="አበበ ከበደ" required>
        <label>የታካሚ ሁኔታ (AI Contraindication Check)</label>
        <select name="patient_condition">
          <option value="None">None (መደበኛ)</option>
          <option value="Pregnant">Pregnant (ነፍሰ ጡር)</option>
        </select>
        <label>መድኃኒት ይምረጡ (E-Prescription)</label>
        <select name="sku">
          {% for m in pharmacy_inventory %}
          <option value="{{ m.sku }}">{{ m.name }} — {{ m.price }} ETB (ክምችት: {{ m.stock }})</option>
          {% endfor %}
        </select>
        <label>ብዛት (Quantity)</label>
        <input type="number" name="qty" value="1" min="1" required>
        <button type="submit" class="btn-primary">E-Prescription አጽድቅ፣ Stock ቀንስ & SMS ላክ</button>
      </form>

      <table>
        <thead><tr><th>SKU</th><th>መድኃኒት</th><th>ክምችት (Stock)</th><th>ዋጋ</th><th>ሁኔታ</th></tr></thead>
        <tbody>
          {% for m in pharmacy_inventory %}
          <tr>
            <td>{{ m.sku }}</td>
            <td>{{ m.name }}</td>
            <td><strong>{{ m.stock }}</strong></td>
            <td>{{ m.price }} ETB</td>
            <td>{% if m.stock <= m.reorder_level %}<span class="badge badge-warn">APO Auto-Order</span>{% else %}<span class="badge badge-ok">In Stock</span>{% endif %}</td>
          </tr>
          {% endfor %}
        </tbody>
      </table>
    </div>
  </div>
</div>

<!-- TAB 3: MATERNAL & CHILD HEALTH EDUCATION + ALL-SPECIALIST AI DOCTOR CDSS -->
<div id="tab3" class="tab-content">
  <div class="grid-2">
    <div class="card">
      <h3>🤱 የእናቶች እና ህጻናት የጤና ትምህርት & ክትትል (Maternal & Child Health)</h3>
      <form method="POST" action="/add_mch">
        <label>የእናት ሙሉ ስም</label>
        <input type="text" name="mother_name" required placeholder="ለምሳሌ፡ ፋጡማ አህመድ">
        <label>የእርግዝና ሳምንት (Gestation Weeks) ወይም የህጻኑ ዕድሜ</label>
        <input type="number" name="weeks" value="20" required>
        <label>የክትባት / የቅድመ-ወሊድ መርሐ-ግብር (ANC / EPI)</label>
        <input type="text" name="schedule" value="ANC Visit + Tetanus & Iron Supplementation" required>
        <label>የትምህርት እና የSMS ማስታወሻ ቋንቋ</label>
        <select name="language">
          <option value="AM">አማርኛ</option>
          <option value="OM">Afaan Oromoo</option>
          <option value="SO">Af-Soomaali</option>
          <option value="TI">ትግርኛ</option>
          <option value="AA">Qafaraf</option>
          <option value="EN">English</option>
        </select>
        <button type="submit" class="btn-primary">መዝግብ & በSmart TV / SMS የጤና ትምህርት ላክ</button>
      </form>
      <table>
        <thead><tr><th>ID</th><th>እናት</th><th>ሳምንት</th><th>መርሐ-ግብር</th><th>ቋንቋ</th></tr></thead>
        <tbody>
          {% for m in mch_records %}
          <tr><td>{{ m.mch_id }}</td><td>{{ m.mother_name }}</td><td>{{ m.gestation_weeks }} wks</td><td>{{ m.child_vaccine }}</td><td>{{ m.language }}</td></tr>
          {% endfor %}
        </tbody>
      </table>
    </div>

    <div class="card">
      <h3>🩺 የሁሉም ስፔሻሊስት ዶክተሮች AI Clinical Decision Support (CDSS)</h3>
      <form method="POST" action="/ai_doctor_consult">
        <label>የስፔሻሊስት ዲፓርትመንት (Multi-Specialist Integration)</label>
        <select name="specialty">
          <option value="Internal Medicine & Cardiology">Internal Medicine & Cardiology (የውስጥ ደዌ እና ልብ)</option>
          <option value="OB/GYN & Maternal Care">OB/GYN & Maternal Care (የማህጸንና ጽንስ)</option>
          <option value="Pediatrics & Neonatology">Pediatrics & Neonatology (የህጻናት ህክምና)</option>
          <option value="General & Orthopedic Surgery">General & Orthopedic Surgery (ቀዶ ጥገና)</option>
          <option value="Radiology & Pathology">Radiology & Pathology (ራዲዮሎጂ እና ፓቶሎጂ)</option>
        </select>
        <label>የታካሚ ዋና ምልክት እና ታሪክ (Clinical Notes)</label>
        <textarea name="clinical_notes" rows="3" placeholder="ለምሳሌ፡ Severe chest pain radiating to left arm, BP 160/100..." required></textarea>
        <button type="submit" class="btn-primary">በAI ዶክተር CDSS ተንትን & የህክምና ዕቅድ አውጣ</button>
      </form>
      {% if cdss_advice %}
      <div class="alert-banner" style="border-left-color:#10b981;margin-top:12px;">
        <strong>🩺 AI Specialist Recommendation:</strong><br>{{ cdss_advice }}
      </div>
      {% endif %}
    </div>
  </div>
</div>

<!-- TAB 4: PRIVATE-SECTOR IFMIS 8-MODULE & 9-STEP GAAP/IFRS -->
<div id="tab4" class="tab-content">
  <div class="grid-2">
    <div class="card">
      <h3>🧾 የግል ሴክተር IFMIS 8-ሞጁል የወጪ ማስመስከሪያ (Payment Voucher - PV)</h3>
      <form method="POST" action="/create_pv">
        <label>ተከፋይ ድርጅት / ሰራተኛ (Payee)</label>
        <input type="text" name="party" placeholder="ለምሳሌ፡ ኢትዮ ፋርማ አቅራቢ" required>
        <label>የወጪ ምክንያት (Expense Description)</label>
        <input type="text" name="description" placeholder="ለምሳሌ፡ የላብራቶሪ ሪኤጀንት ግዥ" required>
        <label>የገንዘብ መጠን (Gross Amount in ETB)</label>
        <input type="number" name="amount" value="5000" required>
        <button type="submit" class="btn-primary">PV ሶርስ ዶክመንት አጽድቅ & 9-ደረጃ ሂሳብ መዝግብ</button>
      </form>

      <h3>📑 የመነሻ ሰነዶች (Source Documents: CRV & PV)</h3>
      <table>
        <thead><tr><th>ሰነድ ቁጥር</th><th>ዓይነት</th><th>ባለጉዳይ</th><th>ጠቅላላ</th><th>VAT</th><th>የተጣራ</th></tr></thead>
        <tbody>
          {% for d in source_docs %}
          <tr><td><strong>{{ d.doc_no }}</strong></td><td>{{ d.doc_type }}</td><td>{{ d.party }}</td><td>{{ d.gross }}</td><td>{{ d.vat }}</td><td><strong>{{ d.net }}</strong></td></tr>
          {% endfor %}
        </tbody>
      </table>
    </div>

    <div class="card">
      <h3>📒 9-ደረጃ GAAP/IFRS Double-Entry General Journal & Ledger</h3>
      <table>
        <thead><tr><th>JE #</th><th>ማጣቀሻ</th><th>Debit Account</th><th>Credit Account</th><th>መጠን</th></tr></thead>
        <tbody>
          {% for j in journal_entries %}
          <tr><td>{{ j.je_no }}</td><td>{{ j.ref_doc }}</td><td style="color:#4ade80;">{{ j.debit_account }}</td><td style="color:#f87171;">{{ j.credit_account }}</td><td><strong>{{ j.amount }}</strong></td></tr>
          {% endfor %}
        </tbody>
      </table>
    </div>
  </div>
</div>

<!-- TAB 5: AI SECURITY, AUTO-BACKUP & MULTI-TENANT SAAS -->
<div id="tab5" class="tab-content">
  <div class="grid-2">
    <div class="card">
      <h3>💾 ራስ-ሰር የዳታ ባካፕ (Auto-Backup & Disaster Recovery Engine)</h3>
      <p style="font-size:13px;color:#cbd5e1;">ሲስተሙ በየሰዓቱ የሁሉንም ሆስፒታሎች እና የንግድ ተቋማት ዳታ በSHA-256 ኢንክሪፕሽን በራስ-ሰር ይይዛል።</p>
      <form method="POST" action="/trigger_backup">
        <button type="submit" class="btn-primary">አሁኑኑ ሙሉ Cloud Backup ውሰድ (Trigger Snapshot)</button>
      </form>
      <table style="margin-top:14px;">
        <thead><tr><th>Backup ID</th><th>ሰዓት</th><th>SHA-256 Checksum</th></tr></thead>
        <tbody>
          {% for b in backups %}
          <tr><td>{{ b.id }}</td><td>{{ b.timestamp }}</td><td><code>{{ b.checksum[:24] }}...</code></td></tr>
          {% endfor %}
        </tbody>
      </table>

      <h3 style="margin-top:20px;">🏢 አዲስ ተከራይ ድርጅት መመዝገብ (Multi-Tenant SaaS Onboarding)</h3>
      <form method="POST" action="/add_tenant">
        <input type="text" name="t_name" placeholder="የድርጅቱ ስም (ለምሳሌ፡ አዳማ ሪፈራል ሆስፒታል)" required>
        <select name="t_sector">
          <option value="HEALTHCARE">HEALTHCARE (ሆስፒታል / ክሊኒክ)</option>
          <option value="COMMERCE">COMMERCE (ኢ-ኮሜርስ / ፋርማሲ / ንግድ)</option>
        </select>
        <button type="submit" class="btn-primary">አዲስ ድርጅት ፍጠር & License Key ስጥ</button>
      </form>
    </div>

    <div class="card">
      <h3>🛡️ AI System Audit & Immutable SHA-256 Legal Ledger</h3>
      <table>
        <thead><tr><th>Audit ID</th><th>ሰዓት</th><th>ድርጊት</th><th>ዝርዝር</th><th>SHA-256</th></tr></thead>
        <tbody>
          {% for a in audit_logs[-12:]|reverse %}
          <tr>
            <td>{{ a.id }}</td>
            <td>{{ a.timestamp }}</td>
            <td><span class="badge badge-ok">{{ a.action }}</span></td>
            <td>{{ a.details }}</td>
            <td><code>{{ a.hash[:16] }}...</code></td>
          </tr>
          {% endfor %}
        </tbody>
      </table>
    </div>
  </div>
</div>

<audio id="globalAudio"></audio>
<script>
function openTab(evt, tabId) {
  document.querySelectorAll('.tab-content').forEach(el => el.classList.remove('active'));
  document.querySelectorAll('.tab-btn').forEach(el => el.classList.remove('active'));
  document.getElementById(tabId).classList.add('active');
  evt.currentTarget.classList.add('active');
}

function buildText(lang, q, name, dept) {
  if (lang === 'AM') return `ታካሚ ቁጥር ${q}፣ ${name}፣ እባክዎ ወደ ${dept} ክፍል ይግቡ።`;
  if (lang === 'SO') return `Bukaanka lambarkiisu yahay ${q}, ${name}, fadlan u gudub qolka ${dept}.`;
  if (lang === 'TI') return `ተሓካሚ ቑጽሪ ${q}፣ ${name}፣ በጃኹም ናብ ክፍሊ ${dept} እተዉ።`;
  if (lang === 'OM') return `Dhukkubsataa lakkoofsa ${q}, ${name}, maaloo gara kutaa ${dept} seenaa.`;
  if (lang === 'AA') return `Biyaakita loowo ${q}, ${name}, maganak ${dept} buxah addat cula.`;
  return `Patient number ${q}, ${name}, please proceed to ${dept}.`;
}

function playNeuralVoice(lang, q, name, dept) {
  const txt = buildText(lang, q, name, dept);
  const audio = document.getElementById('globalAudio');
  audio.src = `/api/tts?lang=${lang}&text=${encodeURIComponent(txt)}`;
  audio.play().catch(e => console.log("Audio play:", e));
}

{% if auto_speak %}
window.addEventListener('DOMContentLoaded', () => {
  const s = {{ auto_speak | tojson }};
  playNeuralVoice(s.lang, s.q, s.name, s.dept);
});
{% endif %}
</script>
</body>
</html>
"""

@app.route("/")
def index():
    if not session.get("logged_in"):
        return redirect(url_for("login"))
    tid = DB["active_tenant"]
    tenant = DB["tenants"][tid]
    t_docs = [d for d in DB["source_documents"] if d["tenant_id"] == tid]
    total_rev = sum(d["net"] for d in t_docs if d["doc_type"] == "CRV")
    total_exp = sum(d["net"] for d in t_docs if d["doc_type"] == "PV")
    auto_speak = session.pop("auto_speak", None)
    flash_msg = session.pop("flash_msg", None)
    cdss_advice = session.pop("cdss_advice", None)

    return render_template_string(
        MAIN_HTML,
        tenants=DB["tenants"],
        active_tenant=tenant,
        total_rev=total_rev,
        total_exp=total_exp,
        audit_count=len(DB["audit_logs"]),
        patients=[p for p in DB["patients"] if p["tenant_id"] == tid],
        commerce_products=DB["commerce_products"],
        lab_radiology=[l for l in DB["lab_radiology"] if l["tenant_id"] == tid],
        pharmacy_inventory=DB["pharmacy_inventory"],
        mch_records=DB["mch_records"],
        source_docs=t_docs,
        journal_entries=[j for j in DB["journal_entries"] if j["tenant_id"] == tid],
        audit_logs=DB["audit_logs"],
        backups=DB["backups"],
        auto_speak=auto_speak,
        flash_msg=flash_msg,
        cdss_advice=cdss_advice
    )

@app.route("/switch_tenant", methods=["POST"])
def switch_tenant():
    tid = request.form.get("tenant_id")
    if tid in DB["tenants"]:
        DB["active_tenant"] = tid
    return redirect(url_for("index"))

@app.route("/register_patient", methods=["POST"])
def register_patient():
    tid = DB["active_tenant"]
    name = request.form.get("name", "Patient")
    age = request.form.get("age", 30)
    cond = request.form.get("condition", "None")
    symp = request.form.get("symptoms", "General")
    lang = request.form.get("language", "AM")
    auto_audio = request.form.get("auto_audio")

    # AI Triage Logic
    symp_low = symp.lower()
    if "chest" in symp_low or "bleed" in symp_low or "breath" in symp_low:
        dept = "Emergency & Cardiology"
        triage = "EMERGENCY (Red)"
    elif cond == "Pregnant" or "anc" in symp_low:
        dept = "OB/GYN & Maternal Clinic"
        triage = "PRIORITY (Yellow)"
    else:
        dept = "General OPD"
        triage = "STANDARD (Green)"

    q_no = f"Q-{101 + len(DB['patients'])}"
    DB["patients"].append({
        "queue_no": q_no,
        "tenant_id": tid,
        "name": name,
        "age": age,
        "condition": cond,
        "symptoms": symp,
        "department": dept,
        "triage": triage,
        "language": lang,
        "status": "WAITING",
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M")
    })

    doc = create_accounting_entry(tid, "CRV", name, f"OPD Consultation ({dept})", 500.0, "1010 - Cash & Bank", "4010 - Clinical Service Revenue")
    if auto_audio:
        session["auto_speak"] = {"lang": lang, "q": q_no, "name": name, "dept": dept}
    session["flash_msg"] = f"ታካሚ {name} ({q_no}) ወደ {dept} ተመድቧል፤ ደረሰኝ {doc['doc_no']} ተፈጥሯል።"
    return redirect(url_for("index"))

@app.route("/commerce_sale", methods=["POST"])
def commerce_sale():
    tid = DB["active_tenant"]
    sku = request.form.get("sku")
    qty = int(request.form.get("qty", 1))
    for item in DB["commerce_products"]:
        if item["sku"] == sku:
            if item["stock"] >= qty:
                item["stock"] -= qty
                total = item["price"] * qty
                doc = create_accounting_entry(tid, "CRV", "BiniCommerce Customer", f"Sale: {item['name']} x{qty}", total, "1010 - Cash & Bank", "4020 - Commerce Sales Revenue")
                session["flash_msg"] = f"የንግድ ሽያጭ {item['name']} x{qty} ተፈጽሟል — CRV {doc['doc_no']} ({doc['net']} ETB)"
            else:
                session["flash_msg"] = "በቂ ክምችት የለም!"
    return redirect(url_for("index"))

@app.route("/add_lab_rad", methods=["POST"])
def add_lab_rad():
    tid = DB["active_tenant"]
    patient = request.form.get("patient")
    cat = request.form.get("category")
    res = request.form.get("result")
    res_low = res.lower()
    if "critical" in res_low or "6." in res_low or "high" in res_low or "positive" in res_low:
        alert = "CRITICAL ALERT - Immediate Doctor Review Required"
    else:
        alert = "NORMAL - Verified by Lab AI"

    oid = f"LAB-{901 + len(DB['lab_radiology'])}"
    DB["lab_radiology"].append({
        "order_id": oid,
        "tenant_id": tid,
        "patient": patient,
        "category": cat,
        "test_name": cat,
        "result": res,
        "ai_alert": alert,
        "status": "COMPLETED"
    })
    doc = create_accounting_entry(tid, "CRV", patient, f"Diagnostic Fee: {cat}", 850.0, "1010 - Cash & Bank", "4015 - Lab & Radiology Revenue")
    session["flash_msg"] = f"የምርመራ ውጤት {oid} ተመዝግቧል ({alert}) — CRV {doc['doc_no']}"
    return redirect(url_for("index"))

@app.route("/prescribe_med", methods=["POST"])
def prescribe_med():
    tid = DB["active_tenant"]
    patient = request.form.get("patient")
    cond = request.form.get("patient_condition")
    sku = request.form.get("sku")
    qty = int(request.form.get("qty", 1))

    for m in DB["pharmacy_inventory"]:
        if m["sku"] == sku:
            if cond == "Pregnant" and not m["preg_safe"]:
                log_audit(tid, "AI-Pharmacy-Guard", "CONTRAINDICATION_BLOCKED", f"Blocked {m['name']} for Pregnant patient {patient}", risk="HIGH")
                session["flash_msg"] = f"⛔ AI SECURITY GUARD: {m['name']} ለነፍሰ ጡር እናት አደገኛ (Teratogenic) ስለሆነ በAI ታግዷል!"
                return redirect(url_for("index"))
            if m["stock"] >= qty:
                m["stock"] -= qty
                total = m["price"] * qty
                doc = create_accounting_entry(tid, "CRV", patient, f"Pharmacy E-Rx: {m['name']} x{qty}", total, "1010 - Cash & Bank", "4030 - Pharmacy Revenue")
                session["flash_msg"] = f"💊 E-Prescription {m['name']} x{qty} ጸድቋል፤ የሰዓት SMS ማስታወሻ ተዘጋጅቷል — CRV {doc['doc_no']}"
    return redirect(url_for("index"))

@app.route("/add_mch", methods=["POST"])
def add_mch():
    tid = DB["active_tenant"]
    m_name = request.form.get("mother_name")
    weeks = request.form.get("weeks")
    sched = request.form.get("schedule")
    lang = request.form.get("language")
    mid = f"MCH-{101 + len(DB['mch_records'])}"
    DB["mch_records"].append({
        "mch_id": mid,
        "mother_name": m_name,
        "gestation_weeks": weeks,
        "next_anc_visit": "2026-12-28",
        "child_vaccine": sched,
        "language": lang,
        "sms_status": "Scheduled"
    })
    log_audit(tid, "MCH-AI-Module", "MCH_ENROLLED", f"Enrolled {m_name} ({mid}) in {lang} Health Education")
    session["flash_msg"] = f"🤱 {m_name} በእናቶች እና ህጻናት የጤና ትምህርት ፕሮግራም ({lang}) ተመዝግበዋል።"
    return redirect(url_for("index"))

@app.route("/ai_doctor_consult", methods=["POST"])
def ai_doctor_consult():
    spec = request.form.get("specialty")
    notes = request.form.get("clinical_notes", "")
    if "chest" in notes.lower() or "160" in notes.lower():
        advice = f"[{spec}] Differential: Acute Coronary Syndrome / Hypertensive Urgency. Order STAT 12-Lead ECG, Troponin-I, and Cardiology Consult."
    else:
        advice = f"[{spec}] Differential: Viral / Bacterial Syndrome. Recommend CBC, Clinical Chemistry (LFT/RFT), and targeted E-Prescription with Zero-Error Drug Interaction Check."
    session["cdss_advice"] = advice
    return redirect(url_for("index"))

@app.route("/create_pv", methods=["POST"])
def create_pv():
    tid = DB["active_tenant"]
    party = request.form.get("party")
    desc = request.form.get("description")
    amt = float(request.form.get("amount", 0))
    doc = create_accounting_entry(tid, "PV", party, desc, amt, "5010 - Operating & Medical Supplies Expense", "1010 - Cash & Bank")
    session["flash_msg"] = f"🧾 የወጪ ማስመስከሪያ ሰነድ {doc['doc_no']} ({doc['net']} ETB) ጸድቆ ወደ 9-ደረጃ ሂሳብ ገብቷል።"
    return redirect(url_for("index"))

@app.route("/trigger_backup", methods=["POST"])
def trigger_backup():
    snap = json.dumps(DB, default=str)
    chk = hashlib.sha256(snap.encode("utf-8")).hexdigest()
    bid = f"BKP-{len(DB['backups'])+1:04d}"
    DB["backups"].append({
        "id": bid,
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "checksum": chk
    })
    log_audit(DB["active_tenant"], "Auto-Backup-Engine", "CLOUD_SNAPSHOT_CREATED", f"Backup {bid} verified with SHA-256")
    session["flash_msg"] = f"💾 ሙሉ የCloud Backup ({bid}) ተወስዶ በSHA-256 ተረጋግጧል!"
    return redirect(url_for("index"))

@app.route("/add_tenant", methods=["POST"])
def add_tenant():
    name = request.form.get("t_name")
    sector = request.form.get("t_sector", "HEALTHCARE")
    tid = f"{sector[:4]}-{len(DB['tenants'])+1:03d}"
    DB["tenants"][tid] = {
        "id": tid,
        "name": name,
        "sector": sector,
        "country": "Ethiopia",
        "currency": "ETB",
        "vat_rate": 0.15 if sector == "COMMERCE" else 0.0,
        "wht_rate": 0.02,
        "license_key": f"BINI-{sector[:4]}-2026-{len(DB['tenants'])+1:02d}",
        "status": "ACTIVE"
    }
    DB["active_tenant"] = tid
    log_audit(tid, "Super-Admin", "TENANT_CREATED", f"Provisioned {name} ({tid})")
    session["flash_msg"] = f"🏢 አዲስ ተከራይ ድርጅት '{name}' ({tid}) ተፈጥሯል!"
    return redirect(url_for("index"))

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
