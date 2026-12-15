import os
import json
import shutil
from datetime import datetime, timedelta
from flask import Flask, request, jsonify, render_template_string, send_file

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "tibeb-biniai-v6-global-enterprise-secret")

DB_FILE = "hospital_saas_db_v6.json"
BACKUP_DIR = "backups"
os.makedirs(BACKUP_DIR, exist_ok=True)

# ---------------------------------------------------------
# 1. GLOBAL TAX PROFILES (ETHIOPIA + INTERNATIONAL)
# ---------------------------------------------------------
TAX_JURISDICTIONS = {
    "ET": {
        "name": "Ethiopia (ኢትዮጵያ - ERCA/MoR)",
        "currency": "ETB",
        "vat_rate": 0.15,
        "wht_rate": 0.02,
        "wht_threshold": 10000.0,
        "corporate_tax_rate": 0.30,
        "rule_note": "15% VAT on taxable supplies, 2% Withholding Tax (>=10,000 ETB), 30% Business Profit Tax."
    },
    "US": {
        "name": "United States (Federal + Avg State)",
        "currency": "USD",
        "vat_rate": 0.075,
        "wht_rate": 0.0,
        "wht_threshold": 0.0,
        "corporate_tax_rate": 0.21,
        "rule_note": "7.5% Avg State Sales Tax, 21% Federal Corporate Income Tax (US GAAP)."
    },
    "AE": {
        "name": "UAE (United Arab Emirates - FTA)",
        "currency": "AED",
        "vat_rate": 0.05,
        "wht_rate": 0.0,
        "wht_threshold": 0.0,
        "corporate_tax_rate": 0.09,
        "rule_note": "5% UAE VAT, 9% Corporate Tax on profits exceeding AED 375,000 (IFRS)."
    },
    "UK": {
        "name": "United Kingdom (HMRC)",
        "currency": "GBP",
        "vat_rate": 0.20,
        "wht_rate": 0.0,
        "wht_threshold": 0.0,
        "corporate_tax_rate": 0.25,
        "rule_note": "20% Standard UK VAT, 25% Main Corporation Tax Rate (UK GAAP / IFRS)."
    },
    "KE": {
        "name": "Kenya (KRA)",
        "currency": "KES",
        "vat_rate": 0.16,
        "wht_rate": 0.05,
        "wht_threshold": 24000.0,
        "corporate_tax_rate": 0.30,
        "rule_note": "16% Kenya VAT, 5% Withholding Tax, 30% Resident Corporate Income Tax (IFRS)."
    }
}

# ---------------------------------------------------------
# 2. MULTI-TENANT SAAS DATABASE ENGINE
# ---------------------------------------------------------
def init_db():
    if not os.path.exists(DB_FILE):
        default_data = {
            "tenants": {
                "HOSP-001": {
                    "name": "ድሬዳዋ ጠቅላላ የግል ሆስፒታል (Dire Dawa General Hospital)",
                    "country": "ET",
                    "accounting_standard": "IFRS / GAAP",
                    "plan": "Global Enterprise SaaS",
                    "status": "ACTIVE",
                    "expires_at": (datetime.now() + timedelta(days=365)).strftime("%Y-%m-%d"),
                    "patients": [],
                    "ledger": [
                        {"id": "JE-1001", "date": datetime.now().strftime("%Y-%m-%d"), "account": "1010 - Cash & Bank", "debit": 500000.0, "credit": 0.0, "desc": "Initial Capital Injection (GAAP/IFRS)"},
                        {"id": "JE-1002", "date": datetime.now().strftime("%Y-%m-%d"), "account": "3010 - Owner Equity", "debit": 0.0, "credit": 500000.0, "desc": "Initial Capital Injection (GAAP/IFRS)"}
                    ],
                    "inventory": [
                        {"sku": "MED-001", "name": "Amoxicillin 500mg", "qty": 120, "reorder_level": 30, "unit_cost": 45.0, "sell_price": 75.0, "expiry": "2027-08-15", "vatable": False},
                        {"sku": "MED-002", "name": "Paracetamol 500mg", "qty": 18, "reorder_level": 25, "unit_cost": 15.0, "sell_price": 30.0, "expiry": "2027-03-10", "vatable": False},
                        {"sku": "SUP-003", "name": "Surgical Gloves (Box)", "qty": 40, "reorder_level": 15, "unit_cost": 350.0, "sell_price": 500.0, "expiry": "2028-01-01", "vatable": True}
                    ],
                    "fixed_assets": [
                        {"asset_id": "FA-01", "name": "Ultrasound Diagnostic Machine", "purchase_date": "2025-01-01", "cost": 850000.0, "salvage_value": 50000.0, "useful_life_years": 5},
                        {"asset_id": "FA-02", "name": "Hematology Lab Analyzer", "purchase_date": "2025-06-01", "cost": 420000.0, "salvage_value": 20000.0, "useful_life_years": 5}
                    ],
                    "procurement_requests": [],
                    "feedbacks": [
                        {"id": "FB-01", "patient": "አበበ ከበደ", "rating": 5, "comment": "ፈጣን እና በቋንቋችን የሚጠራ ድንቅ አገልግሎት ነው!", "sentiment": "POSITIVE", "date": datetime.now().strftime("%Y-%m-%d")}
                    ]
                }
            }
        }
        save_db(default_data)

def load_db():
    init_db()
    with open(DB_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def save_db(data):
    with open(DB_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = os.path.join(BACKUP_DIR, f"backup_{timestamp}.json")
    shutil.copy2(DB_FILE, backup_path)
    backups = sorted(os.listdir(BACKUP_DIR))
    if len(backups) > 10:
        for old in backups[:-10]:
            os.remove(os.path.join(BACKUP_DIR, old))

# ---------------------------------------------------------
# 3. CLINICAL SAFETY GUARDRAILS (v5.1 CORE)
# ---------------------------------------------------------
def run_clinical_guardrails(age, pregnant, allergies, meds_text, lab_glucose, lab_potassium, lab_hb):
    alerts = []
    meds = [m.strip().lower() for m in meds_text.split(",") if m.strip()]
    allergies_list = [a.strip().lower() for a in allergies.split(",") if a.strip()]

    for m in meds:
        for a in allergies_list:
            if a in m or m in a:
                alerts.append(f"ALLERGY BLOCK: ታካሚው ለ '{a.upper()}' አለርጂ አለበት!")

    if "warfarin" in meds and "aspirin" in meds:
        alerts.append("DRUG INTERACTION: Warfarin + Aspirin ከፍተኛ የውስጥ ደም መፍሰስ ስጋት አለው!")
    if "metformin" in meds and "contrast dye" in meds:
        alerts.append("DRUG INTERACTION: Metformin + Contrast Dye (Lactic Acidosis ስጋት)!")
    if "ciprofloxacin" in meds and "theophylline" in meds:
        alerts.append("DRUG INTERACTION: Ciprofloxacin + Theophylline መጋጨት!")
    if "ceftriaxone" in meds and "calcium" in meds:
        alerts.append("DRUG INTERACTION: Ceftriaxone + Calcium IV አይፈቀድም!")

    maternal_banned = ["warfarin", "isotretinoin", "methotrexate", "valproate", "tetracycline", "doxycycline", "enalapril", "losartan"]
    if pregnant == "yes":
        for m in meds:
            if m in maternal_banned:
                alerts.append(f"MATERNAL BLOCK: '{m.upper()}' ለነፍሰ ጡር እናት ጽንስን ስለሚጎዳ ተከልክሏል!")

    pediatric_banned = ["aspirin", "ciprofloxacin", "tetracycline", "doxycycline", "codeine", "tramadol"]
    if age < 12:
        for m in meds:
            if m in pediatric_banned:
                alerts.append(f"PEDIATRIC BLOCK: '{m.upper()}' ከ12 ዓመት በታች ለሆኑ ህጻናት አደገኛ ነው!")

    try:
        if lab_glucose and (float(lab_glucose) < 50 or float(lab_glucose) > 450):
            alerts.append(f"CRITICAL LAB: Glucose ({lab_glucose} mg/dL) አስጊ ደረጃ ላይ ነው!")
        if lab_potassium and (float(lab_potassium) < 2.8 or float(lab_potassium) > 6.2):
            alerts.append(f"CRITICAL LAB: Potassium ({lab_potassium} mmol/L) አስጊ ደረጃ ላይ ነው!")
        if lab_hb and float(lab_hb) < 6.5:
            alerts.append(f"CRITICAL LAB: Hemoglobin ({lab_hb} g/dL) እጅግ ዝቅተኛ ነው!")
    except ValueError:
        pass

    return alerts

# ---------------------------------------------------------
# 4. GLOBAL GAAP/IFRS ACCOUNTING, TAX & DEPRECIATION ENGINE
# ---------------------------------------------------------
def calculate_financials(tenant):
    country_code = tenant.get("country", "ET")
    tax_profile = TAX_JURISDICTIONS.get(country_code, TAX_JURISDICTIONS["ET"])

    revenue = sum(e["credit"] for e in tenant["ledger"] if e["account"].startswith("40"))
    expenses = sum(e["debit"] for e in tenant["ledger"] if e["account"].startswith("50"))
    vat_payable = sum(e["credit"] for e in tenant["ledger"] if e["account"].startswith("2110"))
    wht_payable = sum(e["credit"] for e in tenant["ledger"] if e["account"].startswith("2120"))

    total_annual_dep = 0.0
    for asset in tenant["fixed_assets"]:
        depreciable_base = asset["cost"] - asset["salvage_value"]
        annual_dep = depreciable_base / max(1, asset["useful_life_years"])
        asset["annual_depreciation"] = round(annual_dep, 2)
        total_annual_dep += annual_dep

    net_profit_before_tax = revenue - expenses - total_annual_dep
    corp_rate = tax_profile["corporate_tax_rate"]
    corporate_profit_tax = round(max(0.0, net_profit_before_tax * corp_rate), 2)
    net_profit_after_tax = round(net_profit_before_tax - corporate_profit_tax, 2)

    return {
        "currency": tax_profile["currency"],
        "tax_profile": tax_profile,
        "revenue": round(revenue, 2),
        "expenses": round(expenses, 2),
        "annual_depreciation": round(total_annual_dep, 2),
        "net_profit_before_tax": round(net_profit_before_tax, 2),
        "corporate_profit_tax": corporate_profit_tax,
        "corp_rate_pct": round(corp_rate * 100, 1),
        "vat_rate_pct": round(tax_profile["vat_rate"] * 100, 1),
        "wht_rate_pct": round(tax_profile["wht_rate"] * 100, 1),
        "net_profit_after_tax": net_profit_after_tax,
        "vat_payable": round(vat_payable, 2),
        "wht_payable": round(wht_payable, 2)
    }

# ---------------------------------------------------------
# 5. ROUTES & API ENDPOINTS
# ---------------------------------------------------------
@app.route("/")
def index():
    db = load_db()
    tenant_id = request.args.get("tenant", "HOSP-001")
    if tenant_id not in db["tenants"]:
        tenant_id = "HOSP-001"
    tenant = db["tenants"][tenant_id]
    fin = calculate_financials(tenant)
    low_stock = [item for item in tenant["inventory"] if item["qty"] <= item["reorder_level"]]

    return render_template_string(
        HTML_TEMPLATE,
        tenants=db["tenants"],
        jurisdictions=TAX_JURISDICTIONS,
        current_tenant_id=tenant_id,
        tenant=tenant,
        fin=fin,
        low_stock=low_stock
    )

@app.route("/api/update_tax_country", methods=["POST"])
def update_tax_country():
    data = request.json
    db = load_db()
    tid = data.get("tenant_id", "HOSP-001")
    country = data.get("country", "ET")
    if tid in db["tenants"] and country in TAX_JURISDICTIONS:
        db["tenants"][tid]["country"] = country
        save_db(db)
        return jsonify({"message": f"የታክስ ስርዓት ወደ {TAX_JURISDICTIONS[country]['name']} ተቀይሯል!"})
    return jsonify({"error": "Invalid selection"}), 400

@app.route("/api/register_patient", methods=["POST"])
def register_patient():
    data = request.json
    db = load_db()
    tid = data.get("tenant_id", "HOSP-001")
    tenant = db["tenants"][tid]

    if tenant["status"] != "ACTIVE":
        return jsonify({"error": "የድርጅቱ የSaaS ኪራይ ጊዜ አልቋል፤ እባክዎ ክፍያ ይፈጽሙ።"}), 403

    age = float(data.get("age", 25))
    pregnant = data.get("pregnant", "no")
    lang = data.get("lang", "am")
    name = data.get("name", "Guest")

    if pregnant == "yes":
        dept = "Maternal & OB/GYN"
    elif age < 1:
        dept = "NICU / Infant Care"
    elif age <= 12:
        dept = "Pediatrics"
    else:
        dept = "General OPD"

    queue_num = f"Q-{len(tenant['patients']) + 101}"
    patient_record = {
        "queue": queue_num,
        "name": name,
        "age": age,
        "pregnant": pregnant,
        "allergies": data.get("allergies", ""),
        "lang": lang,
        "dept": dept,
        "time": datetime.now().strftime("%H:%M")
    }
    tenant["patients"].insert(0, patient_record)

    fee = 300.0
    je_id = f"JE-{len(tenant['ledger']) + 1001}"
    today = datetime.now().strftime("%Y-%m-%d")
    tenant["ledger"].insert(0, {"id": je_id, "date": today, "account": "1010 - Cash & Bank", "debit": fee, "credit": 0.0, "desc": f"Consultation Fee ({queue_num})"})
    tenant["ledger"].insert(0, {"id": je_id, "date": today, "account": "4010 - Medical Service Revenue", "debit": 0.0, "credit": fee, "desc": f"Consultation Fee ({queue_num})"})

    save_db(db)

    voice_messages = {
        "am": f"ታካሚ {name}፣ የወረፋ ቁጥር {queue_num}፣ ወደ {dept} ክፍል ይሂዱ።",
        "om": f"Dhukkubsataa {name}, lakkoofsa dabaree {queue_num}, gara kutaa {dept} deemaa.",
        "so": f"Bukaan {name}, lambarka safka {queue_num}, fadlan u gudub qaybta {dept}.",
        "ti": f"ተሓካሚ {name}፣ ቁጽሪ ተራ {queue_num}፣ ናብ ክፍሊ {dept} ኪዱ።",
        "aa": f"Biyaakita {name}, loowo {queue_num}, {dept} fan gex.",
        "en": f"Patient {name}, queue number {queue_num}, please proceed to {dept}."
    }

    return jsonify({"patient": patient_record, "voice_text": voice_messages.get(lang, voice_messages["en"])})

@app.route("/api/safety_check", methods=["POST"])
def safety_check():
    data = request.json
    alerts = run_clinical_guardrails(
        float(data.get("age", 30)),
        data.get("pregnant", "no"),
        data.get("allergies", ""),
        data.get("meds", ""),
        data.get("glucose", ""),
        data.get("potassium", ""),
        data.get("hb", "")
    )
    return jsonify({"safe": len(alerts) == 0, "alerts": alerts})

@app.route("/api/dispense_and_bill", methods=["POST"])
def dispense_and_bill():
    data = request.json
    db = load_db()
    tid = data.get("tenant_id", "HOSP-001")
    tenant = db["tenants"][tid]
    tax_profile = TAX_JURISDICTIONS.get(tenant.get("country", "ET"), TAX_JURISDICTIONS["ET"])
    sku = data.get("sku")
    qty = int(data.get("qty", 1))

    for item in tenant["inventory"]:
        if item["sku"] == sku:
            if item["qty"] < qty:
                return jsonify({"error": "በመጋዘን ውስጥ በቂ እቃ የለም!"}), 400
            item["qty"] -= qty
            subtotal = item["sell_price"] * qty
            vat = round(subtotal * tax_profile["vat_rate"], 2) if item.get("vatable") else 0.0
            total = subtotal + vat
            cogs = item["unit_cost"] * qty

            today = datetime.now().strftime("%Y-%m-%d")
            je_id = f"JE-{len(tenant['ledger']) + 1001}"
            tenant["ledger"].insert(0, {"id": je_id, "date": today, "account": "1010 - Cash & Bank", "debit": total, "credit": 0.0, "desc": f"Pharmacy Sale: {item['name']} x{qty}"})
            tenant["ledger"].insert(0, {"id": je_id, "date": today, "account": "4020 - Pharmacy Sales Revenue", "debit": 0.0, "credit": subtotal, "desc": f"Pharmacy Sale: {item['name']}"})
            if vat > 0:
                vat_pct = round(tax_profile["vat_rate"] * 100, 1)
                tenant["ledger"].insert(0, {"id": je_id, "date": today, "account": f"2110 - VAT/Sales Tax Payable ({vat_pct}%)", "debit": 0.0, "credit": vat, "desc": f"Tax on {item['name']}"})
            tenant["ledger"].insert(0, {"id": je_id, "date": today, "account": "5010 - Cost of Goods Sold (COGS)", "debit": cogs, "credit": 0.0, "desc": f"Inventory Cost: {item['name']}"})
            tenant["ledger"].insert(0, {"id": je_id, "date": today, "account": "1200 - Medical Inventory", "debit": 0.0, "credit": cogs, "desc": f"Stock Reduction: {item['name']}"})

            if item["qty"] <= item["reorder_level"]:
                pr_id = f"PR-{len(tenant['procurement_requests']) + 501}"
                est_cost = item["unit_cost"] * 50
                wht = round(est_cost * tax_profile["wht_rate"], 2) if (tax_profile["wht_rate"] > 0 and est_cost >= tax_profile["wht_threshold"]) else 0.0
                tenant["procurement_requests"].insert(0, {
                    "pr_id": pr_id,
                    "item": item["name"],
                    "order_qty": 50,
                    "est_cost": est_cost,
                    "wht_tax": wht,
                    "status": "AI AUTO-GENERATED (Pending Approval)",
                    "date": today
                })

            save_db(db)
            curr = tax_profile["currency"]
            return jsonify({"message": f"ሽያጩ ተፈጽሟል! ጠቅላላ: {total} {curr} (Tax: {vat} {curr}) ወደ GAAP/IFRS ሂሳብ ገብቷል።"})

    return jsonify({"error": "እቃው አልተገኘም"}), 404

@app.route("/api/add_asset", methods=["POST"])
def add_asset():
    data = request.json
    db = load_db()
    tid = data.get("tenant_id", "HOSP-001")
    tenant = db["tenants"][tid]
    tax_profile = TAX_JURISDICTIONS.get(tenant.get("country", "ET"), TAX_JURISDICTIONS["ET"])

    cost = float(data.get("cost", 0))
    salvage = float(data.get("salvage", 0))
    life = int(data.get("life", 5))
    name = data.get("name", "Medical Equipment")

    asset_id = f"FA-0{len(tenant['fixed_assets']) + 1}"
    today = datetime.now().strftime("%Y-%m-%d")
    tenant["fixed_assets"].append({
        "asset_id": asset_id,
        "name": name,
        "purchase_date": today,
        "cost": cost,
        "salvage_value": salvage,
        "useful_life_years": life
    })

    wht = round(cost * tax_profile["wht_rate"], 2) if (tax_profile["wht_rate"] > 0 and cost >= tax_profile["wht_threshold"]) else 0.0
    net_cash_paid = cost - wht
    je_id = f"JE-{len(tenant['ledger']) + 1001}"
    tenant["ledger"].insert(0, {"id": je_id, "date": today, "account": "1500 - Fixed Assets (Equipment)", "debit": cost, "credit": 0.0, "desc": f"Asset Purchase: {name}"})
    tenant["ledger"].insert(0, {"id": je_id, "date": today, "account": "1010 - Cash & Bank", "debit": 0.0, "credit": net_cash_paid, "desc": f"Payment for {name}"})
    if wht > 0:
        wht_pct = round(tax_profile["wht_rate"] * 100, 1)
        tenant["ledger"].insert(0, {"id": je_id, "date": today, "account": f"2120 - Withholding Tax Payable ({wht_pct}%)", "debit": 0.0, "credit": wht, "desc": f"WHT Deducted on {name}"})

    save_db(db)
    curr = tax_profile["currency"]
    return jsonify({"message": f"ቋሚ ንብረቱ ተመዝግቧል! (Withholding Tax: {wht} {curr})"})

@app.route("/api/feedback", methods=["POST"])
def submit_feedback():
    data = request.json
    db = load_db()
    tid = data.get("tenant_id", "HOSP-001")
    tenant = db["tenants"][tid]

    rating = int(data.get("rating", 5))
    comment = data.get("comment", "")
    neg_words = ["መጥፎ", "ዘገየ", "ቅሬታ", "ውድ", "bad", "slow", "poor", "rude"]
    if rating <= 2 or any(w in comment.lower() for w in neg_words):
        sentiment = "NEGATIVE (Action Required)"
    elif rating == 3:
        sentiment = "NEUTRAL"
    else:
        sentiment = "POSITIVE"

    tenant["feedbacks"].insert(0, {
        "id": f"FB-0{len(tenant['feedbacks']) + 1}",
        "patient": data.get("patient", "Anonymous"),
        "rating": rating,
        "comment": comment,
        "sentiment": sentiment,
        "date": datetime.now().strftime("%Y-%m-%d")
    })
    save_db(db)
    return jsonify({"sentiment": sentiment})

@app.route("/api/create_tenant", methods=["POST"])
def create_tenant():
    data = request.json
    db = load_db()
    new_id = f"HOSP-00{len(db['tenants']) + 1}"
    country = data.get("country", "ET")
    db["tenants"][new_id] = {
        "name": data.get("name", "New Global Clinic"),
        "country": country,
        "accounting_standard": "IFRS / GAAP",
        "plan": data.get("plan", "Global Enterprise SaaS"),
        "status": "ACTIVE",
        "expires_at": (datetime.now() + timedelta(days=30)).strftime("%Y-%m-%d"),
        "patients": [],
        "ledger": [],
        "inventory": [
            {"sku": "MED-101", "name": "Amoxicillin 500mg", "qty": 50, "reorder_level": 20, "unit_cost": 45.0, "sell_price": 75.0, "expiry": "2027-08-15", "vatable": False}
        ],
        "fixed_assets": [],
        "procurement_requests": [],
        "feedbacks": []
    }
    save_db(db)
    return jsonify({"tenant_id": new_id})

@app.route("/api/v1/ecommerce-sync", methods=["GET", "POST"])
def ecommerce_sync():
    db = load_db()
    tid = request.args.get("tenant_id", "HOSP-001")
    tenant = db["tenants"].get(tid)
    if not tenant:
        return jsonify({"error": "Tenant not found"}), 404
    return jsonify({
        "system": "Tibeb BiniAI v6.0 Global Enterprise SaaS",
        "tenant": tenant["name"],
        "country": tenant.get("country", "ET"),
        "available_pharmacy_stock": tenant["inventory"],
        "customer_satisfaction_summary": tenant["feedbacks"][:5]
    })

@app.route("/download_backup")
def download_backup():
    return send_file(DB_FILE, as_attachment=True)

# ---------------------------------------------------------
# 6. GLOBAL ENTERPRISE SAAS DASHBOARD UI
# ---------------------------------------------------------
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="am">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>ጥበብ BiniAI v6.0 Global Enterprise SaaS</title>
<style>
  :root { --bg: #0b1120; --card: #1e293b; --text: #f8fafc; --accent: #38bdf8; --green: #22c55e; --red: #ef4444; --gold: #f59e0b; }
  body { font-family: 'Segoe UI', Tahoma, sans-serif; background: var(--bg); color: var(--text); margin: 0; padding: 0; }
  header { background: #0f172a; padding: 15px 25px; border-bottom: 1px solid #334155; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px; }
  .brand h1 { margin: 0; font-size: 1.35rem; color: var(--accent); }
  .brand small { color: #94a3b8; }
  .container { max-width: 1350px; margin: 20px auto; padding: 0 15px; }
  .tabs { display: flex; gap: 8px; flex-wrap: wrap; margin-bottom: 20px; }
  .tab-btn { background: var(--card); color: var(--text); border: 1px solid #334155; padding: 10px 16px; border-radius: 8px; cursor: pointer; font-weight: bold; }
  .tab-btn.active { background: var(--accent); color: #0f172a; border-color: var(--accent); }
  .section { display: none; }
  .section.active { display: block; }
  .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 16px; }
  .card { background: var(--card); padding: 18px; border-radius: 12px; border: 1px solid #334155; }
  .card h3 { margin-top: 0; color: var(--accent); border-bottom: 1px solid #334155; padding-bottom: 8px; }
  input, select, textarea { width: 100%; padding: 9px; margin: 6px 0 12px; background: #0f172a; border: 1px solid #475569; color: white; border-radius: 6px; box-sizing: border-box; }
  button.action { background: var(--green); color: #052e16; border: none; padding: 10px 15px; border-radius: 6px; font-weight: bold; cursor: pointer; width: 100%; }
  table { width: 100%; border-collapse: collapse; margin-top: 10px; font-size: 0.9rem; }
  th, td { border: 1px solid #334155; padding: 8px; text-align: left; }
  th { background: #0f172a; color: var(--accent); }
  .kpi-box { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 12px; margin-bottom: 20px; }
  .kpi { background: #0f172a; padding: 15px; border-radius: 10px; border-left: 4px solid var(--accent); }
  .kpi span { font-size: 0.85rem; color: #94a3b8; }
  .kpi h2 { margin: 5px 0 0; font-size: 1.25rem; }
  .badge { padding: 3px 8px; border-radius: 12px; font-size: 0.75rem; font-weight: bold; }
  .badge-ok { background: #14532d; color: #86efac; }
  .badge-warn { background: #7f1d1d; color: #fca5a5; }
  .cctv-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 10px; }
  .cctv-cam { background: #020617; border: 1px solid #334155; height: 120px; border-radius: 8px; display: flex; flex-direction: column; justify-content: center; align-items: center; color: #22c55e; font-family: monospace; }
</style>
</head>
<body>

<header>
  <div class="brand">
    <h1>ጥበብ BiniAI v6.0 Global Enterprise SaaS</h1>
    <small>Hospital OS + GAAP/IFRS Accounting + International Tax Engine + Multi-Tenant Cloud</small>
  </div>
  <div style="display:flex; gap:10px; align-items:center; flex-wrap:wrap;">
    <select onchange="window.location='/?tenant='+this.value" style="width:auto; margin:0;">
      {% for tid, t in tenants.items() %}
        <option value="{{ tid }}" {% if tid == current_tenant_id %}selected{% endif %}>{{ t.name }} [{{ t.country }}]</option>
      {% endfor %}
    </select>
    <a href="/download_backup" style="background:#38bdf8; color:#0f172a; padding:9px 14px; border-radius:6px; text-decoration:none; font-weight:bold;">⬇ Auto-Backup</a>
  </div>
</header>

<div class="container">
  <div class="kpi-box">
    <div class="kpi"><span>ጠቅላላ ገቢ (GAAP/IFRS Revenue)</span><h2>{{ fin.revenue }} {{ fin.currency }}</h2></div>
    <div class="kpi" style="border-color:var(--gold);"><span>የእርጅና ቅናሽ (Depreciation)</span><h2>{{ fin.annual_depreciation }} {{ fin.currency }}</h2></div>
    <div class="kpi" style="border-color:var(--red);"><span>ጠቅላላ ታክስ ({{ fin.tax_profile.name }})</span><h2>{{ (fin.vat_payable + fin.wht_payable + fin.corporate_profit_tax)|round(2) }} {{ fin.currency }}</h2></div>
    <div class="kpi" style="border-color:var(--green);"><span>የተጣራ ትርፍ (Net Profit After Tax)</span><h2>{{ fin.net_profit_after_tax }} {{ fin.currency }}</h2></div>
  </div>

  <div class="tabs">
    <button class="tab-btn active" onclick="showTab('clinical', this)">🏥 1. ታካሚ & Clinical AI</button>
    <button class="tab-btn" onclick="showTab('accounting', this)">🌍 2. GAAP/IFRS & ዓለም አቀፍ ታክስ</button>
    <button class="tab-btn" onclick="showTab('inventory', this)">📦 3. ኢንቨንቶሪ & አውቶ-ግዥ</button>
    <button class="tab-btn" onclick="showTab('assets', this)">🏢 4. ቋሚ ንብረት (Fixed Assets)</button>
    <button class="tab-btn" onclick="showTab('satisfaction', this)">⭐ 5. የደንበኛ እርካታ & CCTV</button>
    <button class="tab-btn" onclick="showTab('saas', this)">☁️ 6. Global SaaS ኪራይ & API</button>
  </div>

  <!-- TAB 1: CLINICAL & TRIAGE -->
  <div id="clinical" class="section active">
    <div class="grid">
      <div class="card">
        <h3>የታካሚ ምዝገባ እና ባለ 6 ቋንቋ Auto-Audio</h3>
        <input id="p_name" placeholder="የታካሚ ሙሉ ስም">
        <input id="p_age" type="number" step="0.1" placeholder="ዕድሜ (ዓመት)">
        <select id="p_preg">
          <option value="no">እርግዝና፡ የለም (Not Pregnant)</option>
          <option value="yes">እርግዝና፡ አለ (Pregnant - OB/GYN)</option>
        </select>
        <input id="p_allergy" placeholder="የመድኃኒት አለርጂ (ካለ)">
        <select id="p_lang">
          <option value="am">አማርኛ (Amharic)</option>
          <option value="om">አፋን ኦሮሞ (Afaan Oromoo)</option>
          <option value="so">አፍ-ሶማሊ (Af-Soomaali)</option>
          <option value="ti">ትግርኛ (Tigrinya)</option>
          <option value="aa">አፋርኛ (Qafaraf)</option>
          <option value="en">English</option>
        </select>
        <button class="action" onclick="registerPatient()">Register & Trigger Auto-Audio Call (+300 {{ fin.currency }})</button>
        <p id="voice_status" style="color:var(--accent); font-weight:bold; margin-top:10px;"></p>
      </div>

      <div class="card">
        <h3>AI Clinical Safety Guardrails (የመድኃኒት እና ላብራቶሪ መቆጣጠሪያ)</h3>
        <input id="s_age" type="number" placeholder="የታካሚ ዕድሜ">
        <select id="s_preg"><option value="no">ነፍሰ ጡር አይደለችም</option><option value="yes">ነፍሰ ጡር ናት</option></select>
        <input id="s_allergy" placeholder="አለርጂ (ለምሳሌ፡ Penicillin)">
        <input id="s_meds" placeholder="የሚታዘዙ መድኃኒቶች (በኮማ ይለዩ፡ Warfarin, Aspirin)">
        <div style="display:grid; grid-template-columns:1fr 1fr 1fr; gap:6px;">
          <input id="s_glu" placeholder="Glucose">
          <input id="s_pot" placeholder="Potassium">
          <input id="s_hb" placeholder="Hemoglobin">
        </div>
        <button class="action" style="background:#38bdf8;" onclick="runSafetyCheck()">Run AI Safety Guardrail Check</button>
        <div id="safety_result" style="margin-top:12px; font-weight:bold;"></div>
      </div>
    </div>

    <div class="card" style="margin-top:16px;">
      <h3>የዛሬ የታካሚዎች ወረፋ (Active Triage Queue)</h3>
      <table>
        <tr><th>ወረፋ</th><th>ስም</th><th>ዕድሜ</th><th>የተመደበበት ክፍል (AI Triage)</th><th>ቋንቋ</th><th>ሰዓት</th></tr>
        {% for p in tenant.patients %}
        <tr><td>{{ p.queue }}</td><td>{{ p.name }}</td><td>{{ p.age }}</td><td><span class="badge badge-ok">{{ p.dept }}</span></td><td>{{ p.lang }}</td><td>{{ p.time }}</td></tr>
        {% endfor %}
      </table>
    </div>
  </div>

  <!-- TAB 2: GAAP/IFRS ACCOUNTING & GLOBAL TAX ENGINE -->
  <div id="accounting" class="section">
    <div class="card" style="margin-bottom:16px;">
      <h3>🌍 የሀገር እና ዓለም አቀፍ የታክስ ስርዓት መምረጫ (International Tax Jurisdiction Engine)</h3>
      <div style="display:flex; gap:10px; flex-wrap:wrap; align-items:center;">
        <select id="tax_country_select" style="max-width:350px; margin:0;">
          {% for code, j in jurisdictions.items() %}
            <option value="{{ code }}" {% if code == tenant.country %}selected{% endif %}>{{ j.name }} ({{ j.currency }})</option>
          {% endfor %}
        </select>
        <button class="action" style="width:auto;" onclick="changeTaxCountry()">የታክስ ህጉን ቀይር (Apply Tax Law)</button>
      </div>
      <p style="color:#94a3b8; margin-top:8px;"><strong>ንቁ የታክስ ህግ ({{ fin.tax_profile.name }}):</strong> {{ fin.tax_profile.rule_note }}</p>
    </div>

    <div class="grid">
      <div class="card">
        <h3>የታክስ አውቶሜሽን ስሌት (Automated Tax Report)</h3>
        <table>
          <tr><th>የታክስ ዓይነት</th><th>መጠን ({{ fin.currency }})</th><th>መግለጫ</th></tr>
          <tr><td>VAT / Sales Tax ({{ fin.vat_rate_pct }}%)</td><td>{{ fin.vat_payable }}</td><td>በታክስ የሚሸጡ እቃዎች ላይ የተሰላ</td></tr>
          <tr><td>Withholding Tax ({{ fin.wht_rate_pct }}%)</td><td>{{ fin.wht_payable }}</td><td>በሀገሪቱ ህግ መሰረት ከግዥ የተቀነሰ</td></tr>
          <tr><td>Corporate Profit Tax ({{ fin.corp_rate_pct }}%)</td><td>{{ fin.corporate_profit_tax }}</td><td>ከGAAP/IFRS የተጣራ ትርፍ ላይ የተሰላ</td></tr>
        </table>
      </div>
      <div class="card">
        <h3>GAAP / IFRS Income Statement (የትርፍና ኪሳራ መግለጫ)</h3>
        <table>
          <tr><td>ጠቅላላ ገቢ (Total Revenue)</td><td>{{ fin.revenue }} {{ fin.currency }}</td></tr>
          <tr><td>ቀጥተኛ ወጪዎች (COGS & Expenses)</td><td>-{{ fin.expenses }} {{ fin.currency }}</td></tr>
          <tr><td>የቋሚ ንብረት እርጅና ቅናሽ (Depreciation)</td><td>-{{ fin.annual_depreciation }} {{ fin.currency }}</td></tr>
          <tr><td>ከታክስ በፊት ትርፍ (EBT)</td><td>{{ fin.net_profit_before_tax }} {{ fin.currency }}</td></tr>
          <tr><td><strong>የተጣራ ትርፍ (Net Profit After Tax)</strong></td><td><strong>{{ fin.net_profit_after_tax }} {{ fin.currency }}</strong></td></tr>
        </table>
      </div>
    </div>

    <div class="card" style="margin-top:16px;">
      <h3>GAAP / IFRS General Ledger (Double-Entry Journal)</h3>
      <table>
        <tr><th>መለያ</th><th>ቀን</th><th>የሂሳብ መደብ (Account)</th><th>Debit</th><th>Credit</th><th>መግለጫ</th></tr>
        {% for j in tenant.ledger %}
        <tr><td>{{ j.id }}</td><td>{{ j.date }}</td><td>{{ j.account }}</td><td>{{ j.debit }}</td><td>{{ j.credit }}</td><td>{{ j.desc }}</td></tr>
        {% endfor %}
      </table>
    </div>
  </div>

  <!-- TAB 3: INVENTORY & AUTO-PROCUREMENT -->
  <div id="inventory" class="section">
    <div class="grid">
      <div class="card">
        <h3>የፋርማሲ ሽያጭ እና ቀጥታ GAAP/Tax መመዝገቢያ</h3>
        <select id="inv_sku">
          {% for item in tenant.inventory %}
            <option value="{{ item.sku }}">{{ item.name }} (ክምችት: {{ item.qty }} | ዋጋ: {{ item.sell_price }} {{ fin.currency }})</option>
          {% endfor %}
        </select>
        <input id="inv_qty" type="number" value="1" min="1" placeholder="ብዛት">
        <button class="action" onclick="dispenseAndBill()">ሽያጭ ፈጽም & ወደ GAAP/Tax ሂሳብ አስገባ</button>
      </div>

      <div class="card">
        <h3>🤖 AI አውቶሜትድ የግዥ መጠየቂያዎች (Auto-Procurement)</h3>
        {% if tenant.procurement_requests %}
          <table>
            <tr><th>PR ID</th><th>እቃ</th><th>ብዛት</th><th>ግምት ዋጋ</th><th>WHT Tax</th><th>ሁኔታ</th></tr>
            {% for pr in tenant.procurement_requests %}
            <tr><td>{{ pr.pr_id }}</td><td>{{ pr.item }}</td><td>{{ pr.order_qty }}</td><td>{{ pr.est_cost }}</td><td>{{ pr.wht_tax }}</td><td><span class="badge badge-warn">{{ pr.status }}</span></td></tr>
            {% endfor %}
          </table>
        {% else %}
          <p style="color:#94a3b8;">ሁሉም እቃዎች በቂ ክምችት አላቸው። እቃ ሲያንስ AI በራስ-ሰር የግዥ ጥያቄ ያመነጫል።</p>
        {% endif %}
      </div>
    </div>

    <div class="card" style="margin-top:16px;">
      <h3>የመጋዘን ክምችት ቁጥጥር (Smart Inventory & Expiry Tracker)</h3>
      <table>
        <tr><th>SKU</th><th>የእቃ ስም</th><th>ያለ ብዛት</th><th>መግዣ ዋጋ</th><th>መሸጫ ዋጋ</th><th>Expiry Date</th><th>Tax Status</th></tr>
        {% for item in tenant.inventory %}
        <tr>
          <td>{{ item.sku }}</td>
          <td>{{ item.name }}</td>
          <td>{% if item.qty <= item.reorder_level %}<span class="badge badge-warn">{{ item.qty }} (Low!)</span>{% else %}{{ item.qty }}{% endif %}</td>
          <td>{{ item.unit_cost }}</td>
          <td>{{ item.sell_price }}</td>
          <td>{{ item.expiry }}</td>
          <td>{{ (fin.vat_rate_pct|string + "% Tax") if item.vatable else "Exempt" }}</td>
        </tr>
        {% endfor %}
      </table>
    </div>
  </div>

  <!-- TAB 4: FIXED ASSETS -->
  <div id="assets" class="section">
    <div class="grid">
      <div class="card">
        <h3>አዲስ ቋሚ ንብረት መመዝገቢያ (GAAP/IFRS Fixed Asset)</h3>
        <input id="fa_name" placeholder="የንብረቱ ስም (ለምሳሌ፡ X-Ray Machine)">
        <input id="fa_cost" type="number" placeholder="የተገዛበት ዋጋ ({{ fin.currency }})">
        <input id="fa_salvage" type="number" placeholder="ቀሪ ዋጋ (Salvage Value)">
        <input id="fa_life" type="number" value="5" placeholder="የአገልግሎት ዘመን (በዓመት)">
        <button class="action" onclick="addAsset()">መዝግብ & Withholding Tax አስላ</button>
      </div>

      <div class="card">
        <h3>የቋሚ ንብረቶች መዝገብ እና ዓመታዊ እርጅና ቅናሽ (Depreciation)</h3>
        <table>
          <tr><th>ID</th><th>ንብረት</th><th>ዋጋ</th><th>ዘመን</th><th>ዓመታዊ እርጅና ቅናሽ</th></tr>
          {% for a in tenant.fixed_assets %}
          <tr><td>{{ a.asset_id }}</td><td>{{ a.name }}</td><td>{{ a.cost }}</td><td>{{ a.useful_life_years }} ዓመት</td><td>{{ a.annual_depreciation }} {{ fin.currency }}</td></tr>
          {% endfor %}
        </table>
      </div>
    </div>
  </div>

  <!-- TAB 5: CUSTOMER SATISFACTION & CCTV -->
  <div id="satisfaction" class="section">
    <div class="grid">
      <div class="card">
        <h3>⭐ የደንበኛ እርካታ AI መመርመሪያ (Sentiment Engine)</h3>
        <input id="fb_patient" placeholder="የታካሚ ስም">
        <select id="fb_rating">
          <option value="5">⭐⭐⭐⭐⭐ (5 - እጅግ በጣም ጥሩ)</option>
          <option value="4">⭐⭐⭐⭐ (4 - ጥሩ)</option>
          <option value="3">⭐⭐⭐ (3 - መካከለኛ)</option>
          <option value="2">⭐⭐ (2 - ዝቅተኛ)</option>
          <option value="1">⭐ (1 - በጣም መጥፎ)</option>
        </select>
        <textarea id="fb_comment" placeholder="አስተያየትዎን እዚህ ይጻፉ..."></textarea>
        <button class="action" onclick="submitFeedback()">አስተያየት ላክ (AI Analysis)</button>
        <table>
          <tr><th>ታካሚ</th><th>ደረጃ</th><th>አስተያየት</th><th>AI ትንተና</th></tr>
          {% for f in tenant.feedbacks %}
          <tr><td>{{ f.patient }}</td><td>{{ f.rating }}/5</td><td>{{ f.comment }}</td><td>{{ f.sentiment }}</td></tr>
          {% endfor %}
        </table>
      </div>

      <div class="card">
        <h3>📹 4-Zone CCTV Security Hub (የሆስፒታል ደህንነት)</h3>
        <div class="cctv-grid">
          <div class="cctv-cam"><strong>CAM 01: ዋና መግቢያ</strong><span>● REC [LIVE AI]</span></div>
          <div class="cctv-cam"><strong>CAM 02: እናቶች & NICU</strong><span>● REC [LIVE AI]</span></div>
          <div class="cctv-cam"><strong>CAM 03: ፋርማሲ & መጋዘን</strong><span>● REC [LIVE AI]</span></div>
          <div class="cctv-cam"><strong>CAM 04: ላብራቶሪ</strong><span>● REC [LIVE AI]</span></div>
        </div>
      </div>
    </div>
  </div>

  <!-- TAB 6: SAAS MULTI-TENANT & BINI E-COMMERCE BRIDGE -->
  <div id="saas" class="section">
    <div class="grid">
      <div class="card">
        <h3>☁️ አዲስ ተከራይ ድርጅት መመዝገቢያ (Global SaaS Onboarding)</h3>
        <input id="t_name" placeholder="የሆስፒታሉ ወይም የክሊኒኩ ስም">
        <select id="t_country">
          {% for code, j in jurisdictions.items() %}
            <option value="{{ code }}">{{ j.name }} ({{ j.currency }})</option>
          {% endfor %}
        </select>
        <select id="t_plan">
          <option value="Global Enterprise SaaS">Global Enterprise SaaS (ሙሉ ጥቅል)</option>
          <option value="Clinic Standard">Clinic Standard</option>
        </select>
        <button class="action" onclick="createTenant()">አዲስ ተከራይ ፍጠር (Create Tenant)</button>
      </div>

      <div class="card">
        <h3>🔗 Bini E-Commerce API Integration Bridge</h3>
        <p style="color:#94a3b8;">ይህ ሲስተም ከ<strong>ቢኒ ኢ-ኮሜርስ (Bini E-Commerce)</strong> ጋር በቀጥታ የሚናበብበት API Endpoint ነው፦</p>
        <code style="display:block; background:#020617; padding:10px; border-radius:6px; color:#38bdf8;">GET /api/v1/ecommerce-sync?tenant_id={{ current_tenant_id }}</code>
        <p style="color:#94a3b8; margin-top:10px;">የፋርማሲ ክምችትን እና የደንበኛ እርካታ ውጤቶችን በቀጥታ ወደ ቢኒ ኢ-ኮሜርስ ያስተላልፋል።</p>
      </div>
    </div>
  </div>
</div>

<script>
const TENANT_ID = "{{ current_tenant_id }}";

function showTab(id, btn) {
  document.querySelectorAll('.section').forEach(s => s.classList.remove('active'));
  document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
  document.getElementById(id).classList.add('active');
  btn.classList.add('active');
}

async function changeTaxCountry() {
  const res = await fetch('/api/update_tax_country', {
    method: 'POST', headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({ tenant_id: TENANT_ID, country: document.getElementById('tax_country_select').value })
  });
  const data = await res.json();
  alert(data.message || data.error);
  location.reload();
}

async function registerPatient() {
  const res = await fetch('/api/register_patient', {
    method: 'POST', headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({
      tenant_id: TENANT_ID,
      name: document.getElementById('p_name').value,
      age: document.getElementById('p_age').value,
      pregnant: document.getElementById('p_preg').value,
      allergies: document.getElementById('p_allergy').value,
      lang: document.getElementById('p_lang').value
    })
  });
  const data = await res.json();
  if (data.error) return alert(data.error);
  document.getElementById('voice_status').innerText = "🔊 " + data.voice_text;
  if ('speechSynthesis' in window) {
    const msg = new SpeechSynthesisUtterance(data.voice_text);
    window.speechSynthesis.speak(msg);
  }
  setTimeout(() => location.reload(), 2500);
}

async function runSafetyCheck() {
  const res = await fetch('/api/safety_check', {
    method: 'POST', headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({
      age: document.getElementById('s_age').value,
      pregnant: document.getElementById('s_preg').value,
      allergies: document.getElementById('s_allergy').value,
      meds: document.getElementById('s_meds').value,
      glucose: document.getElementById('s_glu').value,
      potassium: document.getElementById('s_pot').value,
      hb: document.getElementById('s_hb').value
    })
  });
  const data = await res.json();
  const box = document.getElementById('safety_result');
  if (data.safe) {
    box.style.color = "#22c55e";
    box.innerHTML = "✅ SAFE: ምንም የመድኃኒት መጋጨት ወይም አስጊ ውጤት አልተገኘም።";
  } else {
    box.style.color = "#ef4444";
    box.innerHTML = data.alerts.join("<br>");
  }
}

async function dispenseAndBill() {
  const res = await fetch('/api/dispense_and_bill', {
    method: 'POST', headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({
      tenant_id: TENANT_ID,
      sku: document.getElementById('inv_sku').value,
      qty: document.getElementById('inv_qty').value
    })
  });
  const data = await res.json();
  alert(data.message || data.error);
  location.reload();
}

async function addAsset() {
  const res = await fetch('/api/add_asset', {
    method: 'POST', headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({
      tenant_id: TENANT_ID,
      name: document.getElementById('fa_name').value,
      cost: document.getElementById('fa_cost').value,
      salvage: document.getElementById('fa_salvage').value,
      life: document.getElementById('fa_life').value
    })
  });
  const data = await res.json();
  alert(data.message);
  location.reload();
}

async function submitFeedback() {
  const res = await fetch('/api/feedback', {
    method: 'POST', headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({
      tenant_id: TENANT_ID,
      patient: document.getElementById('fb_patient').value,
      rating: document.getElementById('fb_rating').value,
      comment: document.getElementById('fb_comment').value
    })
  });
  const data = await res.json();
  alert("AI Sentiment Result: " + data.sentiment);
  location.reload();
}

async function createTenant() {
  const res = await fetch('/api/create_tenant', {
    method: 'POST', headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({
      name: document.getElementById('t_name').value,
      country: document.getElementById('t_country').value,
      plan: document.getElementById('t_plan').value
    })
  });
  const data = await res.json();
  window.location = '/?tenant=' + data.tenant_id;
}
</script>
</body>
</html>
"""

if __name__ == "__main__":
    init_db()
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)
