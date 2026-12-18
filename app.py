import sqlite3
from datetime import datetime
from flask import Flask, render_template_string, request, jsonify

app = Flask(__name__)
DB_NAME = "tibeb_biniai_v6.db"

# 1. ባለ 7 ቋንቋ ድጋፍ (Amharic, Afaan Oromoo, Af-Soomaali, Tigrinya, Qafaraf, English, Arabic)
LANGUAGES = {
    "am": "አማርኛ (Amharic)",
    "om": "አፋን ኦሮሞ (Afaan Oromoo)",
    "so": "አፍ-ሶማሊ (Af-Soomaali)",
    "ti": "ትግርኛ (Tigrinya)",
    "aa": "አፋርኛ (Qafaraf)",
    "en": "English",
    "ar": "العربية (Arabic)"
}

# 2. 10ሩ ስፔሻሊስቶች (10 Medical Specialists)
SPECIALISTS = [
    "1. Internal Medicine (የውስጥ ደዌ)",
    "2. Pediatrics (የሕፃናት ሕክምና)",
    "3. OB/GYN (የማህፀንና ፅንስ)",
    "4. General Surgery (አጠቃላይ ቀዶ ሕክምና)",
    "5. Cardiology (የልብ ሕክምና)",
    "6. Orthopedics (የአጥንት ሕክምና)",
    "7. Neurology (የነርቭ ሕክምና)",
    "8. Dermatology (የቆዳ ሕክምና)",
    "9. ENT (የጆሮ፣ አፍንጫና ጉሮሮ)",
    "10. Psychiatry (የአእምሮ ሕክምና)"
]

# 3. 13ቱ የላብራቶሪ ክፍሎች (13 Laboratory Departments)
LAB_DEPARTMENTS = [
    "1. Hematology (CBC)",
    "2. Clinical Chemistry (Glucose, LFT, RFT)",
    "3. Urinalysis",
    "4. Parasitology (Stool Exam)",
    "5. Microbiology & Culture",
    "6. Serology & Immunology",
    "7. Hormonal Assay (Thyroid, etc.)",
    "8. Coagulation Profile",
    "9. Blood Bank & Crossmatch",
    "10. Molecular Biology (PCR)",
    "11. Histopathology & Cytology",
    "12. Cardiac Markers (Troponin)",
    "13. Electrolytes (Na+, K+, Cl-)"
]

def init_db():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    # የታካሚዎች እና የትሪያጅ ሠንጠረዥ
    c.execute("""CREATE TABLE IF NOT EXISTS patients (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT, age INTEGER, pregnant TEXT, allergy TEXT,
        language TEXT, specialist TEXT, created_at TEXT
    )""")
    # የላብራቶሪ ውጤቶች ሠንጠረዥ
    c.execute("""CREATE TABLE IF NOT EXISTS lab_orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        patient_id INTEGER, department TEXT, result TEXT,
        status TEXT, created_at TEXT
    )""")
    # የታማሚ/ዶክተር መልዕክት ማስተላለፊያ እና አስታዋሾች (Reminders/Messaging)
    c.execute("""CREATE TABLE IF NOT EXISTS messages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        patient_id INTEGER, sender TEXT, receiver TEXT,
        message TEXT, language TEXT, remind_at TEXT, created_at TEXT
    )""")
    conn.commit()
    conn.close()

init_db()

# --- API Routes ---

@app.route("/")
def index():
    return jsonify({
        "system": "ጥበብ BiniAI v6.0 Global Enterprise SaaS",
        "languages_count": len(LANGUAGES),
        "specialists_count": len(SPECIALISTS),
        "lab_departments_count": len(LAB_DEPARTMENTS),
        "status": "Ready for integration with v5.2 HTML UI"
    })

@app.route("/api/register_patient", methods=["POST"])
def register_patient():
    data = request.json
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("""INSERT INTO patients (name, age, pregnant, allergy, language, specialist, created_at)
                 VALUES (?, ?, ?, ?, ?, ?, ?)""",
              (data.get("name"), data.get("age"), data.get("pregnant", "No"),
               data.get("allergy", "None"), data.get("language", "am"),
               data.get("specialist", SPECIALISTS[0]), datetime.now().isoformat()))
    patient_id = c.lastrowid
    conn.commit()
    conn.close()
    return jsonify({"status": "success", "patient_id": patient_id})

@app.route("/api/order_lab", methods=["POST"])
def order_lab():
    data = request.json
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("""INSERT INTO lab_orders (patient_id, department, result, status, created_at)
                 VALUES (?, ?, ?, ?, ?)""",
              (data.get("patient_id"), data.get("department"), "Pending", "Ordered", datetime.now().isoformat()))
    conn.commit()
    conn.close()
    return jsonify({"status": "success", "message": "Lab order created"})

@app.route("/api/send_message", methods=["POST"])
def send_message():
    data = request.json
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("""INSERT INTO messages (patient_id, sender, receiver, message, language, remind_at, created_at)
                 VALUES (?, ?, ?, ?, ?, ?, ?)""",
              (data.get("patient_id"), data.get("sender"), data.get("receiver"),
               data.get("message"), data.get("language", "am"),
               data.get("remind_at", ""), datetime.now().isoformat()))
    conn.commit()
    conn.close()
    return jsonify({"status": "success", "message": "Message/Reminder logged"})

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)