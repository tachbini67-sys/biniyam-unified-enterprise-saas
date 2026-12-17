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
app.secret_key = os.environ.get("SECRET_KEY", "biniai_enterprise_v52_tibeb_v6_2026")

DATABASE_URL = os.environ.get("DATABASE_URL")
DB_NAME = os.environ.get("ERP_DB_NAME", "biniyam_enterprise_v52.db")

SUPPORTED_LANGS = ("am", "en")


def get_lang():
    q_lang = request.args.get("lang", "").strip().lower()
    if q_lang in SUPPORTED_LANGS:
        session["lang"] = q_lang
        return q_lang
    s_lang = str(session.get("lang", "am")).strip().lower()
    if s_lang in SUPPORTED_LANGS:
        return s_lang
    return "am"


@app.route("/set_lang/<lang_code>")
def set_lang(lang_code):
    code = (lang_code or "am").strip().lower()
    session["lang"] = code if code in SUPPORTED_LANGS else "am"
    next_url = request.args.get("next") or request.referrer or "/"
    if not next_url.startswith("/") or next_url.startswith("//"):
        next_url = "/"
    return redirect(next_url)


UI_STRINGS = {
    "am": {
        "login_title": "BINIAI Enterprise v5.2 - መግቢያ",
        "login_sub": "የተቀናጀ ክላውድ ERP፣ Tibeb BiniAI v6 ሆስፒታል፣ POS እና ሱቅ",
        "username_ph": "የተጠቃሚ ስም (admin)",
        "password_ph": "የይለፍ ቃል",
        "login_btn": "ግባ (Next -> 2FA)",
        "err_login": "የተሳሳተ የተጠቃሚ ስም ወይም የይለፍ ቃል!",
        "otp_title": "2FA ደህንነት ማረጋገጫ",
        "otp_heading": "2FA ማረጋገጫ",
        "otp_prompt": "የደህንነት ኮድዎን ከታች ያስገቡ፦",
        "otp_ph": "6-Digit OTP",
        "otp_btn": "አረጋግጥና ግባ",
        "err_otp": "የገባው የ2FA ኮድ ትክክል አይደለም!",
        "dash_title": "BINIAI Enterprise v5.2 - ማዕከላዊ ዳሽቦርድ",
        "hosp_link": "🏥 Tibeb Hospital (/hospital)",
        "hosp_full_link": "ሙሉ የሆስፒታል ክፍል ይክፈቱ (/hospital)",
        "store_link": "🛍️ Online Store",
        "tv_link": "📺 Smart TV Queue",
        "logout_link": "ውጣ (Logout)",
        "erp_dash_link": "ERP Dashboard",
        "stat_daily_sales": "የዕለቱ POS & Store ሽያጭ",
        "stat_income": "ጠቅላላ IFMIS ገቢ (Income)",
        "stat_expense": "ጠቅላላ IFMIS ወጪ (Expense)",
        "stat_net": "የተጣራ ሚዛን (Net Balance)",
        "stat_inv": "የዕቃ ክምችት (Inventory)",
        "stat_patients": "የሆስፒታል ታካሚዎች (Patients)",
        "low_label": "ዝቅተኛ",
        "inv_heading": "📦 የዕቃ እና መድኃኒት ክምችት ቁጥጥር (Inventory Management)",
        "sku_ph": "SKU (ለምሳሌ MED-005)",
        "item_name_ph": "የእቃው / መድኃኒቱ ስም",
        "cat_pharmacy": "Pharmacy",
        "cat_retail": "Retail / Shop",
        "unit_price_ph": "የአንዱ ዋጋ (ETB)",
        "stock_qty_ph": "ብዛት (Stock)",
        "add_inv_btn": "+ ወደ ክምችት አስገባ",
        "th_sku": "SKU",
        "th_item_name": "የእቃ ስም",
        "th_category": "ምድብ",
        "th_unit_price": "የአንዱ ዋጋ",
        "th_stock": "ቀሪ ክምችት (Stock)",
        "th_status": "ሁኔታ",
        "out_of_stock": "አልቋል (Out of Stock)",
        "low_stock": "⚠️ እያለቀ ነው (Low Stock)",
        "in_stock": "✅ በቂ ክምችት አለ",
        "pos_heading": "🛒 ፋርማሲ እና ሱቅ ሽያጭ (POS & Receipt Printing)",
        "print_daily_btn": "🖨️ የዕለት ሪፖርት አትም (Print Daily Report)",
        "select_item_opt": "-- ከክምችት እቃ ይምረጡ --",
        "rem_label": "ቀሪ",
        "qty_ph": "ብዛት",
        "cust_opt_ph": "የደንበኛ ስም (Optional)",
        "add_sale_btn": "+ ሽያጭ መዝግብና ከክምችት ቀንስ",
        "th_receipt": "ደረሰኝ ቁጥር",
        "th_customer": "ደንበኛ",
        "th_item": "እቃ",
        "th_qty": "ብዛት",
        "th_total": "ጠቅላላ ዋጋ",
        "th_source": "መንገድ",
        "th_time": "ጊዜ",
        "th_receipt_col": "ደረሰኝ",
        "receipt_btn": "🖨️ ደረሰኝ",
        "dash_hosp_heading": "🏥 የሆስፒታል ታካሚ መመዝገቢያ (Hospital EHR & Queue)",
        "mrn_ex_ph": "MRN (ለምሳሌ P-101)",
        "hosp_mrn_ex_ph": "MRN (ለምሳሌ P-201)",
        "patient_name_ph": "የታካሚ ሙሉ ስም",
        "age_ph": "ዕድሜ",
        "gender_male": "Male",
        "gender_female": "Female",
        "dept_opd": "OPD / General",
        "dept_mch": "MCH (እናቶችና ህጻናት)",
        "dept_rad_lab": "Radiology & Lab",
        "dept_emerg": "Emergency",
        "diag_note_ph": "ምርመራ / ማስታወሻ",
        "add_patient_btn": "+ ታካሚ መዝግብ",
        "th_mrn": "MRN",
        "th_name": "ስም",
        "th_age_gender": "ዕድሜ/ጾታ",
        "th_dept": "ክፍል",
        "th_triage": "Triage",
        "th_ai_triage": "AI Triage",
        "th_lang": "ቋንቋ",
        "th_call": "ጥሪ / Call",
        "call_btn": "🔊 ጥራ (Call)",
        "ledger_heading": "💰 የፋይናንስ መዝገብ (IFMIS Ledger)",
        "voucher_ph": "Voucher No",
        "desc_ph": "መግለጫ",
        "tx_income": "Income (ገቢ)",
        "tx_expense": "Expense (ወጪ)",
        "amount_ph": "መጠን (ETB)",
        "add_ledger_btn": "+ መዝግብ",
        "th_voucher": "Voucher",
        "th_desc": "መግለጫ",
        "th_type": "አይነት",
        "th_amount": "መጠን (ETB)",
        "hosp_title": "Tibeb BiniAI v6 - የሆስፒታል አስተዳደር (/hospital)",
        "hosp_header": "🏥 Tibeb BiniAI v6 —",
        "voice_label": "ባለ 6 ቋንቋ የድምጽ ጥሪ / ማስታወቂያ:",
        "hstat_total_p": "ጠቅላላ ታካሚዎች",
        "hstat_waiting": "በወረፋ ላይ (Waiting)",
        "hstat_rx": "የሐኪም ትዕዛዝ (Prescriptions)",
        "hstat_lab": "የላብራቶሪ ምርመራ (Lab)",
        "hstat_rad_mch": "Radiology & MCH",
        "reg_triage_heading": "🩺 የታካሚ ምዝገባ፣ AI Triage እና ባለ 6 ቋንቋ ጥሪ (Patient Registration & Triage)",
        "symptoms_ph": "ምልክቶች / ምርመራ (Symptoms / Diagnosis)",
        "rx_heading": "💊 የሐኪም ትዕዛዝ (E-Prescription)",
        "patient_mrn_ph": "Patient MRN",
        "patient_short_ph": "የታካሚ ስም",
        "doctor_ph": "የሐኪም ስም",
        "med_ph": "መድኃኒት (Medication)",
        "dosage_ph": "መጠን (Dosage, e.g. 500mg 2x/day)",
        "instr_ph": "መመሪያ (Instructions)",
        "add_rx_btn": "+ ትዕዛዝ መዝግብ",
        "th_doctor": "ሐኪም",
        "th_med": "መድኃኒት",
        "th_dosage": "መጠን",
        "th_instr": "መመሪያ",
        "th_date": "ቀን",
        "lab_heading": "🧪 የላብራቶሪ ምርመራ (Laboratory Tests)",
        "test_type_ph": "የምርመራ አይነት (e.g. CBC, Malaria RDT)",
        "result_ph": "ውጤት (Result)",
        "critical_chk": "Critical Alert",
        "add_lab_btn": "+ ላብራቶሪ መዝግብ",
        "th_test": "ምርመራ",
        "th_result": "ውጤት",
        "th_critical": "Critical",
        "rad_mch_heading": "🩻 ራዲዮሎጂ እና እናቶችና ህጻናት ክፍል (Radiology & MCH Records)",
        "scan_type_ph": "Scan Type (e.g. Chest X-Ray, Ultrasound)",
        "findings_ph": "Findings / ሪፖርት",
        "add_rad_btn": "+ Radiology መዝግብ",
        "mc_name_ph": "የእናት / የህጻን ስም",
        "visit_type_ph": "Visit Type (ANC / PNC / Vaccination)",
        "next_date_ph": "ቀጣይ ቀጠሮ (YYYY-MM-DD)",
        "notes_ph": "ማስታወሻ",
        "add_mch_btn": "+ MCH መዝግብ",
        "th_service_visit": "አገልግሎት / Visit",
        "th_res_appt": "ውጤት / ቀጠሮ",
        "lang_am": "አማርኛ",
        "lang_en": "English",
    },
    "en": {
        "login_title": "BINIAI Enterprise v5.2 - Login",
        "login_sub": "Unified Cloud ERP, Tibeb BiniAI v6 Hospital, POS & Store",
        "username_ph": "Username (admin)",
        "password_ph": "Password",
        "login_btn": "Sign In (Next -> 2FA)",
        "err_login": "Invalid username or password!",
        "otp_title": "2FA Security Verification",
        "otp_heading": "2FA Verification",
        "otp_prompt": "Enter your security verification code below:",
        "otp_ph": "6-Digit OTP",
        "otp_btn": "Verify & Continue",
        "err_otp": "The 2FA code entered is incorrect!",
        "dash_title": "BINIAI Enterprise v5.2 - Command Center",
        "hosp_link": "🏥 Tibeb Hospital (/hospital)",
        "hosp_full_link": "Open Full Hospital Module (/hospital)",
        "store_link": "🛍️ Online Store",
        "tv_link": "📺 Smart TV Queue",
        "logout_link": "Logout",
        "erp_dash_link": "ERP Dashboard",
        "stat_daily_sales": "Daily POS & Store Sales",
        "stat_income": "Total IFMIS Income",
        "stat_expense": "Total IFMIS Expense",
        "stat_net": "Net Balance",
        "stat_inv": "Inventory Items",
        "stat_patients": "Hospital Patients",
        "low_label": "Low",
        "inv_heading": "📦 Inventory & Pharmacy Stock Control",
        "sku_ph": "SKU (e.g. MED-005)",
        "item_name_ph": "Item / Medication Name",
        "cat_pharmacy": "Pharmacy",
        "cat_retail": "Retail / Shop",
        "unit_price_ph": "Unit Price (ETB)",
        "stock_qty_ph": "Stock Qty",
        "add_inv_btn": "+ Add to Inventory",
        "th_sku": "SKU",
        "th_item_name": "Item Name",
        "th_category": "Category",
        "th_unit_price": "Unit Price",
        "th_stock": "Stock Qty",
        "th_status": "Status",
        "out_of_stock": "Out of Stock",
        "low_stock": "⚠️ Low Stock",
        "in_stock": "✅ In Stock",
        "pos_heading": "🛒 Pharmacy & Retail POS + Receipt Printing",
        "print_daily_btn": "🖨️ Print Daily Report",
        "select_item_opt": "-- Select item from inventory --",
        "rem_label": "Left",
        "qty_ph": "Qty",
        "cust_opt_ph": "Customer Name (Optional)",
        "add_sale_btn": "+ Record Sale & Deduct Stock",
        "th_receipt": "Receipt No",
        "th_customer": "Customer",
        "th_item": "Item",
        "th_qty": "Qty",
        "th_total": "Total Price",
        "th_source": "Channel",
        "th_time": "Time",
        "th_receipt_col": "Receipt",
        "receipt_btn": "🖨️ Receipt",
        "dash_hosp_heading": "🏥 Hospital Patient Registration (EHR & Queue)",
        "mrn_ex_ph": "MRN (e.g. P-101)",
        "hosp_mrn_ex_ph": "MRN (e.g. P-201)",
        "patient_name_ph": "Patient Full Name",
        "age_ph": "Age",
        "gender_male": "Male",
        "gender_female": "Female",
        "dept_opd": "OPD / General",
        "dept_mch": "MCH (Maternal & Child)",
        "dept_rad_lab": "Radiology & Lab",
        "dept_emerg": "Emergency",
        "diag_note_ph": "Diagnosis / Notes",
        "add_patient_btn": "+ Register Patient",
        "th_mrn": "MRN",
        "th_name": "Name",
        "th_age_gender": "Age/Gender",
        "th_dept": "Department",
        "th_triage": "Triage",
        "th_ai_triage": "AI Triage",
        "th_lang": "Language",
        "th_call": "Call",
        "call_btn": "🔊 Call",
        "ledger_heading": "💰 Financial Ledger (IFMIS)",
        "voucher_ph": "Voucher No",
        "desc_ph": "Description",
        "tx_income": "Income (ገቢ)",
        "tx_expense": "Expense (ወጪ)",
        "amount_ph": "Amount (ETB)",
        "add_ledger_btn": "+ Record Entry",
        "th_voucher": "Voucher",
        "th_desc": "Description",
        "th_type": "Type",
        "th_amount": "Amount (ETB)",
        "hosp_title": "Tibeb BiniAI v6 - Hospital Management (/hospital)",
        "hosp_header": "🏥 Tibeb BiniAI v6 —",
        "voice_label": "6-Language Voice Call / Queue Alert:",
        "hstat_total_p": "Total Patients",
        "hstat_waiting": "Waiting in Queue",
        "hstat_rx": "Prescriptions",
        "hstat_lab": "Lab Tests",
        "hstat_rad_mch": "Radiology & MCH",
        "reg_triage_heading": "🩺 Patient Registration, AI Triage & 6-Language Call",
        "symptoms_ph": "Symptoms / Diagnosis",
        "rx_heading": "💊 E-Prescription",
        "patient_mrn_ph": "Patient MRN",
        "patient_short_ph": "Patient Name",
        "doctor_ph": "Doctor Name",
        "med_ph": "Medication",
        "dosage_ph": "Dosage (e.g. 500mg 2x/day)",
        "instr_ph": "Instructions",
        "add_rx_btn": "+ Save Prescription",
        "th_doctor": "Doctor",
        "th_med": "Medication",
        "th_dosage": "Dosage",
        "th_instr": "Instructions",
        "th_date": "Date",
        "lab_heading": "🧪 Laboratory Tests",
        "test_type_ph": "Test Type (e.g. CBC, Malaria RDT)",
        "result_ph": "Result",
        "critical_chk": "Critical Alert",
        "add_lab_btn": "+ Save Lab Test",
        "th_test": "Test",
        "th_result": "Result",
        "th_critical": "Critical",
        "rad_mch_heading": "🩻 Radiology & Maternal/Child Health (MCH)",
        "scan_type_ph": "Scan Type (e.g. Chest X-Ray, Ultrasound)",
        "findings_ph": "Findings / Report",
        "add_rad_btn": "+ Save Radiology",
        "mc_name_ph": "Mother / Child Name",
        "visit_type_ph": "Visit Type (ANC / PNC / Vaccination)",
        "next_date_ph": "Next Visit (YYYY-MM-DD)",
        "notes_ph": "Notes",
        "add_mch_btn": "+ Save MCH",
        "th_service_visit": "Service / Visit",
        "th_res_appt": "Result / Appointment",
        "lang_am": "አማርኛ",
        "lang_en": "English",
    },
}

LANG_TOGGLE_CSS = """
.lang-switch { display: inline-flex; align-items: center; gap: 4px; background: #0f172a; padding: 3px; border-radius: 8px; border: 1px solid #475569; }
.lang-btn { padding: 5px 10px; border-radius: 6px; text-decoration: none; font-size: 12px; font-weight: bold; color: #94a3b8; }
.lang-btn.active { background: #0284c7; color: #ffffff; }
"""

LANG_TOGGLE_HTML = """
<div class="lang-switch" aria-label="Language toggle">
  <a href="/set_lang/am?next={{ request.full_path }}" class="lang-btn {% if lang == 'am' %}active{% endif %}">{{ t['lang_am'] }}</a>
  <a href="/set_lang/en?next={{ request.full_path }}" class="lang-btn {% if lang == 'en' %}active{% endif %}">{{ t['lang_en'] }}</a>
</div>
"""


@app.context_processor
def inject_i18n():
    lang = get_lang()
    return {
        "lang": lang,
        "html_lang": lang,
        "t": UI_STRINGS.get(lang, UI_STRINGS["am"]),
    }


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

    def rollback(self):
        self.conn.rollback()

    def close(self):
        self.conn.close()


def get_db():
    if DATABASE_URL and psycopg2:
        url = DATABASE_URL
        if url.startswith("postgres://"):
            url = url.replace("postgres://", "postgresql://", 1)
        conn = psycopg2.connect(url)
        return DBWrapper(conn, is_pg=True)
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
            triage_level TEXT DEFAULT 'Standard',
            call_lang TEXT DEFAULT 'Amharic',
            status TEXT DEFAULT 'Waiting',
            created_at TEXT
        )
    """)
    db.execute("""
        CREATE TABLE IF NOT EXISTS prescriptions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tenant_id INTEGER DEFAULT 1,
            patient_mrn TEXT,
            patient_name TEXT,
            doctor_name TEXT,
            medication TEXT,
            dosage TEXT,
            instructions TEXT,
            created_at TEXT
        )
    """)
    db.execute("""
        CREATE TABLE IF NOT EXISTS lab_tests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tenant_id INTEGER DEFAULT 1,
            patient_mrn TEXT,
            patient_name TEXT,
            test_type TEXT,
            result TEXT DEFAULT 'Pending',
            is_critical INTEGER DEFAULT 0,
            tested_at TEXT
        )
    """)
    db.execute("""
        CREATE TABLE IF NOT EXISTS radiology_scans (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tenant_id INTEGER DEFAULT 1,
            patient_mrn TEXT,
            patient_name TEXT,
            scan_type TEXT,
            findings TEXT,
            created_at TEXT
        )
    """)
    db.execute("""
        CREATE TABLE IF NOT EXISTS mch_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tenant_id INTEGER DEFAULT 1,
            mother_child_name TEXT,
            visit_type TEXT,
            next_date TEXT,
            notes TEXT,
            created_at TEXT
        )
    """)
    db.execute("""
        CREATE TABLE IF NOT EXISTS inventory (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tenant_id INTEGER DEFAULT 1,
            sku TEXT,
            item_name TEXT NOT NULL,
            category TEXT,
            unit_price REAL NOT NULL,
            stock_qty INTEGER NOT NULL,
            updated_at TEXT
        )
    """)
    db.execute("""
        CREATE TABLE IF NOT EXISTS pos_sales (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tenant_id INTEGER DEFAULT 1,
            receipt_no TEXT,
            customer_name TEXT DEFAULT 'Walk-in Customer',
            item_name TEXT,
            category TEXT,
            qty INTEGER,
            total_price REAL,
            source TEXT DEFAULT 'POS',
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

    if not db.is_pg:
        p_cols = [r["name"] for r in db.execute("PRAGMA table_info(patients)").fetchall()]
        if "triage_level" not in p_cols:
            db.execute("ALTER TABLE patients ADD COLUMN triage_level TEXT DEFAULT 'Standard'")
        if "call_lang" not in p_cols:
            db.execute("ALTER TABLE patients ADD COLUMN call_lang TEXT DEFAULT 'Amharic'")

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

    cur = db.execute("SELECT id FROM inventory LIMIT 1")
    if not cur.fetchone():
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
        db.execute(
            "INSERT INTO inventory (tenant_id, sku, item_name, category, unit_price, stock_qty, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (1, "MED-001", "Amoxicillin 500mg", "Pharmacy", 180.0, 45, now_str)
        )
        db.execute(
            "INSERT INTO inventory (tenant_id, sku, item_name, category, unit_price, stock_qty, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (1, "SHP-002", "Digital Thermometer", "Retail / Shop", 450.0, 12, now_str)
        )

    db.commit()
    db.close()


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


def compute_triage_advice(symptoms, age=0):
    text = (symptoms or "").lower()
    urgent_keywords = [
        "chest pain", "shortness of breath", "breathing", "bleeding", "unconscious",
        "fainting", "stroke", "seizure", "severe pain", "high fever", "trauma",
        "የደረት ህመም", "መተንፈስ", "ደም መፍሰስ", "ራስ መሳት", "ከፍተኛ ትኩሳት", "አደጋ"
    ]
    if any(k in text for k in urgent_keywords) or age >= 65:
        return ("Urgent / Priority", "Immediate clinical triage & vital signs check recommended.")
    if any(w in text for w in ["cough", "fever", "headache", "malaria", "ሳል", "ራስ ምታት", "ትኩሳት"]):
        return ("Moderate", "Routine OPD evaluation; check temperature and hydration.")
    return ("Standard", "Standard OPD registration and general consultation.")


def get_voice_call_phrase(patient_name, department, lang):
    dept_map = {
        "Amharic": f"ታካሚ {patient_name}፣ እባክዎ ወደ {department} ይግቡ።",
        "Afaan Oromo": f"Dhukkubsataan {patient_name}, maaloo gara {department} seenaa.",
        "Soomaali": f"Bukaan {patient_name}, fadlan u gudub {department}.",
        "Tigrigna": f"ሕሙም {patient_name}፣ በጃኹም ናብ {department} ይእተዉ።",
        "Afar": f"Buxa {patient_name}, {department} fan culay.",
        "English": f"Patient {patient_name}, please proceed to {department}."
    }
    return dept_map.get(lang, dept_map["English"])


LOGIN_HTML = """
<!DOCTYPE html>
<html lang="{{ html_lang }}">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{ t['login_title'] }}</title>
    <style>
        body { font-family: 'Segoe UI', sans-serif; background: #0b1120; color: #f8fafc; display: flex; justify-content: center; align-items: center; height: 100vh; margin: 0; }
        .card { background: #1e293b; padding: 35px; border-radius: 14px; width: 360px; box-shadow: 0 10px 30px rgba(0,0,0,0.5); border: 1px solid #334155; }
        .top-bar { display: flex; justify-content: flex-end; margin-bottom: 10px; }
        h2 { margin: 0 0 8px; color: #38bdf8; text-align: center; }
        p.sub { text-align: center; color: #94a3b8; font-size: 13px; margin-bottom: 24px; }
        input { width: 100%; padding: 12px; margin-bottom: 15px; border-radius: 8px; border: 1px solid #475569; background: #0f172a; color: #fff; box-sizing: border-box; }
        button { width: 100%; padding: 12px; background: #0284c7; color: #fff; border: none; border-radius: 8px; font-weight: bold; cursor: pointer; font-size: 15px; }
        button:hover { background: #0369a1; }
        .err { background: #7f1d1d; color: #fecaca; padding: 10px; border-radius: 8px; margin-bottom: 15px; font-size: 13px; text-align: center; }
        .badge { display: inline-block; background: #064e3b; color: #6ee7b7; padding: 3px 8px; border-radius: 6px; font-size: 11px; margin-top: 12px; }
        .links { display: flex; justify-content: space-between; margin-top: 15px; font-size: 13px; }
        .links a { color: #38bdf8; text-decoration: none; }

.lang-switch { display: inline-flex; align-items: center; gap: 4px; background: #0f172a; padding: 3px; border-radius: 8px; border: 1px solid #475569; }
.lang-btn { padding: 5px 10px; border-radius: 6px; text-decoration: none; font-size: 12px; font-weight: bold; color: #94a3b8; }
.lang-btn.active { background: #0284c7; color: #ffffff; }

    </style>
</head>
<body>
    <div class="card">
        <div class="top-bar">
<div class="lang-switch" aria-label="Language toggle">
  <a href="/set_lang/am?next={{ request.full_path }}" class="lang-btn {% if lang == 'am' %}active{% endif %}">{{ t['lang_am'] }}</a>
  <a href="/set_lang/en?next={{ request.full_path }}" class="lang-btn {% if lang == 'en' %}active{% endif %}">{{ t['lang_en'] }}</a>
</div>
</div>
        <h2>BINIAI Enterprise v5.2</h2>
        <p class="sub">{{ t['login_sub'] }}</p>
        {% if error %}<div class="err">{{ error }}</div>{% endif %}
        <form method="POST">
            <input type="text" name="username" placeholder="{{ t['username_ph'] }}" required>
            <input type="password" name="password" placeholder="{{ t['password_ph'] }}" required>
            <button type="submit">{{ t['login_btn'] }}</button>
        </form>
        <div class="links">
            <a href="/hospital">{{ t['hosp_link'] }}</a>
            <a href="/store">{{ t['store_link'] }}</a>
        </div>
        <div style="text-align:center;"><span class="badge">DB: {{ db_mode }}</span></div>
    </div>
</body>
</html>
"""

OTP_HTML = """
<!DOCTYPE html>
<html lang="{{ html_lang }}">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{ t['otp_title'] }}</title>
    <style>
        body { font-family: 'Segoe UI', sans-serif; background: #0b1120; color: #f8fafc; display: flex; justify-content: center; align-items: center; height: 100vh; margin: 0; }
        .card { background: #1e293b; padding: 35px; border-radius: 14px; width: 360px; box-shadow: 0 10px 30px rgba(0,0,0,0.5); border: 1px solid #334155; text-align: center; }
        .top-bar { display: flex; justify-content: flex-end; margin-bottom: 10px; }
        h2 { color: #38bdf8; margin-bottom: 10px; }
        .code-box { background: #0f172a; border: 1px dashed #38bdf8; padding: 12px; font-size: 22px; letter-spacing: 5px; font-weight: bold; color: #38bdf8; border-radius: 8px; margin: 15px 0; }
        input { width: 100%; padding: 12px; margin-bottom: 15px; border-radius: 8px; border: 1px solid #475569; background: #0f172a; color: #fff; text-align: center; font-size: 18px; letter-spacing: 4px; box-sizing: border-box; }
        button { width: 100%; padding: 12px; background: #16a34a; color: #fff; border: none; border-radius: 8px; font-weight: bold; cursor: pointer; }
        .err { background: #7f1d1d; color: #fecaca; padding: 10px; border-radius: 8px; margin-bottom: 15px; font-size: 13px; }

.lang-switch { display: inline-flex; align-items: center; gap: 4px; background: #0f172a; padding: 3px; border-radius: 8px; border: 1px solid #475569; }
.lang-btn { padding: 5px 10px; border-radius: 6px; text-decoration: none; font-size: 12px; font-weight: bold; color: #94a3b8; }
.lang-btn.active { background: #0284c7; color: #ffffff; }

    </style>
</head>
<body>
    <div class="card">
        <div class="top-bar">
<div class="lang-switch" aria-label="Language toggle">
  <a href="/set_lang/am?next={{ request.full_path }}" class="lang-btn {% if lang == 'am' %}active{% endif %}">{{ t['lang_am'] }}</a>
  <a href="/set_lang/en?next={{ request.full_path }}" class="lang-btn {% if lang == 'en' %}active{% endif %}">{{ t['lang_en'] }}</a>
</div>
</div>
        <h2>{{ t['otp_heading'] }}</h2>
        <p style="color:#94a3b8;font-size:13px;">{{ t['otp_prompt'] }}</p>
        <div class="code-box">{{ demo_otp }}</div>
        {% if error %}<div class="err">{{ error }}</div>{% endif %}
        <form method="POST">
            <input type="text" name="otp" placeholder="{{ t['otp_ph'] }}" maxlength="6" required>
            <button type="submit">{{ t['otp_btn'] }}</button>
        </form>
    </div>
</body>
</html>
"""

DASHBOARD_HTML = """
<!DOCTYPE html>
<html lang="{{ html_lang }}">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{ t['dash_title'] }}</title>
    <style>
        body { font-family: 'Segoe UI', sans-serif; background: #0b1120; color: #f8fafc; margin: 0; }
        header { background: #1e293b; padding: 15px 25px; display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid #334155; flex-wrap: wrap; gap: 10px; }
        header h1 { margin: 0; font-size: 20px; color: #38bdf8; }
        .container { max-width: 1250px; margin: 25px auto; padding: 0 20px; }
        .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 15px; margin-bottom: 25px; }
        .stat { background: #1e293b; padding: 20px; border-radius: 12px; border: 1px solid #334155; }
        .stat h3 { margin: 0; font-size: 13px; color: #94a3b8; }
        .stat p { margin: 8px 0 0; font-size: 24px; font-weight: bold; color: #38bdf8; }
        .panel { background: #1e293b; padding: 20px; border-radius: 12px; border: 1px solid #334155; margin-bottom: 20px; overflow-x: auto; }
        .panel h2 { margin-top: 0; font-size: 17px; color: #e2e8f0; border-bottom: 1px solid #334155; padding-bottom: 10px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px; }
        form.inline { display: flex; flex-wrap: wrap; gap: 10px; margin-bottom: 15px; }
        input, select { padding: 10px; border-radius: 6px; border: 1px solid #475569; background: #0f172a; color: #fff; }
        button { padding: 10px 18px; background: #0284c7; color: #fff; border: none; border-radius: 6px; cursor: pointer; font-weight: bold; }
        button:hover { background: #0369a1; }
        .print-btn { background: #475569; font-size: 13px; padding: 7px 14px; }
        table { width: 100%; border-collapse: collapse; font-size: 14px; }
        th, td { padding: 10px; text-align: left; border-bottom: 1px solid #334155; }
        th { color: #94a3b8; }
        a.btn { background: #dc2626; color: #fff; padding: 8px 14px; border-radius: 6px; text-decoration: none; font-size: 13px; }
        a.hosp { background: #0284c7; color: #fff; padding: 8px 14px; border-radius: 6px; text-decoration: none; font-size: 13px; font-weight: bold; }
        a.tv { background: #7c3aed; color: #fff; padding: 8px 14px; border-radius: 6px; text-decoration: none; font-size: 13px; }
        a.store { background: #059669; color: #fff; padding: 8px 14px; border-radius: 6px; text-decoration: none; font-size: 13px; }
        a.rcpt { background: #334155; color: #38bdf8; padding: 5px 10px; border-radius: 5px; text-decoration: none; font-size: 12px; font-weight: bold; }
        .low-stock { color: #f87171; font-weight: bold; }
        .ok-stock { color: #4ade80; font-weight: bold; }
        .alert { background: #064e3b; color: #6ee7b7; padding: 12px; border-radius: 8px; margin-bottom: 20px; border: 1px solid #059669; }
        .warn { background: #7f1d1d; color: #fecaca; padding: 12px; border-radius: 8px; margin-bottom: 20px; border: 1px solid #dc2626; }

.lang-switch { display: inline-flex; align-items: center; gap: 4px; background: #0f172a; padding: 3px; border-radius: 8px; border: 1px solid #475569; }
.lang-btn { padding: 5px 10px; border-radius: 6px; text-decoration: none; font-size: 12px; font-weight: bold; color: #94a3b8; }
.lang-btn.active { background: #0284c7; color: #ffffff; }

        @media print {
            header, form.inline, a.btn, a.hosp, a.tv, a.store, a.rcpt, .print-btn, .lang-switch { display: none !important; }
            body { background: #fff; color: #000; }
            .panel, .stat { border: 1px solid #ccc; background: #fff; color: #000; }
            th, td { border-bottom: 1px solid #ccc; color: #000; }
        }
    </style>
</head>
<body>
    <header>
        <h1>BINIAI Enterprise v5.2 — {{ tenant['name'] }}</h1>
        <div style="display:flex; gap:8px; flex-wrap:wrap; align-items:center;">

<div class="lang-switch" aria-label="Language toggle">
  <a href="/set_lang/am?next={{ request.full_path }}" class="lang-btn {% if lang == 'am' %}active{% endif %}">{{ t['lang_am'] }}</a>
  <a href="/set_lang/en?next={{ request.full_path }}" class="lang-btn {% if lang == 'en' %}active{% endif %}">{{ t['lang_en'] }}</a>
</div>

            <a href="/hospital" class="hosp">{{ t['hosp_link'] }}</a>
            <a href="/store" target="_blank" class="store">{{ t['store_link'] }}</a>
            <a href="/tv" target="_blank" class="tv">{{ t['tv_link'] }}</a>
            <a href="/logout" class="btn">{{ t['logout_link'] }}</a>
        </div>
    </header>
    <div class="container">
        {% if msg %}<div class="alert">{{ msg }}</div>{% endif %}
        {% if err %}<div class="warn">{{ err }}</div>{% endif %}

        <div class="grid">
            <div class="stat">
                <h3>{{ t['stat_daily_sales'] }}</h3>
                <p>{{ "%.2f"|format(daily_sales_total) }} ETB</p>
            </div>
            <div class="stat">
                <h3>{{ t['stat_income'] }}</h3>
                <p style="color:#4ade80;">{{ "%.2f"|format(total_income) }} ETB</p>
            </div>
            <div class="stat">
                <h3>{{ t['stat_expense'] }}</h3>
                <p style="color:#f87171;">{{ "%.2f"|format(total_expense) }} ETB</p>
            </div>
            <div class="stat">
                <h3>{{ t['stat_net'] }}</h3>
                <p>{{ "%.2f"|format(total_income - total_expense) }} ETB</p>
            </div>
            <div class="stat">
                <h3>{{ t['stat_inv'] }}</h3>
                <p>{{ inventory|length }} <span style="font-size:14px; color:#f87171;">({{ low_stock_count }} {{ t['low_label'] }})</span></p>
            </div>
            <div class="stat">
                <h3>{{ t['stat_patients'] }}</h3>
                <p style="color:#a78bfa;">{{ patients|length }}</p>
            </div>
        </div>

        <div class="panel">
            <h2>{{ t['inv_heading'] }}</h2>
            <form method="POST" action="/add_inventory" class="inline">
                <input type="text" name="sku" placeholder="{{ t['sku_ph'] }}" required style="width:140px;">
                <input type="text" name="item_name" placeholder="{{ t['item_name_ph'] }}" required>
                <select name="category">
                    <option>{{ t['cat_pharmacy'] }}</option>
                    <option>{{ t['cat_retail'] }}</option>
                </select>
                <input type="number" step="0.01" name="unit_price" placeholder="{{ t['unit_price_ph'] }}" required style="width:140px;">
                <input type="number" name="stock_qty" placeholder="{{ t['stock_qty_ph'] }}" required style="width:120px;">
                <button type="submit">{{ t['add_inv_btn'] }}</button>
            </form>
            <table>
                <tr><th>{{ t['th_sku'] }}</th><th>{{ t['th_item_name'] }}</th><th>{{ t['th_category'] }}</th><th>{{ t['th_unit_price'] }}</th><th>{{ t['th_stock'] }}</th><th>{{ t['th_status'] }}</th></tr>
                {% for item in inventory %}
                <tr>
                    <td>{{ item['sku'] }}</td>
                    <td>{{ item['item_name'] }}</td>
                    <td>{{ item['category'] }}</td>
                    <td>{{ "%.2f"|format(item['unit_price']) }} ETB</td>
                    <td>{{ item['stock_qty'] }}</td>
                    <td>
                        {% if item['stock_qty'] <= 0 %}
                            <span class="low-stock">{{ t['out_of_stock'] }}</span>
                        {% elif item['stock_qty'] <= 5 %}
                            <span class="low-stock">{{ t['low_stock'] }}</span>
                        {% else %}
                            <span class="ok-stock">{{ t['in_stock'] }}</span>
                        {% endif %}
                    </td>
                </tr>
                {% endfor %}
            </table>
        </div>

        <div class="panel">
            <h2>
                <span>{{ t['pos_heading'] }}</span>
                <button type="button" class="print-btn" onclick="window.print()">{{ t['print_daily_btn'] }}</button>
            </h2>
            <form method="POST" action="/add_sale" class="inline">
                <select name="inventory_id" required>
                    <option value="">{{ t['select_item_opt'] }}</option>
                    {% for item in inventory %}
                        {% if item['stock_qty'] > 0 %}
                        <option value="{{ item['id'] }}">{{ item['item_name'] }} ({{ item['unit_price'] }} ETB - {{ t['rem_label'] }}: {{ item['stock_qty'] }})</option>
                        {% endif %}
                    {% endfor %}
                </select>
                <input type="number" name="qty" placeholder="{{ t['qty_ph'] }}" value="1" min="1" required style="width:80px;">
                <input type="text" name="customer_name" placeholder="{{ t['cust_opt_ph'] }}">
                <button type="submit">{{ t['add_sale_btn'] }}</button>
            </form>
            <table>
                <tr><th>{{ t['th_receipt'] }}</th><th>{{ t['th_customer'] }}</th><th>{{ t['th_item'] }}</th><th>{{ t['th_qty'] }}</th><th>{{ t['th_total'] }}</th><th>{{ t['th_source'] }}</th><th>{{ t['th_time'] }}</th><th>{{ t['th_receipt_col'] }}</th></tr>
                {% for s in sales %}
                <tr>
                    <td>{{ s['receipt_no'] }}</td>
                    <td>{{ s['customer_name'] }}</td>
                    <td>{{ s['item_name'] }}</td>
                    <td>{{ s['qty'] }}</td>
                    <td>{{ "%.2f"|format(s['total_price']) }} ETB</td>
                    <td>{{ s['source'] }}</td>
                    <td>{{ s['created_at'] }}</td>
                    <td><a href="/receipt/{{ s['id'] }}" target="_blank" class="rcpt">{{ t['receipt_btn'] }}</a></td>
                </tr>
                {% endfor %}
            </table>
        </div>

        <div class="panel">
            <h2>
                <span>{{ t['dash_hosp_heading'] }}</span>
                <a href="/hospital" class="hosp">{{ t['hosp_full_link'] }}</a>
            </h2>
            <form method="POST" action="/add_patient" class="inline">
                <input type="text" name="mrn" placeholder="{{ t['mrn_ex_ph'] }}" required>
                <input type="text" name="full_name" placeholder="{{ t['patient_name_ph'] }}" required>
                <input type="number" name="age" placeholder="{{ t['age_ph'] }}" required style="width:80px;">
                <select name="gender"><option>{{ t['gender_male'] }}</option><option>{{ t['gender_female'] }}</option></select>
                <select name="department">
                    <option>{{ t['dept_opd'] }}</option>
                    <option>{{ t['dept_mch'] }}</option>
                    <option>{{ t['dept_rad_lab'] }}</option>
                    <option>{{ t['dept_emerg'] }}</option>
                </select>
                <input type="text" name="diagnosis" placeholder="{{ t['diag_note_ph'] }}">
                <button type="submit">{{ t['add_patient_btn'] }}</button>
            </form>
            <table>
                <tr><th>{{ t['th_mrn'] }}</th><th>{{ t['th_name'] }}</th><th>{{ t['th_age_gender'] }}</th><th>{{ t['th_dept'] }}</th><th>{{ t['th_triage'] }}</th><th>{{ t['th_status'] }}</th></tr>
                {% for p in patients %}
                <tr><td>{{ p['mrn'] }}</td><td>{{ p['full_name'] }}</td><td>{{ p['age'] }} / {{ p['gender'] }}</td><td>{{ p['department'] }}</td><td>{{ p['triage_level'] or 'Standard' }}</td><td>{{ p['status'] }}</td></tr>
                {% endfor %}
            </table>
        </div>

        <div class="panel">
            <h2>{{ t['ledger_heading'] }}</h2>
            <form method="POST" action="/add_ledger" class="inline">
                <input type="text" name="voucher_no" placeholder="{{ t['voucher_ph'] }}" required>
                <input type="text" name="description" placeholder="{{ t['desc_ph'] }}" required>
                <select name="tx_type"><option>{{ t['tx_income'] }}</option><option>{{ t['tx_expense'] }}</option></select>
                <input type="number" step="0.01" name="amount" placeholder="{{ t['amount_ph'] }}" required>
                <button type="submit">{{ t['add_ledger_btn'] }}</button>
            </form>
            <table>
                <tr><th>{{ t['th_voucher'] }}</th><th>{{ t['th_desc'] }}</th><th>{{ t['th_type'] }}</th><th>{{ t['th_amount'] }}</th><th>{{ t['th_time'] }}</th></tr>
                {% for l in ledger %}
                <tr><td>{{ l['voucher_no'] }}</td><td>{{ l['description'] }}</td><td>{{ l['tx_type'] }}</td><td>{{ "%.2f"|format(l['amount']) }}</td><td>{{ l['created_at'] }}</td></tr>
                {% endfor %}
            </table>
        </div>
    </div>
</body>
</html>
"""

HOSPITAL_HTML = """
<!DOCTYPE html>
<html lang="{{ html_lang }}">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{ t['hosp_title'] }}</title>
    <style>
        body { font-family: 'Segoe UI', sans-serif; background: #0b1120; color: #f8fafc; margin: 0; }
        header { background: #1e293b; padding: 15px 25px; display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid #334155; flex-wrap: wrap; gap: 10px; }
        header h1 { margin: 0; font-size: 20px; color: #38bdf8; }
        .container { max-width: 1250px; margin: 25px auto; padding: 0 20px; }
        .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr)); gap: 15px; margin-bottom: 25px; }
        .stat { background: #1e293b; padding: 18px; border-radius: 12px; border: 1px solid #334155; }
        .stat h3 { margin: 0; font-size: 13px; color: #94a3b8; }
        .stat p { margin: 8px 0 0; font-size: 24px; font-weight: bold; color: #38bdf8; }
        .panel { background: #1e293b; padding: 20px; border-radius: 12px; border: 1px solid #334155; margin-bottom: 20px; overflow-x: auto; }
        .panel h2 { margin-top: 0; font-size: 17px; color: #e2e8f0; border-bottom: 1px solid #334155; padding-bottom: 10px; }
        form.inline { display: flex; flex-wrap: wrap; gap: 10px; margin-bottom: 15px; }
        input, select { padding: 10px; border-radius: 6px; border: 1px solid #475569; background: #0f172a; color: #fff; }
        button { padding: 10px 16px; background: #0284c7; color: #fff; border: none; border-radius: 6px; cursor: pointer; font-weight: bold; }
        button:hover { background: #0369a1; }
        .call-btn { background: #16a34a; padding: 6px 12px; font-size: 12px; }
        .crit-btn { background: #d97706; padding: 6px 12px; font-size: 12px; }
        table { width: 100%; border-collapse: collapse; font-size: 14px; }
        th, td { padding: 10px; text-align: left; border-bottom: 1px solid #334155; }
        th { color: #94a3b8; }
        a.nav-link { background: #334155; color: #fff; padding: 8px 14px; border-radius: 6px; text-decoration: none; font-size: 13px; }
        a.tv { background: #7c3aed; color: #fff; padding: 8px 14px; border-radius: 6px; text-decoration: none; font-size: 13px; }
        .urgent { color: #f87171; font-weight: bold; }
        .moderate { color: #fbbf24; font-weight: bold; }
        .standard { color: #4ade80; font-weight: bold; }
        .alert { background: #064e3b; color: #6ee7b7; padding: 12px; border-radius: 8px; margin-bottom: 20px; border: 1px solid #059669; }
        .voice-box { background: #0f172a; border: 1px solid #38bdf8; color: #bae6fd; padding: 12px 16px; border-radius: 8px; margin-bottom: 20px; font-size: 14px; }

.lang-switch { display: inline-flex; align-items: center; gap: 4px; background: #0f172a; padding: 3px; border-radius: 8px; border: 1px solid #475569; }
.lang-btn { padding: 5px 10px; border-radius: 6px; text-decoration: none; font-size: 12px; font-weight: bold; color: #94a3b8; }
.lang-btn.active { background: #0284c7; color: #ffffff; }

    </style>
</head>
<body>
    <header>
        <h1>{{ t['hosp_header'] }} {{ tenant['name'] }} (/hospital)</h1>
        <div style="display:flex; gap:8px; flex-wrap:wrap; align-items:center;">

<div class="lang-switch" aria-label="Language toggle">
  <a href="/set_lang/am?next={{ request.full_path }}" class="lang-btn {% if lang == 'am' %}active{% endif %}">{{ t['lang_am'] }}</a>
  <a href="/set_lang/en?next={{ request.full_path }}" class="lang-btn {% if lang == 'en' %}active{% endif %}">{{ t['lang_en'] }}</a>
</div>

            <a href="/dashboard" class="nav-link">{{ t['erp_dash_link'] }}</a>
            <a href="/tv" target="_blank" class="tv">{{ t['tv_link'] }}</a>
            <a href="/store" target="_blank" class="nav-link">{{ t['store_link'] }}</a>
        </div>
    </header>
    <div class="container">
        {% if msg %}<div class="alert">{{ msg }}</div>{% endif %}
        {% if voice_phrase %}
        <div class="voice-box" id="voiceAnnouncement">
            🔊 <strong>{{ t['voice_label'] }}</strong> <span id="voiceText">{{ voice_phrase }}</span>
        </div>
        {% endif %}

        <div class="grid">
            <div class="stat">
                <h3>{{ t['hstat_total_p'] }}</h3>
                <p>{{ patients|length }}</p>
            </div>
            <div class="stat">
                <h3>{{ t['hstat_waiting'] }}</h3>
                <p style="color:#fbbf24;">{{ waiting_count }}</p>
            </div>
            <div class="stat">
                <h3>{{ t['hstat_rx'] }}</h3>
                <p style="color:#4ade80;">{{ prescriptions|length }}</p>
            </div>
            <div class="stat">
                <h3>{{ t['hstat_lab'] }}</h3>
                <p style="color:#38bdf8;">{{ lab_tests|length }}</p>
            </div>
            <div class="stat">
                <h3>{{ t['hstat_rad_mch'] }}</h3>
                <p style="color:#c084fc;">{{ radiology|length + mch_records|length }}</p>
            </div>
        </div>

        <div class="panel">
            <h2>{{ t['reg_triage_heading'] }}</h2>
            <form method="POST" action="/hospital/patients" class="inline">
                <input type="text" name="mrn" placeholder="{{ t['hosp_mrn_ex_ph'] }}" required style="width:120px;">
                <input type="text" name="full_name" placeholder="{{ t['patient_name_ph'] }}" required>
                <input type="number" name="age" placeholder="{{ t['age_ph'] }}" required style="width:80px;">
                <select name="gender">
                    <option>{{ t['gender_male'] }}</option>
                    <option>{{ t['gender_female'] }}</option>
                </select>
                <select name="department">
                    <option>{{ t['dept_opd'] }}</option>
                    <option>{{ t['dept_mch'] }}</option>
                    <option>{{ t['dept_rad_lab'] }}</option>
                    <option>{{ t['dept_emerg'] }}</option>
                </select>
                <select name="call_lang">
                    <option>Amharic</option>
                    <option>Afaan Oromo</option>
                    <option>Soomaali</option>
                    <option>Tigrigna</option>
                    <option>Afar</option>
                    <option>English</option>
                </select>
                <input type="text" name="symptoms" placeholder="{{ t['symptoms_ph'] }}" style="min-width:220px;">
                <button type="submit">{{ t['add_patient_btn'] }}</button>
            </form>
            <table>
                <tr>
                    <th>{{ t['th_mrn'] }}</th>
                    <th>{{ t['th_name'] }}</th>
                    <th>{{ t['th_age_gender'] }}</th>
                    <th>{{ t['th_dept'] }}</th>
                    <th>{{ t['th_ai_triage'] }}</th>
                    <th>{{ t['th_lang'] }}</th>
                    <th>{{ t['th_status'] }}</th>
                    <th>{{ t['th_call'] }}</th>
                </tr>
                {% for p in patients %}
                <tr>
                    <td>{{ p['mrn'] }}</td>
                    <td>{{ p['full_name'] }}</td>
                    <td>{{ p['age'] }} / {{ p['gender'] }}</td>
                    <td>{{ p['department'] }}</td>
                    <td>
                        {% set t_lvl = p['triage_level'] or 'Standard' %}
                        {% if 'Urgent' in t_lvl %}
                            <span class="urgent">🚨 {{ t_lvl }}</span>
                        {% elif 'Moderate' in t_lvl %}
                            <span class="moderate">⚠️ {{ t_lvl }}</span>
                        {% else %}
                            <span class="standard">✅ {{ t_lvl }}</span>
                        {% endif %}
                    </td>
                    <td>{{ p['call_lang'] or 'Amharic' }}</td>
                    <td>{{ p['status'] }}</td>
                    <td>
                        <form method="POST" action="/hospital/call/{{ p['id'] }}" style="display:inline;">
                            <button type="submit" class="call-btn">{{ t['call_btn'] }}</button>
                        </form>
                    </td>
                </tr>
                {% endfor %}
            </table>
        </div>

        <div class="panel">
            <h2>{{ t['rx_heading'] }}</h2>
            <form method="POST" action="/hospital/prescriptions" class="inline">
                <input type="text" name="patient_mrn" placeholder="{{ t['patient_mrn_ph'] }}" required style="width:120px;">
                <input type="text" name="patient_name" placeholder="{{ t['patient_short_ph'] }}" required>
                <input type="text" name="doctor_name" placeholder="{{ t['doctor_ph'] }}" value="Dr. Biniyam" required style="width:140px;">
                <input type="text" name="medication" placeholder="{{ t['med_ph'] }}" required>
                <input type="text" name="dosage" placeholder="{{ t['dosage_ph'] }}" required>
                <input type="text" name="instructions" placeholder="{{ t['instr_ph'] }}">
                <button type="submit">{{ t['add_rx_btn'] }}</button>
            </form>
            <table>
                <tr><th>{{ t['th_mrn'] }}</th><th>{{ t['th_name'] }}</th><th>{{ t['th_doctor'] }}</th><th>{{ t['th_med'] }}</th><th>{{ t['th_dosage'] }}</th><th>{{ t['th_instr'] }}</th><th>{{ t['th_date'] }}</th></tr>
                {% for rx in prescriptions %}
                <tr>
                    <td>{{ rx['patient_mrn'] }}</td>
                    <td>{{ rx['patient_name'] }}</td>
                    <td>{{ rx['doctor_name'] }}</td>
                    <td>{{ rx['medication'] }}</td>
                    <td>{{ rx['dosage'] }}</td>
                    <td>{{ rx['instructions'] }}</td>
                    <td>{{ rx['created_at'] }}</td>
                </tr>
                {% endfor %}
            </table>
        </div>

        <div class="panel">
            <h2>{{ t['lab_heading'] }}</h2>
            <form method="POST" action="/hospital/lab" class="inline">
                <input type="text" name="patient_mrn" placeholder="{{ t['patient_mrn_ph'] }}" required style="width:120px;">
                <input type="text" name="patient_name" placeholder="{{ t['patient_short_ph'] }}" required>
                <input type="text" name="test_type" placeholder="{{ t['test_type_ph'] }}" required>
                <input type="text" name="result" placeholder="{{ t['result_ph'] }}" value="Pending">
                <label style="display:inline-flex; align-items:center; gap:5px; font-size:13px;">
                    <input type="checkbox" name="is_critical" value="1"> {{ t['critical_chk'] }}
                </label>
                <button type="submit">{{ t['add_lab_btn'] }}</button>
            </form>
            <table>
                <tr><th>{{ t['th_mrn'] }}</th><th>{{ t['th_name'] }}</th><th>{{ t['th_test'] }}</th><th>{{ t['th_result'] }}</th><th>{{ t['th_critical'] }}</th><th>{{ t['th_date'] }}</th></tr>
                {% for lt in lab_tests %}
                <tr>
                    <td>{{ lt['patient_mrn'] }}</td>
                    <td>{{ lt['patient_name'] }}</td>
                    <td>{{ lt['test_type'] }}</td>
                    <td>{{ lt['result'] }}</td>
                    <td>{% if lt['is_critical'] %}<span class="urgent">🚨 CRITICAL</span>{% else %}Normal{% endif %}</td>
                    <td>{{ lt['tested_at'] }}</td>
                </tr>
                {% endfor %}
            </table>
        </div>

        <div class="panel">
            <h2>{{ t['rad_mch_heading'] }}</h2>
            <form method="POST" action="/hospital/radiology" class="inline">
                <input type="text" name="patient_mrn" placeholder="{{ t['patient_mrn_ph'] }}" required style="width:120px;">
                <input type="text" name="patient_name" placeholder="{{ t['patient_short_ph'] }}" required>
                <input type="text" name="scan_type" placeholder="{{ t['scan_type_ph'] }}" required>
                <input type="text" name="findings" placeholder="{{ t['findings_ph'] }}" required>
                <button type="submit">{{ t['add_rad_btn'] }}</button>
            </form>
            <form method="POST" action="/hospital/mch" class="inline">
                <input type="text" name="mother_child_name" placeholder="{{ t['mc_name_ph'] }}" required>
                <input type="text" name="visit_type" placeholder="{{ t['visit_type_ph'] }}" required>
                <input type="text" name="next_date" placeholder="{{ t['next_date_ph'] }}">
                <input type="text" name="notes" placeholder="{{ t['notes_ph'] }}">
                <button type="submit">{{ t['add_mch_btn'] }}</button>
            </form>
            <table>
                <tr><th>{{ t['th_dept'] }}</th><th>{{ t['th_mrn'] }} / {{ t['th_name'] }}</th><th>{{ t['th_service_visit'] }}</th><th>{{ t['th_res_appt'] }}</th><th>{{ t['th_date'] }}</th></tr>
                {% for r in radiology %}
                <tr>
                    <td>Radiology</td>
                    <td>{{ r['patient_mrn'] }} — {{ r['patient_name'] }}</td>
                    <td>{{ r['scan_type'] }}</td>
                    <td>{{ r['findings'] }}</td>
                    <td>{{ r['created_at'] }}</td>
                </tr>
                {% endfor %}
                {% for m in mch_records %}
                <tr>
                    <td>MCH</td>
                    <td>{{ m['mother_child_name'] }}</td>
                    <td>{{ m['visit_type'] }}</td>
                    <td>Next: {{ m['next_date'] or '-' }} ({{ m['notes'] or '' }})</td>
                    <td>{{ m['created_at'] }}</td>
                </tr>
                {% endfor %}
            </table>
        </div>
    </div>
    <script>
        (function() {
            var el = document.getElementById("voiceText");
            if (el && "speechSynthesis" in window) {
                var utter = new SpeechSynthesisUtterance(el.innerText);
                window.speechSynthesis.cancel();
                window.speechSynthesis.speak(utter);
            }
        })();
    </script>
</body>
</html>
"""

RECEIPT_HTML = """
<!DOCTYPE html>
<html lang="{{ html_lang }}">
<head>
    <meta charset="UTF-8">
    <title>Receipt - {{ sale['receipt_no'] }}</title>
    <style>
        body { font-family: 'Courier New', monospace; background: #f1f5f9; display: flex; justify-content: center; padding: 30px; }
        .ticket { background: #fff; width: 340px; padding: 25px; border: 1px dashed #334155; box-shadow: 0 4px 15px rgba(0,0,0,0.1); color: #0f172a; }
        h2, p { margin: 4px 0; text-align: center; }
        .line { border-top: 1px dashed #64748b; margin: 12px 0; }
        table { width: 100%; font-size: 13px; border-collapse: collapse; }
        td { padding: 4px 0; }
        .right { text-align: right; }
        .total { font-size: 16px; font-weight: bold; }
        .actions { text-align: center; margin-top: 20px; }
        button { padding: 10px 18px; background: #0284c7; color: #fff; border: none; border-radius: 6px; cursor: pointer; font-weight: bold; }
        @media print {
            body { background: #fff; padding: 0; }
            .ticket { box-shadow: none; border: none; width: 100%; }
            .actions { display: none; }
        }
    </style>
</head>
<body>
    <div class="ticket">
        <h2>{{ tenant['name'] }}</h2>
        <p style="font-size:12px;">BINIAI Enterprise v5.2 Official Receipt</p>
        <div class="line"></div>
        <p style="text-align:left; font-size:12px;"><strong>ደረሰኝ ቁጥር:</strong> {{ sale['receipt_no'] }}</p>
        <p style="text-align:left; font-size:12px;"><strong>ደንበኛ:</strong> {{ sale['customer_name'] }}</p>
        <p style="text-align:left; font-size:12px;"><strong>ቀን/ሰዓት:</strong> {{ sale['created_at'] }}</p>
        <p style="text-align:left; font-size:12px;"><strong>መንገድ:</strong> {{ sale['source'] }}</p>
        <div class="line"></div>
        <table>
            <tr><td><strong>እቃ</strong></td><td class="right"><strong>ብዛት</strong></td><td class="right"><strong>ዋጋ (ETB)</strong></td></tr>
            <tr>
                <td>{{ sale['item_name'] }}</td>
                <td class="right">{{ sale['qty'] }}</td>
                <td class="right">{{ "%.2f"|format(sale['total_price']) }}</td>
            </tr>
        </table>
        <div class="line"></div>
        <table>
            <tr class="total"><td>ጠቅላላ ክፍያ (Total)</td><td class="right">{{ "%.2f"|format(sale['total_price']) }} ETB</td></tr>
        </table>
        <div class="line"></div>
        <p style="font-size:12px;">ስለመጡ እናመሰግናለን! / Thank You!</p>
        <div class="actions">
            <button onclick="window.print()">🖨️ ደረሰኝ አትም (Print)</button>
        </div>
    </div>
</body>
</html>
"""

STORE_HTML = """
<!DOCTYPE html>
<html lang="{{ html_lang }}">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>BINIAI Online Store (E-Commerce)</title>
    <style>
        body { font-family: 'Segoe UI', sans-serif; background: #0b1120; color: #f8fafc; margin: 0; }
        header { background: #1e293b; padding: 18px 30px; display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid #334155; flex-wrap: wrap; gap: 10px; }
        header h1 { margin: 0; font-size: 22px; color: #38bdf8; }
        .container { max-width: 1100px; margin: 30px auto; padding: 0 20px; }
        .products { display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 20px; }
        .card { background: #1e293b; padding: 20px; border-radius: 12px; border: 1px solid #334155; display: flex; flex-direction: column; justify-content: space-between; }
        .badge { display: inline-block; background: #0f172a; color: #38bdf8; padding: 4px 10px; border-radius: 6px; font-size: 12px; margin-bottom: 10px; }
        .price { font-size: 22px; font-weight: bold; color: #4ade80; margin: 10px 0; }
        input { width: 100%; padding: 10px; margin-bottom: 10px; border-radius: 6px; border: 1px solid #475569; background: #0f172a; color: #fff; box-sizing: border-box; }
        button { width: 100%; padding: 11px; background: #059669; color: #fff; border: none; border-radius: 6px; font-weight: bold; cursor: pointer; }
        button:hover { background: #047857; }
        .msg { background: #064e3b; color: #6ee7b7; padding: 14px; border-radius: 8px; margin-bottom: 20px; text-align: center; }
        a.admin-btn { color: #94a3b8; text-decoration: none; font-size: 13px; border: 1px solid #475569; padding: 6px 12px; border-radius: 6px; }

.lang-switch { display: inline-flex; align-items: center; gap: 4px; background: #0f172a; padding: 3px; border-radius: 8px; border: 1px solid #475569; }
.lang-btn { padding: 5px 10px; border-radius: 6px; text-decoration: none; font-size: 12px; font-weight: bold; color: #94a3b8; }
.lang-btn.active { background: #0284c7; color: #ffffff; }

    </style>
</head>
<body>
    <header>
        <h1>🛍️ {{ tenant['name'] }} — Online Store</h1>
        <div style="display:flex; gap:8px; align-items:center;">

<div class="lang-switch" aria-label="Language toggle">
  <a href="/set_lang/am?next={{ request.full_path }}" class="lang-btn {% if lang == 'am' %}active{% endif %}">{{ t['lang_am'] }}</a>
  <a href="/set_lang/en?next={{ request.full_path }}" class="lang-btn {% if lang == 'en' %}active{% endif %}">{{ t['lang_en'] }}</a>
</div>

            <a href="/hospital" class="admin-btn">Hospital</a>
            <a href="/dashboard" class="admin-btn">Admin Dashboard</a>
        </div>
    </header>
    <div class="container">
        {% if order_msg %}<div class="msg">{{ order_msg }}</div>{% endif %}
        <div class="products">
            {% for item in items %}
            <div class="card">
                <div>
                    <span class="badge">{{ item['category'] }} | SKU: {{ item['sku'] }}</span>
                    <h3 style="margin:5px 0;">{{ item['item_name'] }}</h3>
                    <div class="price">{{ "%.2f"|format(item['unit_price']) }} ETB</div>
                    <p style="color:#94a3b8; font-size:13px;">ቀሪ ክምችት: {{ item['stock_qty'] }} ፍሬ</p>
                </div>
                {% if item['stock_qty'] > 0 %}
                <form method="POST" action="/store/order">
                    <input type="hidden" name="inventory_id" value="{{ item['id'] }}">
                    <input type="text" name="customer_name" placeholder="ሙሉ ስምዎን ያስገቡ" required>
                    <input type="number" name="qty" value="1" min="1" max="{{ item['stock_qty'] }}" required>
                    <button type="submit">🛒 አሁን ይዘዙ (Order Now)</button>
                </form>
                {% else %}
                <button disabled style="background:#475569; cursor:not-allowed;">አልቋል (Out of Stock)</button>
                {% endif %}
            </div>
            {% endfor %}
        </div>
    </div>
</body>
</html>
"""

TV_HTML = """
<!DOCTYPE html>
<html lang="{{ html_lang }}">
<head>
    <meta charset="UTF-8">
    <meta http-equiv="refresh" content="15">
    <title>Smart TV Queue Display</title>
    <style>
        body { font-family: 'Segoe UI', sans-serif; background: #020617; color: #fff; text-align: center; padding: 30px; }
        h1 { color: #38bdf8; font-size: 36px; }
        table { width: 85%; margin: 30px auto; border-collapse: collapse; font-size: 22px; background: #0f172a; }
        th, td { padding: 16px; border: 1px solid #1e293b; }
        th { background: #1e293b; color: #38bdf8; }
    </style>
</head>
<body>
    <h1>🏥 Tibeb BiniAI Smart TV Queue Display</h1>
    <table>
        <tr><th>MRN</th><th>የታካሚ ስም</th><th>ክፍል</th><th>Triage</th><th>ሁኔታ</th></tr>
        {% for p in patients %}
        <tr>
            <td>{{ p['mrn'] }}</td>
            <td>{{ p['full_name'] }}</td>
            <td>{{ p['department'] }}</td>
            <td>{{ p['triage_level'] or 'Standard' }}</td>
            <td style="color:#4ade80;">{{ p['status'] }}</td>
        </tr>
        {% endfor %}
    </table>
</body>
</html>
"""

@app.route("/", methods=["GET", "POST"])
def login():
    t = UI_STRINGS.get(get_lang(), UI_STRINGS["am"])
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
            error = t["err_login"]
    return render_template_string(LOGIN_HTML, error=error, db_mode=db_mode)


@app.route("/2fa", methods=["GET", "POST"])
def verify_2fa():
    if "pre_2fa_user" not in session:
        return redirect("/")
    t = UI_STRINGS.get(get_lang(), UI_STRINGS["am"])
    error = None
    if request.method == "POST":
        entered = request.form.get("otp", "").strip()
        if entered == session.get("otp_code"):
            session["user"] = session.pop("pre_2fa_user")
            log_action(session["user"], "Logged in with 2FA")
            return redirect("/dashboard")
        else:
            error = t["err_otp"]
    return render_template_string(OTP_HTML, demo_otp=session.get("otp_code"), error=error)


@app.route("/dashboard")
def dashboard():
    if "user" not in session:
        return redirect("/")
    tenant_id = session.get("tenant_id", 1)
    db = get_db()
    t_cur = db.execute("SELECT * FROM tenants WHERE id = ?", (tenant_id,))
    tenant = t_cur.fetchone() or {"name": "Biniyam Unified Enterprise HQ"}
    patients = db.execute("SELECT * FROM patients ORDER BY id DESC LIMIT 20").fetchall()
    inventory = db.execute("SELECT * FROM inventory ORDER BY id DESC").fetchall()
    sales = db.execute("SELECT * FROM pos_sales ORDER BY id DESC LIMIT 30").fetchall()
    ledger = db.execute("SELECT * FROM ifmis_ledger ORDER BY id DESC LIMIT 30").fetchall()

    today_prefix = datetime.now().strftime("%Y-%m-%d")
    daily_sales_total = sum(s["total_price"] for s in sales if str(s["created_at"]).startswith(today_prefix))
    total_income = sum(l["amount"] for l in ledger if "Income" in str(l["tx_type"]))
    total_expense = sum(l["amount"] for l in ledger if "Expense" in str(l["tx_type"]))
    low_stock_count = sum(1 for i in inventory if i["stock_qty"] <= 5)

    db.close()
    msg = session.pop("flash_msg", None)
    err = session.pop("flash_err", None)
    return render_template_string(
        DASHBOARD_HTML,
        tenant=tenant,
        patients=patients,
        inventory=inventory,
        sales=sales,
        ledger=ledger,
        daily_sales_total=daily_sales_total,
        total_income=total_income,
        total_expense=total_expense,
        low_stock_count=low_stock_count,
        msg=msg,
        err=err
    )


@app.route("/hospital")
def hospital_home():
    tenant_id = session.get("tenant_id", 1)
    db = get_db()
    tenant = db.execute("SELECT * FROM tenants WHERE id = ?", (tenant_id,)).fetchone() or {"name": "Tibeb BiniAI v6 Hospital"}
    patients = db.execute("SELECT * FROM patients ORDER BY id DESC LIMIT 30").fetchall()
    prescriptions = db.execute("SELECT * FROM prescriptions ORDER BY id DESC LIMIT 30").fetchall()
    lab_tests = db.execute("SELECT * FROM lab_tests ORDER BY id DESC LIMIT 30").fetchall()
    radiology = db.execute("SELECT * FROM radiology_scans ORDER BY id DESC LIMIT 20").fetchall()
    mch_records = db.execute("SELECT * FROM mch_records ORDER BY id DESC LIMIT 20").fetchall()
    db.close()

    waiting_count = sum(1 for p in patients if str(p["status"]).lower() in ("waiting", "called"))
    msg = session.pop("hosp_msg", None)
    voice_phrase = session.pop("voice_phrase", None)
    return render_template_string(
        HOSPITAL_HTML,
        tenant=tenant,
        patients=patients,
        prescriptions=prescriptions,
        lab_tests=lab_tests,
        radiology=radiology,
        mch_records=mch_records,
        waiting_count=waiting_count,
        msg=msg,
        voice_phrase=voice_phrase
    )


@app.route("/hospital/patients", methods=["POST"])
def hospital_add_patient():
    try:
        age = int(request.form.get("age", 0))
    except ValueError:
        age = 0
    symptoms = request.form.get("symptoms", "").strip()
    triage_level, advice = compute_triage_advice(symptoms, age=age)
    call_lang = request.form.get("call_lang", "Amharic")
    full_name = request.form.get("full_name", "").strip()
    department = request.form.get("department", "OPD / General")
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")

    db = get_db()
    db.execute(
        """INSERT INTO patients
           (tenant_id, mrn, full_name, age, gender, department, diagnosis, triage_level, call_lang, status, created_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            session.get("tenant_id", 1),
            request.form.get("mrn", "").strip(),
            full_name,
            age,
            request.form.get("gender", "Male"),
            department,
            symptoms,
            triage_level,
            call_lang,
            "Waiting",
            now_str
        )
    )
    db.commit()
    db.close()
    session["hosp_msg"] = f"ታካሚ '{full_name}' ተመዝግቧል (AI Triage: {triage_level}) — {advice}"
    log_action(session.get("user", "hospital_desk"), f"Registered patient {full_name} ({triage_level})")
    return redirect("/hospital")


@app.route("/hospital/call/<int:patient_id>", methods=["POST"])
def hospital_call_patient(patient_id):
    db = get_db()
    patient = db.execute("SELECT * FROM patients WHERE id = ?", (patient_id,)).fetchone()
    if patient:
        lang = patient["call_lang"] or "Amharic"
        phrase = get_voice_call_phrase(patient["full_name"], patient["department"], lang)
        db.execute("UPDATE patients SET status = ? WHERE id = ?", ("Called", patient_id))
        db.commit()
        session["voice_phrase"] = phrase
        session["hosp_msg"] = f"🔊 ጥሪ ተላልፏል: {patient['full_name']} -> {patient['department']} ({lang})"
        log_action(session.get("user", "hospital_desk"), f"Called patient {patient['full_name']} in {lang}")
    db.close()
    return redirect("/hospital")


@app.route("/hospital/prescriptions", methods=["POST"])
def hospital_add_prescription():
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
    patient_name = request.form.get("patient_name", "").strip()
    medication = request.form.get("medication", "").strip()
    db = get_db()
    db.execute(
        """INSERT INTO prescriptions
           (tenant_id, patient_mrn, patient_name, doctor_name, medication, dosage, instructions, created_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            session.get("tenant_id", 1),
            request.form.get("patient_mrn", "").strip(),
            patient_name,
            request.form.get("doctor_name", "Dr. Biniyam").strip(),
            medication,
            request.form.get("dosage", "").strip(),
            request.form.get("instructions", "").strip(),
            now_str
        )
    )
    db.commit()
    db.close()
    session["hosp_msg"] = f"የሐኪም ትዕዛዝ '{medication}' ለ '{patient_name}' ተመዝግቧል።"
    log_action(session.get("user", "doctor"), f"Prescription {medication} for {patient_name}")
    return redirect("/hospital")


@app.route("/hospital/lab", methods=["POST"])
def hospital_add_lab():
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
    patient_name = request.form.get("patient_name", "").strip()
    test_type = request.form.get("test_type", "").strip()
    is_critical = 1 if request.form.get("is_critical") else 0
    db = get_db()
    db.execute(
        """INSERT INTO lab_tests
           (tenant_id, patient_mrn, patient_name, test_type, result, is_critical, tested_at)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (
            session.get("tenant_id", 1),
            request.form.get("patient_mrn", "").strip(),
            patient_name,
            test_type,
            request.form.get("result", "Pending").strip(),
            is_critical,
            now_str
        )
    )
    db.commit()
    db.close()
    session["hosp_msg"] = f"የላብራቶሪ ምርመራ '{test_type}' ለ '{patient_name}' ተመዝግቧል።"
    log_action(session.get("user", "lab"), f"Lab test {test_type} for {patient_name}")
    return redirect("/hospital")


@app.route("/hospital/radiology", methods=["POST"])
def hospital_add_radiology():
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
    patient_name = request.form.get("patient_name", "").strip()
    scan_type = request.form.get("scan_type", "").strip()
    db = get_db()
    db.execute(
        """INSERT INTO radiology_scans
           (tenant_id, patient_mrn, patient_name, scan_type, findings, created_at)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (
            session.get("tenant_id", 1),
            request.form.get("patient_mrn", "").strip(),
            patient_name,
            scan_type,
            request.form.get("findings", "").strip(),
            now_str
        )
    )
    db.commit()
    db.close()
    session["hosp_msg"] = f"የራዲዮሎጂ ሪፖርት '{scan_type}' ለ '{patient_name}' ተመዝግቧል።"
    return redirect("/hospital")


@app.route("/hospital/mch", methods=["POST"])
def hospital_add_mch():
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
    mc_name = request.form.get("mother_child_name", "").strip()
    visit_type = request.form.get("visit_type", "").strip()
    db = get_db()
    db.execute(
        """INSERT INTO mch_records
           (tenant_id, mother_child_name, visit_type, next_date, notes, created_at)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (
            session.get("tenant_id", 1),
            mc_name,
            visit_type,
            request.form.get("next_date", "").strip(),
            request.form.get("notes", "").strip(),
            now_str
        )
    )
    db.commit()
    db.close()
    session["hosp_msg"] = f"የ MCH መዝገብ '{visit_type}' ለ '{mc_name}' ተመዝግቧል።"
    return redirect("/hospital")


@app.route("/add_inventory", methods=["POST"])
def add_inventory():
    if "user" not in session:
        return redirect("/")
    try:
        unit_price = float(request.form.get("unit_price", 0))
        stock_qty = int(request.form.get("stock_qty", 0))
    except ValueError:
        session["flash_err"] = "የዋጋ ወይም የብዛት ግብዓት ትክክል አይደለም።"
        return redirect("/dashboard")

    db = get_db()
    db.execute(
        "INSERT INTO inventory (tenant_id, sku, item_name, category, unit_price, stock_qty, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (
            session.get("tenant_id", 1),
            request.form.get("sku", "").strip(),
            request.form.get("item_name", "").strip(),
            request.form.get("category"),
            unit_price,
            stock_qty,
            datetime.now().strftime("%Y-%m-%d %H:%M")
        )
    )
    db.commit()
    db.close()
    session["flash_msg"] = f"'{request.form.get('item_name')}' ወደ ክምችት ገብቷል።"
    log_action(session["user"], f"Added inventory {request.form.get('item_name')}")
    return redirect("/dashboard")


@app.route("/add_sale", methods=["POST"])
def add_sale():
    if "user" not in session:
        return redirect("/")
    try:
        inv_id = int(request.form.get("inventory_id"))
        qty = int(request.form.get("qty", 1))
    except (TypeError, ValueError):
        session["flash_err"] = "የእቃ ምርጫ ወይም ብዛት ትክክል አይደለም።"
        return redirect("/dashboard")

    if qty <= 0:
        session["flash_err"] = "ብዛት ከ 0 በላይ መሆን አለበት።"
        return redirect("/dashboard")

    customer_name = request.form.get("customer_name", "").strip() or "Walk-in Customer"

    db = get_db()
    item = db.execute("SELECT * FROM inventory WHERE id = ?", (inv_id,)).fetchone()
    if not item or item["stock_qty"] < qty:
        db.close()
        session["flash_err"] = "በቂ ክምችት የለም! እባክዎ የእቃውን ብዛት ያረጋግጡ።"
        return redirect("/dashboard")

    total_price = item["unit_price"] * qty
    receipt_no = f"RCP-{random.randint(10000, 99999)}"
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")

    updated = db.execute(
        "UPDATE inventory SET stock_qty = stock_qty - ?, updated_at = ? WHERE id = ? AND stock_qty >= ?",
        (qty, now_str, inv_id, qty)
    )
    if updated.rowcount == 0:
        db.rollback()
        db.close()
        session["flash_err"] = "በቂ ክምችት የለም! እባክዎ የእቃውን ብዛት ያረጋግጡ።"
        return redirect("/dashboard")

    db.execute(
        "INSERT INTO pos_sales (tenant_id, receipt_no, customer_name, item_name, category, qty, total_price, source, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (session.get("tenant_id", 1), receipt_no, customer_name, item["item_name"], item["category"], qty, total_price, "POS", now_str)
    )
    db.execute(
        "INSERT INTO ifmis_ledger (tenant_id, voucher_no, description, tx_type, amount, created_at) VALUES (?, ?, ?, ?, ?, ?)",
        (session.get("tenant_id", 1), receipt_no, f"POS Sale: {item['item_name']} x{qty}", "Income (ገቢ)", total_price, now_str)
    )
    db.commit()
    db.close()
    session["flash_msg"] = f"ሽያጩ ተመዝግቧል ({receipt_no})! ከክምችት {qty} ቀንሷል።"
    log_action(session["user"], f"POS Sale {receipt_no}")
    return redirect("/dashboard")


@app.route("/receipt/<int:sale_id>")
def print_receipt(sale_id):
    db = get_db()
    sale = db.execute("SELECT * FROM pos_sales WHERE id = ?", (sale_id,)).fetchone()
    tenant = db.execute("SELECT * FROM tenants WHERE id = 1").fetchone() or {"name": "Biniyam Unified Enterprise HQ"}
    db.close()
    if not sale:
        return "Receipt not found", 404
    return render_template_string(RECEIPT_HTML, sale=sale, tenant=tenant)


@app.route("/store")
def online_store():
    db = get_db()
    items = db.execute("SELECT * FROM inventory ORDER BY id DESC").fetchall()
    tenant = db.execute("SELECT * FROM tenants WHERE id = 1").fetchone() or {"name": "Biniyam Unified Enterprise HQ"}
    db.close()
    order_msg = session.pop("store_msg", None)
    return render_template_string(STORE_HTML, items=items, tenant=tenant, order_msg=order_msg)


@app.route("/store/order", methods=["POST"])
def store_order():
    try:
        inv_id = int(request.form.get("inventory_id"))
        qty = int(request.form.get("qty", 1))
    except (TypeError, ValueError):
        session["store_msg"] = "⚠️ ትዕዛዝ ማስገባት አልተቻለም፤ የገባው ብዛት ትክክል አይደለም።"
        return redirect("/store")

    if qty <= 0:
        session["store_msg"] = "⚠️ ብዛት ከ 0 በላይ መሆን አለበት።"
        return redirect("/store")

    customer_name = request.form.get("customer_name", "").strip() or "Online Customer"

    db = get_db()
    item = db.execute("SELECT * FROM inventory WHERE id = ?", (inv_id,)).fetchone()
    if item and item["stock_qty"] >= qty:
        total_price = item["unit_price"] * qty
        receipt_no = f"WEB-{random.randint(10000, 99999)}"
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M")

        updated = db.execute(
            "UPDATE inventory SET stock_qty = stock_qty - ?, updated_at = ? WHERE id = ? AND stock_qty >= ?",
            (qty, now_str, inv_id, qty)
        )
        if updated.rowcount > 0:
            db.execute(
                "INSERT INTO pos_sales (tenant_id, receipt_no, customer_name, item_name, category, qty, total_price, source, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (1, receipt_no, customer_name, item["item_name"], item["category"], qty, total_price, "Online Store", now_str)
            )
            db.execute(
                "INSERT INTO ifmis_ledger (tenant_id, voucher_no, description, tx_type, amount, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                (1, receipt_no, f"Online Order: {item['item_name']} x{qty} ({customer_name})", "Income (ገቢ)", total_price, now_str)
            )
            db.commit()
            session["store_msg"] = f"✅ ትዕዛዝዎ በተሳካ ሁኔታ ተመዝግቧል! የትዕዛዝ ቁጥር: {receipt_no} | ጠቅላላ: {total_price:.2f} ETB"
        else:
            db.rollback()
            session["store_msg"] = "⚠️ ይቅርታ፣ የጠየቁት ብዛት በክምችት ውስጥ የለም።"
    else:
        session["store_msg"] = "⚠️ ይቅርታ፣ የጠየቁት ብዛት በክምችት ውስጥ የለም።"
    db.close()
    return redirect("/store")


@app.route("/add_patient", methods=["POST"])
def add_patient():
    if "user" not in session:
        return redirect("/")
    try:
        age = int(request.form.get("age", 0))
    except ValueError:
        age = 0
    symptoms = request.form.get("diagnosis", "")
    triage_level, _ = compute_triage_advice(symptoms, age=age)

    db = get_db()
    db.execute(
        """INSERT INTO patients
           (tenant_id, mrn, full_name, age, gender, department, diagnosis, triage_level, call_lang, status, created_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            session.get("tenant_id", 1),
            request.form.get("mrn"),
            request.form.get("full_name"),
            age,
            request.form.get("gender"),
            request.form.get("department"),
            symptoms,
            triage_level,
            "Amharic",
            "Waiting",
            datetime.now().strftime("%Y-%m-%d %H:%M")
        )
    )
    db.commit()
    db.close()
    log_action(session["user"], f"Added patient {request.form.get('full_name')}")
    return redirect("/dashboard")


@app.route("/add_ledger", methods=["POST"])
def add_ledger():
    if "user" not in session:
        return redirect("/")
    try:
        amount = float(request.form.get("amount", 0))
    except ValueError:
        session["flash_err"] = "የመጠን ግብዓት ትክክል አይደለም።"
        return redirect("/dashboard")

    db = get_db()
    db.execute(
        "INSERT INTO ifmis_ledger (tenant_id, voucher_no, description, tx_type, amount, created_at) VALUES (?, ?, ?, ?, ?, ?)",
        (
            session.get("tenant_id", 1),
            request.form.get("voucher_no"),
            request.form.get("description"),
            request.form.get("tx_type"),
            amount,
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
