# ==============================================================================
# ጥበብ BiniAI (Tibeb BiniAI v6.0) - ባለ 6 ቋንቋ (6-Language) የAI ላብራቶሪ እና የስፔሻሊስቶች ሞጁል
# የሚደገፉ ቋንቋዎች: አማርኛ (am), English (en), Afaan Oromoo (om), ትግርኛ (ti), Soomaali (so), العربية (ar)
# ማሳሰቢያ: ይህንን ክፍል ከነባሩ app.py ፋይል ግርጌ (ከ if __name__ == "__main__": በፊት) ይጨምሩት።
# ==============================================================================

from flask import Blueprint, request, session, redirect, render_template_string
from datetime import datetime

tibeb_ai_bp = Blueprint("tibeb_ai_bp", __name__)
def get_db():
    from app import get_db as app_get_db
    return app_get_db()
def log_action(*args, **kwargs):
    from app import log_action as app_log_action
    return app_log_action(*args, **kwargs)

# 1. ባለ 6 ቋንቋ መዝገበ-ቃላት (6-Language Dictionary)
TRANSLATIONS = {
    "am": {
        "dir": "ltr",
        "title": "ጥበብ BiniAI — ባለ 6 ቋንቋ የAI ሆስፒታል፣ ዶክተሮች እና ላብራቶሪ ማዕከል",
        "back": "← ወደ ዋናው ዳሽቦርድ ተመለስ",
        "lang_label": "ቋንቋ ይምረጡ (Language):",
        "doc_header": "👨‍⚕️ በAI የሚመራ የሆስፒታል ስፔሻሊስቶች ምደባ (10 ዋና ዋና ዘርፎች)",
        "lab_header": "🔬 በAI የሚመራ የተሟላ የላብራቶሪ ምርመራ ማዘዣ እና ውጤት መተንተኛ",
        "mrn": "የታካሚ መለያ (MRN)",
        "patient_name": "የታካሚ ሙሉ ስም",
        "specialty": "የህክምና ዘርፍ (Specialty)",
        "lab_category": "የላብራቶሪ ክፍል",
        "test_name": "የምርመራ አይነት",
        "result_val": "የምርመራ ውጤት / መጠን",
        "ref_range": "መደበኛ መጠን (Reference Range)",
        "flag": "የAI ግምገማ (AI Status)",
        "submit_btn": "+ ምርመራ መዝግብና በAI ተንትን",
        "table_title": "የተመዘገቡ የAI ላብራቶሪ ምርመራዎች",
        "ai_alert_high": "⚠️ ከመደበኛ በላይ / ትኩረት የሚሻ (AI Alert)",
        "ai_alert_normal": "✅ መደበኛ ውጤት (Normal)"
    },
    "en": {
        "dir": "ltr",
        "title": "Tibeb BiniAI — 6-Language AI Hospital, Specialists & Lab Command Center",
        "back": "← Back to Main Dashboard",
        "lang_label": "Select Language:",
        "doc_header": "👨‍⚕️ AI-Guided Hospital Specialists & Departments (10 Core Specialties)",
        "lab_header": "🔬 AI-Driven Comprehensive Laboratory Request & Result Analyzer",
        "mrn": "Patient MRN",
        "patient_name": "Patient Full Name",
        "specialty": "Medical Specialty",
        "lab_category": "Laboratory Department",
        "test_name": "Lab Test Name",
        "result_val": "Result Value",
        "ref_range": "Reference Range",
        "flag": "AI Evaluation",
        "submit_btn": "+ Record & Analyze with AI",
        "table_title": "Recorded AI Laboratory Results",
        "ai_alert_high": "⚠️ Abnormal / Clinical Attention Needed",
        "ai_alert_normal": "✅ Normal Result"
    },
    "om": {
        "dir": "ltr",
        "title": "Tibeb BiniAI — Giddugala Hospitaala AI, Ispeeshaalistootaa fi Laaboraatoorii (Afaan 6)",
        "back": "← Gara Daashboordii Guddichaatti Deebi'i",
        "lang_label": "Afaan Filadhu:",
        "doc_header": "👨‍⚕️ Ramaddii Ispeeshaalistoota Hospitaalaa AI'n Hoogganamu (Dameewwan 10)",
        "lab_header": "🔬 Ajaja Qorannoo Laaboraatoorii Guutuu fi Xiinxala Bu'aa AI",
        "mrn": "Lakkoofsa Dhukkubsataa (MRN)",
        "patient_name": "Maqaa Guutuu Dhukkubsataa",
        "specialty": "Damee Yaalaa (Specialty)",
        "lab_category": "Kutaa Laaboraatoorii",
        "test_name": "Gosa Qorannoo",
        "result_val": "Bu'aa Qorannoo",
        "ref_range": "Sadarkaa Idilee (Reference Range)",
        "flag": "Madaallii AI",
        "submit_btn": "+ Galmeessi fi AI'n Xiinxali",
        "table_title": "Bu'aawwan Qorannoo Laaboraatoorii AI Galmaa'an",
        "ai_alert_high": "⚠️ Idilee Ol / Xiyyeeffannoo Barbaada",
        "ai_alert_normal": "✅ Bu'aa Idilee (Normal)"
    },
    "ti": {
        "dir": "ltr",
        "title": "ጥበብ BiniAI — ብ6 ቋንቋታት ዝሰርሕ ብAI ዝምራሕ ማእከል ሆስፒታልን ላብራቶርን",
        "back": "← ናብ ዋና ዳሽቦርድ ተመለስ",
        "lang_label": "ቋንቋ ምረጽ:",
        "doc_header": "👨‍⚕️ ብAI ዝምራሕ ምደባ ስፔሻሊስት ሓካይም (10 ቀንዲ ዓውድታት)",
        "lab_header": "🔬 ብAI ዝምራሕ ምሉእ መመርመሪ ላብራቶሪን ትንተና ውጽኢትን",
        "mrn": "መለለዪ ሕሙም (MRN)",
        "patient_name": "ምሉእ ስም ሕሙም",
        "specialty": "ዓውዲ ሕክምና (Specialty)",
        "lab_category": "ክፍሊ ላብራቶሪ",
        "test_name": "ዓይነት መርመራ",
        "result_val": "ውጽኢት መርመራ",
        "ref_range": "ንቡር መጠን (Reference Range)",
        "flag": "ገምጋም AI",
        "submit_btn": "+ መዝግብን ብAI ተንትንን",
        "table_title": "ዝተመዝገቡ ውጽኢታት ላብራቶሪ AI",
        "ai_alert_high": "⚠️ ካብ ንቡር ወጻኢ / ቆላሕታ ዘድልዮ",
        "ai_alert_normal": "✅ ንቡር ውጽኢት (Normal)"
    },
    "so": {
        "dir": "ltr",
        "title": "Tibeb BiniAI — Xarunta Isbitaalka AI, Dhakhaatiirta iyo Shaybaarka (6 Luqadood)",
        "back": "← Ku Noqo Dashboard-ka Weyn",
        "lang_label": "Dooro Luqadda:",
        "doc_header": "👨‍⚕️ Qaybinta Dhakhaatiirta Takhasuska leh ee AI (10 Waaxood)",
        "lab_header": "🔬 Codsiga Shaybaarka Dhamaystiran iyo Falanqaynta Natiijada AI",
        "mrn": "Aqoonsiga Bukaanka (MRN)",
        "patient_name": "Magaca Buuxa ee Bukaanka",
        "specialty": "Takhasuska Caafimaadka",
        "lab_category": "Qaybta Shaybaarka",
        "test_name": "Nooca Baaritaanka",
        "result_val": "Natiijada Baaritaanka",
        "ref_range": "Heerka Caadiga ah (Reference Range)",
        "flag": "Qiimaynta AI",
        "submit_btn": "+ Diiwaangeli & Ku Falanqee AI",
        "table_title": "Natiijooyinka Shaybaarka AI ee Diiwaangashan",
        "ai_alert_high": "⚠️ Aan Caadi Ahayn / U Baahan Fiiro Gaar ah",
        "ai_alert_normal": "✅ Natiijo Caadi ah (Normal)"
    },
    "ar": {
        "dir": "rtl",
        "title": "طيبب BiniAI — مركز المستشفى والأطباء والمختبر الذكي بـ 6 لغات",
        "back": "→ العودة إلى لوحة التحكم الرئيسية",
        "lang_label": "اختر اللغة:",
        "doc_header": "👨‍⚕️ توزيع الأطباء الأخصائيين بالذكاء الاصطناعي (10 تخصصات رئيسية)",
        "lab_header": "🔬 نظام طلبات المختبر الشامل وتحليل النتائج بالذكاء الاصطناعي",
        "mrn": "رقم ملف المريض (MRN)",
        "patient_name": "الاسم الكامل للمريض",
        "specialty": "التخصص الطبي",
        "lab_category": "قسم المختبر",
        "test_name": "اسم الفحص المخبري",
        "result_val": "نتيجة الفحص",
        "ref_range": "المعدل الطبيعي (Reference Range)",
        "flag": "تقييم الذكاء الاصطناعي",
        "submit_btn": "+ تسجيل وتحليل بالذكاء الاصطناعي",
        "table_title": "نتائج المختبر المسجلة بالذكاء الاصطناعي",
        "ai_alert_high": "⚠️ غير طبيعي / يتطلب عناية طبية",
        "ai_alert_normal": "✅ نتيجة طبيعية (Normal)"
    }
}

# 2. የ10 ዓለም አቀፍ የህክምና ዘርፎች እና የዶክተሮች መደበኛ ብዛት
SPECIALTIES_DATA = [
    ("1. Emergency & ICU (ድንገተኛ እና ጽኑ ህሙማን)", "8 - 12 Specialists", "AI Vital Signs Early Warning & Triage"),
    ("2. Internal Medicine (የውስጥ ደዌ - ልብ፣ ኩላሊት፣ ሳንባ፣ ስኳር)", "10 - 15 Specialists", "NCD Tracking & AI Drug-Interaction Check"),
    ("3. General & Specialized Surgery (ቀዶ ጥገና - አጥንት፣ ነርቭ፣ ዩሮሎጂ)", "8 - 14 Surgeons", "Pre/Post-Op Risk & Recovery Analytics"),
    ("4. OB/GYN & Pediatrics (የእናቶች፣ ጽንስ እና ህጻናት ህክምና)", "10 - 16 Specialists", "ANC Maternal Risk & Neonatal Growth AI"),
    ("5. Radiology & Imaging (ራዲዮሎጂ - CT, MRI, X-Ray, Ultrasound)", "4 - 6 Radiologists", "AI Medical Image Anomaly Detection"),
    ("6. Clinical Pathology & Lab (ፓቶሎጂ እና ላብራቶሪ ህክምና)", "3 - 5 Pathologists", "AI Lab Auto-Verification & Pattern Alert"),
    ("7. Anesthesiology (ሰመመን እና ህመም ማስታገሻ)", "5 - 8 Anesthesiologists", "Real-Time Intraoperative Oxygen & ECG AI"),
    ("8. Ophthalmology, ENT & Dermatology (ዓይን፣ ጆሮ/ጉሮሮ፣ ቆዳ)", "6 - 9 Specialists", "AI Retinal & Dermoscopic Image Screening"),
    ("9. Neurology & Psychiatry (የነርቭ እና የአእምሮ ጤና)", "4 - 6 Specialists", "Neuro-Cognitive & Behavioral Assessment AI"),
    ("10. General Practitioners - GPs (ጠቅላላ ሐኪሞች - OPD)", "15 - 25 Doctors", "AI Symptom Checker & Smart Queue Routing")
]

# 3. የተሟላ የላብራቶሪ ምርመራ ዝርዝር (8 ዋና ክፍሎች)
LAB_MENU = {
    "Hematology & Coagulation (የደም ህዋሳት)": [
        "CBC (Complete Blood Count)", "ESR", "PT / PTT / INR", "Peripheral Blood Smear", "Hemoglobin Electrophoresis"
    ],
    "Clinical Chemistry (ክሊኒካል ኬሚስትሪ)": [
        "LFT (ALT, AST, ALP, Bilirubin, Albumin)", "RFT (Creatinine, Urea, Uric Acid)",
        "Electrolytes (Na+, K+, Cl-, Ca++)", "Diabetes (FBS, RBS, HbA1c)",
        "Lipid Profile (Cholesterol, HDL, LDL, TG)", "Cardiac Markers (Troponin I/T, CK-MB)"
    ],
    "Hormones & Endocrinology (ሆርሞን)": [
        "Thyroid Panel (TSH, Free T3, Free T4)", "Fertility (Beta-hCG, FSH, LH, Prolactin)",
        "Cortisol & Insulin", "Vitamin D, Vitamin B12 & Ferritin"
    ],
    "Microbiology & Culture (ማይክሮባዮሎጂ)": [
        "Blood Culture & Sensitivity", "Urine Culture & Sensitivity", "Stool & Pus Swab Culture",
        "AFB / GeneXpert (TB)", "Gram Stain & Fungal KOH"
    ],
    "Serology & Infectious (ሴሮሎጂ)": [
        "HIV 1/2 & Viral Load", "Hepatitis (HBsAg & Anti-HCV)", "Widal & Weil-Felix",
        "VDRL / RPR / TPHA", "H. Pylori Antigen/Antibody", "CRP, ASO Titer & RF"
    ],
    "Urinalysis & Parasitology (ሽንትና ሰገራ)": [
        "Urinalysis (Chemical & Microscopic)", "Stool Examination & Occult Blood", "Blood Film (Malaria)"
    ],
    "Tumor Markers (የካንሰር ጠቋሚዎች)": [
        "PSA (Total & Free)", "CA-125 & CA 15-3", "CEA & AFP"
    ],
    "Molecular PCR & Blood Bank (ሞለኪውላር እና ደም ባንክ)": [
        "RT-PCR Viral Panel", "Biopsy / Histopathology / Pap Smear", "Blood Group (ABO/Rh) & Cross-Match"
    ]
}

def init_ai_lab_db():
    db = get_db()
    db.execute("""
        CREATE TABLE IF NOT EXISTS ai_lab_orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tenant_id INTEGER DEFAULT 1,
            mrn TEXT,
            patient_name TEXT,
            specialty TEXT,
            lab_category TEXT,
            test_name TEXT,
            result_val TEXT,
            ref_range TEXT,
            ai_flag TEXT,
            created_at TEXT
        )
    """)
    db.commit()
    db.close()

init_ai_lab_db()

AI_HOSPITAL_HTML = """
<!DOCTYPE html>
<html lang="{{ lang }}" dir="{{ t['dir'] }}">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{ t['title'] }}</title>
    <style>
        body { font-family: 'Segoe UI', Tahoma, sans-serif; background: #0b1120; color: #f8fafc; margin: 0; }
        header { background: #1e293b; padding: 15px 25px; display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; border-bottom: 1px solid #334155; gap: 10px; }
        header h1 { margin: 0; font-size: 19px; color: #38bdf8; }
        .lang-bar a { color: #e2e8f0; text-decoration: none; padding: 6px 10px; border-radius: 6px; background: #0f172a; border: 1px solid #334155; font-size: 12px; margin: 0 2px; display: inline-block; }
        .lang-bar a.active { background: #0284c7; color: #fff; border-color: #38bdf8; font-weight: bold; }
        .back-btn { background: #475569; color: #fff; padding: 8px 14px; border-radius: 6px; text-decoration: none; font-size: 13px; font-weight: bold; }
        .container { max-width: 1240px; margin: 22px auto; padding: 0 20px; }
        .panel { background: #1e293b; padding: 20px; border-radius: 12px; border: 1px solid #334155; margin-bottom: 22px; }
        .panel h2 { margin-top: 0; font-size: 17px; color: #38bdf8; border-bottom: 1px solid #334155; padding-bottom: 10px; }
        form.grid-form { display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 12px; margin-bottom: 15px; }
        input, select { padding: 10px; border-radius: 6px; border: 1px solid #475569; background: #0f172a; color: #fff; width: 100%; box-sizing: border-box; }
        button { padding: 11px 18px; background: #16a34a; color: #fff; border: none; border-radius: 6px; cursor: pointer; font-weight: bold; font-size: 14px; }
        table { width: 100%; border-collapse: collapse; font-size: 13px; }
        th, td { padding: 10px; text-align: start; border-bottom: 1px solid #334155; }
        th { color: #94a3b8; background: #0f172a; }
        .badge-alert { background: #7f1d1d; color: #fecaca; padding: 4px 8px; border-radius: 5px; font-weight: bold; }
        .badge-ok { background: #064e3b; color: #6ee7b7; padding: 4px 8px; border-radius: 5px; font-weight: bold; }
    </style>
</head>
<body>
    <header>
        <h1>{{ t['title'] }}</h1>
        <div class="lang-bar">
            <span style="font-size:12px;color:#94a3b8;">{{ t['lang_label'] }}</span>
            <a href="/ai_hospital?lang=am" class="{{ 'active' if lang == 'am' else '' }}">አማርኛ</a>
            <a href="/ai_hospital?lang=om" class="{{ 'active' if lang == 'om' else '' }}">Afaan Oromoo</a>
            <a href="/ai_hospital?lang=ti" class="{{ 'active' if lang == 'ti' else '' }}">ትግርኛ</a>
            <a href="/ai_hospital?lang=so" class="{{ 'active' if lang == 'so' else '' }}">Soomaali</a>
            <a href="/ai_hospital?lang=ar" class="{{ 'active' if lang == 'ar' else '' }}">العربية</a>
            <a href="/ai_hospital?lang=en" class="{{ 'active' if lang == 'en' else '' }}">English</a>
        </div>
        <a href="/dashboard" class="back-btn">{{ t['back'] }}</a>
    </header>

    <div class="container">
        <div class="panel">
            <h2>{{ t['lab_header'] }}</h2>
            <form method="POST" action="/add_ai_lab" class="grid-form">
                <input type="text" name="mrn" placeholder="{{ t['mrn'] }} (P-101)" required>
                <input type="text" name="patient_name" placeholder="{{ t['patient_name'] }}" required>
                <select name="specialty">
                    {% for sp in specialties %}
                    <option value="{{ sp[0] }}">{{ sp[0] }}</option>
                    {% endfor %}
                </select>
                <select name="lab_category">
                    {% for cat in lab_menu.keys() %}
                    <option value="{{ cat }}">{{ cat }}</option>
                    {% endfor %}
                </select>
                <select name="test_name">
                    {% for cat, tests in lab_menu.items() %}
                        {% for tst in tests %}
                        <option value="{{ tst }}">[{{ cat.split('(')[0].strip() }}] {{ tst }}</option>
                        {% endfor %}
                    {% endfor %}
                </select>
                <input type="text" name="result_val" placeholder="{{ t['result_val'] }} (e.g. 185 mg/dL or Positive)" required>
                <input type="text" name="ref_range" placeholder="{{ t['ref_range'] }} (e.g. 70-110 mg/dL)" required>
                <select name="ai_flag">
                    <option value="Normal">{{ t['ai_alert_normal'] }}</option>
                    <option value="Abnormal">{{ t['ai_alert_high'] }}</option>
                </select>
                <button type="submit">{{ t['submit_btn'] }}</button>
            </form>

            <h3 style="color:#e2e8f0;font-size:15px;margin-top:20px;">{{ t['table_title'] }}</h3>
            <table>
                <tr>
                    <th>MRN</th>
                    <th>{{ t['patient_name'] }}</th>
                    <th>{{ t['specialty'] }}</th>
                    <th>{{ t['test_name'] }}</th>
                    <th>{{ t['result_val'] }}</th>
                    <th>{{ t['ref_range'] }}</th>
                    <th>{{ t['flag'] }}</th>
                </tr>
                {% for r in lab_records %}
                <tr>
                    <td>{{ r['mrn'] }}</td>
                    <td>{{ r['patient_name'] }}</td>
                    <td>{{ r['specialty'] }}</td>
                    <td><strong>{{ r['test_name'] }}</strong></td>
                    <td>{{ r['result_val'] }}</td>
                    <td>{{ r['ref_range'] }}</td>
                    <td>
                        {% if r['ai_flag'] == 'Abnormal' %}
                        <span class="badge-alert">{{ t['ai_alert_high'] }}</span>
                        {% else %}
                        <span class="badge-ok">{{ t['ai_alert_normal'] }}</span>
                        {% endif %}
                    </td>
                </tr>
                {% endfor %}
            </table>
        </div>

        <div class="panel">
            <h2>{{ t['doc_header'] }}</h2>
            <table>
                <tr>
                    <th>Department / Specialty</th>
                    <th>International Standard Staffing</th>
                    <th>Tibeb BiniAI Clinical Role</th>
                </tr>
                {% for sp in specialties %}
                <tr>
                    <td><strong>{{ sp[0] }}</strong></td>
                    <td style="color:#4ade80;font-weight:bold;">{{ sp[1] }}</td>
                    <td>{{ sp[2] }}</td>
                </tr>
                {% endfor %}
            </table>
        </div>
    </div><div style="position:fixed; bottom:20px; right:20px; background:#0f172a; border:1px solid #38bdf8; padding:12px 16px; border-radius:12px; z-index:9999; box-shadow:0 4px 15px rgba(0,0,0,0.5); color:white; font-family:sans-serif;">
  <div style="font-size:13px; margin-bottom:8px; color:#38bdf8; font-weight:bold;">🔊 ጥበብ AI ድምጽ (7 ቋንቋዎች)</div>
  <select id="tibebLangSelect" style="padding:6px; border-radius:6px; background:#1e293b; color:white; border:1px solid #475569; margin-right:6px;">
    <option value="am">አማርኛ (Amharic)</option>
    <option value="om">Afaan Oromoo (ኦሮምኛ)</option>
    <option value="ti">ትግርኛ (Tigrinya)</option>
    <option value="so">Soomaali (ሶማሊኛ)</option>
    <option value="aa">Qafar af (አፋርኛ)</option>
    <option value="ar">العربية (ዓረብኛ)</option>
    <option value="en">English (እንግሊዝኛ)</option>
  </select>
  <button onclick="speakTibebPage()" style="padding:6px 14px; border-radius:6px; background:#38bdf8; color:#0f172a; font-weight:bold; border:none; cursor:pointer;">አንብብ (Speak)</button>
  <audio id="tibebAudioPlayer" style="display:none;"></audio>
 
</body>
</html>"""

@tibeb_ai_bp.route("/ai_hospital")
def ai_hospital_page():
    if "user" not in session:
        return redirect("/")
    lang = request.args.get("lang") or session.get("lang", "am")
    if lang not in TRANSLATIONS:
        lang = "am"
    session["lang"] = lang
    tenant_id = session.get("tenant_id", 1)

    db = get_db()
    lab_records = db.execute(
        "SELECT * FROM ai_lab_orders WHERE tenant_id = ? ORDER BY id DESC LIMIT 30", (tenant_id,)
    ).fetchall()
    db.close()

    return render_template_string(
        AI_HOSPITAL_HTML,
        t=TRANSLATIONS[lang],
        lang=lang,
        specialties=S
<script>
const DEFAULT_GREETINGS = {
  am: "እንኳን ወደ ጥበብ ቢኒ AI ሆስፒታል እና የላቦራቶሪ ሲስተም በሰላም መጡ።",
  om: "Baga gara sirna hospitaalaa fi laaboraatoorii Tibeb Bini AI nagaan dhuftan.",
  ti: "እንቋዕ ናብ ጥበብ ቢኒ AI ሆስፒታልን ላቦራቶሪን ሲስተም ብደሓን መጻእኩም።",
  so: "Ku soo dhawaada nidaamka isbitaalka iyo shaybaarka ee Tibeb Bini AI.",
  aa: "Tibeb Bini AI hospitaala kee laaboraatoorih maknayti fan nagay temeeten.",
  ar: "مرحباً بكم في نظام مستشفى ومختبر طِبَبْ بيني للذكاء الاصطناعي.",
  en: "Welcome to the Tibeb Bini AI Hospital and Laboratory Management System."
};

async function speakTibebPage() {
  const lang = document.getElementById('tibebLangSelect').value;
  let textToRead = window.getSelection().toString().trim();
  
  if (!textToRead) {
    textToRead = DEFAULT_GREETINGS[lang] || DEFAULT_GREETINGS.am;
  }

  try {
    const res = await fetch('/api/speak', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ text: textToRead, lang: lang })
    });
    if (!res.ok) throw new Error('የድምጽ ስህተት ተፈጥሯል');
    const blob = await res.blob();
    const audio = document.getElementById('tibebAudioPlayer');
    audio.src = URL.createObjectURL(blob);
    audio.play();
  } catch (err) {
    alert(err.message);
  }
}
</script>
PECIALTIES_DATA,
        lab_menu=LAB_MENU,
        lab_records=lab_records
    )

@tibeb_ai_bp.route("/add_ai_lab", methods=["POST"])
def add_ai_lab():
    if "user" not in session:
        return redirect("/")
    tenant_id = session.get("tenant_id", 1)
    result_val = request.form.get("result_val", "").strip()
    ai_flag = request.form.get("ai_flag", "Normal")

    # Auto-detect positive/reactive keywords if user left Normal
    if any(k in result_val.lower() for k in ["positive", "reactive", "high", "critical"]):
        ai_flag = "Abnormal"

    db = get_db()
    db.execute(
        """INSERT INTO ai_lab_orders 
           (tenant_id, mrn, patient_name, specialty, lab_category, test_name, result_val, ref_range, ai_flag, created_at) 
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            tenant_id,
            request.form.get("mrn"),
            request.form.get("patient_name"),
            request.form.get("specialty"),
            request.form.get("lab_category"),
            request.form.get("test_name"),
            result_val,
            request.form.get("ref_range"),
            ai_flag,
            datetime.now().strftime("%Y-%m-%d %H:%M")
        )
    )
    db.commit()
    db.close()
    log_action(session["user"], f"AI Lab Order: {request.form.get('test_name')} for {request.form.get('mrn')}", tenant_id)
    return redirect("/ai_hospital")

# ይህንን አንድ መስመር ከ if __name__ == "__main__": በፊት በ app.py ውስጥ ያስገቡት:

