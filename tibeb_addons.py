import io
import os
import re
import sqlite3
from datetime import datetime
from flask import Blueprint, request, render_template_string, Response, session
from gtts import gTTS

tibeb_ai_bp = Blueprint("tibeb_ai", __name__)
tibeb_reminder_bp = Blueprint("tibeb_reminder", __name__)
tts_bp = Blueprint("tts", __name__)

DB_PATH = os.environ.get("SQLITE_DB_PATH", "bini_enterprise.db")

def get_addon_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_addon_tables():
    conn = get_addon_db()
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS ai_lab_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            mrn TEXT,
            patient_name TEXT,
            specialty TEXT,
            test_name TEXT,
            result_val TEXT,
            ref_range TEXT,
            status TEXT,
            lang TEXT,
            ai_summary TEXT,
            created_at TEXT
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS ai_reminders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            mrn TEXT,
            patient_name TEXT,
            phone TEXT,
            med_or_appt TEXT,
            schedule_time TEXT,
            lang TEXT,
            status TEXT,
            message_text TEXT,
            created_at TEXT
        )
    """)
    conn.commit()
    conn.close()

init_addon_tables()

LANG_CONFIG = {
    "am": {
        "label": "አማርኛ (Amharic)",
        "dir": "ltr",
        "gtts_lang": "am",
        "title": "ጥበብ BiniAI — ባለ 7 ቋንቋ የAI ሆስፒታል፣ ዶክተሮች እና ላብራቶሪ",
        "back": "← ወደ ዋናው ዳሽቦርድ ተመለስ",
        "sec_lab": "በAI የሚመራ የተሟላ ላብራቶሪ እና የታካሚ ምርመራ",
        "mrn": "የታካሚ መለያ (MRN)",
        "pname": "የታካሚ ሙሉ ስም",
        "test": "የምርመራ አይነት",
        "res": "የምርመራ ውጤት / ምልክት",
        "ref": "መደበኛ መጠን",
        "btn_add": "+ በAI ተንትን እና መዝግብ",
        "listen": "🔊 ድምፅ ስማ",
        "sec_spec": "10 ዓለም አቀፍ የሆስፒታል ስፔሻሊስቶች ምደባ",
        "greet": "ሰላም! ወደ ጥበብ ቢኒ AI ባለ ሰባት ቋንቋ የሆስፒታል እና የላብራቶሪ ሲስተም እንኳን ደህና መጡ።",
        "abnormal": "⚠️ ትኩረት የሚሻ (Abnormal)",
        "normal": "✅ መደበኛ (Normal)",
        "rem_title": "ጥበብ BiniAI — ባለ 7 ቋንቋ የመድኃኒት እና የቀጠሮ AI አስታዋሽ",
        "rem_btn": "+ አስታዋሽ መልዕክት ፍጠር",
        "rem_missed": "🚨 ዘግይቷል / ለዶክተር አሳውቅ",
        "rem_ok": "✅ በሰዓቱ ተወስዷል"
    },
    "en": {
        "label": "English",
        "dir": "ltr",
        "gtts_lang": "en",
        "title": "Tibeb BiniAI — 7-Language AI Hospital, Doctors & Laboratory",
        "back": "← Back to Main Dashboard",
        "sec_lab": "AI-Powered Full Laboratory & Patient Diagnostics",
        "mrn": "Patient MRN",
        "pname": "Patient Full Name",
        "test": "Lab Test / Investigation",
        "res": "Result / Symptoms",
        "ref": "Reference Range",
        "btn_add": "+ Analyze with AI & Save",
        "listen": "🔊 Listen Voice",
        "sec_spec": "10 International Hospital Specialist Departments",
        "greet": "Welcome to Tibeb Bini AI seven language hospital and laboratory system.",
        "abnormal": "⚠️ Attention Required (Abnormal)",
        "normal": "✅ Normal Result",
        "rem_title": "Tibeb BiniAI — 7-Language AI Medication & Appointment Reminders",
        "rem_btn": "+ Generate AI Reminder",
        "rem_missed": "🚨 Missed Dose / Alert Doctor",
        "rem_ok": "✅ Taken on Time"
    },
    "om": {
        "label": "Afaan Oromoo",
        "dir": "ltr",
        "gtts_lang": "sw",
        "title": "Tibeb BiniAI — Hospitaala AI Afaan 7, Doktoototaa fi Laaboraatoorii",
        "back": "← Gara Daashboordii Jalqabaatti Deebi'i",
        "sec_lab": "Laaboraatoorii Guutuu fi Qorannoo Dhukkubsataa AI'n Deeggarame",
        "mrn": "Eenyummaa Dhukkubsataa (MRN)",
        "pname": "Maqaa Guutuu Dhukkubsataa",
        "test": "Gosa Qorannoo",
        "res": "Bu'aa Qorannoo / Mallattoo",
        "ref": "Safartuu Idilee",
        "btn_add": "+ AI'n Xiinxali & Galmeessi",
        "listen": "🔊 Sagalee Dhaggeeffadhu",
        "sec_spec": "Ramaddii Ispeeshaalistoota Hospitaalaa 10",
        "greet": "Akkam jirtu! Gara sirna hospitaalaa fi laaboraatoorii Tibeb Bini AI afaan torbaa baga nagaan dhuftan.",
        "abnormal": "⚠️ Xiyyeeffannoo Barbaada (Abnormal)",
        "normal": "✅ Idilee (Normal)",
        "rem_title": "Tibeb BiniAI — Yaadachiisa Qorichaa fi Beellamaa Afaan 7",
        "rem_btn": "+ Ergaa Yaadachiisaa Uumi",
        "rem_missed": "🚨 Yeroon Darbe / Doktoora Beeksisaa",
        "rem_ok": "✅ Yeroon Fudhatameera"
    },
    "so": {
        "label": "Af-Soomaali",
        "dir": "ltr",
        "gtts_lang": "so",
        "title": "Tibeb BiniAI — Isbitaalka AI ee 7-da Luqadood, Dhakhaatiirta & Shaybaarka",
        "back": "← Ku Noqo Bogga Hore",
        "sec_lab": "Shaybaarka Buuxa iyo Baaritaanka Bukaanka ee AI",
        "mrn": "Aqoonsiga Bukaanka (MRN)",
        "pname": "Magaca Buuxa ee Bukaanka",
        "test": "Nooca Baaritaanka",
        "res": "Natiijada Baaritaanka",
        "ref": "Heerka Caadiga ah",
        "btn_add": "+ AI ku Falanqee & Keydi",
        "listen": "🔊 Dhageyso Codka",
        "sec_spec": "10-ka Waaxood ee Dhakhaatiirta Takhasuska leh",
        "greet": "Salaan! Ku soo dhawaada nidaamka isbitaalka iyo shaybaarka Tibeb Bini AI ee toddobada luqadood.",
        "abnormal": "⚠️ Taxaddar U Baahan (Abnormal)",
        "normal": "✅ Caadi ah (Normal)",
        "rem_title": "Tibeb BiniAI — Xasuusinta Daawada iyo Ballanta ee 7-da Luqadood",
        "rem_btn": "+ Samee Fariin Xasuusin ah",
        "rem_missed": "🚨 Daawadii Waa La Seegay / U Sheeg Dhakhtarka",
        "rem_ok": "✅ Waqtigeeda Ayaa La Qaatay"
    },
    "aa": {
        "label": "Qafar af (Afar)",
        "dir": "ltr",
        "gtts_lang": "sw",
        "title": "Tibeb BiniAI — 7 Afih AI Hospitaala, Doktooritte kee Laaboraatoorii",
        "back": "← Naharsi Daashboordil Uduur",
        "sec_lab": "AI-lluk Fokkaaqo kee Biyaakita Fokkaaq",
        "mrn": "Biyaakita Astaan (MRN)",
        "pname": "Biyaakita Migaaq",
        "test": "Fokkaaqo Qaynat",
        "res": "Fokkaaqo Xalu",
        "ref": "Caadi Caddo",
        "btn_add": "+ AI-lluk Fokkaaq kee Qaddoys",
        "listen": "🔊 Xangah Oobbi",
        "sec_spec": "10 Hospitaal Ispeeshaalistitte Kurruuma",
        "greet": "Nagay! Tibeb Bini AI malhina afih hospitaala kee laaboraatoorii sirnal nagayama.",
        "abnormal": "⚠️ Fayyaale Katayyo Faxxa (Abnormal)",
        "normal": "✅ Caadi (Normal)",
        "rem_title": "Tibeb BiniAI — 7 Afih Dawaa kee Beellam Kassiise",
        "rem_btn": "+ Kassiise Farmo Hadaf",
        "rem_missed": "🚨 Wakti Tatre / Doktoor Uysiss",
        "rem_ok": "✅ Waktil Beysime"
    },
    "ti": {
        "label": "ትግርኛ (Tigrinya)",
        "dir": "ltr",
        "gtts_lang": "am",
        "title": "ጥበብ BiniAI — ብ7 ቋንቋታት ዝሰርሕ AI ሆስፒታል፣ ሓካይምን ላብራቶሪን",
        "back": "← ናብ ቀንዲ ዳሽቦርድ ተመለስ",
        "sec_lab": "ብAI ዝተደገፈ ምሉእ ላብራቶሪን መርመራ ሕሙማትን",
        "mrn": "መለለዪ ሕሙም (MRN)",
        "pname": "ምሉእ ስም ሕሙም",
        "test": "ዓይነት መርመራ",
        "res": "ውጽኢት መርመራ",
        "ref": "ንቡር መጠን",
        "btn_add": "+ ብAI ተንቲንካ መዝግብ",
        "listen": "🔊 ብድምጺ ስማዕ",
        "sec_spec": "10 ዓለም ለኻዊ ክፍልታት ስፔሻሊስት ሓካይም",
        "greet": "ሰላም! ናብ ጥበብ ቢኒ AI ብሸውዓተ ቋንቋታት ዝሰርሕ ሆስፒታልን ላብራቶሪን እንቋዕ ብደሓን መጻእኩም።",
        "abnormal": "⚠️ ቆላሕታ ዘድልዮ (Abnormal)",
        "normal": "✅ ንቡር (Normal)",
        "rem_title": "ጥበብ BiniAI — ብ7 ቋንቋታት መዘኻኸሪ መድሓኒትን ቆጸራን",
        "rem_btn": "+ መዘኻኸሪ መልእኽቲ ፍጠር",
        "rem_missed": "🚨 ግዜኡ ሓሊፉ / ንሓኪም ኣፍልጥ",
        "rem_ok": "✅ ብግዜኡ ተወሲዱ"
    },
    "ar": {
        "label": "العربية (Arabic)",
        "dir": "rtl",
        "gtts_lang": "ar",
        "title": "طيبب BiniAI — مستشفى ومختبر الذكاء الاصطناعي بـ 7 لغات",
        "back": "← العودة إلى لوحة التحكم الرئيسية",
        "sec_lab": "المختبر الشامل وتشخيص المرضى بالذكاء الاصطناعي",
        "mrn": "رقم ملف المريض (MRN)",
        "pname": "الاسم الكامل للمريض",
        "test": "نوع الفحص المخبري",
        "res": "نتيجة الفحص / الأعراض",
        "ref": "المعدل الطبيعي",
        "btn_add": "+ تحليل بالذكاء الاصطناعي وحفظ",
        "listen": "🔊 استمع للصوت",
        "sec_spec": "10 أقسام طبية تخصصية عالمية",
        "greet": "مرحباً بكم في نظام مستشفى ومختبر طيبب بيني للذكاء الاصطناعي بسبع لغات.",
        "abnormal": "⚠️ يتطلب عناية طبية (Abnormal)",
        "normal": "✅ نتيجة طبيعية (Normal)",
        "rem_title": "طيبب BiniAI — تذكير الأدوية والمواعيد بـ 7 لغات",
        "rem_btn": "+ إنشاء رسالة تذكير",
        "rem_missed": "🚨 تأخر عن الجرعة / تنبيه الطبيب",
        "rem_ok": "✅ تم أخذ الدواء في الوقت المحدد"
    }
}

SPECIALTIES = [
    ("1. Emergency & ICU (ድንገተኛ እና ጽኑ ህክምና)", "8 - 12 Specialists", "AI Vital Signs Early Warning & Triage"),
    ("2. Internal Medicine (የውስጥ ደዌ ህክምና)", "10 - 15 Specialists", "NCD Tracking & Drug Interaction AI"),
    ("3. General & Specialized Surgery (ቀዶ ህክምና)", "8 - 14 Surgeons", "Pre/Post-Op Risk Analytics"),
    ("4. OB/GYN & Pediatrics (የእናቶችና ሕፃናት ህክምና)", "10 - 16 Specialists", "Maternal & Neonatal Smart Alerts"),
    ("5. Radiology & Medical Imaging (ራዲዮሎጂ)", "5 - 8 Radiologists", "AI X-Ray / CT / MRI Anomaly Flagging"),
    ("6. Pathology & Laboratory Medicine (ፓቶሎጂ እና ላብራቶሪ)", "6 - 10 Pathologists", "Automated Lab Reference & Critical Alerts"),
    ("7. Anesthesiology & Pain Management (ማደንዘዣ)", "6 - 9 Anesthesiologists", "Intra-Operative Dosage & Airway AI"),
    ("8. Ophthalmology, ENT & Dermatology (ዓይን፣ ጆሮ እና ቆዳ)", "6 - 9 Specialists", "Image-Assisted Screening & Outpatient Queue"),
    ("9. Neurology & Psychiatry (ነርቭ እና የአእምሮ ህክምና)", "5 - 8 Specialists", "Stroke Rapid Protocol & Adherence AI"),
    ("10. General Practitioners & OPD (ጠቅላላ ሐኪሞች)", "15 - 25 Physicians", "Multi-Language Symptom Intake & Routing")
]

LAB_TESTS = [
    "Hematology: CBC (Complete Blood Count)",
    "Hematology: ESR & Blood Film (Malaria)",
    "Hematology: PT / INR & Coagulation",
    "Clinical Chemistry: Liver Function (LFT: AST, ALT, Bilirubin)",
    "Clinical Chemistry: Renal Function (RFT: Urea, Creatinine)",
    "Clinical Chemistry: Fasting Blood Sugar (FBS) & HbA1c",
    "Clinical Chemistry: Lipid Profile & Electrolytes (Na, K, Cl)",
    "Clinical Chemistry: Cardiac Troponin I & CK-MB",
    "Hormones: Thyroid Panel (TSH, Free T3, Free T4)",
    "Serology: HIV 1/2, HBsAg, HCV, VDRL, Widal, H. Pylori",
    "Microbiology: Blood / Urine Culture & GeneXpert TB",
    "Urinalysis & Stool Microscopy",
    "Tumor Markers & Molecular PCR"
]

def build_spoken_lab(lang, pname, test_name, res_val, is_abnormal):
    if lang == "am":
        state = "ትኩረት የሚሻ ውጤት ነው፣ ዶክተር ይመልከተው።" if is_abnormal else "መደበኛ ውጤት ነው።"
        return f"ታካሚ {pname}፣ የምርመራ አይነት {test_name}፣ ውጤቱ {res_val}። {state}"
    elif lang == "om":
        state = "Xiyyeeffannoo barbaada, doktoorri haa ilaalu." if is_abnormal else "Bu'aan idilee dha."
        return f"Dhukkubsataa {pname}, qorannoon {test_name}, bu'aan {res_val}. {state}"
    elif lang == "so":
        state = "Wuxuu u baahan yahay taxaddar dhakhtar." if is_abnormal else "Natiijadu waa caadi."
        return f"Bukaanka {pname}, baaritaanka {test_name}, natiijadu waa {res_val}. {state}"
    elif lang == "aa":
        state = "Doktoor fayyaale katayyo faxxa." if is_abnormal else "Caadi xalu kinni."
        return f"Biyaakita {pname}, fokkaaqo {test_name}, xalu {res_val}. {state}"
    elif lang == "ti":
        state = "ቆላሕታ ዘድልዮ ውጽኢት እዩ፣ ሓኪም ይርኣዮ።" if is_abnormal else "ንቡር ውጽኢት እዩ።"
        return f"ሕሙም {pname}፣ ዓይነት መርመራ {test_name}፣ ውጽኢት {res_val}። {state}"
    elif lang == "ar":
        state = "النتيجة تتطلب مراجعة الطبيب فوراً." if is_abnormal else "النتيجة طبيعية."
        return f"المريض {pname}، فحص {test_name}، النتيجة {res_val}. {state}"
    else:
        state = "Attention required, abnormal result flagged for physician." if is_abnormal else "Result is within normal range."
        return f"Patient {pname}, investigation {test_name}, result is {res_val}. {state}"

def build_spoken_reminder(lang, pname, med_appt, sched_time, missed=False):
    if lang == "am":
        if missed:
            return f"አስቸኳይ ማንቂያ ለዶክተር! ታካሚ {pname} በሰዓቱ {sched_time} መውሰድ የነበረበትን {med_appt} አልወሰደም።"
        return f"ሰላም {pname}፣ የመድኃኒት ወይም የቀጠሮ አስታዋሽ፦ {med_appt} በሰዓቱ {sched_time} እንዲወስዱ እናሳስባለን።"
    elif lang == "om":
        if missed:
            return f"Akeekkachiisa hatattamaa doktooraaf! Dhukkubsataan {pname} qoricha {med_appt} sa'aatii {sched_time} hin fudhanne."
        return f"Akkam {pname}, yaadachiisa qorichaa fi beellamaa: {med_appt} sa'aatii {sched_time} akka fudhattan isin yaadachiisna."
    elif lang == "so":
        if missed:
            return f"Digniin degdeg ah dhakhtarka! Bukaanka {pname} ma qaadan {med_appt} waqtigii {sched_time}."
        return f"Salaan {pname}, xasuusinta daawada iyo ballanta: fadlan qaado {med_appt} saacadda {sched_time}."
    elif lang == "aa":
        if missed:
            return f"Doktooruh sissik oyti! Biyaakita {pname} {med_appt} waktil {sched_time} ma beysinna."
        return f"Nagay {pname}, dawaa kee beellam kassiise: {med_appt} saaku {sched_time} bey."
    elif lang == "ti":
        if missed:
            return f"ህጹጽ መጠንቀቕታ ንሓኪም! ሕሙም {pname} ብሰዓቱ {sched_time} ክወስዶ ዝነበሮ {med_appt} ኣይወሰደን።"
        return f"ሰላም {pname}፣ መዘኻኸሪ መድሓኒትን ቆጸራን፦ {med_appt} ብሰዓቱ {sched_time} ክትወስዱ ነዘኻኽር።"
    elif lang == "ar":
        if missed:
            return f"تنبيه عاجل للطبيب! المريض {pname} لم يتناول {med_appt} في الوقت المحدد {sched_time}."
        return f"مرحباً {pname}، تذكير بالدواء والموعد: يرجى تناول {med_appt} في الساعة {sched_time}."
    else:
        if missed:
            return f"Urgent Doctor Alert! Patient {pname} missed scheduled dose or appointment: {med_appt} at {sched_time}."
        return f"Hello {pname}, medication and appointment reminder: please take {med_appt} at {sched_time}."

def detect_abnormal(res_text):
    t = (res_text or "").lower()
    keywords = ["positive", "pos", "reactive", "high", "low", "abnormal", "critical", "elevated", "ፖዘቲቭ", "ከፍተኛ"]
    if any(k in t for k in keywords):
        return True
    nums = re.findall(r"\d+\.?\d*", t)
    for n in nums:
        val = float(n)
        if val > 140 or (0 < val < 3.5):
            return True
    return False

@tts_bp.route("/api/tibeb_voice", methods=["GET", "POST"])
def tibeb_voice_api():
    if request.method == "POST":
        data = request.get_json(silent=True) or request.form or {}
        text = (data.get("text") or "").strip()
        lang = (data.get("lang") or "am").strip().lower()
    else:
        text = (request.args.get("text") or "").strip()
        lang = (request.args.get("lang") or "am").strip().lower()

    if not text:
        text = LANG_CONFIG.get(lang, LANG_CONFIG["am"])["greet"]

    text = text.replace("'", " ").replace('"', " ")[:350]
    gtts_code = LANG_CONFIG.get(lang, {}).get("gtts_lang", "en")

    try:
        mp3_fp = io.BytesIO()
        tts = gTTS(text=text, lang=gtts_code, slow=False)
        tts.write_to_fp(mp3_fp)
        mp3_fp.seek(0)
        return Response(mp3_fp.read(), mimetype="audio/mpeg")
    except Exception:
        try:
            mp3_fp = io.BytesIO()
            tts = gTTS(text=text, lang="en", slow=False)
            tts.write_to_fp(mp3_fp)
            mp3_fp.seek(0)
            return Response(mp3_fp.read(), mimetype="audio/mpeg")
        except Exception as e:
            return Response(str(e), status=500)

VOICE_WIDGET_HTML = """
<div id="tibebVoiceBox" style="position:fixed; bottom:18px; right:18px; background:#0f172a; border:1px solid #38bdf8; border-radius:12px; padding:12px 14px; z-index:9999; box-shadow:0 8px 25px rgba(0,0,0,0.6); width:290px; color:#f8fafc; font-family:sans-serif;">
  <div style="font-size:13px; font-weight:bold; color:#38bdf8; margin-bottom:6px;">🔊 ጥበብ AI ድምጽ (7 ቋንቋዎች)</div>
  <select id="tibebLangSelect" style="width:100%; padding:6px; border-radius:6px; background:#1e293b; color:#fff; border:1px solid #475569; margin-bottom:6px;">
    <option value="am" {{ 'selected' if lang=='am' else '' }}>አማርኛ (Amharic)</option>
    <option value="om" {{ 'selected' if lang=='om' else '' }}>Afaan Oromoo (ኦሮምኛ)</option>
    <option value="so" {{ 'selected' if lang=='so' else '' }}>Af-Soomaali (ሶማሊኛ)</option>
    <option value="aa" {{ 'selected' if lang=='aa' else '' }}>Qafar af (አፋርኛ)</option>
    <option value="ti" {{ 'selected' if lang=='ti' else '' }}>ትግርኛ (Tigrinya)</option>
    <option value="ar" {{ 'selected' if lang=='ar' else '' }}>العربية (አረብኛ)</option>
    <option value="en" {{ 'selected' if lang=='en' else '' }}>English (እንግሊዝኛ)</option>
  </select>
  <input id="tibebCustomText" type="text" placeholder="ጽሑፍ ይጻፉ ወይም ይምረጡ..." style="width:100%; box-sizing:border-box; padding:6px; border-radius:6px; background:#1e293b; color:#fff; border:1px solid #475569; margin-bottom:6px; font-size:12px;">
  <div style="display:flex; gap:6px;">
    <button type="button" onclick="playTibebVoice()" style="flex:1; background:#10b981; color:#fff; border:none; padding:7px; border-radius:6px; font-weight:bold; cursor:pointer;">🔊 አንብብ (Speak)</button>
    <button type="button" onclick="stopTibebVoice()" style="background:#ef4444; color:#fff; border:none; padding:7px 10px; border-radius:6px; font-weight:bold; cursor:pointer;">⏹</button>
  </div>
  <div id="tibebVoiceStatus" style="font-size:11px; color:#94a3b8; margin-top:5px;">ዝግጁ ነው (Ready)</div>
</div>
<audio id="tibebAudioPlayer" preload="none"></audio>
<script>
function speakDirectText(text, langCode) {
  const player = document.getElementById('tibebAudioPlayer');
  const status = document.getElementById('tibebVoiceStatus');
  if (!langCode) {
    langCode = document.getElementById('tibebLangSelect').value || 'am';
  }
  if (status) status.innerText = '⏳ ድምፅ በማዘጋጀት ላይ (' + langCode.toUpperCase() + ')...';
  const url = '/api/tibeb_voice?lang=' + encodeURIComponent(langCode) + '&text=' + encodeURIComponent(text) + '&t=' + Date.now();
  player.src = url;
  player.play().then(() => {
    if (status) status.innerText = '🔊 በመናገር ላይ (' + langCode.toUpperCase() + ')...';
  }).catch(err => {
    if (status) status.innerText = '⚠️ እባክዎ ቁልፉን ድጋሚ ይጫኑ';
  });
  player.onended = () => {
    if (status) status.innerText = '✅ ተጠናቋል (Ready)';
  };
}

function playTibebVoice() {
  const langCode = document.getElementById('tibebLangSelect').value || 'am';
  const selectedText = window.getSelection().toString().trim();
  const customInput = document.getElementById('tibebCustomText').value.trim();
  const textToRead = selectedText || customInput || "";
  speakDirectText(textToRead, langCode);
}

function stopTibebVoice() {
  const player = document.getElementById('tibebAudioPlayer');
  player.pause();
  player.currentTime = 0;
  document.getElementById('tibebVoiceStatus').innerText = '⏹ ቆሟል';
}

{% if auto_speak_text %}
window.addEventListener('load', function() {
  setTimeout(function() {
    speakDirectText({{ auto_speak_text | tojson }}, {{ lang | tojson }});
  }, 500);
});
{% endif %}
</script>
"""

AI_HOSPITAL_HTML = """
<!DOCTYPE html>
<html lang="{{ lang }}" dir="{{ cfg.dir }}">
<head>
  <meta charset="UTF-8">
  <title>{{ cfg.title }}</title>
  <style>
    body { background:#0b1120; color:#f1f5f9; font-family: 'Segoe UI', Tahoma, sans-serif; margin:0; padding:20px; padding-bottom:160px; }
    .topbar { display:flex; flex-wrap:wrap; justify-content:space-between; align-items:center; background:#1e293b; padding:15px 20px; border-radius:12px; border:1px solid #334155; margin-bottom:20px; gap:10px; }
    .lang-bar { display:flex; flex-wrap:wrap; gap:8px; }
    .lang-btn { padding:8px 14px; border-radius:8px; text-decoration:none; font-weight:bold; font-size:13px; background:#0f172a; color:#cbd5e1; border:1px solid #334155; }
    .lang-btn.active { background:#0284c7; color:#fff; border-color:#38bdf8; }
    .card { background:#1e293b; border:1px solid #334155; border-radius:12px; padding:20px; margin-bottom:20px; }
    .grid { display:grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap:12px; margin-bottom:14px; }
    input, select { width:100%; box-sizing:border-box; padding:10px; border-radius:8px; background:#0f172a; color:#fff; border:1px solid #475569; }
    .btn-submit { background:#10b981; color:#fff; border:none; padding:12px 20px; border-radius:8px; font-weight:bold; cursor:pointer; font-size:14px; }
    table { width:100%; border-collapse:collapse; margin-top:15px; }
    th, td { padding:10px; border-bottom:1px solid #334155; text-align:start; font-size:13px; }
    th { background:#0f172a; color:#38bdf8; }
    .badge-abn { background:#7f1d1d; color:#fecaca; padding:4px 8px; border-radius:6px; font-weight:bold; }
    .badge-norm { background:#064e3b; color:#a7f3d0; padding:4px 8px; border-radius:6px; font-weight:bold; }
    .btn-voice { background:#0284c7; color:#fff; border:none; padding:6px 12px; border-radius:6px; cursor:pointer; font-weight:bold; }
  </style>
</head>
<body>
  <div class="topbar">
    <div>
      <h2 style="margin:0; color:#38bdf8;">{{ cfg.title }}</h2>
      <a href="/dashboard" style="color:#94a3b8; text-decoration:none; font-size:13px;">{{ cfg.back }}</a>
    </div>
    <div class="lang-bar">
      {% for code, info in all_langs.items() %}
        <a href="/ai_hospital?lang={{ code }}&greet=1" class="lang-btn {{ 'active' if lang==code else '' }}">{{ info.label }}</a>
      {% endfor %}
    </div>
  </div>

  <div class="card">
    <h3 style="margin-top:0; color:#38bdf8;">🔬 {{ cfg.sec_lab }}</h3>
    <form method="POST" action="/ai_hospital?lang={{ lang }}">
      <div class="grid">
        <input type="text" name="mrn" placeholder="{{ cfg.mrn }} (P-101)" required>
        <input type="text" name="patient_name" placeholder="{{ cfg.pname }}" required>
        <select name="specialty">
          {% for sp, stf, role in specialties %}
            <option value="{{ sp }}">{{ sp }}</option>
          {% endfor %}
        </select>
        <select name="test_name">
          {% for lt in lab_tests %}
            <option value="{{ lt }}">{{ lt }}</option>
          {% endfor %}
        </select>
        <input type="text" name="result_val" placeholder="{{ cfg.res }} (e.g. Positive / 185 mg/dL)" required>
        <input type="text" name="ref_range" placeholder="{{ cfg.ref }} (70 - 110)" value="70 - 110">
      </div>
      <button type="submit" class="btn-submit">{{ cfg.btn_add }}</button>
    </form>

    <table>
      <thead>
        <tr>
          <th>MRN</th>
          <th>{{ cfg.pname }}</th>
          <th>{{ cfg.test }}</th>
          <th>{{ cfg.res }}</th>
          <th>{{ cfg.ref }}</th>
          <th>AI Status</th>
          <th>Voice ({{ lang.upper() }})</th>
        </tr>
      </thead>
      <tbody>
        {% for r in records %}
        <tr>
          <td>{{ r['mrn'] }}</td>
          <td>{{ r['patient_name'] }}</td>
          <td>{{ r['test_name'] }}</td>
          <td><strong>{{ r['result_val'] }}</strong></td>
          <td>{{ r['ref_range'] }}</td>
          <td>
            {% if 'Abnormal' in r['status'] %}
              <span class="badge-abn">{{ cfg.abnormal }}</span>
            {% else %}
              <span class="badge-norm">{{ cfg.normal }}</span>
            {% endif %}
          </td>
          <td>
            <button type="button" class="btn-voice" onclick='speakDirectText({{ r["spoken_text"] | tojson }}, {{ lang | tojson }})'>{{ cfg.listen }}</button>
          </td>
        </tr>
        {% endfor %}
      </tbody>
    </table>
  </div>

  <div class="card">
    <h3 style="margin-top:0; color:#38bdf8;">🩺 {{ cfg.sec_spec }}</h3>
    <table>
      <thead>
        <tr>
          <th>Specialty</th>
          <th>Staffing</th>
          <th>AI Clinical Role</th>
        </tr>
      </thead>
      <tbody>
        {% for sp, stf, role in specialties %}
        <tr>
          <td><strong>{{ sp }}</strong></td>
          <td>{{ stf }}</td>
          <td>{{ role }}</td>
        </tr>
        {% endfor %}
      </tbody>
    </table>
  </div>

  """ + VOICE_WIDGET_HTML + """
</body>
</html>
"""

AI_REMINDERS_HTML = """
<!DOCTYPE html>
<html lang="{{ lang }}" dir="{{ cfg.dir }}">
<head>
  <meta charset="UTF-8">
  <title>{{ cfg.rem_title }}</title>
  <style>
    body { background:#0b1120; color:#f1f5f9; font-family: 'Segoe UI', Tahoma, sans-serif; margin:0; padding:20px; padding-bottom:160px; }
    .topbar { display:flex; flex-wrap:wrap; justify-content:space-between; align-items:center; background:#1e293b; padding:15px 20px; border-radius:12px; border:1px solid #334155; margin-bottom:20px; gap:10px; }
    .lang-bar { display:flex; flex-wrap:wrap; gap:8px; }
    .lang-btn { padding:8px 14px; border-radius:8px; text-decoration:none; font-weight:bold; font-size:13px; background:#0f172a; color:#cbd5e1; border:1px solid #334155; }
    .lang-btn.active { background:#10b981; color:#fff; border-color:#34d399; }
    .card { background:#1e293b; border:1px solid #334155; border-radius:12px; padding:20px; margin-bottom:20px; }
    .grid { display:grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap:12px; margin-bottom:14px; }
    input, select { width:100%; box-sizing:border-box; padding:10px; border-radius:8px; background:#0f172a; color:#fff; border:1px solid #475569; }
    .btn-submit { background:#10b981; color:#fff; border:none; padding:12px 20px; border-radius:8px; font-weight:bold; cursor:pointer; }
    table { width:100%; border-collapse:collapse; margin-top:15px; }
    th, td { padding:10px; border-bottom:1px solid #334155; text-align:start; font-size:13px; }
    th { background:#0f172a; color:#34d399; }
    .btn-voice { background:#0284c7; color:#fff; border:none; padding:6px 12px; border-radius:6px; cursor:pointer; font-weight:bold; }
  </style>
</head>
<body>
  <div class="topbar">
    <div>
      <h2 style="margin:0; color:#34d399;">💊 {{ cfg.rem_title }}</h2>
      <a href="/dashboard" style="color:#94a3b8; text-decoration:none; font-size:13px;">{{ cfg.back }}</a>
    </div>
    <div class="lang-bar">
      {% for code, info in all_langs.items() %}
        <a href="/ai_reminders?lang={{ code }}&greet=1" class="lang-btn {{ 'active' if lang==code else '' }}">{{ info.label }}</a>
      {% endfor %}
    </div>
  </div>

  <div class="card">
    <form method="POST" action="/ai_reminders?lang={{ lang }}">
      <div class="grid">
        <input type="text" name="mrn" placeholder="{{ cfg.mrn }} (P-101)" required>
        <input type="text" name="patient_name" placeholder="{{ cfg.pname }}" required>
        <input type="text" name="phone" placeholder="Phone (+2519...)" value="+251911000000">
        <input type="text" name="med_or_appt" placeholder="Medication / Appointment (e.g. Amoxicillin 500mg)" required>
        <input type="text" name="schedule_time" placeholder="Time (e.g. 08:00 AM)" value="08:00 AM">
        <select name="status">
          <option value="Scheduled">{{ cfg.rem_ok }}</option>
          <option value="Missed">{{ cfg.rem_missed }}</option>
        </select>
      </div>
      <button type="submit" class="btn-submit">{{ cfg.rem_btn }}</button>
    </form>

    <table>
      <thead>
        <tr>
          <th>MRN</th>
          <th>{{ cfg.pname }}</th>
          <th>Medication / Appt</th>
          <th>Time</th>
          <th>Status</th>
          <th>Voice ({{ lang.upper() }})</th>
        </tr>
      </thead>
      <tbody>
        {% for r in reminders %}
        <tr>
          <td>{{ r['mrn'] }}</td>
          <td>{{ r['patient_name'] }}</td>
          <td><strong>{{ r['med_or_appt'] }}</strong></td>
          <td>{{ r['schedule_time'] }}</td>
          <td>{{ cfg.rem_missed if r['status']=='Missed' else cfg.rem_ok }}</td>
          <td>
            <button type="button" class="btn-voice" onclick='speakDirectText({{ r["spoken_text"] | tojson }}, {{ lang | tojson }})'>{{ cfg.listen }}</button>
          </td>
        </tr>
        {% endfor %}
      </tbody>
    </table>
  </div>

  """ + VOICE_WIDGET_HTML + """
</body>
</html>
"""

@tibeb_ai_bp.route("/ai_hospital", methods=["GET", "POST"])
def ai_hospital_page():
    init_addon_tables()
    lang = request.args.get("lang", "am")
    if lang not in LANG_CONFIG:
        lang = "am"
    cfg = LANG_CONFIG[lang]
    auto_speak_text = None

    conn = get_addon_db()
    c = conn.cursor()

    if request.method == "POST":
        mrn = request.form.get("mrn", "P-101").strip()
        pname = request.form.get("patient_name", "Patient").strip()
        spec = request.form.get("specialty", SPECIALTIES[0][0]).strip()
        tname = request.form.get("test_name", LAB_TESTS[0]).strip()
        rval = request.form.get("result_val", "").strip()
        rrange = request.form.get("ref_range", "70 - 110").strip()
        is_abn = detect_abnormal(rval)
        status = "Abnormal" if is_abn else "Normal"
        spoken = build_spoken_lab(lang, pname, tname, rval, is_abn)
        c.execute(
            "INSERT INTO ai_lab_records (mrn, patient_name, specialty, test_name, result_val, ref_range, status, lang, ai_summary, created_at) VALUES (?,?,?,?,?,?,?,?,?,?)",
            (mrn, pname, spec, tname, rval, rrange, status, lang, spoken, datetime.now().strftime("%Y-%m-%d %H:%M"))
        )
        conn.commit()
        auto_speak_text = spoken
    elif request.args.get("greet") == "1":
        auto_speak_text = cfg["greet"]

    c.execute("SELECT * FROM ai_lab_records ORDER BY id DESC LIMIT 30")
    rows = c.fetchall()
    conn.close()

    records = []
    for r in rows:
        item = {k: r[k] for k in r.keys()}
        is_abn = "Abnormal" in (item.get("status") or "")
        item["spoken_text"] = build_spoken_lab(lang, item["patient_name"], item["test_name"], item["result_val"], is_abn)
        records.append(item)

    return render_template_string(
        AI_HOSPITAL_HTML,
        lang=lang,
        cfg=cfg,
        all_langs=LANG_CONFIG,
        specialties=SPECIALTIES,
        lab_tests=LAB_TESTS,
        records=records,
        auto_speak_text=auto_speak_text
    )

@tibeb_reminder_bp.route("/ai_reminders", methods=["GET", "POST"])
def ai_reminders_page():
    init_addon_tables()
    lang = request.args.get("lang", "am")
    if lang not in LANG_CONFIG:
        lang = "am"
    cfg = LANG_CONFIG[lang]
    auto_speak_text = None

    conn = get_addon_db()
    c = conn.cursor()

    if request.method == "POST":
        mrn = request.form.get("mrn", "P-101").strip()
        pname = request.form.get("patient_name", "Patient").strip()
        phone = request.form.get("phone", "").strip()
        med = request.form.get("med_or_appt", "").strip()
        stime = request.form.get("schedule_time", "08:00 AM").strip()
        status = request.form.get("status", "Scheduled").strip()
        spoken = build_spoken_reminder(lang, pname, med, stime, missed=(status == "Missed"))
        c.execute(
            "INSERT INTO ai_reminders (mrn, patient_name, phone, med_or_appt, schedule_time, lang, status, message_text, created_at) VALUES (?,?,?,?,?,?,?,?,?)",
            (mrn, pname, phone, med, stime, lang, status, spoken, datetime.now().strftime("%Y-%m-%d %H:%M"))
        )
        conn.commit()
        auto_speak_text = spoken
    elif request.args.get("greet") == "1":
        auto_speak_text = cfg["greet"]

    c.execute("SELECT * FROM ai_reminders ORDER BY id DESC LIMIT 30")
    rows = c.fetchall()
    conn.close()

    reminders = []
    for r in rows:
        item = {k: r[k] for k in r.keys()}
        item["spoken_text"] = build_spoken_reminder(lang, item["patient_name"], item["med_or_appt"], item["schedule_time"], missed=(item["status"] == "Missed"))
        reminders.append(item)

    return render_template_string(
        AI_REMINDERS_HTML,
        lang=lang,
        cfg=cfg,
        all_langs=LANG_CONFIG,
        reminders=reminders,
        auto_speak_text=auto_speak_text
    )
