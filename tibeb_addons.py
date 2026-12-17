import os
import re
import asyncio
import tempfile
from datetime import datetime
from flask import Blueprint, render_template_string, request, redirect, session, send_file, after_this_request

try:
    import edge_tts
except ImportError:
    edge_tts = None

tibeb_ai_bp = Blueprint("tibeb_ai_bp", __name__)
tibeb_reminder_bp = Blueprint("tibeb_reminder_bp", __name__)
tts_bp = Blueprint("tts_bp", __name__)

def get_addon_db():
    from app import get_db
    return get_db()

def ensure_addon_tables():
    try:
        db = get_addon_db()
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

def row_to_dict(row):
    if row is None:
        return {}
    if isinstance(row, dict):
        return row
    try:
        return {k: row[k] for k in row.keys()}
    except Exception:
        return dict(row)

# ==============================================================================
# PHONETIC TRANSLITERATOR FOR ETHIOPIAN & HORN LANGUAGES (AMHARIC VOICE ENGINE)
# ==============================================================================
def latin_to_amharic_phonetic(text):
    if not text:
        return ""
    # If text already contains Ge'ez or Arabic characters, return as-is
    if re.search(r'[\u1200-\u137F\u0600-\u06FF]', text):
        return text

    t = text.lower()
    # Clean punctuation for smoother speech
    t = t.replace("'", "አ").replace("’", "አ").replace("-", " ")

    # Multi-character consonants first
    digraphs = [
        ("dh", "ድ"), ("ny", "ኝ"), ("sh", "ሽ"), ("ch", "ች"),
        ("th", "ት"), ("ph", "ፕ"), ("ts", "ጽ"), ("kh", "ኽ"),
        ("q", "ቅ"), ("x", "ጥ"), ("c", "ጭ")
    ]
    for lat, amh in digraphs:
        t = t.replace(lat, amh)

    consonant_map = {
        'b': ['ባ', 'ቤ', 'ቢ', 'ቦ', 'ቡ', 'ብ'],
        'd': ['ዳ', 'ዴ', 'ዲ', 'ዶ', 'ዱ', 'ድ'],
        'f': ['ፋ', 'ፌ', 'ፊ', 'ፎ', 'ፉ', 'ፍ'],
        'g': ['ጋ', 'ጌ', 'ጊ', 'ጎ', 'ጉ', 'ግ'],
        'h': ['ሃ', 'ሄ', 'ሂ', 'ሆ', 'ሁ', 'ህ'],
        'j': ['ጃ', 'ጄ', 'ጂ', 'ጆ', 'ጁ', 'ጅ'],
        'k': ['ካ', 'ኬ', 'ኪ', 'ኮ', 'ኩ', 'ክ'],
        'l': ['ላ', 'ሌ', 'ሊ', 'ሎ', 'ሉ', 'ል'],
        'm': ['ማ', 'ሜ', 'ሚ', 'ሞ', 'ሙ', 'ም'],
        'n': ['ና', 'ኔ', 'ኒ', 'ኖ', 'ኑ', 'ን'],
        'p': ['ፓ', 'ፔ', 'ፒ', 'ፖ', 'ፑ', 'ፕ'],
        'r': ['ራ', 'ሬ', 'ሪ', 'ሮ', 'ሩ', 'ር'],
        's': ['ሳ', 'ሴ', 'ሲ', 'ሶ', 'ሱ', 'ስ'],
        't': ['ታ', 'ቴ', 'ቲ', 'ቶ', 'ቱ', 'ት'],
        'v': ['ቫ', 'ቬ', 'ቪ', 'ቮ', 'ቩ', 'ቭ'],
        'w': ['ዋ', 'ዌ', 'ዊ', 'ዎ', 'ዉ', 'ው'],
        'y': ['ያ', 'ዬ', 'ዪ', 'ዮ', 'ዩ', 'ይ'],
        'z': ['ዛ', 'ዜ', 'ዚ', 'ዞ', 'ዙ', 'ዝ'],
        'ቅ': ['ቃ', 'ቄ', 'ቂ', 'ቆ', 'ቁ', 'ቅ'],
        'ጥ': ['ጣ', 'ጤ', 'ጢ', 'ጦ', 'ጡ', 'ጥ'],
        'ጭ': ['ጫ', 'ጬ', 'ጪ', 'ጮ', 'ጩ', 'ጭ'],
        'ኝ': ['ኛ', 'ኜ', 'ኚ', 'ኞ', 'ኙ', 'ኝ'],
        'ሽ': ['ሻ', 'ሼ', 'ሺ', 'ሾ', 'ሹ', 'ሽ'],
        'ች': ['ቻ', 'ቼ', 'ቺ', 'ቾ', 'ቹ', 'ች']
    }
    vowel_idx = {'a': 0, 'e': 1, 'i': 2, 'o': 3, 'u': 4}
    standalone_vowels = {'a': 'አ', 'e': 'ኤ', 'i': 'ኢ', 'o': 'ኦ', 'u': 'ኡ'}

    out = []
    i = 0
    n = len(t)
    while i < n:
        ch = t[i]
        if ch in consonant_map:
            if i + 1 < n and t[i + 1] in vowel_idx:
                v = vowel_idx[t[i + 1]]
                out.append(consonant_map[ch][v])
                i += 2
                # Skip doubled vowel (aa, ee, ii, oo, uu)
                if i < n and t[i] == t[i - 1]:
                    i += 1
            else:
                out.append(consonant_map[ch][5])
                i += 1
        elif ch in standalone_vowels:
            out.append(standalone_vowels[ch])
            i += 1
            if i < n and t[i] == ch:
                i += 1
        else:
            out.append(ch)
            i += 1
    return "".join(out)

# ==============================================================================
# 7-LANGUAGE DICTIONARY & CLINICAL TRANSLATIONS
# ==============================================================================
LANG_UI = {
    "am": {
        "dir": "ltr", "name": "አማርኛ",
        "lab_title": "ጥበብ BiniAI — ባለ 7 ቋንቋ የAI ላብራቶሪ እና 10 ስፔሻሊስቶች",
        "rem_title": "ጥበብ BiniAI — ባለ 7 ቋንቋ የመድኃኒት እና የቀጠሮ አስታዋሽ",
        "back": "← ወደ ዳሽቦርድ ተመለስ",
        "lab_h": "🔬 የAI ላብራቶሪ ምርመራ እና ውጤት መተንተኛ",
        "doc_h": "👨‍⚕️ 10 ዓለም አቀፍ የህክምና ስፔሻሊስቶች ምደባ",
        "med_h": "💊 የመድኃኒት አወሳሰድ መከታተያ",
        "appt_h": "📅 የህክምና ቀጠሮ መከታተያ",
        "mrn": "የታካሚ MRN", "pname": "የታካሚ ስም", "phone": "ስልክ ቁጥር",
        "dname": "የዶክተር ስም", "med": "የመድኃኒት ስም", "sched": "የአወሳሰድ ሰዓት",
        "test": "የምርመራ አይነት", "res": "የምርመራ ውጤት", "ref": "መደበኛ መጠን",
        "btn_lab": "+ በAI ተንትን", "btn_med": "+ መድኃኒት መዝግብ", "btn_appt": "+ ቀጠሮ መዝግብ",
        "normal": "✅ መደበኛ", "abnormal": "⚠️ ትኩረት የሚሻ (Abnormal)",
        "listen": "🔊 ድምፅ ስማ"
    },
    "om": {
        "dir": "ltr", "name": "Afaan Oromoo",
        "lab_title": "Tibeb BiniAI — Laaboraatoorii AI fi Ispeeshaalistoota 10 (Afaan 7)",
        "rem_title": "Tibeb BiniAI — Hordoffii Qorichaa fi Beellamaa AI",
        "back": "← Gara Daashboordiitti",
        "lab_h": "🔬 Laaboraatoorii AI fi Ispeeshaalistoota 10",
        "doc_h": "👨‍⚕️ Ramaddii Ispeeshaalistoota Hospitaalaa (10)",
        "med_h": "💊 Hordoffii Fudhatama Qorichaa",
        "appt_h": "📅 Hordoffii Beellama Yaalaa",
        "mrn": "Lakkoofsa MRN", "pname": "Maqaa Dhukkubsataa", "phone": "Lakkoofsa Bilbilaa",
        "dname": "Maqaa Doktoraa", "med": "Maqaa Qorichaa", "sched": "Sa'aatii Fudhatamuu",
        "test": "Gosa Qorannoo", "res": "Bu'aa Qorannoo", "ref": "Sadarkaa Idilee",
        "btn_lab": "+ AI'n Xiinxali", "btn_med": "+ Qoricha Galmeessi", "btn_appt": "+ Beellama Galmeessi",
        "normal": "✅ Idilee", "abnormal": "⚠️ Xiyyeeffannoo Barbaada",
        "listen": "🔊 Dhaggeeffadhu"
    },
    "aa": {
        "dir": "ltr", "name": "Qafaraf (አፋርኛ)",
        "lab_title": "Tibeb BiniAI — AI Laaboraatoorii Kee 10 Hakimi (7 Af)",
        "rem_title": "Tibeb BiniAI — Diwa Kee Beellama AI Maysaxxaga",
        "back": "← Daashboordil Gac",
        "lab_h": "🔬 AI-lluk Fokkaaq Kee Xalu",
        "doc_h": "👨‍⚕️ 10 Baaxoh Hakimiino Curri",
        "med_h": "💊 Diwa Maaqiddi Katayya",
        "appt_h": "📅 Qafiyat Beellama Katayya",
        "mrn": "Biyaakita MRN", "pname": "Biyaakita Migaq", "phone": "Telefoon",
        "dname": "Hakim Migaq", "med": "Diwa Migaq", "sched": "Diwa Wakti",
        "test": "Fokkaaq Qaynat", "res": "Fokkaaq Xalu", "ref": "Caadi Caddo",
        "btn_lab": "+ AI-lluk Fokkaaq", "btn_med": "+ Diwa Uktub", "btn_appt": "+ Beellama Uktub",
        "normal": "✅ Caadi", "abnormal": "⚠️ Fayyaale (Abnormal)",
        "listen": "🔊 Oobbi (Voice)"
    },
    "so": {
        "dir": "ltr", "name": "Soomaali",
        "lab_title": "Tibeb BiniAI — Shaybaarka AI iyo 10 Takhasus (7 Luqadood)",
        "rem_title": "Tibeb BiniAI — Xasuusiyaha Daawada iyo Ballanta AI",
        "back": "← Ku Noqo Dashboard",
        "lab_h": "🔬 Shaybaarka AI iyo Falanqaynta",
        "doc_h": "👨‍⚕️ 10 Takhasusyada Dhakhaatiirta",
        "med_h": "💊 Dabagalka Qaadashada Daawada",
        "appt_h": "📅 Dabagalka Ballanta Caafimaadka",
        "mrn": "Aqoonsiga MRN", "pname": "Magaca Bukaanka", "phone": "Telefoonka",
        "dname": "Magaca Dhakhtarka", "med": "Magaca Daawada", "sched": "Waqtiga Daawada",
        "test": "Nooca Baaritaanka", "res": "Natiijada", "ref": "Heerka Caadiga",
        "btn_lab": "+ Ku Falanqee AI", "btn_med": "+ Diiwaangeli Daawada", "btn_appt": "+ Diiwaangeli Ballanta",
        "normal": "✅ Caadi", "abnormal": "⚠️ Fiiro Gaar ah",
        "listen": "🔊 Dhagayso"
    },
    "ti": {
        "dir": "ltr", "name": "ትግርኛ",
        "lab_title": "ጥበብ BiniAI — ባለ 7 ቋንቋ AI ላብራቶሪን 10 ስፔሻሊስታትን",
        "rem_title": "ጥበብ BiniAI — መዘኻኸሪ መድሓኒትን ቆጸራን AI",
        "back": "← ናብ ዳሽቦርድ ተመለስ",
        "lab_h": "🔬 መመርመሪ ላብራቶሪ AI",
        "doc_h": "👨‍⚕️ 10 ዓለምለኻዊ ስፔሻሊስት ሓካይም",
        "med_h": "💊 ክትትል ኣወሳስዳ መድሓኒት",
        "appt_h": "📅 ክትትል ቆጸራ ሕክምና",
        "mrn": "መለለዪ MRN", "pname": "ስም ሕሙም", "phone": "ስልኪ",
        "dname": "ስም ዶክተር", "med": "ስም መድሓኒት", "sched": "ሰዓት መድሓኒት",
        "test": "ዓይነት መርመራ", "res": "ውጽኢት", "ref": "ንቡር መጠን",
        "btn_lab": "+ ብAI ተንትን", "btn_med": "+ መድሓኒት መዝግብ", "btn_appt": "+ ቆጸራ መዝግብ",
        "normal": "✅ ንቡር", "abnormal": "⚠️ ቆላሕታ ዘድልዮ",
        "listen": "🔊 ድምጺ ስማዕ"
    },
    "ar": {
        "dir": "rtl", "name": "العربية",
        "lab_title": "طيبب BiniAI — المختبر الذكي بـ 7 لغات و 10 تخصصات",
        "rem_title": "طيبب BiniAI — نظام تذكير الأدوية والمواعيد الذكي",
        "back": "→ العودة إلى لوحة التحكم",
        "lab_h": "🔬 تحليل المختبر بالذكاء الاصطناعي",
        "doc_h": "👨‍⚕️ 10 تخصصات طبية عالمية",
        "med_h": "💊 متابعة الالتزام بالأدوية",
        "appt_h": "📅 متابعة المواعيد الطبية",
        "mrn": "رقم الملف", "pname": "اسم المريض", "phone": "رقم الهاتف",
        "dname": "اسم الطبيب", "med": "اسم الدواء", "sched": "مواعيد الجرعة",
        "test": "اسم الفحص", "res": "النتيجة", "ref": "المعدل الطبيعي",
        "btn_lab": "+ تحليل بالذكاء الاصطناعي", "btn_med": "+ حفظ الدواء", "btn_appt": "+ حفظ الموعد",
        "normal": "✅ طبيعي", "abnormal": "⚠️ يتطلب عناية",
        "listen": "🔊 استمع"
    },
    "en": {
        "dir": "ltr", "name": "English",
        "lab_title": "Tibeb BiniAI — 7-Language AI Lab & 10 Specialists",
        "rem_title": "Tibeb BiniAI — AI Medication & Appointment Alerts",
        "back": "← Back to Dashboard",
        "lab_h": "🔬 AI Laboratory Analyzer",
        "doc_h": "👨‍⚕️ 10 International Medical Specialties",
        "med_h": "💊 Medication Adherence Tracker",
        "appt_h": "📅 Medical Appointment Tracker",
        "mrn": "Patient MRN", "pname": "Patient Name", "phone": "Phone Number",
        "dname": "Doctor Name", "med": "Medication Name", "sched": "Dosage Schedule",
        "test": "Lab Test", "res": "Result Value", "ref": "Reference Range",
        "btn_lab": "+ Analyze with AI", "btn_med": "+ Save Medication", "btn_appt": "+ Save Appointment",
        "normal": "✅ Normal", "abnormal": "⚠️ Abnormal Alert",
        "listen": "🔊 Listen"
    }
}

SPECIALTIES_DATA = [
    ("1. Emergency & ICU (ድንገተኛ እና ጽኑ ህሙማን)", "8 - 12 Specialists", "AI Vital Signs Early Warning & Triage"),
    ("2. Internal Medicine (የውስጥ ደዌ)", "10 - 15 Specialists", "NCD Tracking & Drug Interaction AI"),
    ("3. General & Specialized Surgery (ቀዶ ጥገና)", "8 - 14 Surgeons", "Pre/Post-Op Risk Analytics"),
    ("4. OB/GYN & Pediatrics (የእናቶች እና ህጻናት)", "10 - 16 Specialists", "Maternal & Neonatal Growth AI"),
    ("5. Radiology & Imaging (ራዲዮሎጂ)", "4 - 6 Radiologists", "AI Medical Image Anomaly Detection"),
    ("6. Clinical Pathology & Lab (ላብራቶሪ)", "3 - 5 Pathologists", "AI Lab Auto-Verification"),
    ("7. Anesthesiology (ሰመመን)", "5 - 8 Anesthesiologists", "Intraoperative Oxygen & ECG AI"),
    ("8. Ophthalmology, ENT & Derm (ዓይን፣ ጆሮ፣ ቆዳ)", "6 - 9 Specialists", "AI Retinal & Skin Screening"),
    ("9. Neurology & Psychiatry (ነርቭ እና አእምሮ)", "4 - 6 Specialists", "Neuro-Cognitive AI Assessment"),
    ("10. General Practitioners - GPs (ጠቅላላ ሐኪሞች)", "15 - 25 Doctors", "AI Symptom Checker & Smart Queue")
]

LAB_MENU = {
    "Hematology": ["CBC (Complete Blood Count)", "ESR", "PT / PTT / INR", "Blood Film (Malaria)"],
    "Chemistry": ["FBS / RBS / HbA1c", "LFT (ALT, AST)", "RFT (Creatinine, Urea)", "Lipid Profile", "Troponin I/T"],
    "Hormones": ["TSH / Free T3 / T4", "Beta-hCG", "Vitamin D & B12"],
    "Microbiology": ["Blood Culture", "Urine Culture", "GeneXpert (TB)"],
    "Serology": ["HIV 1/2", "HBsAg & HCV", "Widal & Weil-Felix", "H. Pylori", "CRP"]
}

def build_spoken_lab_text(lang, patient, test_name, result_val, flag):
    is_abn = (flag == "Abnormal")
    spoken_map = {
        "am": f"ታካሚ {patient}፣ የምርመራ አይነት {test_name}፣ ውጤቱ {result_val}። {'ትኩረት የሚሻ ውጤት ነው።' if is_abn else 'ውጤቱ መደበኛ ነው።'}",
        "om": f"Dhukkubsataa {patient}, qorannoo {test_name}, bu'aan isaa {result_val}. {'Xiyyeeffannoo barbaada.' if is_abn else 'Bu aan idilee dha.'}",
        "aa": f"Biyaakita {patient}, fokkaaq {test_name}, xalu {result_val}. {'Fayyaale fokkaaq kinni.' if is_abn else 'Caadi xalu kinni.'}",
        "so": f"Bukaanka {patient}, baaritaanka {test_name}, natiijadu waa {result_val}. {'Wuxuu u baahan yahay fiiro gaar ah.' if is_abn else 'Natiijadu waa caadi.'}",
        "ti": f"ሕሙም {patient}፣ ዓይነት መርመራ {test_name}፣ ውጽኢት {result_val}። {'ቆላሕታ ዘድልዮ ውጽኢት እዩ።' if is_abn else 'ንቡር ውጽኢት እዩ።'}",
        "ar": f"المريض {patient}، فحص {test_name}، النتيجة {result_val}. {'يتطلب عناية طبية.' if is_abn else 'النتيجة طبيعية.'}",
        "en": f"Patient {patient}, test {test_name}, result is {result_val}. {'Clinical attention needed.' if is_abn else 'Result is normal.'}"
    }
    return spoken_map.get(lang, spoken_map["am"])

# ==============================================================================
# SERVER-SIDE NEURAL TTS ENGINE (7 LANGUAGES VIA AMHARIC, ARABIC & ENGLISH VOICES)
# ==============================================================================
async def _synthesize_edge_tts(text, voice, out_path):
    communicate = edge_tts.Communicate(text, voice)
    await communicate.save(out_path)

@tts_bp.route("/api/speak", methods=["POST"])
def api_speak():
    data = request.get_json(silent=True) or {}
    text = (data.get("text") or "").strip()
    lang = (data.get("lang") or "am").strip()

    if not text or edge_tts is None:
        return ("TTS unavailable", 503)

    # Route Amharic, Tigrinya, Oromo, Afar, Somali through Ethiopian Amharic Neural Voice
    # Route Arabic through Arabic Neural Voice, English through English Neural Voice
    if lang == "ar":
        voice = "ar-SA-ZariyahNeural"
        spoken_text = text[:350]
    elif lang == "en":
        voice = "en-US-AriaNeural"
        spoken_text = text[:350]
    elif lang in ("am", "ti"):
        voice = "am-ET-MekdesNeural"
        spoken_text = text[:350]
    else:
        # Oromo (om), Afar (aa), Somali (so) -> Phonetic Amharic Script + MekdesNeural
        voice = "am-ET-MekdesNeural"
        spoken_text = latin_to_amharic_phonetic(text[:350])

    try:
        fd, tmp_path = tempfile.mkstemp(suffix=".mp3")
        os.close(fd)
        asyncio.run(_synthesize_edge_tts(spoken_text, voice, tmp_path))

        if not os.path.exists(tmp_path) or os.path.getsize(tmp_path) == 0:
            return ("Empty audio", 503)

        @after_this_request
        def cleanup(response):
            try:
                if os.path.exists(tmp_path):
                    os.remove(tmp_path)
            except Exception:
                pass
            return response

        return send_file(tmp_path, mimetype="audio/mpeg")
    except Exception as e:
        return (str(e), 503)

# ==============================================================================
# FLOATING 7-LANGUAGE SPEAKER WIDGET + HYBRID AUDIO PLAYER JS
# ==============================================================================
FLOATING_SPEAKER_HTML = """
<div id="tibebVoiceWidget" style="position:fixed;bottom:18px;right:18px;background:#1e293b;border:1px solid #38bdf8;border-radius:12px;padding:12px 14px;box-shadow:0 8px 25px rgba(0,0,0,0.6);z-index:9999;width:270px;font-family:'Segoe UI',sans-serif;">
    <div style="font-size:13px;font-weight:bold;color:#38bdf8;margin-bottom:8px;">🔊 ጥበብ AI ድምጽ (7 ቋንቋዎች)</div>
    <select id="tibebLangSelect" style="width:100%;padding:7px;border-radius:6px;background:#0f172a;color:#fff;border:1px solid #475569;margin-bottom:8px;font-size:12px;">
        <option value="am" {{ 'selected' if lang == 'am' else '' }}>አማርኛ (Amharic)</option>
        <option value="om" {{ 'selected' if lang == 'om' else '' }}>Afaan Oromoo (ኦሮምኛ)</option>
        <option value="aa" {{ 'selected' if lang == 'aa' else '' }}>Qafar af (አፋርኛ)</option>
        <option value="so" {{ 'selected' if lang == 'so' else '' }}>Soomaali (ሶማሊኛ)</option>
        <option value="ti" {{ 'selected' if lang == 'ti' else '' }}>ትግርኛ (Tigrinya)</option>
        <option value="ar" {{ 'selected' if lang == 'ar' else '' }}>العربية (አረብኛ)</option>
        <option value="en" {{ 'selected' if lang == 'en' else '' }}>English (እንግሊዝኛ)</option>
    </select>
    <input type="text" id="tibebCustomText" placeholder="ጽሑፍ ይጻፉ ወይም ይምረጡ..." style="width:100%;padding:7px;border-radius:6px;background:#0f172a;color:#fff;border:1px solid #475569;margin-bottom:8px;font-size:12px;box-sizing:border-box;">
    <button type="button" onclick="speakWidgetText()" style="width:100%;padding:8px;background:#0284c7;color:#fff;border:none;border-radius:6px;font-weight:bold;cursor:pointer;font-size:13px;">🔊 አንብብ (Speak)</button>
    <div id="ttsStatus" style="margin-top:6px;font-size:11px;color:#4ade80;display:none;"></div>
</div>

<script>
let currentAudio = null;

function showTtsStatus(msg) {
    const el = document.getElementById('ttsStatus');
    if (el) {
        el.innerText = msg;
        el.style.display = 'block';
    }
}

async function speakTibeb(text, lang) {
    if (!text) return;
    if (currentAudio) {
        currentAudio.pause();
        currentAudio = null;
    }
    if ('speechSynthesis' in window) {
        window.speechSynthesis.cancel();
    }
    showTtsStatus("🔊 በማንበብ ላይ (" + lang.toUpperCase() + ")...");
    try {
        const res = await fetch('/api/speak', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ text: text, lang: lang })
        });
        if (res.ok) {
            const blob = await res.blob();
            if (blob.size > 100) {
                const url = URL.createObjectURL(blob);
                currentAudio = new Audio(url);
                currentAudio.onended = () => showTtsStatus("✅ ተጠናቋል");
                await currentAudio.play();
                return;
            }
        }
    } catch (e) {}

    if ('speechSynthesis' in window) {
        const u = new SpeechSynthesisUtterance(text);
        u.lang = (lang === 'ar') ? 'ar-SA' : (lang === 'en' ? 'en-US' : 'am-ET');
        u.onend = () => showTtsStatus("✅ ተጠናቋል");
        window.speechSynthesis.speak(u);
    }
}

function speakFromBtn(btn) {
    const text = btn.getAttribute('data-msg');
    const lang = btn.getAttribute('data-lang') || 'am';
    speakTibeb(text, lang);
}

function speakWidgetText() {
    const lang = document.getElementById('tibebLangSelect').value;
    const selected = window.getSelection ? window.getSelection().toString().trim() : '';
    const custom = document.getElementById('tibebCustomText').value.trim();
    const defaults = {
        'am': 'ጤና ይስጥልኝ፣ ይህ የጥበብ ቢኒ AI ባለ ሰባት ቋንቋ የድምፅ አገልግሎት ነው።',
        'om': 'Akkam jirtu, kun tajaajila sagalee Tibeb BiniAI afaan torbaati.',
        'aa': 'Assalaamu caleykum, ta Tibeb BiniAI malcina afih xayyoow kinni.',
        'so': 'Salaan wanaagsan, kani waa adeegga codka ee Tibeb BiniAI ee todobada luqadood.',
        'ti': 'ሰላም፣ እዚ ናይ ጥበብ ቢኒ AI ባለ ሸውዓተ ቋንቋ ኣገልግሎት ድምጺ እዩ።',
        'ar': 'مرحباً بكم في نظام طيبب بيني الذكي للرعاية الصحية بسبع لغات.',
        'en': 'Welcome to Tibeb BiniAI seven language healthcare voice assistant.'
    };
    const textToRead = selected || custom || defaults[lang] || defaults['am'];
    speakTibeb(textToRead, lang);
}
</script>
"""

AI_LAB_HTML = """
<!DOCTYPE html>
<html lang="{{ lang }}" dir="{{ t['dir'] }}">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{ t['lab_title'] }}</title>
    <style>
        body { font-family: 'Segoe UI', sans-serif; background: #0b1120; color: #f8fafc; margin: 0; padding-bottom: 140px; }
        header { background: #1e293b; padding: 15px 25px; display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; border-bottom: 1px solid #334155; gap: 10px; }
        header h1 { margin: 0; font-size: 17px; color: #38bdf8; }
        .lang-bar a { color: #e2e8f0; text-decoration: none; padding: 6px 10px; border-radius: 6px; background: #0f172a; border: 1px solid #334155; font-size: 12px; margin: 2px; display: inline-block; }
        .lang-bar a.active { background: #0284c7; color: #fff; font-weight: bold; border-color: #38bdf8; }
        .back-btn { background: #475569; color: #fff; padding: 7px 12px; border-radius: 6px; text-decoration: none; font-size: 12px; font-weight: bold; }
        .container { max-width: 1200px; margin: 20px auto; padding: 0 18px; }
        .panel { background: #1e293b; padding: 20px; border-radius: 12px; border: 1px solid #334155; margin-bottom: 20px; }
        .panel h2 { margin-top: 0; font-size: 16px; color: #38bdf8; border-bottom: 1px solid #334155; padding-bottom: 10px; }
        form.grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 10px; margin-bottom: 15px; }
        input, select { padding: 10px; border-radius: 6px; border: 1px solid #475569; background: #0f172a; color: #fff; width: 100%; box-sizing: border-box; }
        button.submit-btn { padding: 10px 16px; background: #16a34a; color: #fff; border: none; border-radius: 6px; cursor: pointer; font-weight: bold; }
        table { width: 100%; border-collapse: collapse; font-size: 13px; }
        th, td { padding: 10px; text-align: start; border-bottom: 1px solid #334155; }
        th { color: #94a3b8; background: #0f172a; }
        .ok { background: #064e3b; color: #6ee7b7; padding: 4px 8px; border-radius: 5px; font-weight: bold; }
        .warn { background: #7f1d1d; color: #fecaca; padding: 4px 8px; border-radius: 5px; font-weight: bold; }
        .speak-btn { background: #0284c7; color: #fff; border: none; padding: 6px 10px; border-radius: 5px; cursor: pointer; font-size: 12px; font-weight: bold; }
    </style>
</head>
<body>
    <header>
        <h1>{{ t['lab_title'] }}</h1>
        <div class="lang-bar">
            <a href="/ai_hospital?lang=am" class="{{ 'active' if lang == 'am' else '' }}">አማርኛ</a>
            <a href="/ai_hospital?lang=om" class="{{ 'active' if lang == 'om' else '' }}">Afaan Oromoo</a>
            <a href="/ai_hospital?lang=aa" class="{{ 'active' if lang == 'aa' else '' }}">Qafaraf (አፋርኛ)</a>
            <a href="/ai_hospital?lang=so" class="{{ 'active' if lang == 'so' else '' }}">Soomaali</a>
            <a href="/ai_hospital?lang=ti" class="{{ 'active' if lang == 'ti' else '' }}">ትግርኛ</a>
            <a href="/ai_hospital?lang=ar" class="{{ 'active' if lang == 'ar' else '' }}">العربية</a>
            <a href="/ai_hospital?lang=en" class="{{ 'active' if lang == 'en' else '' }}">English</a>
        </div>
        <a href="/dashboard" class="back-btn">{{ t['back'] }}</a>
    </header>

    <div class="container">
        <div class="panel">
            <h2>{{ t['lab_h'] }}</h2>
            <form method="POST" action="/add_ai_lab" class="grid">
                <input type="text" name="mrn" placeholder="{{ t['mrn'] }}" required>
                <input type="text" name="patient_name" placeholder="{{ t['pname'] }}" required>
                <select name="specialty">
                    {% for sp in specialties %}<option value="{{ sp[0] }}">{{ sp[0] }}</option>{% endfor %}
                </select>
                <select name="test_name">
                    {% for cat, tests in lab_menu.items() %}
                        {% for tst in tests %}<option value="{{ tst }}">{{ cat }}: {{ tst }}</option>{% endfor %}
                    {% endfor %}
                </select>
                <input type="text" name="result_val" placeholder="{{ t['res'] }}" required>
                <input type="text" name="ref_range" placeholder="{{ t['ref'] }}" required>
                <select name="ai_flag">
                    <option value="Normal">{{ t['normal'] }}</option>
                    <option value="Abnormal">{{ t['abnormal'] }}</option>
                </select>
                <button type="submit" class="submit-btn">{{ t['btn_lab'] }}</button>
            </form>

            <table>
                <tr>
                    <th>MRN</th><th>{{ t['pname'] }}</th><th>{{ t['test'] }}</th><th>{{ t['res'] }}</th><th>{{ t['ref'] }}</th><th>AI Status</th><th>Voice ({{ lang.upper() }})</th>
                </tr>
                {% for r in records %}
                <tr>
                    <td>{{ r['mrn'] }}</td>
                    <td>{{ r['patient_name'] }}</td>
                    <td><strong>{{ r['test_name'] }}</strong></td>
                    <td>{{ r['result_val'] }}</td>
                    <td>{{ r['ref_range'] }}</td>
                    <td>
                        {% if r['ai_flag'] == 'Abnormal' %}<span class="warn">{{ t['abnormal'] }}</span>
                        {% else %}<span class="ok">{{ t['normal'] }}</span>{% endif %}
                    </td>
                    <td>
                        <button type="button" class="speak-btn" data-lang="{{ lang }}" data-msg="{{ r['spoken_msg'] }}" onclick="speakFromBtn(this)">{{ t['listen'] }}</button>
                    </td>
                </tr>
                {% endfor %}
            </table>
        </div>

        <div class="panel">
            <h2>{{ t['doc_h'] }}</h2>
            <table>
                <tr><th>Specialty</th><th>Staffing</th><th>AI Clinical Role</th></tr>
                {% for sp in specialties %}
                <tr><td><strong>{{ sp[0] }}</strong></td><td style="color:#4ade80;">{{ sp[1] }}</td><td>{{ sp[2] }}</td></tr>
                {% endfor %}
            </table>
        </div>
    </div>
    {{ floating_speaker|safe }}
</body>
</html>
"""

AI_REMINDER_HTML = """
<!DOCTYPE html>
<html lang="{{ lang }}" dir="{{ t['dir'] }}">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{ t['rem_title'] }}</title>
    <style>
        body { font-family: 'Segoe UI', sans-serif; background: #0b1120; color: #f8fafc; margin: 0; padding-bottom: 140px; }
        header { background: #1e293b; padding: 15px 25px; display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; border-bottom: 1px solid #334155; gap: 10px; }
        header h1 { margin: 0; font-size: 17px; color: #38bdf8; }
        .lang-bar a { color: #e2e8f0; text-decoration: none; padding: 6px 10px; border-radius: 6px; background: #0f172a; border: 1px solid #334155; font-size: 12px; margin: 2px; display: inline-block; }
        .lang-bar a.active { background: #0284c7; color: #fff; font-weight: bold; }
        .back-btn { background: #475569; color: #fff; padding: 7px 12px; border-radius: 6px; text-decoration: none; font-size: 12px; font-weight: bold; }
        .container { max-width: 1200px; margin: 20px auto; padding: 0 18px; }
        .panel { background: #1e293b; padding: 20px; border-radius: 12px; border: 1px solid #334155; margin-bottom: 20px; }
        .panel h2 { margin-top: 0; font-size: 16px; color: #38bdf8; border-bottom: 1px solid #334155; padding-bottom: 10px; }
        form.grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr)); gap: 10px; margin-bottom: 15px; }
        input, select { padding: 10px; border-radius: 6px; border: 1px solid #475569; background: #0f172a; color: #fff; width: 100%; box-sizing: border-box; }
        button.submit-btn { padding: 10px 16px; background: #16a34a; color: #fff; border: none; border-radius: 6px; cursor: pointer; font-weight: bold; }
        table { width: 100%; border-collapse: collapse; font-size: 13px; }
        th, td { padding: 10px; text-align: start; border-bottom: 1px solid #334155; }
        th { color: #94a3b8; background: #0f172a; }
        .speak-btn { background: #0284c7; color: #fff; border: none; padding: 6px 10px; border-radius: 5px; cursor: pointer; font-size: 12px; font-weight: bold; }
    </style>
</head>
<body>
    <header>
        <h1>{{ t['rem_title'] }}</h1>
        <div class="lang-bar">
            <a href="/ai_reminders?lang=am" class="{{ 'active' if lang == 'am' else '' }}">አማርኛ</a>
            <a href="/ai_reminders?lang=om" class="{{ 'active' if lang == 'om' else '' }}">Afaan Oromoo</a>
            <a href="/ai_reminders?lang=aa" class="{{ 'active' if lang == 'aa' else '' }}">Qafaraf (አፋርኛ)</a>
            <a href="/ai_reminders?lang=so" class="{{ 'active' if lang == 'so' else '' }}">Soomaali</a>
            <a href="/ai_reminders?lang=ti" class="{{ 'active' if lang == 'ti' else '' }}">ትግርኛ</a>
            <a href="/ai_reminders?lang=ar" class="{{ 'active' if lang == 'ar' else '' }}">العربية</a>
            <a href="/ai_reminders?lang=en" class="{{ 'active' if lang == 'en' else '' }}">English</a>
        </div>
        <a href="/dashboard" class="back-btn">{{ t['back'] }}</a>
    </header>

    <div class="container">
        <div class="panel">
            <h2>{{ t['med_h'] }}</h2>
            <form method="POST" action="/add_med_reminder" class="grid">
                <input type="text" name="mrn" placeholder="{{ t['mrn'] }}" required>
                <input type="text" name="patient_name" placeholder="{{ t['pname'] }}" required>
                <input type="text" name="phone" placeholder="{{ t['phone'] }}" required>
                <input type="text" name="doctor_name" placeholder="{{ t['dname'] }}" required>
                <input type="text" name="med_name" placeholder="{{ t['med'] }}" required>
                <input type="text" name="schedule" placeholder="{{ t['sched'] }}" required>
                <button type="submit" class="submit-btn">{{ t['btn_med'] }}</button>
            </form>
            <table>
                <tr><th>MRN / Patient</th><th>Medication</th><th>Patient Message</th><th>Voice ({{ lang.upper() }})</th></tr>
                {% for m in meds %}
                <tr>
                    <td><strong>{{ m['mrn'] }}</strong> - {{ m['patient_name'] }}</td>
                    <td>{{ m['med_name'] }} ({{ m['schedule'] }})</td>
                    <td>{{ m['patient_msg'] }}</td>
                    <td><button type="button" class="speak-btn" data-lang="{{ lang }}" data-msg="{{ m['patient_msg'] }}" onclick="speakFromBtn(this)">{{ t['listen'] }}</button></td>
                </tr>
                {% endfor %}
            </table>
        </div>

        <div class="panel">
            <h2>{{ t['appt_h'] }}</h2>
            <form method="POST" action="/add_appt_reminder" class="grid">
                <input type="text" name="mrn" placeholder="{{ t['mrn'] }}" required>
                <input type="text" name="patient_name" placeholder="{{ t['pname'] }}" required>
                <input type="text" name="phone" placeholder="{{ t['phone'] }}" required>
                <input type="text" name="doctor_name" placeholder="{{ t['dname'] }}" required>
                <input type="date" name="appt_date" required>
                <input type="time" name="appt_time" required>
                <button type="submit" class="submit-btn" style="background:#0284c7;">{{ t['btn_appt'] }}</button>
            </form>
            <table>
                <tr><th>MRN / Patient</th><th>Date & Time</th><th>Patient Message</th><th>Voice ({{ lang.upper() }})</th></tr>
                {% for a in appts %}
                <tr>
                    <td><strong>{{ a['mrn'] }}</strong> - {{ a['patient_name'] }}</td>
                    <td>{{ a['appt_date'] }} @ {{ a['appt_time'] }}</td>
                    <td>{{ a['patient_msg'] }}</td>
                    <td><button type="button" class="speak-btn" data-lang="{{ lang }}" data-msg="{{ a['patient_msg'] }}" onclick="speakFromBtn(this)">{{ t['listen'] }}</button></td>
                </tr>
                {% endfor %}
            </table>
        </div>
    </div>
    {{ floating_speaker|safe }}
</body>
</html>
"""

@tibeb_ai_bp.route("/ai_hospital")
def ai_hospital():
    if "user" not in session:
        return redirect("/")
    ensure_addon_tables()
    lang = request.args.get("lang") or session.get("lang", "am")
    if lang not in LANG_UI:
        lang = "am"
    session["lang"] = lang
    tenant_id = session.get("tenant_id", 1)

    db = get_addon_db()
    rows = db.execute("SELECT * FROM ai_lab_orders WHERE tenant_id = ? ORDER BY id DESC LIMIT 25", (tenant_id,)).fetchall()
    db.close()

    records = []
    for r in rows:
        d = row_to_dict(r)
        d["spoken_msg"] = build_spoken_lab_text(lang, d.get("patient_name", ""), d.get("test_name", ""), d.get("result_val", ""), d.get("ai_flag", "Normal"))
        records.append(d)

    floating_html = render_template_string(FLOATING_SPEAKER_HTML, lang=lang)
    return render_template_string(
        AI_LAB_HTML,
        t=LANG_UI[lang],
        lang=lang,
        specialties=SPECIALTIES_DATA,
        lab_menu=LAB_MENU,
        records=records,
        floating_speaker=floating_html
    )

@tibeb_ai_bp.route("/add_ai_lab", methods=["POST"])
def add_ai_lab():
    if "user" not in session:
        return redirect("/")
    ensure_addon_tables()
    tenant_id = session.get("tenant_id", 1)
    res_val = request.form.get("result_val", "").strip()
    flag = request.form.get("ai_flag", "Normal")
    if any(w in res_val.lower() for w in ["positive", "reactive", "high", "critical"]):
        flag = "Abnormal"

    db = get_addon_db()
    db.execute(
        "INSERT INTO ai_lab_orders (tenant_id, mrn, patient_name, specialty, lab_category, test_name, result_val, ref_range, ai_flag, created_at) VALUES (?,?,?,?,?,?,?,?,?,?)",
        (tenant_id, request.form.get("mrn"), request.form.get("patient_name"), request.form.get("specialty"), "General", request.form.get("test_name"), res_val, request.form.get("ref_range"), flag, datetime.now().strftime("%Y-%m-%d %H:%M"))
    )
    db.commit()
    db.close()
    return redirect("/ai_hospital")

def gen_msgs(lang, pname, dname, med, sched, adate="", atime="", is_appt=False):
    if not is_appt:
        m = {
            "am": (f"ጤና ይስጥልኝ {pname}፣ መድኃኒትዎን ({med}) {sched} መውሰድዎን አይርሱ።", f"ዶ/ር {dname}፦ ለ{pname} {med} ታዟል።"),
            "om": (f"Akkam {pname}, qoricha keessan ({med}) {sched} fudhachuu hin dagatinaa.", f"Dr. {dname}: Qorichi {med} {pname}'f ajajameera."),
            "aa": (f"Assalaamu caleykum {pname}, ku diwa ({med}) {sched} taakimeem ma hawin.", f"Hakim {dname}: {pname}-h diwa {med} yunkuttube."),
            "so": (f"Salaan {pname}, ha illoobin inaad qaadato daawadaada ({med}) {sched}.", f"Dr. {dname}: Daawada {med} waxaa loo qoray {pname}."),
            "ti": (f"ሰላም {pname}፣ መድሓኒትኩም ({med}) {sched} ምውሳድ ኣይትረስዑ።", f"ዶ/ር {dname}፦ ን{pname} {med} ተኣዚዙ ኣሎ።"),
            "ar": (f"مرحباً {pname}، يرجى تناول دوائك ({med}) {sched}.", f"د. {dname}: تم وصف {med} للمريض {pname}."),
            "en": (f"Hello {pname}, remember to take {med} {sched}.", f"Dr. {dname}: {med} prescribed for {pname}.")
        }
    else:
        m = {
            "am": (f"ውድ {pname}፣ ከዶ/ር {dname} ጋር በ {adate} ሰዓት {atime} ቀጠሮ አለዎት።", f"ዶ/ር {dname}፦ {pname} በ {adate} ቀጠሮ አለው።"),
            "om": (f"Kabajamoo {pname}, Dr. {dname} waliin gaafa {adate} sa'aatii {atime} beellama qabdu.", f"Dr. {dname}: {pname} gaafa {adate} beellama qaba."),
            "aa": (f"Assalaamu caleykum {pname}, Hakim {dname} lih {adate} {atime} beellama lito.", f"Hakim {dname}: {pname} {adate} beellama le."),
            "so": (f"Mudane {pname}, waxaad ballan la leedahay Dr. {dname} {adate} saacadda {atime}.", f"Dr. {dname}: {pname} wuxuu ballan leeyahay {adate}."),
            "ti": (f"ዝኸበርኩም {pname}፣ ምስ ዶ/ር {dname} ዕለት {adate} ሰዓት {atime} ቆጸራ ኣለኩም።", f"ዶ/ር {dname}፦ {pname} ዕለት {adate} ቆጸራ ኣለዎ።"),
            "ar": (f"عزيزي {pname}، لديك موعد مع د. {dname} بتاريخ {adate} الساعة {atime}.", f"د. {dname}: موعد المريض {pname} بتاريخ {adate}."),
            "en": (f"Dear {pname}, your appointment with Dr. {dname} is on {adate} at {atime}.", f"Dr. {dname}: {pname} scheduled on {adate}.")
        }
    return m.get(lang, m["am"])

@tibeb_reminder_bp.route("/ai_reminders")
def ai_reminders():
    if "user" not in session:
        return redirect("/")
    ensure_addon_tables()
    lang = request.args.get("lang") or session.get("lang", "am")
    if lang not in LANG_UI:
        lang = "am"
    session["lang"] = lang
    tenant_id = session.get("tenant_id", 1)

    db = get_addon_db()
    meds = [row_to_dict(r) for r in db.execute("SELECT * FROM ai_med_reminders WHERE tenant_id = ? ORDER BY id DESC LIMIT 20", (tenant_id,)).fetchall()]
    appts = [row_to_dict(r) for r in db.execute("SELECT * FROM ai_appointments WHERE tenant_id = ? ORDER BY id DESC LIMIT 20", (tenant_id,)).fetchall()]
    db.close()

    floating_html = render_template_string(FLOATING_SPEAKER_HTML, lang=lang)
    return render_template_string(
        AI_REMINDER_HTML,
        t=LANG_UI[lang],
        lang=lang,
        meds=meds,
        appts=appts,
        floating_speaker=floating_html
    )

@tibeb_reminder_bp.route("/add_med_reminder", methods=["POST"])
def add_med_reminder():
    if "user" not in session:
        return redirect("/")
    ensure_addon_tables()
    tenant_id = session.get("tenant_id", 1)
    lang = session.get("lang", "am")
    pname = request.form.get("patient_name", "")
    dname = request.form.get("doctor_name", "")
    med = request.form.get("med_name", "")
    sched = request.form.get("schedule", "")
    p_msg, d_msg = gen_msgs(lang, pname, dname, med, sched, is_appt=False)

    db = get_addon_db()
    db.execute(
        "INSERT INTO ai_med_reminders (tenant_id, mrn, patient_name, phone, doctor_name, med_name, schedule, duration_days, patient_msg, doctor_msg, status, created_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
        (tenant_id, request.form.get("mrn"), pname, request.form.get("phone"), dname, med, sched, 7, p_msg, d_msg, "Active", datetime.now().strftime("%Y-%m-%d %H:%M"))
    )
    db.commit()
    db.close()
    return redirect("/ai_reminders")

@tibeb_reminder_bp.route("/add_appt_reminder", methods=["POST"])
def add_appt_reminder():
    if "user" not in session:
        return redirect("/")
    ensure_addon_tables()
    tenant_id = session.get("tenant_id", 1)
    lang = session.get("lang", "am")
    pname = request.form.get("patient_name", "")
    dname = request.form.get("doctor_name", "")
    adate = request.form.get("appt_date", "")
    atime = request.form.get("appt_time", "")
    p_msg, d_msg = gen_msgs(lang, pname, dname, "", "", adate, atime, is_appt=True)

    db = get_addon_db()
    db.execute(
        "INSERT INTO ai_appointments (tenant_id, mrn, patient_name, phone, doctor_name, department, appt_date, appt_time, patient_msg, doctor_msg, status, created_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
        (tenant_id, request.form.get("mrn"), pname, request.form.get("phone"), dname, "OPD", adate, atime, p_msg, d_msg, "Scheduled", datetime.now().strftime("%Y-%m-%d %H:%M"))
    )
    db.commit()
    db.close()
    return redirect("/ai_reminders")
