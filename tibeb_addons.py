import os
import sqlite3
import tempfile
from datetime import datetime
from flask import Blueprint, request, jsonify, send_file

# የ 7 ቋንቋዎች ድምፅ (TTS) ላይብረሪ — ካልተጫነ በሰላም እንዲያልፍ try/except ተደርጓል
try:
    from gtts import gTTS
    HAS_GTTS = True
except ImportError:
    HAS_GTTS = False

DB_PATH = os.environ.get("BINIAI_DB_PATH", "biniyam_enterprise.db")

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_tibeb_tables():
    """የዶክተሮች፣ የ13 ላብራቶሪ ምርመራዎች እና የሪማይንደር ሰንጠረዦችን ይፈጥራል"""
    conn = get_db()
    cur = conn.cursor()

    # 1. የዶክተሮች መመዝገቢያ ሰንጠረዥ
    cur.execute("""
        CREATE TABLE IF NOT EXISTS doctors (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            specialty TEXT NOT NULL,
            license_no TEXT UNIQUE,
            phone TEXT,
            email TEXT,
            hospital TEXT DEFAULT 'BINIAI Health',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # 2. የላብራቶሪ ምርመራ ውጤቶች ሰንጠረዥ
    cur.execute("""
        CREATE TABLE IF NOT EXISTS lab_orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_name TEXT NOT NULL,
            doctor_id INTEGER,
            test_code TEXT NOT NULL,
            test_name TEXT NOT NULL,
            result_value TEXT,
            status TEXT DEFAULT 'Pending',
            notes TEXT,
            ordered_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (doctor_id) REFERENCES doctors(id)
        )
    """)

    # 3. የሪማይንደር ሰንጠረዥ
    cur.execute("""
        CREATE TABLE IF NOT EXISTS reminders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            message TEXT,
            remind_at TEXT NOT NULL,
            channel TEXT DEFAULT 'app',
            is_done INTEGER DEFAULT 0,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    conn.commit()
    conn.close()


# ============================================================
# 13 የላብራቶሪ ምርመራዎች (Standard 13 Lab Panel)
# ============================================================
LAB_TESTS_13 = [
    {"code": "CBC",  "name": "Complete Blood Count (CBC)",          "category": "Hematology",     "unit": "panel"},
    {"code": "FBS",  "name": "Fasting Blood Sugar (FBS)",           "category": "Biochemistry",   "unit": "mg/dL"},
    {"code": "HBA1C","name": "Hemoglobin A1c (HbA1c)",              "category": "Biochemistry",   "unit": "%"},
    {"code": "LIPID","name": "Lipid Profile (Total/HDL/LDL/TG)",    "category": "Biochemistry",   "unit": "mg/dL"},
    {"code": "LFT",  "name": "Liver Function Test (ALT/AST/ALP)",   "category": "Biochemistry",   "unit": "U/L"},
    {"code": "RFT",  "name": "Renal Function Test (Creatinine/BUN)","category": "Biochemistry",   "unit": "mg/dL"},
    {"code": "UA",   "name": "Urinalysis (Urine Routine)",          "category": "Clinical Path.", "unit": "qualitative"},
    {"code": "STOOL","name": "Stool Examination (O&P)",             "category": "Parasitology",   "unit": "qualitative"},
    {"code": "MAL",  "name": "Malaria Rapid Test / Blood Film",     "category": "Microbiology",   "unit": "pos/neg"},
    {"code": "WIDAL","name": "Widal & Weil-Felix Test",             "category": "Serology",       "unit": "titer"},
    {"code": "HPYL", "name": "H. pylori Antigen/Antibody",          "category": "Serology",       "unit": "pos/neg"},
    {"code": "TSH",  "name": "Thyroid Stimulating Hormone (TSH)",   "category": "Endocrinology",  "unit": "mIU/L"},
    {"code": "CRP",  "name": "C-Reactive Protein (CRP) / ESR",      "category": "Immunology",     "unit": "mg/L"},
]

LAB_TEST_MAP = {t["code"]: t for t in LAB_TESTS_13}


# ============================================================
# ባለ 7 ቋንቋ ድምፅ (7-Language TTS Config)
# ============================================================
SUPPORTED_TTS_LANGS = {
    "am": {"name": "አማርኛ (Amharic)",    "gtts_code": "am"},
    "en": {"name": "English",             "gtts_code": "en"},
    "om": {"name": "Afaan Oromoo",        "gtts_code": "en"},  # gTTS ቀጥታ ካልደገፈው fallback
    "ti": {"name": "ትግርኛ (Tigrinya)",   "gtts_code": "am"},  # fallback ወደ አማርኛ ድምፅ
    "so": {"name": "Soomaali",            "gtts_code": "so"},
    "ar": {"name": "العربية (Arabic)",    "gtts_code": "ar"},
    "fr": {"name": "Français (French)",   "gtts_code": "fr"},
}


# ============================================================
# BLUEPRINT 1: tibeb_ai_bp (AI, ዶክተሮች እና 13 ላብራቶሪ)
# ============================================================
tibeb_ai_bp = Blueprint("tibeb_ai", __name__, url_prefix="/api/tibeb")

@tibeb_ai_bp.route("/status", methods=["GET"])
def ai_status():
    return jsonify({
        "status": "online",
        "module": "BINIAI Enterprise v6.0 - tibeb_addons",
        "lab_tests_count": len(LAB_TESTS_13),
        "tts_languages": list(SUPPORTED_TTS_LANGS.keys()),
        "gtts_available": HAS_GTTS
    })

# --- የዶክተሮች መመዝገቢያ (Doctors CRUD) ---
@tibeb_ai_bp.route("/doctors", methods=["GET"])
def list_doctors():
    conn = get_db()
    rows = conn.execute("SELECT * FROM doctors ORDER BY id DESC").fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])

@tibeb_ai_bp.route("/doctors/register", methods=["POST"])
def register_doctor():
    data = request.get_json(silent=True) or {}
    full_name = (data.get("full_name") or "").strip()
    specialty = (data.get("specialty") or "").strip()
    if not full_name or not specialty:
        return jsonify({"error": "full_name እና specialty መሞላት አለባቸው"}), 400

    conn = get_db()
    try:
        cur = conn.execute(
            """INSERT INTO doctors (full_name, specialty, license_no, phone, email, hospital)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (
                full_name,
                specialty,
                data.get("license_no"),
                data.get("phone"),
                data.get("email"),
                data.get("hospital", "BINIAI Health"),
            ),
        )
        conn.commit()
        doc_id = cur.lastrowid
    except sqlite3.IntegrityError:
        conn.close()
        return jsonify({"error": "ይህ የፍቃድ ቁጥር (license_no) ቀድሞ ተመዝግቧል"}), 409
    conn.close()
    return jsonify({"message": "ዶክተሩ በተሳካ ሁኔታ ተመዝግቧል", "id": doc_id}), 201

# --- 13 የላብራቶሪ ምርመራዎች (Lab Tests & Orders) ---
@tibeb_ai_bp.route("/labs", methods=["GET"])
def get_lab_tests():
    return jsonify({"count": len(LAB_TESTS_13), "tests": LAB_TESTS_13})

@tibeb_ai_bp.route("/labs/order", methods=["POST"])
def order_lab_test():
    data = request.get_json(silent=True) or {}
    patient_name = (data.get("patient_name") or "").strip()
    test_code = (data.get("test_code") or "").strip().upper()
    if not patient_name or test_code not in LAB_TEST_MAP:
        return jsonify({"error": "ትክክለኛ patient_name እና ከ13ቱ አንዱን test_code ያስገቡ"}), 400

    test_info = LAB_TEST_MAP[test_code]
    conn = get_db()
    cur = conn.execute(
        """INSERT INTO lab_orders (patient_name, doctor_id, test_code, test_name, result_value, notes)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (
            patient_name,
            data.get("doctor_id"),
            test_code,
            test_info["name"],
            data.get("result_value"),
            data.get("notes"),
        ),
    )
    conn.commit()
    order_id = cur.lastrowid
    conn.close()
    return jsonify({"message": "የላብራቶሪ ትዕዛዝ ተመዝግቧል", "order_id": order_id, "test": test_info}), 201

@tibeb_ai_bp.route("/labs/orders", methods=["GET"])
def list_lab_orders():
    conn = get_db()
    rows = conn.execute("SELECT * FROM lab_orders ORDER BY id DESC").fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


# ============================================================
# BLUEPRINT 2: tibeb_reminder_bp (የቀጠሮ እና የስራ ማስታወሻ)
# ============================================================
tibeb_reminder_bp = Blueprint("tibeb_reminder", __name__, url_prefix="/api/reminders")

@tibeb_reminder_bp.route("/", methods=["GET"])
def list_reminders():
    conn = get_db()
    rows = conn.execute("SELECT * FROM reminders ORDER BY remind_at ASC").fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])

@tibeb_reminder_bp.route("/add", methods=["POST"])
def add_reminder():
    data = request.get_json(silent=True) or {}
    title = (data.get("title") or "").strip()
    remind_at = (data.get("remind_at") or datetime.utcnow().isoformat()).strip()
    if not title:
        return jsonify({"error": "title መሞላት አለበት"}), 400

    conn = get_db()
    cur = conn.execute(
        "INSERT INTO reminders (title, message, remind_at, channel) VALUES (?, ?, ?, ?)",
        (title, data.get("message", ""), remind_at, data.get("channel", "app")),
    )
    conn.commit()
    rem_id = cur.lastrowid
    conn.close()
    return jsonify({"message": "ማስታወሻ ተመዝግቧል", "id": rem_id}), 201

@tibeb_reminder_bp.route("/
