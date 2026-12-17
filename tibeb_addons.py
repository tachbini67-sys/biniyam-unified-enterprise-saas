import os
import sqlite3
import asyncio
import io
import re
from datetime import datetime
from flask import Blueprint, render_template_string, request, redirect, session, send_file, jsonify

try:
    import psycopg2
    from psycopg2.extras import DictCursor
except ImportError:
    psycopg2 = None

try:
    import edge_tts
except ImportError:
    edge_tts = None

# ==============================================================================
# SAFE STANDALONE DB HELPER (Fixes Circular Import with app.py!)
# ==============================================================================
DATABASE_URL = os.environ.get("DATABASE_URL")
DB_NAME = "biniyam_enterprise_v60.db"

class AddonDBWrapper:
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

    def close(self):
        self.conn.close()

def get_db():
    if DATABASE_URL and psycopg2:
        url = DATABASE_URL
        if url.startswith("postgres://"):
            url = url.replace("postgres://", "postgresql://", 1)
        conn = psycopg2.connect(url)
        return AddonDBWrapper(conn, is_pg=True)
    else:
        conn = sqlite3.connect(DB_NAME)
        conn.row_factory = sqlite3.Row
        return AddonDBWrapper(conn, is_pg=False)

def log_action(username, action, tenant_id=1):
    try:
        db = get_db()
        db.execute(
            "INSERT INTO audit_logs (tenant_id, username, action, timestamp) VALUES (?, ?, ?, ?)",
            (tenant_id, username, action, datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
        )
        db.commit()
        db.close()
    except Exception:
        pass

def row_to_dict(r):
    if isinstance(r, dict):
        return r
    return {k: r[k] for k in r.keys()}

def ensure_addon_tables():
    try:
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
        db.execute("""
            CREATE TABLE IF NOT EXISTS ai_med_reminders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tenant_id INTEGER DEFAULT 1,
                mrn TEXT,
                patient_name TEXT,
                phone TEXT,
                doctor_name TEXT,
                med_name TEXT,
                schedule TEXT,
                duration_days INTEGER DEFAULT 7,
                patient_msg TEXT,
                doctor_msg TEXT,
                status TEXT DEFAULT 'Active (Sent)',
                created_at TEXT
            )
        """)
        db.execute("""
            CREATE TABLE IF NOT EXISTS ai_appointments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tenant_id INTEGER DEFAULT 1,
                mrn TEXT,
                patient_name TEXT,
                phone TEXT,
                doctor_name TEXT,
                department TEXT,
                appt_date TEXT,
                appt_time TEXT,
                patient_msg TEXT,
                doctor_msg TEXT,
                status TEXT DEFAULT 'Scheduled (Notified)',
                created_at TEXT
            )
        """)
        db.commit()
        db.close()
    except Exception:
        pass

ensure_addon_tables()

# ==============================================================================
# 7-LANGUAGE NEURAL VOICE ENGINE (Amharic, Oromo, Afar, Somali, Tigrinya, Arabic, English)
# ==============================================================================
tts_bp = Blueprint("tts_bp", __name__)

VOICE_MAP = {
    "am": ["am-ET-MekdesNeural", "am-ET-AmehaNeural"],
    "ti": ["am-ET-MekdesNeural", "am-ET-AmehaNeural"],
    "so": ["so-SO-UbaxNeural", "so-SO-MuuseNeural", "sw-KE-ZuriNeural"],
    "om": ["so-SO-UbaxNeural", "sw-KE-ZuriNeural", "sw-TZ-RehemaNeural"],
    "aa": ["so-SO-UbaxNeural", "sw-KE-ZuriNeural"],
    "ar": ["ar-SA-ZariyahNeural", "ar-EG-SalmaNeural"],
    "en": ["en-US-AriaNeural", "en-GB-SoniaNeural"]
}

def clean_for_speech(text, lang):
    if not text:
        return ""
    # Clean apostrophes & special characters so Somali/Oromo TTS doesn't break
    t = text.replace("'", "").replace("’", "").replace("`", "")
    t = re.sub(r"[\*#_\[\]\(\)\|]", " ", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t[:450]

async def _synthesize(text, voices):
    for v in voices:
        try:
            communicate = edge_tts.Communicate(text, v)
            buf = io.BytesIO()
            async for chunk in communicate.stream():
                if chunk["type"] == "audio":
                    buf.write(chunk["data"])
            data = buf.getvalue()
            if len(data) > 100:
                return data
        except Exception:
            continue
    return b""

@tts_bp.route("/api/speak", methods=["POST"])
def api_speak():
    data = request.get_json(silent=True) or {}
    text = data.get("text", "").strip()
    lang = data.get("lang", "am").strip()
    if lang not in VOICE_MAP:
        lang = "am"

    cleaned = clean_for_speech(text, lang)
    if not cleaned or not edge_tts:
        return jsonify({"error": "TTS unavailable"}), 503

    voices = VOICE_MAP[lang]
    try:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        audio_bytes = loop.run_until_complete(_synthesize(cleaned, voices))
        loop.close()
    except Exception:
        audio_bytes = b""

    if not audio_bytes:
        return jsonify({"error": "Empty audio"}), 503

    return send_file(io.BytesIO(audio_bytes), mimetype="audio/mpeg")

# ==============================================================================
# MODULE 1: 7-LANGUAGE AI HOSPITAL, 10 SPECIALISTS & COMPREHENSIVE LAB
# ==============================================================================
tibeb_ai_bp = Blueprint("tibeb_ai_bp", __name__)

LANG_UI = {
    "am": {
        "dir": "ltr",
        "title": "ጥበብ BiniAI — ባለ 7 ቋንቋ የAI ሆስፒታል፣ ዶክተሮች እና ላብራቶሪ",
        "back": "← ወደ ዋናው ዳሽቦርድ ተመለስ",
        "greeting": "ጤና ይስጥልኝ፣ እንኳን ወደ ጥበብ ቢኒ ኤአይ ባለ ሰባት ቋንቋ ሆስፒታል እና ላብራቶሪ በደህና መጡ።",
        "lab_header": "🔬 በAI የሚመራ የተሟላ ላብራቶሪ እና የታካሚ ምርመራ",
        "doc_header": "👨‍⚕️ 10 ዓለም አቀፍ የሆስፒታል ስፔሻሊስቶች ምደባ",
        "mrn": "የታካሚ መለያ (MRN)",
        "patient_name": "የታካሚ ሙሉ ስም",
        "specialty": "የህክምና ዘርፍ",
        "test_name": "የምርመራ አይነት",
        "result_val": "የምርመራ ውጤት / ምልክት",
        "ref_range": "መደበኛ መጠን",
        "submit_btn": "+ በAI ተንትን እና መዝግብ",
        "listen_btn": "🔊 ድምፅ ስማ",
        "normal_lbl": "✅ መደበኛ (Normal)",
        "abnormal_lbl": "⚠️ ትኩረት የሚሻ (Abnormal)"
    },
    "en": {
        "dir": "ltr",
        "title": "Tibeb BiniAI — 7-Language AI Hospital, Specialists & Lab",
        "back": "← Back to Dashboard",
        "greeting": "Welcome to Tibeb BiniAI seven language smart hospital and laboratory command center.",
        "lab_header": "🔬 AI-Driven Comprehensive Laboratory & Clinical Analyzer",
        "doc_header": "👨‍⚕️ 10 International Hospital Medical Specialties",
        "mrn": "Patient MRN",
        "patient_name": "Patient Full Name",
        "specialty": "Medical Specialty",
        "test_name": "Lab Test Name",
        "result_val": "Result / Symptoms",
        "ref_range": "Reference Range",
        "submit_btn": "+ Analyze with AI & Save",
        "listen_btn": "🔊 Listen",
        "normal_lbl": "✅ Normal",
        "abnormal_lbl": "⚠️ Abnormal / Alert"
    },
    "om": {
        "dir": "ltr",
        "title": "Tibeb BiniAI — Laaboraatoorii AI fi Ispeeshaalistoota 10 (Afaan 7)",
        "back": "← Gara Daashboordiitti Deebi'i",
        "greeting": "Akkam jirtu, baga gara giddugala hospitaalaa fi laaboraatoorii ammayyaa Tibeb BiniAI nagaan dhuftan.",
        "lab_header": "🔬 Qorannoo Laaboraatoorii Guutuu fi Xiinxala AI",
        "doc_header": "👨‍⚕️ Ramaddii Ispeeshaalistoota Hospitaalaa 10",
        "mrn": "Lakkoofsa MRN",
        "patient_name": "Maqaa Guutuu Dhukkubsataa",
        "specialty": "Damee Yaalaa",
        "test_name": "Gosa Qorannoo",
        "result_val": "Bu'aa Qorannoo / Mallattoo",
        "ref_range": "Sadarkaa Idilee",
        "submit_btn": "+ AI'n Xiinxali & Galmeessi",
        "listen_btn": "🔊 Dhaggeeffadhu",
        "normal_lbl": "✅ Idilee (Normal)",
        "abnormal_lbl": "⚠️ Xiyyeeffannoo Barbaada"
    },
    "so": {
        "dir": "ltr",
        "title": "Tibeb BiniAI — Isbitaalka AI, Dhakhaatiirta iyo Shaybaarka (7 Luqadood)",
        "back": "← Ku Noqo Dashboard-ka",
        "greeting": "Salaan, ku soo dhawaada xarunta isbitaalka iyo shaybaarka caqliga leh ee Tibeb BiniAI.",
        "lab_header": "🔬 Shaybaarka Dhamaystiran iyo Falanqaynta AI",
        "doc_header": "👨‍⚕️ 10 Takhasus oo Caafimaad oo Caalami ah",
        "mrn": "Aqoonsiga MRN",
        "patient_name": "Magaca Buuxa ee Bukaanka",
        "specialty": "Takhasuska Caafimaadka",
        "test_name": "Nooca Baaritaanka",
        "result_val": "Natiijada / Calaamadaha",
        "ref_range": "Heerka Caadiga ah",
        "submit_btn": "+ Ku Falanqee AI & Keydi",
        "listen_btn": "🔊 Dhageyso",
        "normal_lbl": "✅ Caadi ah (Normal)",
        "abnormal_lbl": "⚠️ Aan Caadi Ahayn"
    },
    "aa": {
        "dir": "ltr",
        "title": "Tibeb BiniAI — Qafaraf AI Hospitaal kee Laaboraatoorii (7 Af)",
        "back": "← Daashboordil Gac",
        "greeting": "Salaama, Tibeb BiniAI hospitaal kee laaboraatoorii fan nagaa luk temeeten.",
        "lab_header": "🔬 Laaboraatoorii Fokkaaq kee AI Xiinxala",
        "doc_header": "👨‍⚕️ 10 Hospitaal Doktooritte Buxa",
        "mrn": "MRN Ixxima",
        "patient_name": "Biyaakita Migaaqa",
        "specialty": "Dayli Ludda",
        "test_name": "Fokkaaq Qaynaata",
        "result_val": "Fokkaaq Xalu / Asta",
        "ref_range": "Massa Caddo",
        "submit_btn": "+ AI-lluk Fokkaaq & Oobis",
        "listen_btn": "🔊 Oobbi",
        "normal_lbl": "✅ Massa (Normal)",
        "abnormal_lbl": "⚠️ Fayxi Faxxa"
    },
    "ti": {
        "dir": "ltr",
        "title": "ጥበብ BiniAI — ብ7 ቋንቋታት ዝሰርሕ AI ሆስፒታልን ላብራቶርን",
        "back": "← ናብ ዳሽቦርድ ተመለስ",
        "greeting": "ሰላም፣ እንቋዕ ናብ ጥበብ ቢኒ ኤአይ ብሸውዓተ ቋንቋታት ዝሰርሕ ሆስፒታልን ላብራቶርን ብደሓን መጻእኩም።",
        "lab_header": "🔬 ብAI ዝምራሕ ምሉእ መርመራ ላብራቶሪ",
        "doc_header": "👨‍⚕️ 10 ዓለም ለኻዊ ስፔሻሊስት ሓካይም",
        "mrn": "መለለዪ MRN",
        "patient_name": "ምሉእ ስም ሕሙም",
        "specialty": "ዓውዲ ሕክምና",
        "test_name": "ዓይነት መርመራ",
        "result_val": "ውጽኢት መርመራ / ምልክት",
        "ref_range": "ንቡር መጠን",
        "submit_btn": "+ ብAI ተንትንን መዝግብን",
        "listen_btn": "🔊 ድምጺ ስማዕ",
        "normal_lbl": "✅ ንቡር (Normal)",
        "abnormal_lbl": "⚠️ ቆላሕታ ዘድልዮ"
    },
    "ar": {
        "dir": "rtl",
        "title": "طيبب BiniAI — المستشفى والمختبر الذكي بـ 7 لغات",
        "back": "→ العودة إلى لوحة التحكم",
        "greeting": "مرحباً بكم في مركز طيبب بيني للذكاء الاصطناعي والمختبر الطبي بسبع لغات.",
        "lab_header": "🔬 نظام المختبر الشامل وتحليل النتائج بالذكاء الاصطناعي",
        "doc_header": "👨‍⚕️ 10 تخصصات طبية عالمية بالمستشفى",
        "mrn": "رقم ملف المريض",
        "patient_name": "الاسم الكامل للمريض",
        "specialty": "التخصص الطبي",
        "test_name": "اسم الفحص المخبري",
        "result_val": "نتيجة الفحص / الأعراض",
        "ref_range": "المعدل الطبيعي",
        "submit_btn": "+ تحليل بالذكاء الاصطناعي وحفظ",
        "listen_btn": "🔊 استمع",
        "normal_lbl": "✅ طبيعي (Normal)",
        "abnormal_lbl": "⚠️ غير طبيعي / تنبيه"
    }
}

def build_spoken_lab_text(lang, r):
    p = r.get("patient_name", "")
    tst = r.get("test_name", "")
    res = r.get("result_val", "")
    abn = (r.get("ai_flag") == "Abnormal")
    if lang == "am":
        status = "ከመደበኛ በላይ ስለሆነ የሐኪም ትኩረት ያስፈልገዋል" if abn else "መደበኛ ውጤት ነው"
        return f"ታካሚ {p}፣ የምርመራ አይነት {tst}፣ ውጤቱ {res} ሲሆን {status}።"
    elif lang == "om":
        status = "idilee ol waan taheef xiyyeeffannoo doktoraa barbaada" if abn else "bu'aa idilee fi nagaa dha"
        return f"Dhukkubsataa {p}, qorannoon {tst}, bu'aan isaa {res} yoo tahu, {status}."
    elif lang == "so":
        status = "waa ka sareeyaa heerka caadiga ah wuxuuna u baahan yahay dhakhtar" if abn else "natiijadu waa caadi"
        return f"Bukaanka {p}, baaritaanka {tst}, natiijadu waa {res}, {status}."
    elif lang == "aa":
        status = "massa caddok daga takkemih sababatah doktoor fayxi faxxa" if abn else "massa xalu kinni"
        return f"Biyaakita {p}, fokkaaq {tst}, xalu {res} kinni, {status}."
    elif lang == "ti":
        status = "ካብ ንቡር ወጻኢ ስለዝኾነ ቆላሕታ ሓኪም የድልዮ" if abn else "ንቡር ውጽኢት እዩ"
        return f"ሕሙም {p}፣ ዓይነት መርመራ {tst}፣ ውጽኢት {res}፣ {status}።"
    elif lang == "ar":
        status = "غير طبيعي ويتطلب مراجعة الطبيب فوراً" if abn else "النتيجة طبيعية"
        return f"المريض {p}، الفحص {tst}، النتيجة {res}، {status}."
    else:
        status = "abnormal and requires immediate clinical attention" if abn else "within normal reference range"
        return f"Patient {p}, test {tst}, result is {res}, which is {status}."

SPECIALTIES_DATA = [
    ("1. Emergency & ICU (ድንገተኛ እና ጽኑ ህሙማን)", "8 - 12 Specialists", "AI Vital Signs Early Warning & Triage"),
    ("2. Internal Medicine (የውስጥ ደዌ)", "10 - 15 Specialists", "NCD Tracking & Drug-Interaction Check"),
    ("3. General & Specialized Surgery (ቀዶ ጥገና)", "8 - 14 Surgeons", "Pre/Post-Op Risk & Recovery Analytics"),
    ("4. OB/GYN & Pediatrics (እናቶችና ህጻናት)", "10 - 16 Specialists", "ANC Maternal Risk & Neonatal Growth AI"),
    ("5. Radiology & Imaging (ራዲዮሎጂ)", "4 - 6 Radiologists", "AI Medical Image Anomaly Detection"),
    ("6. Clinical Pathology & Lab (ፓቶሎጂ እና ላብራቶሪ)", "3 - 5 Pathologists", "AI Lab Auto-Verification & Pattern Alert"),
    ("7. Anesthesiology (ሰመመን)", "5 - 8 Anesthesiologists", "Real-Time Intraoperative Oxygen & ECG AI"),
    ("8. Ophthalmology, ENT & Dermatology (ዓይን፣ ጆሮ፣ ቆዳ)", "6 - 9 Specialists", "AI Retinal & Dermoscopic Screening"),
    ("9. Neurology & Psychiatry (ነርቭ እና አእምሮ)", "4 - 6 Specialists", "Neuro-Cognitive Assessment AI"),
    ("10. General Practitioners - GPs (ጠቅላላ ሐኪሞች)", "15 - 25 Doctors", "AI Symptom Checker & Smart Queue")
]

LAB_TESTS = [
    "Hematology: CBC (Complete Blood Count)",
    "Hematology: ESR / PT / INR",
    "Chemistry: FBS / RBS / HbA1c (Diabetes)",
    "Chemistry: LFT (ALT, AST, Bilirubin)",
    "Chemistry: RFT (Creatinine, Urea)",
    "Chemistry: Lipid Profile & Troponin I",
    "Hormones: Thyroid (TSH, Free T3/T4)",
    "Microbiology: Blood / Urine Culture / GeneXpert TB",
    "Serology: HIV 1/2 / HBsAg / HCV / Widal / H. Pylori",
    "Parasitology: Blood Film (Malaria) / Stool / Urinalysis"
]

AI_HOSPITAL_HTML = """
<!DOCTYPE html>
<html lang="{{ lang }}" dir="{{ t['dir'] }}">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{ t['title'] }}</title>
    <style>
        body { font-family: 'Segoe UI', Tahoma, sans-serif; background: #0b1120; color: #f8fafc; margin: 0; }
        header { background: #1e293b; padding: 14px 22px; display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; border-bottom: 1px solid #334155; gap: 10px; }
        header h1 { margin: 0; font-size: 17px; color: #38bdf8; }
        .lang-bar { display: flex; flex-wrap: wrap; gap: 6px; }
        .lang-bar a { color: #e2e8f0; text-decoration: none; padding: 7px 12px; border-radius: 6px; background: #0f172a; border: 1px solid #334155; font-size: 13px; font-weight: bold; }
        .lang-bar a.active { background: #0284c7; color: #fff; border-color: #38bdf8; }
        .back-btn { background: #475569; color: #fff; padding: 7px 12px; border-radius: 6px; text-decoration: none; font-size: 12px; font-weight: bold; }
        .container { max-width: 1240px; margin: 20px auto; padding: 0 20px; }
        .panel { background: #1e293b; padding: 20px; border-radius: 12px; border: 1px solid #334155; margin-bottom: 20px; }
        .panel h2 { margin-top: 0; font-size: 16px; color: #38bdf8; border-bottom: 1px solid #334155; padding-bottom: 10px; }
        form.grid-form { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 10px; margin-bottom: 15px; }
        input, select { padding: 10px; border-radius: 6px; border: 1px solid #475569; background: #0f172a; color: #fff; width: 100%; box-sizing: border-box; }
        button.submit-btn { padding: 10px 16px; background: #16a34a; color: #fff; border: none; border-radius: 6px; cursor: pointer; font-weight: bold; }
        table { width: 100%; border-collapse: collapse; font-size: 13px; }
        th, td { padding: 10px; text-align: start; border-bottom: 1px solid #334155; }
        th { color: #94a3b8; background: #0f172a; }
        .speak-btn { background: #0284c7; color: #fff; border: none; padding: 6px 10px; border-radius: 5px; cursor: pointer; font-size: 12px; font-weight: bold; }
        .badge-alert { background: #7f1d1d; color: #fecaca; padding: 4px 8px; border-radius: 5px; font-weight: bold; }
        .badge-ok { background: #064e3b; color: #6ee7b7; padding: 4px 8px; border-radius: 5px; font-weight: bold; }
        #voiceToast { position: fixed; bottom: 18px; right: 18px; background: #0284c7; color: #fff; padding: 10px 16px; border-radius: 8px; font-size: 13px; font-weight: bold; display: none; box-shadow: 0 6px 20px rgba(0,0,0,0.4); z-index: 9999; }
    </style>
</head>
<body>
    <header>
        <h1>{{ t['title'] }}</h1>
        <div class="lang-bar">
            <a href="/ai_hospital?lang=am&greet=1" class="{{ 'active' if lang == 'am' else '' }}">አማርኛ (Amharic)</a>
            <a href="/ai_hospital?lang=en&greet=1" class="{{ 'active' if lang == 'en' else '' }}">English</a>
            <a href="/ai_hospital?lang=om&greet=1" class="{{ 'active' if lang == 'om' else '' }}">Afaan Oromoo</a>
            <a href="/ai_hospital?lang=so&greet=1" class="{{ 'active' if lang == 'so' else '' }}">Af-Soomaali</a>
            <a href="/ai_hospital?lang=aa&greet=1" class="{{ 'active' if lang == 'aa' else '' }}">Qafar af (Afar)</a>
            <a href="/ai_hospital?lang=ti&greet=1" class="{{ 'active' if lang == 'ti' else '' }}">ትግርኛ (Tigrinya)</a>
            <a href="/ai_hospital?lang=ar&greet=1" class="{{ 'active' if lang == 'ar' else '' }}">العربية (Arabic)</a>
        </div>
        <a href="/dashboard" class="back-btn">{{ t['back'] }}</a>
    </header>

    <div class="container">
        <div class="panel">
            <div style="display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid #334155;padding-bottom:10px;margin-bottom:15px;">
                <h2 style="border:none;margin:0;padding:0;">{{ t['lab_header'] }}</h2>
                <button type="button" class="speak-btn" data-lang="{{ lang }}" data-text="{{ t['greeting'] }}" onclick="playRowVoice(this)">🔊 {{ t['listen_btn'] }}</button>
            </div>
            <form method="POST" action="/add_ai_lab" class="grid-form">
                <input type="text" name="mrn" placeholder="{{ t['mrn'] }} (P-101)" required>
                <input type="text" name="patient_name" placeholder="{{ t['patient_name'] }}" required>
                <select name="specialty">
                    {% for sp in specialties %}
                    <option value="{{ sp[0] }}">{{ sp[0] }}</option>
                    {% endfor %}
                </select>
                <select name="test_name">
                    {% for tst in lab_tests %}
                    <option value="{{ tst }}">{{ tst }}</option>
                    {% endfor %}
                </select>
                <input type="text" name="result_val" placeholder="{{ t['result_val'] }}" required>
                <input type="text" name="ref_range" placeholder="{{ t['ref_range'] }}" value="70 - 110" required>
                <button type="submit" class="submit-btn">{{ t['submit_btn'] }}</button>
            </form>

            <table>
                <tr>
                    <th>MRN</th>
                    <th>{{ t['patient_name'] }}</th>
                    <th>{{ t['test_name'] }}</th>
                    <th>{{ t['result_val'] }}</th>
                    <th>AI Status</th>
                    <th>Voice ({{ lang.upper() }})</th>
                </tr>
                {% for r in lab_records %}
                <tr>
                    <td>{{ r['mrn'] }}</td>
                    <td>{{ r['patient_name'] }}</td>
                    <td><strong>{{ r['test_name'] }}</strong></td>
                    <td>{{ r['result_val'] }}</td>
                    <td>
                        {% if r['ai_flag'] == 'Abnormal' %}
                        <span class="badge-alert">{{ t['abnormal_lbl'] }}</span>
                        {% else %}
                        <span class="badge-ok">{{ t['normal_lbl'] }}</span>
                        {% endif %}
                    </td>
                    <td>
                        <button type="button" class="speak-btn" data-lang="{{ lang }}" data-text="{{ r['spoken_text'] }}" onclick="playRowVoice(this)">{{ t['listen_btn'] }}</button>
                    </td>
                </tr>
                {% endfor %}
            </table>
        </div>

        <div class="panel">
            <h2>{{ t['doc_header'] }}</h2>
            <table>
                <tr>
                    <th>Specialty</th>
                    <th>Staffing</th>
                    <th>AI Clinical Role</th>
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
    </div>

    <div id="voiceToast">🔊 Speaking...</div>
    <audio id="aiAudioPlayer" style="display:none;"></audio>

    <script>
        async function speakText(text, lang) {
            if (!text) return;
            const toast = document.getElementById("voiceToast");
            toast.innerText = "🔊 Speaking (" + lang.toUpperCase() + ")...";
            toast.style.display = "block";

            try {
                const resp = await fetch("/api/speak", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ text: text, lang: lang })
                });
                if (resp.ok) {
                    const blob = await resp.blob();
                    const url = URL.createObjectURL(blob);
                    const player = document.getElementById("aiAudioPlayer");
                    player.src = url;
                    player.onended = () => { toast.style.display = "none"; };
                    await player.play();
                    return;
                }
            } catch (e) {}

            // Fallback to browser TTS if server TTS fails
            if ("speechSynthesis" in window) {
                window.speechSynthesis.cancel();
                const u = new SpeechSynthesisUtterance(text);
                u.lang = lang === "ar" ? "ar-SA" : (lang === "am" || lang === "ti" ? "am-ET" : "en-US");
                u.onend = () => { toast.style.display = "none"; };
                window.speechSynthesis.speak(u);
            } else {
                toast.style.display = "none";
            }
        }

        function playRowVoice(btn) {
            const text = btn.getAttribute("data-text");
            const lang = btn.getAttribute("data-lang");
            speakText(text, lang);
        }

        window.addEventListener("DOMContentLoaded", () => {
            const params = new URLSearchParams(window.location.search);
            if (params.get("greet") === "1") {
                speakText({{ t['greeting'] | tojson }}, "{{ lang }}");
            } else if (params.get("speak_latest") === "1") {
                const firstBtn = document.querySelector("table .speak-btn");
                if (firstBtn) playRowVoice(firstBtn);
            }
        });
    </script>
</body>
</html>
"""

@tibeb_ai_bp.route("/ai_hospital")
def ai_hospital_page():
    if "user" not in session:
        return redirect("/")
    lang = request.args.get("lang") or session.get("lang", "am")
    if lang not in LANG_UI:
        lang = "am"
    session["lang"] = lang
    tenant_id = session.get("tenant_id", 1)

    db = get_db()
    rows = db.execute("SELECT * FROM ai_lab_orders WHERE tenant_id = ? ORDER BY id DESC LIMIT 25", (tenant_id,)).fetchall()
    db.close()

    lab_records = []
    for row in rows:
        d = row_to_dict(row)
        d["spoken_text"] = build_spoken_lab_text(lang, d)
        lab_records.append(d)

    return render_template_string(
        AI_HOSPITAL_HTML,
        t=LANG_UI[lang],
        lang=lang,
        specialties=SPECIALTIES_DATA,
        lab_tests=LAB_TESTS,
        lab_records=lab_records
    )

@tibeb_ai_bp.route("/add_ai_lab", methods=["POST"])
def add_ai_lab():
    if "user" not in session:
        return redirect("/")
    tenant_id = session.get("tenant_id", 1)
    result_val = request.form.get("result_val", "").strip()
    ai_flag = "Abnormal" if any(k in result_val.lower() for k in ["positive", "reactive", "high", "critical", "positve"]) else "Normal"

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
            "Clinical Lab",
            request.form.get("test_name"),
            result_val,
            request.form.get("ref_range"),
            ai_flag,
            datetime.now().strftime("%Y-%m-%d %H:%M")
        )
    )
    db.commit()
    db.close()
    log_action(session["user"], f"AI Lab Order: {request.form.get('test_name')}", tenant_id)
    return redirect("/ai_hospital?speak_latest=1")

# ==============================================================================
# MODULE 2: 7-LANGUAGE AI MEDICATION & APPOINTMENT REMINDERS
# ==============================================================================
tibeb_reminder_bp = Blueprint("tibeb_reminder_bp", __name__)

REM_UI = {
    "am": {
        "dir": "ltr",
        "title": "ጥበብ BiniAI — ባለ 7 ቋንቋ የመድኃኒት እና የቀጠሮ AI መልእክት",
        "back": "← ወደ ዳሽቦርድ ተመለስ",
        "med_title": "💊 የመድኃኒት አወሳሰድ መከታተያ",
        "appt_title": "📅 የህክምና ቀጠሮ መከታተያ",
        "mrn": "MRN",
        "patient_name": "የታካሚ ስም",
        "phone": "ስልክ",
        "doctor_name": "የዶክተር ስም",
        "med_name": "መድኃኒት እና መጠን",
        "schedule": "የአወሳሰድ ሰዓት",
        "save_med": "+ መድኃኒት መዝግብ",
        "save_appt": "+ ቀጠሮ መዝግብ",
        "listen_btn": "🔊 ድምፅ ስማ"
    },
    "en": {
        "dir": "ltr",
        "title": "Tibeb BiniAI — 7-Language Medication & Appointment AI",
        "back": "← Back to Dashboard",
        "med_title": "💊 Medication Adherence Tracker",
        "appt_title": "📅 Appointment & Follow-Up Tracker",
        "mrn": "MRN",
        "patient_name": "Patient Name",
        "phone": "Phone",
        "doctor_name": "Doctor Name",
        "med_name": "Medication & Dose",
        "schedule": "Schedule",
        "save_med": "+ Save Medication",
        "save_appt": "+ Save Appointment",
        "listen_btn": "🔊 Listen"
    },
    "om": {
        "dir": "ltr",
        "title": "Tibeb BiniAI — Hordoffii Qorichaa fi Beellamaa (Afaan 7)",
        "back": "← Gara Daashboordiitti Deebi'i",
        "med_title": "💊 Hordoffii Qorichaa",
        "appt_title": "📅 Hordoffii Beellamaa",
        "mrn": "MRN",
        "patient_name": "Maqaa Dhukkubsataa",
        "phone": "Bilbila",
        "doctor_name": "Maqaa Doktoraa",
        "med_name": "Maqaa Qorichaa",
        "schedule": "Sa'aatii",
        "save_med": "+ Qoricha Galmeessi",
        "save_appt": "+ Beellama Galmeessi",
        "listen_btn": "🔊 Dhaggeeffadhu"
    },
    "so": {
        "dir": "ltr",
        "title": "Tibeb BiniAI — Xasuusiyaha Daawada iyo Ballanta (7 Luqadood)",
        "back": "← Ku Noqo Dashboard-ka",
        "med_title": "💊 Dabagalka Daawada",
        "appt_title": "📅 Dabagalka Ballanta",
        "mrn": "MRN",
        "patient_name": "Magaca Bukaanka",
        "phone": "Telefoonka",
        "doctor_name": "Magaca Dhakhtarka",
        "med_name": "Magaca Daawada",
        "schedule": "Waqtiga",
        "save_med": "+ Keydi Daawada",
        "save_appt": "+ Keydi Ballanta",
        "listen_btn": "🔊 Dhageyso"
    },
    "aa": {
        "dir": "ltr",
        "title": "Tibeb BiniAI — Dayla kee Ballan Kassisa (7 Af)",
        "back": "← Daashboordil Gac",
        "med_title": "💊 Dayla Kataayyo",
        "appt_title": "📅 Ballan Kataayyo",
        "mrn": "MRN",
        "patient_name": "Biyaakita Migaaqa",
        "phone": "Silki",
        "doctor_name": "Doktoor Migaaqa",
        "med_name": "Dayla Migaaqa",
        "schedule": "Wakhti",
        "save_med": "+ Dayla Oobis",
        "save_appt": "+ Ballan Oobis",
        "listen_btn": "🔊 Oobbi"
    },
    "ti": {
        "dir": "ltr",
        "title": "ጥበብ BiniAI — ብ7 ቋንቋታት መዘኻኸሪ መድሓኒትን ቆጸራን",
        "back": "← ናብ ዳሽቦርድ ተመለስ",
        "med_title": "💊 ክትትል መድሓኒት",
        "appt_title": "📅 ክትትል ቆጸራ",
        "mrn": "MRN",
        "patient_name": "ስም ሕሙም",
        "phone": "ስልኪ",
        "doctor_name": "ስም ዶክተር",
        "med_name": "መድሓኒት",
        "schedule": "ሰዓት",
        "save_med": "+ መድሓኒት መዝግብ",
        "save_appt": "+ ቆጸራ መዝግብ",
        "listen_btn": "🔊 ድምጺ ስማዕ"
    },
    "ar": {
        "dir": "rtl",
        "title": "طيبب BiniAI — تذكير الأدوية والمواعيد بـ 7 لغات",
        "back": "→ العودة إلى لوحة التحكم",
        "med_title": "💊 متابعة الأدوية",
        "appt_title": "📅 متابعة المواعيد",
        "mrn": "رقم الملف",
        "patient_name": "اسم المريض",
        "phone": "الهاتف",
        "doctor_name": "اسم الطبيب",
        "med_name": "الدواء",
        "schedule": "الوقت",
        "save_med": "+ حفظ الدواء",
        "save_appt": "+ حفظ الموعد",
        "listen_btn": "🔊 استمع"
    }
}

def gen_msgs(lang, p_name, d_name, med="", sched="", d_date="", d_time="", is_appt=False):
    if not is_appt:
        m = {
            "am": (f"ጤና ይስጥልኝ {p_name}፣ መድኃኒትዎን {med} {sched} መውሰድዎን አይርሱ።", f"ዶ/ር {d_name}፦ ለታካሚ {p_name} {med} ታዟል።"),
            "om": (f"Akkam {p_name}, qoricha keessan {med} {sched} fudhachuu hin dagatinaa.", f"Dr {d_name}: Qorichi {med} dhukkubsataa {p_name} f ajajameera."),
            "so": (f"Salaan {p_name}, ha illoobin inaad qaadato daawadaada {med} {sched}.", f"Dr {d_name}: Daawada {med} waxaa loo qoray {p_name}."),
            "aa": (f"Salaama {p_name}, ku dayla {med} {sched} beytaamih ma hawweenin.", f"Dr {d_name}: {med} biyaakita {p_name} h yontocowwe."),
            "ti": (f"ሰላም {p_name}፣ መድሓኒትኩም {med} {sched} ምውሳድ ኣይትረስዑ።", f"ዶ/ር {d_name}፦ ንሕሙም {p_name} {med} ተኣዚዙ ኣሎ።"),
            "ar": (f"مرحباً {p_name}، يرجى تناول دوائك {med} في وقت {sched}.", f"د. {d_name}: تم وصف {med} للمريض {p_name}."),
            "en": (f"Hello {p_name}, please remember to take {med} {sched}.", f"Dr. {d_name}: Prescribed {med} for {p_name}.")
        }
    else:
        m = {
            "am": (f"ውድ {p_name}፣ ከዶ/ር {d_name} ጋር በ {d_date} በ {d_time} ቀጠሮ አለዎት።", f"ዶ/ር {d_name}፦ ታካሚ {p_name} በ {d_date} ቀጠሮ አለው።"),
            "om": (f"Kabajamoo {p_name}, Dr {d_name} waliin gaafa {d_date} sa'aatii {d_time} beellama qabdu.", f"Dr {d_name}: {p_name} gaafa {d_date} beellama qaba."),
            "so": (f"Mudane {p_name}, waxaad ballan la leedahay Dr {d_name} taariikhda {d_date} saacadda {d_time}.", f"Dr {d_name}: {p_name} wuxuu ballan leeyahay {d_date}."),
            "aa": (f"Saqalah {p_name}, Dr {d_name} lih {d_date} {d_time} ballan lito.", f"Dr {d_name}: {p_name} {d_date} ballan le."),
            "ti": (f"ዝኸበርኩም {p_name}፣ ምስ ዶ/ር {d_name} ዕለት {d_date} ሰዓት {d_time} ቆጸራ ኣለኩም።", f"ዶ/ር {d_name}፦ {p_name} ዕለት {d_date} ቆጸራ ኣለዎ።"),
            "ar": (f"عزيزي {p_name}، لديك موعد مع د. {d_name} بتاريخ {d_date} الساعة {d_time}.", f"د. {d_name}: موعد المريض {p_name} بتاريخ {d_date}."),
            "en": (f"Dear {p_name}, you have an appointment with Dr. {d_name} on {d_date} at {d_time}.", f"Dr. {d_name}: {p_name} scheduled on {d_date}.")
        }
    return m.get(lang, m["am"])

REMINDER_HTML = """
<!DOCTYPE html>
<html lang="{{ lang }}" dir="{{ t['dir'] }}">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{ t['title'] }}</title>
    <style>
        body { font-family: 'Segoe UI', Tahoma, sans-serif; background: #0b1120; color: #f8fafc; margin: 0; }
        header { background: #1e293b; padding: 14px 22px; display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; border-bottom: 1px solid #334155; gap: 10px; }
        header h1 { margin: 0; font-size: 17px; color: #38bdf8; }
        .lang-bar { display: flex; flex-wrap: wrap; gap: 6px; }
        .lang-bar a { color: #e2e8f0; text-decoration: none; padding: 6px 10px; border-radius: 6px; background: #0f172a; border: 1px solid #334155; font-size: 12px; font-weight: bold; }
        .lang-bar a.active { background: #0284c7; color: #fff; }
        .back-btn { background: #475569; color: #fff; padding: 7px 12px; border-radius: 6px; text-decoration: none; font-size: 12px; font-weight: bold; }
        .container { max-width: 1240px; margin: 20px auto; padding: 0 20px; }
        .panel { background: #1e293b; padding: 20px; border-radius: 12px; border: 1px solid #334155; margin-bottom: 20px; }
        .panel h2 { margin-top: 0; font-size: 16px; color: #38bdf8; border-bottom: 1px solid #334155; padding-bottom: 10px; }
        form.grid-form { display: grid; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr)); gap: 10px; margin-bottom: 15px; }
        input, select { padding: 10px; border-radius: 6px; border: 1px solid #475569; background: #0f172a; color: #fff; width: 100%; box-sizing: border-box; }
        button.submit-btn { padding: 10px 16px; background: #16a34a; color: #fff; border: none; border-radius: 6px; cursor: pointer; font-weight: bold; }
        table { width: 100%; border-collapse: collapse; font-size: 13px; }
        th, td { padding: 10px; text-align: start; border-bottom: 1px solid #334155; }
        th { color: #94a3b8; background: #0f172a; }
        .speak-btn { background: #0284c7; color: #fff; border: none; padding: 5px 9px; border-radius: 5px; cursor: pointer; font-size: 12px; font-weight: bold; }
        #voiceToast { position: fixed; bottom: 18px; right: 18px; background: #0284c7; color: #fff; padding: 10px 16px; border-radius: 8px; font-size: 13px; font-weight: bold; display: none; z-index: 9999; }
    </style>
</head>
<body>
    <header>
        <h1>{{ t['title'] }}</h1>
        <div class="lang-bar">
            <a href="/ai_reminders?lang=am" class="{{ 'active' if lang == 'am' else '' }}">አማርኛ</a>
            <a href="/ai_reminders?lang=en" class="{{ 'active' if lang == 'en' else '' }}">English</a>
            <a href="/ai_reminders?lang=om" class="{{ 'active' if lang == 'om' else '' }}">Afaan Oromoo</a>
            <a href="/ai_reminders?lang=so" class="{{ 'active' if lang == 'so' else '' }}">Af-Soomaali</a>
            <a href="/ai_reminders?lang=aa" class="{{ 'active' if lang == 'aa' else '' }}">Qafar af</a>
            <a href="/ai_reminders?lang=ti" class="{{ 'active' if lang == 'ti' else '' }}">ትግርኛ</a>
            <a href="/ai_reminders?lang=ar" class="{{ 'active' if lang == 'ar' else '' }}">العربية</a>
        </div>
        <a href="/dashboard" class="back-btn">{{ t['back'] }}</a>
    </header>

    <div class="container">
        <div class="panel">
            <h2>{{ t['med_title'] }}</h2>
            <form method="POST" action="/add_med_reminder" class="grid-form">
                <input type="text" name="mrn" placeholder="{{ t['mrn'] }}" required>
                <input type="text" name="patient_name" placeholder="{{ t['patient_name'] }}" required>
                <input type="text" name="phone" placeholder="{{ t['phone'] }}" required>
                <input type="text" name="doctor_name" placeholder="{{ t['doctor_name'] }}" required>
                <input type="text" name="med_name" placeholder="{{ t['med_name'] }}" required>
                <input type="text" name="schedule" placeholder="{{ t['schedule'] }}" required>
                <button type="submit" class="submit-btn">{{ t['save_med'] }}</button>
            </form>
            <table>
                <tr><th>MRN</th><th>Patient</th><th>Medication</th><th>Message</th><th>Voice</th></tr>
                {% for m in meds %}
                <tr>
                    <td>{{ m['mrn'] }}</td>
                    <td>{{ m['patient_name'] }}</td>
                    <td><strong>{{ m['med_name'] }}</strong> ({{ m['schedule'] }})</td>
                    <td>{{ m['patient_msg'] }}</td>
                    <td><button type="button" class="speak-btn" data-lang="{{ lang }}" data-text="{{ m['patient_msg'] }}" onclick="playRowVoice(this)">{{ t['listen_btn'] }}</button></td>
                </tr>
                {% endfor %}
            </table>
        </div>

        <div class="panel">
            <h2>{{ t['appt_title'] }}</h2>
            <form method="POST" action="/add_appt_reminder" class="grid-form">
                <input type="text" name="mrn" placeholder="{{ t['mrn'] }}" required>
                <input type="text" name="patient_name" placeholder="{{ t['patient_name'] }}" required>
                <input type="text" name="phone" placeholder="{{ t['phone'] }}" required>
                <input type="text" name="doctor_name" placeholder="{{ t['doctor_name'] }}" required>
                <input type="date" name="appt_date" required>
                <input type="time" name="appt_time" required>
                <button type="submit" class="submit-btn" style="background:#0284c7;">{{ t['save_appt'] }}</button>
            </form>
            <table>
                <tr><th>MRN</th><th>Patient</th><th>Date & Time</th><th>Message</th><th>Voice</th></tr>
                {% for a in appts %}
                <tr>
                    <td>{{ a['mrn'] }}</td>
                    <td>{{ a['patient_name'] }}</td>
                    <td><strong>{{ a['appt_date'] }}</strong> @ {{ a['appt_time'] }}</td>
                    <td>{{ a['patient_msg'] }}</td>
                    <td><button type="button" class="speak-btn" data-lang="{{ lang }}" data-text="{{ a['patient_msg'] }}" onclick="playRowVoice(this)">{{ t['listen_btn'] }}</button></td>
                </tr>
                {% endfor %}
            </table>
        </div>
    </div>

    <div id="voiceToast">🔊 Speaking...</div>
    <audio id="aiAudioPlayer" style="display:none;"></audio>

    <script>
        async function playRowVoice(btn) {
            const text = btn.getAttribute("data-text");
            const lang = btn.getAttribute("data-lang");
            const toast = document.getElementById("voiceToast");
            toast.innerText = "🔊 Speaking (" + lang.toUpperCase() + ")...";
            toast.style.display = "block";
            try {
                const resp = await fetch("/api/speak", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ text: text, lang: lang })
                });
                if (resp.ok) {
                    const blob = await resp.blob();
                    const url = URL.createObjectURL(blob);
                    const player = document.getElementById("aiAudioPlayer");
                    player.src = url;
                    player.onended = () => { toast.style.display = "none"; };
                    await player.play();
                    return;
                }
            } catch (e) {}
            toast.style.display = "none";
        }
    </script>
</body>
</html>
"""

@tibeb_reminder_bp.route("/ai_reminders")
def ai_reminders_page():
    if "user" not in session:
        return redirect("/")
    lang = request.args.get("lang") or session.get("lang", "am")
    if lang not in REM_UI:
        lang = "am"
    session["lang"] = lang
    tenant_id = session.get("tenant_id", 1)

    db = get_db()
    meds = [row_to_dict(r) for r in db.execute("SELECT * FROM ai_med_reminders WHERE tenant_id = ? ORDER BY id DESC LIMIT 20", (tenant_id,)).fetchall()]
    appts = [row_to_dict(r) for r in db.execute("SELECT * FROM ai_appointments WHERE tenant_id = ? ORDER BY id DESC LIMIT 20", (tenant_id,)).fetchall()]
    db.close()

    return render_template_string(REMINDER_HTML, t=REM_UI[lang], lang=lang, meds=meds, appts=appts)

@tibeb_reminder_bp.route("/add_med_reminder", methods=["POST"])
def add_med_reminder():
    if "user" not in session:
        return redirect("/")
    tenant_id = session.get("tenant_id", 1)
    lang = session.get("lang", "am")
    p_name = request.form.get("patient_name", "").strip()
    d_name = request.form.get("doctor_name", "").strip()
    med = request.form.get("med_name", "").strip()
    sched = request.form.get("schedule", "").strip()
    p_msg, d_msg = gen_msgs(lang, p_name, d_name, med, sched, is_appt=False)

    db = get_db()
    db.execute(
        """INSERT INTO ai_med_reminders 
           (tenant_id, mrn, patient_name, phone, doctor_name, med_name, schedule, duration_days, patient_msg, doctor_msg, status, created_at) 
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (tenant_id, request.form.get("mrn"), p_name, request.form.get("phone"), d_name, med, sched, 7, p_msg, d_msg, "Active", datetime.now().strftime("%Y-%m-%d %H:%M"))
    )
    db.commit()
    db.close()
    return redirect("/ai_reminders")

@tibeb_reminder_bp.route("/add_appt_reminder", methods=["POST"])
def add_appt_reminder():
    if "user" not in session:
        return redirect("/")
    tenant_id = session.get("tenant_id", 1)
    lang = session.get("lang", "am")
    p_name = request.form.get("patient_name", "").strip()
    d_name = request.form.get("doctor_name", "").strip()
    d_date = request.form.get("appt_date", "")
    d_time = request.form.get("appt_time", "")
    p_msg, d_msg = gen_msgs(lang, p_name, d_name, "", "", d_date, d_time, is_appt=True)

    db = get_db()
    db.execute(
        """INSERT INTO ai_appointments 
           (tenant_id, mrn, patient_name, phone, doctor_name, department, appt_date, appt_time, patient_msg, doctor_msg, status, created_at) 
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (tenant_id, request.form.get("mrn"), p_name, request.form.get("phone"), d_name, "OPD", d_date, d_time, p_msg, d_msg, "Scheduled", datetime.now().strftime("%Y-%m-%d %H:%M"))
    )
    db.commit()
    db.close()
    return redirect("/ai_reminders")
