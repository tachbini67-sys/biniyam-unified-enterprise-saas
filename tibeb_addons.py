import io
import os
import re
import sqlite3
from datetime import datetime
from flask import Blueprint, request, render_template_string, session, redirect, url_for, send_file, jsonify
from gtts import gTTS

tibeb_ai_bp = Blueprint("tibeb_ai", __name__)
tibeb_reminder_bp = Blueprint("tibeb_reminder", __name__)
tts_bp = Blueprint("tts_bp", __name__)

DB_PATH = os.environ.get("DB_PATH", "ecommerce.db")

def get_local_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_addon_tables():
    conn = get_local_db()
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS ai_lab_orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tenant_id TEXT DEFAULT 'default',
            mrn TEXT,
            patient_name TEXT,
            specialty TEXT,
            test_name TEXT,
            result_val TEXT,
            ref_range TEXT,
            status TEXT,
            ai_flag TEXT,
            created_at TEXT
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS ai_reminders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tenant_id TEXT DEFAULT 'default',
            mrn TEXT,
            patient_name TEXT,
            phone TEXT,
            med_name TEXT,
            dosage TEXT,
            next_appt TEXT,
            lang TEXT DEFAULT 'am',
            status TEXT DEFAULT 'Pending',
            created_at TEXT
        )
    """)
    conn.commit()
    conn.close()

try:
    init_addon_tables()
except Exception:
    pass

LANG_META = {
    "am": {
        "label": "አማርኛ (Amharic)",
        "dir": "ltr",
        "title": "ጥበብ BiniAI — ባለ 7 ቋንቋ የAI ሆስፒታል፣ ዶክተሮች እና ላብራቶሪ",
        "rem_title": "ጥበብ BiniAI — ባለ 7 ቋንቋ የመድኃኒት እና ቀጠሮ AI አስታዋሽ",
        "back": "← ወደ ዋናው ዳሽቦርድ ተመለስ",
        "lab_hdr": "🔬 በAI የሚመራ የተሟላ ላብራቶሪ እና የታካሚ ምርመራ",
        "mrn": "የታካሚ መለያ (MRN)",
        "pname": "የታካሚ ሙሉ ስም",
        "result": "የምርመራ ውጤት / ምልክት",
        "ref": "መደበኛ መጠን (Ref)",
        "btn_lab": "+ በAI ተንትን እና መዝግብ",
        "listen": "🔊 ድምፅ ስማ",
        "greet": "ሰላም! የጥበብ ቢኒ AI ባለ ሰባት ቋንቋ የጤና እና የላብራቶሪ ሲስተም ዝግጁ ነው።",
        "normal_txt": "መደበኛ (Normal)",
        "abn_txt": "⚠️ ትኩረት የሚሻ (Abnormal)",
        "rem_hdr": "💊 የታካሚ መድኃኒት እና ቀጠሮ AI አስታዋሽ",
        "med": "የመድኃኒት ስም",
        "dose": "አወሳሰድ (ለምሳሌ፡ ጠዋትና ማታ)",
        "appt": "ቀጣይ ቀጠሮ",
        "btn_rem": "+ AI አስታዋሽ ፍጠር",
        "missed_btn": "⚠️ ዘግይቷል (Doctor Alert)"
    },
    "en": {
        "label": "English",
        "dir": "ltr",
        "title": "Tibeb BiniAI — 7-Language AI Hospital, Specialists & Lab",
        "rem_title": "Tibeb BiniAI — 7-Language AI Medication & Appointment Reminders",
        "back": "← Back to Main Dashboard",
        "lab_hdr": "🔬 AI-Powered Comprehensive Laboratory & Diagnostics",
        "mrn": "Patient MRN",
        "pname": "Patient Full Name",
        "result": "Test Result / Symptoms",
        "ref": "Reference Range",
        "btn_lab": "+ Analyze with AI & Save",
        "listen": "🔊 Listen",
        "greet": "Welcome to Tibeb Bini AI seven-language clinical and laboratory system.",
        "normal_txt": "Normal",
        "abn_txt": "⚠️ Critical / Abnormal",
        "rem_hdr": "💊 Patient Medication & Appointment AI Reminder",
        "med": "Medication Name",
        "dose": "Dosage Schedule",
        "appt": "Next Appointment",
        "btn_rem": "+ Create AI Reminder",
        "missed_btn": "⚠️ Missed Dose (Doctor Alert)"
    },
    "om": {
        "label": "Afaan Oromoo",
        "dir": "ltr",
        "title": "Tibeb BiniAI — Hospitaala AI Afaan 7, Ispeeshaalistootaa fi Laaboraatoorii",
        "rem_title": "Tibeb BiniAI — Yaadachiisaa Qorichaa fi Beellamaa AI Afaan 7",
        "back": "← Gara Daashboordii Deebi'i",
        "lab_hdr": "🔬 Laaboraatoorii Guutuu fi Qorannoo AI'n Deeggarame",
        "mrn": "Lakkoofsa Dhukkubsataa (MRN)",
        "pname": "Maqaa Guutuu Dhukkubsataa",
        "result": "Bu'aa Qorannoo / Mallattoo",
        "ref": "Hanga Idilee (Ref)",
        "btn_lab": "+ AI'n Xiinxali & Galmeessi",
        "listen": "🔊 Dhaggeeffadhu",
        "greet": "Akkam! Sirni yaalaa fi laaboraatoorii Tibeb Bini AI afaan torbaa qophaa'aa dha.",
        "normal_txt": "Idilee (Normal)",
        "abn_txt": "⚠️ Xiyyeeffannoo Barbaada (Abnormal)",
        "rem_hdr": "💊 Yaadachiisaa Qorichaa fi Beellama Dhukkubsataa",
        "med": "Maqaa Qorichaa",
        "dose": "Akkaataa Fudhatamu",
        "appt": "Beellama Itti Aanu",
        "btn_rem": "+ Yaadachiisaa AI Uumi",
        "missed_btn": "⚠️ Darbeera (Doctor Alert)"
    },
    "so": {
        "label": "Af-Soomaali",
        "dir": "ltr",
        "title": "Tibeb BiniAI — Isbitaalka AI ee 7-Luqadood, Dhakhaatiirta & Shaybaarka",
        "rem_title": "Tibeb BiniAI — Xasuusiyaha Daawada & Ballanta AI ee 7-Luqadood",
        "back": "← Ku Noqo Bogga Hore",
        "lab_hdr": "🔬 Shaybaarka Dhammaystiran ee AI-gu Hago",
        "mrn": "Lambarka Bukaanka (MRN)",
        "pname": "Magaca Buuxa ee Bukaanka",
        "result": "Natiijada Baaritaanka",
        "ref": "Heerka Caadiga ah",
        "btn_lab": "+ Ku Falanqee AI & Keydi",
        "listen": "🔊 Dhagayso",
        "greet": "Soo dhawow! Nidaamka caafimaadka iyo shaybaarka ee Tibeb Bini AI waa diyaar.",
        "normal_txt": "Caadi (Normal)",
        "abn_txt": "⚠️ Digniin Degdeg ah (Abnormal)",
        "rem_hdr": "💊 Xasuusiyaha Daawada iyo Ballanta Bukaanka",
        "med": "Magaca Daawada",
        "dose": "Qaabka Qaadashada",
        "appt": "Ballanta Xigta",
        "btn_rem": "+ Samee Xasuusin AI",
        "missed_btn": "⚠️ Waa Dhaafay (Doctor Alert)"
    },
    "aa": {
        "label": "Qafar af (Afar)",
        "dir": "ltr",
        "title": "Tibeb BiniAI — 7 Afih AI Hospitaal, Daktooritte kee Laaboraatoorii",
        "rem_title": "Tibeb BiniAI — 7 Afih AI Daawah kee Ballamah Kassiise",
        "back": "← Naharsi Guba fan Gac",
        "lab_hdr": "🔬 AI-lluk Fokkaaqsimta Laaboraatoorii kee Biyaakiteyna",
        "mrn": "Biyaakiteynah Loowo (MRN)",
        "pname": "Biyaakiteynah Migaq",
        "result": "Fokkaaqo Xalu / Astooti",
        "ref": "Madqah Caddi (Ref)",
        "btn_lab": "+ AI-lluk Fokkaaq & Uktub",
        "listen": "🔊 Oobbi",
        "greet": "Maacisse! Tibeb Bini AI malcina afih caafimaad kee laaboraatoorii gexsit bicah yan.",
        "normal_txt": "Madqah Caddi (Normal)",
        "abn_txt": "⚠️ Sissik Fayyaale (Abnormal)",
        "rem_hdr": "💊 Biyaakiteynah Daawah kee Ballamah Kassiise",
        "med": "Daawah Migaq",
        "dose": "Nakabuh Inna",
        "appt": "Ciggiila Ballama",
        "btn_rem": "+ AI Kassiise Haddos",
        "missed_btn": "⚠️ Taturte (Doctor Alert)"
    },
    "ti": {
        "label": "ትግርኛ (Tigrinya)",
        "dir": "ltr",
        "title": "ጥበብ BiniAI — ብ7 ቋንቋታት ዝሰርሕ AI ሆስፒታል፣ ሓካይምን ላብራቶርን",
        "rem_title": "ጥበብ BiniAI — ብ7 ቋንቋታት ዝሰርሕ መዘኻኸሪ መድሓኒትን ቆጸራን",
        "back": "← ናብ ቀንዲ ዳሽቦርድ ተመለስ",
        "lab_hdr": "🔬 ብAI ዝምራሕ ምሉእ ላብራቶርን መርመራ ሕሙማትን",
        "mrn": "መለለዪ ሕሙም (MRN)",
        "pname": "ምሉእ ስም ሕሙም",
        "result": "ውጽኢት መርመራ / ምልክት",
        "ref": "ንቡር መጠን (Ref)",
        "btn_lab": "+ ብAI ተንትንን መዝግብን",
        "listen": "🔊 ድምጺ ስማዕ",
        "greet": "ሰላም! ናይ ጥበብ ቢኒ AI ብሸውዓተ ቋንቋታት ዝሰርሕ ስርዓት ጥዕናን ላብራቶርን ድሉው እዩ።",
        "normal_txt": "ንቡር (Normal)",
        "abn_txt": "⚠️ ህጹጽ ቆላሕታ ዘድልዮ (Abnormal)",
        "rem_hdr": "💊 መዘኻኸሪ መድሓኒትን ቆጸራ ሕሙምን",
        "med": "ስም መድሓኒት",
        "dose": "ኣወሳስዳ (ንኣብነት፡ ንግሆን ምሸትን)",
        "appt": "ዝቕጽል ቆጸራ",
        "btn_rem": "+ AI መዘኻኸሪ ፍጠር",
        "missed_btn": "⚠️ ደንጒዩ (Doctor Alert)"
    },
    "ar": {
        "label": "العربية (Arabic)",
        "dir": "rtl",
        "title": "طبيب BiniAI — مستشفى الذكاء الاصطناعي بـ 7 لغات والمختبر",
        "rem_title": "طبيب BiniAI — تذكير الأدوية والمواعيد الذكي بـ 7 لغات",
        "back": "العودة إلى لوحة التحكم ←",
        "lab_hdr": "🔬 المختبر الشامل والتشخيص بالذكاء الاصطناعي",
        "mrn": "رقم المريض (MRN)",
        "pname": "الاسم الكامل للمريض",
        "result": "نتيجة الفحص / الأعراض",
        "ref": "المعدل الطبيعي",
        "btn_lab": "+ تحليل بالذكاء الاصطناعي وحفظ",
        "listen": "🔊 استماع",
        "greet": "مرحباً بكم في نظام طبيب بيني للذكاء الاصطناعي الطبي والمختبري بسبع لغات.",
        "normal_txt": "طبيعي (Normal)",
        "abn_txt": "⚠️ يتطلب عناية عاجلة (Abnormal)",
        "rem_hdr": "💊 تذكير المريض بالأدوية والمواعيد",
        "med": "اسم الدواء",
        "dose": "الجرعة ومواعيدها",
        "appt": "الموعد القادم",
        "btn_rem": "+ إنشاء تذكير ذكي",
        "missed_btn": "⚠️ تم تفويت الجرعة (تنبيه الطبيب)"
    }
}

SPECIALTIES = [
    ("1. Emergency & ICU", "12 Specialists", "AI Vital Signs Early Warning & Triage"),
    ("2. Internal Medicine", "18 Specialists", "AI Chronic Disease & Sepsis Risk Scoring"),
    ("3. Surgery & Orthopedics", "14 Specialists", "AI Pre-Op Risk & Post-Op Recovery"),
    ("4. OB/GYN & Pediatrics", "16 Specialists", "AI Maternal Fetal & Neonatal Monitoring"),
    ("5. Radiology & Imaging", "9 Specialists", "AI X-Ray, CT & Ultrasound Anomaly Flag"),
    ("6. Pathology & Lab", "11 Specialists", "AI Auto-Flagging Critical Lab Values"),
    ("7. Anesthesiology", "8 Specialists", "AI Intra-Op Hemodynamic Prediction"),
    ("8. Ophthalmology, ENT & Derm", "10 Specialists", "AI Retinal & Skin Lesion Screening"),
    ("9. Neurology & Psychiatry", "7 Specialists", "AI Stroke Alert & Mental Health Triage"),
    ("10. General Practitioners (GP)", "22 Doctors", "AI Multilingual Symptom Checker")
]

LAB_TESTS = [
    "Hematology: CBC (Complete Blood Count)",
    "Hematology: ESR & Coagulation (PT/INR)",
    "Clinical Chemistry: Fasting Blood Sugar (FBS) & HbA1c",
    "Clinical Chemistry: Liver Function Test (LFT)",
    "Clinical Chemistry: Renal Function Test (RFT)",
    "Clinical Chemistry: Lipid Profile & Electrolytes",
    "Serology: HIV, HBsAg, HCV, Widal & H. Pylori",
    "Microbiology: Malaria Film, Blood/Urine Culture & GeneXpert TB",
    "Hormones: Thyroid (TSH, T3, T4) & Fertility Panel",
    "Urinalysis & Stool Microscopy"
]

def tune_phonetics(text, lang):
    t = str(text or "").strip()
    if lang == "om":
        t = t.replace("'", " ")
        t = re.sub(r'q', 'k', t)
        t = re.sub(r'Q', 'K', t)
        t = t.replace("q", "k").replace("Q", "K")
        t = t.replace("x", "t").replace("X", "T")
        t = re.sub(r'(?<![cC])c(?![hH])', 'ch', t)
        t = re.sub(r'(?<![cC])C(?![hH])', 'Ch', t)
        t = t.replace("dh", "d").replace("Dh", "D")
        t = t.replace("ny", "ni").replace("Ny", "Ni")
        t = t.replace("aa", "a").replace("ee", "e").replace("ii", "i").replace("oo", "o").replace("uu", "u")
    elif lang == "so":
        t = t.replace("'", " ")
        t = t.replace("x", "h").replace("X", "H")
        t = t.replace("c", "a").replace("C", "A")
        t = t.replace("q", "k").replace("Q", "K")
        t = t.replace("dh", "d").replace("Dh", "D")
        t = t.replace("aa", "a").replace("ee", "e").replace("ii", "i").replace("oo", "o").replace("uu", "u")
    elif lang == "aa":
        t = t.replace("'", " ")
        t = t.replace("q", "k").replace("Q", "K")
        t = t.replace("c", "a").replace("C", "A")
        t = t.replace("x", "d").replace("X", "D")
        t = t.replace("aa", "a").replace("ee", "e").replace("ii", "i").replace("oo", "o").replace("uu", "u")
    return re.sub(r'\s+', ' ', t).strip()

def build_lab_voice(row, lang):
    pname = row["patient_name"]
    test = row["test_name"].split(":")[-1].strip()
    res = row["result_val"]
    is_abn = "Abnormal" in str(row["ai_flag"])
    if lang == "am":
        status = "አስቸኳይ ትኩረት የሚሻ ውጤት ነው" if is_abn else "ውጤቱ መደበኛ ነው"
        return f"ታካሚ {pname}፣ የምርመራ አይነት {test}፣ ውጤት {res}፣ {status}።"
    elif lang == "ti":
        status = "ህጹጽ ቆላሕታ ዘድልዮ ውጽኢት እዩ" if is_abn else "ውጽኢቱ ንቡር እዩ"
        return f"ሕሙም {pname}፣ ዓይነት መርመራ {test}፣ ውጽኢት {res}፣ {status}።"
    elif lang == "om":
        status = "xiyyeeffannoo ariifachisaa barbaada" if is_abn else "bu'aan isaa idilee dha"
        return f"Dhukkubsataa {pname}, qorannoo {test}, bu'aan {res}, {status}."
    elif lang == "so":
        status = "waxay u baahan tahay daryeel degdeg ah" if is_abn else "natiijadu waa caadi"
        return f"Bukaanka {pname}, baaritaanka {test}, natiijada {res}, {status}."
    elif lang == "aa":
        status = "sissik fayyaale faxximta" if is_abn else "xalu madqah caddi kinni"
        return f"Biyaakiteyna {pname}, fokkaaqo {test}, xalu {res}, {status}."
    elif lang == "ar":
        status = "النتيجة تتطلب عناية طبية عاجلة" if is_abn else "النتيجة طبيعية"
        return f"المريض {pname}، فحص {test}، النتيجة {res}، {status}."
    else:
        status = "critical abnormal result requiring immediate clinical attention" if is_abn else "result is within normal range"
        return f"Patient {pname}, test {test}, result {res}, {status}."

def build_rem_voice(row, lang):
    pname = row["patient_name"]
    med = row["med_name"]
    dose = row["dosage"]
    appt = row["next_appt"]
    missed = "Missed" in str(row["status"])
    if lang == "am":
        alert = "ማሳሰቢያ፡ መድኃኒቱ ዘግይቷል፣ ለዶክተር ማንቂያ ተልኳል።" if missed else "እባክዎ መድኃኒትዎን በሰዓቱ ይውሰዱ።"
        return f"ሰላም {pname}፣ መድኃኒትዎ {med}፣ አወሳሰድ {dose}፣ ቀጣይ ቀጠሮ {appt}። {alert}"
    elif lang == "ti":
        alert = "መጠንቀቕታ፡ መድሓኒት ደንጒዩ ኣሎ።" if missed else "በጃኹም መድሓኒትኩም ብሰዓቱ ውሰዱ።"
        return f"ሰላም {pname}፣ መድሓኒትኩም {med}፣ ኣወሳስዳ {dose}፣ ዝቕጽል ቆጸራ {appt}። {alert}"
    elif lang == "om":
        alert = "Akeekkachiisa: Qorichi darbeera." if missed else "Maaloo qoricha keessan yeroon fudhadhaa."
        return f"Akkam {pname}, qorichi keessan {med}, akkaataa {dose}, beellamni {appt}. {alert}"
    elif lang == "so":
        alert = "Digniin: Daawadu way dhaaftay." if missed else "Fadlan daawadaada waqtigeeda qaado."
        return f"Nabadgelyo {pname}, daawadaadu waa {med}, qaadashada {dose}, ballanta {appt}. {alert}"
    elif lang == "aa":
        alert = "Akeekisa: Daawah taturte." if missed else "Kummaata sinni daawah wakti luk oobba."
        return f"Maacisse {pname}, daawah {med}, nakabuh inna {dose}, ballama {appt}. {alert}"
    elif lang == "ar":
        alert = "تنبيه: تم تفويت موعد الجرعة." if missed else "يرجى تناول الدواء في الوقت المحدد."
        return f"مرحباً {pname}، دواء {med}، الجرعة {dose}، الموعد القادم {appt}. {alert}"
    else:
        alert = "Alert: Medication dose missed, doctor notified." if missed else "Please take your medication on time."
        return f"Hello {pname}, medication {med}, schedule {dose}, next appointment {appt}. {alert}"

@tts_bp.route("/api/tibeb_voice", methods=["POST"])
@tts_bp.route("/api/speak", methods=["POST"])
def api_tibeb_voice():
    data = request.get_json(silent=True) or {}
    raw_text = str(data.get("text", "")).strip()
    lang = str(data.get("lang", "am")).strip().lower()
    if not raw_text:
        return jsonify({"error": "empty"}), 400

    tuned_text = tune_phonetics(raw_text, lang)
    gtts_map = {
        "am": ["am"],
        "ti": ["am"],
        "ar": ["ar"],
        "en": ["en"],
        "so": ["so", "sw"],
        "om": ["sw", "so"],
        "aa": ["sw", "so"]
    }
    candidates = gtts_map.get(lang, ["en"])

    for code in candidates:
        try:
            buf = io.BytesIO()
            tts = gTTS(text=tuned_text[:280], lang=code, slow=False)
            tts.write_to_fp(buf)
            buf.seek(0)
            if buf.getbuffer().nbytes > 200:
                return send_file(buf, mimetype="audio/mpeg")
        except Exception:
            continue

    return jsonify({"error": "tts_unavailable"}), 503

VOICE_SCRIPT = """
<script>
let currentAudio = null;
function speakTibeb(text, lang) {
  if (!text) return;
  const bar = document.getElementById('voiceStatusBar');
  if (bar) {
    bar.style.display = 'block';
    bar.innerText = '🔊 Speaking (' + lang.toUpperCase() + '): ' + text;
  }
  if (currentAudio) {
    currentAudio.pause();
    currentAudio = null;
  }
  fetch('/api/tibeb_voice', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({text: text, lang: lang})
  })
  .then(res => {
    if (!res.ok) throw new Error('Server TTS fallback');
    return res.blob();
  })
  .then(blob => {
    if (blob.size < 200) throw new Error('Empty audio');
    const url = URL.createObjectURL(blob);
    currentAudio = new Audio(url);
    currentAudio.play().catch(() => {});
  })
  .catch(() => {
    if ('speechSynthesis' in window) {
      window.speechSynthesis.cancel();
      const u = new SpeechSynthesisUtterance(text);
      u.lang = (lang === 'ar') ? 'ar-SA' : 'en-US';
      window.speechSynthesis.speak(u);
    }
  });
}
window.addEventListener('DOMContentLoaded', () => {
  const autoMsg = document.body.getAttribute('data-autogreet');
  const autoLang = document.body.getAttribute('data-lang') || 'am';
  if (autoMsg) {
    setTimeout(() => speakTibeb(autoMsg, autoLang), 350);
  }
});
</script>
"""

LAB_HTML = """
<!DOCTYPE html>
<html lang="{{ lang }}" dir="{{ m.dir }}">
<head>
  <meta charset="UTF-8">
  <title>{{ m.title }}</title>
  <style>
    body { font-family: 'Segoe UI', Tahoma, sans-serif; background: #0b132b; color: #f8fafc; margin: 0; padding: 20px; }
    .top-bar { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; background: #1c2541; padding: 15px 20px; border-radius: 12px; margin-bottom: 20px; border: 1px solid #3a506b; gap: 10px; }
    .lang-btns a { text-decoration: none; color: #e2e8f0; background: #0b132b; padding: 8px 12px; border-radius: 8px; margin: 2px; display: inline-block; font-size: 13px; border: 1px solid #3a506b; }
    .lang-btns a.active { background: #2563eb; color: #fff; font-weight: bold; border-color: #60a5fa; }
    .card { background: #1c2541; padding: 20px; border-radius: 12px; margin-bottom: 20px; border: 1px solid #3a506b; }
    .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 12px; }
    input, select { width: 100%; padding: 10px; border-radius: 8px; border: 1px solid #475569; background: #0f172a; color: #fff; box-sizing: border-box; }
    .btn { background: #10b981; color: #fff; border: none; padding: 11px 18px; border-radius: 8px; cursor: pointer; font-weight: bold; }
    .btn-voice { background: #0284c7; color: #fff; border: none; padding: 7px 12px; border-radius: 6px; cursor: pointer; font-weight: bold; }
    table { width: 100%; border-collapse: collapse; margin-top: 15px; }
    th, td { padding: 12px; border-bottom: 1px solid #334155; text-align: start; font-size: 14px; }
    th { background: #0f172a; color: #38bdf8; }
    .badge-ok { background: #065f46; color: #a7f3d0; padding: 4px 10px; border-radius: 20px; font-size: 12px; }
    .badge-abn { background: #991b1b; color: #fecaca; padding: 4px 10px; border-radius: 20px; font-size: 12px; font-weight: bold; }
    #voiceStatusBar { display:none; position:fixed; bottom:15px; right:15px; background:#1d4ed8; color:#fff; padding:12px 18px; border-radius:10px; box-shadow:0 4px 15px rgba(0,0,0,0.4); z-index:9999; max-width:420px; font-size:13px; }
  </style>
</head>
<body data-lang="{{ lang }}" data-autogreet="{{ autogreet }}">
  <div class="top-bar">
    <div>
      <h2 style="margin:0; color:#38bdf8;">{{ m.title }}</h2>
      <a href="/dashboard" style="color:#94a3b8; text-decoration:none; font-size:13px;">{{ m.back }}</a>
    </div>
    <div class="lang-btns">
      {% for code, info in all_langs.items() %}
        <a href="/ai_hospital?lang={{ code }}&greet=1" class="{{ 'active' if lang == code else '' }}">{{ info.label }}</a>
      {% endfor %}
    </div>
  </div>

  <div class="card">
    <h3 style="margin-top:0; color:#38bdf8;">{{ m.lab_hdr }}</h3>
    <form method="POST" action="/ai_hospital?lang={{ lang }}">
      <div class="grid">
        <input type="text" name="mrn" placeholder="{{ m.mrn }}" required>
        <input type="text" name="patient_name" placeholder="{{ m.pname }}" required>
        <select name="specialty">
          {% for sp, st, rl in specialties %}
            <option value="{{ sp }}">{{ sp }}</option>
          {% endfor %}
        </select>
        <select name="test_name">
          {% for lt in lab_tests %}
            <option value="{{ lt }}">{{ lt }}</option>
          {% endfor %}
        </select>
        <input type="text" name="result_val" placeholder="{{ m.result }}" required>
        <input type="text" name="ref_range" value="70 - 110 mg/dL" placeholder="{{ m.ref }}">
      </div>
      <div style="margin-top:12px;">
        <button type="submit" class="btn">{{ m.btn_lab }}</button>
      </div>
    </form>

    <table>
      <thead>
        <tr>
          <th>MRN</th>
          <th>{{ m.pname }}</th>
          <th>Test / Specialty</th>
          <th>{{ m.result }}</th>
          <th>AI Status</th>
          <th>Voice ({{ lang.upper() }})</th>
        </tr>
      </thead>
      <tbody>
        {% for r in rows %}
        <tr>
          <td><strong>{{ r.mrn }}</strong></td>
          <td>{{ r.patient_name }}</td>
          <td>{{ r.test_name }}<br><small style="color:#94a3b8;">{{ r.specialty }}</small></td>
          <td>{{ r.result_val }} <small style="color:#94a3b8;">({{ r.ref_range }})</small></td>
          <td>
            {% if 'Abnormal' in r.ai_flag %}
              <span class="badge-abn">{{ m.abn_txt }}</span>
            {% else %}
              <span class="badge-ok">{{ m.normal_txt }}</span>
            {% endif %}
          </td>
          <td>
            <button type="button" class="btn-voice" data-msg="{{ r.spoken }}" data-lang="{{ lang }}" onclick="speakTibeb(this.dataset.msg, this.dataset.lang)">{{ m.listen }}</button>
          </td>
        </tr>
        {% endfor %}
      </tbody>
    </table>
  </div>

  <div class="card">
    <h3 style="margin-top:0; color:#38bdf8;">🩺 10 Global Medical Specialties Allocation</h3>
    <table>
      <thead>
        <tr><th>Specialty</th><th>Staffing</th><th>AI Clinical Role</th></tr>
      </thead>
      <tbody>
        {% for sp, st, rl in specialties %}
        <tr><td><strong>{{ sp }}</strong></td><td>{{ st }}</td><td>{{ rl }}</td></tr>
        {% endfor %}
      </tbody>
    </table>
  </div>

  <div id="voiceStatusBar"></div>
  """ + VOICE_SCRIPT + """
</body>
</html>
"""

REM_HTML = """
<!DOCTYPE html>
<html lang="{{ lang }}" dir="{{ m.dir }}">
<head>
  <meta charset="UTF-8">
  <title>{{ m.rem_title }}</title>
  <style>
    body { font-family: 'Segoe UI', Tahoma, sans-serif; background: #0b132b; color: #f8fafc; margin: 0; padding: 20px; }
    .top-bar { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; background: #1c2541; padding: 15px 20px; border-radius: 12px; margin-bottom: 20px; border: 1px solid #3a506b; gap: 10px; }
    .lang-btns a { text-decoration: none; color: #e2e8f0; background: #0b132b; padding: 8px 12px; border-radius: 8px; margin: 2px; display: inline-block; font-size: 13px; border: 1px solid #3a506b; }
    .lang-btns a.active { background: #10b981; color: #fff; font-weight: bold; }
    .card { background: #1c2541; padding: 20px; border-radius: 12px; margin-bottom: 20px; border: 1px solid #3a506b; }
    .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 12px; }
    input { width: 100%; padding: 10px; border-radius: 8px; border: 1px solid #475569; background: #0f172a; color: #fff; box-sizing: border-box; }
    .btn { background: #10b981; color: #fff; border: none; padding: 11px 18px; border-radius: 8px; cursor: pointer; font-weight: bold; }
    .btn-voice { background: #0284c7; color: #fff; border: none; padding: 7px 12px; border-radius: 6px; cursor: pointer; font-weight: bold; }
    .btn-miss { background: #dc2626; color: #fff; text-decoration: none; padding: 6px 10px; border-radius: 6px; font-size: 12px; font-weight: bold; }
    table { width: 100%; border-collapse: collapse; margin-top: 15px; }
    th, td { padding: 12px; border-bottom: 1px solid #334155; text-align: start; font-size: 14px; }
    th { background: #0f172a; color: #34d399; }
    #voiceStatusBar { display:none; position:fixed; bottom:15px; right:15px; background:#047857; color:#fff; padding:12px 18px; border-radius:10px; box-shadow:0 4px 15px rgba(0,0,0,0.4); z-index:9999; max-width:420px; font-size:13px; }
  </style>
</head>
<body data-lang="{{ lang }}" data-autogreet="{{ autogreet }}">
  <div class="top-bar">
    <div>
      <h2 style="margin:0; color:#34d399;">{{ m.rem_title }}</h2>
      <a href="/dashboard" style="color:#94a3b8; text-decoration:none; font-size:13px;">{{ m.back }}</a>
    </div>
    <div class="lang-btns">
      {% for code, info in all_langs.items() %}
        <a href="/ai_reminders?lang={{ code }}&greet=1" class="{{ 'active' if lang == code else '' }}">{{ info.label }}</a>
      {% endfor %}
    </div>
  </div>

  <div class="card">
    <h3 style="margin-top:0; color:#34d399;">{{ m.rem_hdr }}</h3>
    <form method="POST" action="/ai_reminders?lang={{ lang }}">
      <div class="grid">
        <input type="text" name="mrn" placeholder="{{ m.mrn }}" required>
        <input type="text" name="patient_name" placeholder="{{ m.pname }}" required>
        <input type="text" name="phone" placeholder="Phone (+2519...)">
        <input type="text" name="med_name" placeholder="{{ m.med }}" required>
        <input type="text" name="dosage" placeholder="{{ m.dose }}" required>
        <input type="text" name="next_appt" placeholder="{{ m.appt }}" required>
      </div>
      <div style="margin-top:12px;">
        <button type="submit" class="btn">{{ m.btn_rem }}</button>
      </div>
    </form>

    <table>
      <thead>
        <tr>
          <th>MRN</th>
          <th>{{ m.pname }}</th>
          <th>{{ m.med }} & {{ m.dose }}</th>
          <th>{{ m.appt }}</th>
          <th>Status</th>
          <th>Voice ({{ lang.upper() }})</th>
        </tr>
      </thead>
      <tbody>
        {% for r in rows %}
        <tr>
          <td><strong>{{ r.mrn }}</strong></td>
          <td>{{ r.patient_name }}<br><small style="color:#94a3b8;">{{ r.phone }}</small></td>
          <td>{{ r.med_name }}<br><small style="color:#94a3b8;">{{ r.dosage }}</small></td>
          <td>{{ r.next_appt }}</td>
          <td>
            {% if 'Missed' in r.status %}
              <span style="background:#991b1b; color:#fecaca; padding:4px 8px; border-radius:6px; font-size:12px;">🚨 Doctor Alert Sent</span>
            {% else %}
              <a href="/ai_reminders/missed/{{ r.id }}?lang={{ lang }}" class="btn-miss">{{ m.missed_btn }}</a>
            {% endif %}
          </td>
          <td>
            <button type="button" class="btn-voice" data-msg="{{ r.spoken }}" data-lang="{{ lang }}" onclick="speakTibeb(this.dataset.msg, this.dataset.lang)">{{ m.listen }}</button>
          </td>
        </tr>
        {% endfor %}
      </tbody>
    </table>
  </div>

  <div id="voiceStatusBar"></div>
  """ + VOICE_SCRIPT + """
</body>
</html>
"""

@tibeb_ai_bp.route("/ai_hospital", methods=["GET", "POST"])
def ai_hospital():
    if "user" not in session:
        return redirect(url_for("login"))
    init_addon_tables()
    lang = request.args.get("lang", "am")
    if lang not in LANG_META:
        lang = "am"
    tenant_id = session.get("tenant_id", "default")
    conn = get_local_db()
    c = conn.cursor()
    autogreet = ""

    if request.method == "POST":
        mrn = request.form.get("mrn", "").strip()
        pname = request.form.get("patient_name", "").strip()
        spec = request.form.get("specialty", "")
        test = request.form.get("test_name", "")
        res_val = request.form.get("result_val", "").strip()
        ref = request.form.get("ref_range", "").strip()
        abn_words = ["pos", "high", "reactive", "critical", "severe", "18", "19", "20", "30", "40", "50", "+"]
        is_abn = any(w in res_val.lower() for w in abn_words)
        ai_flag = "Abnormal" if is_abn else "Normal"
        c.execute(
            "INSERT INTO ai_lab_orders (tenant_id, mrn, patient_name, specialty, test_name, result_val, ref_range, status, ai_flag, created_at) VALUES (?,?,?,?,?,?,?,?,?,?)",
            (tenant_id, mrn, pname, spec, test, res_val, ref, "Completed", ai_flag, datetime.now().strftime("%Y-%m-%d %H:%M"))
        )
        conn.commit()
        autogreet = build_lab_voice({"patient_name": pname, "test_name": test, "result_val": res_val, "ai_flag": ai_flag}, lang)
    elif request.args.get("greet") == "1":
        autogreet = LANG_META[lang]["greet"]

    c.execute("SELECT * FROM ai_lab_orders WHERE tenant_id=? ORDER BY id DESC LIMIT 30", (tenant_id,))
    raw_rows = c.fetchall()
    rows = []
    for r in raw_rows:
        d = {k: r[k] for k in r.keys()}
        d["spoken"] = build_lab_voice(d, lang)
        rows.append(d)
    conn.close()

    return render_template_string(
        LAB_HTML,
        lang=lang,
        m=LANG_META[lang],
        all_langs=LANG_META,
        specialties=SPECIALTIES,
        lab_tests=LAB_TESTS,
        rows=rows,
        autogreet=autogreet
    )

@tibeb_reminder_bp.route("/ai_reminders", methods=["GET", "POST"])
def ai_reminders():
    if "user" not in session:
        return redirect(url_for("login"))
    init_addon_tables()
    lang = request.args.get("lang", "am")
    if lang not in LANG_META:
        lang = "am"
    tenant_id = session.get("tenant_id", "default")
    conn = get_local_db()
    c = conn.cursor()
    autogreet = ""

    if request.method == "POST":
        mrn = request.form.get("mrn", "").strip()
        pname = request.form.get("patient_name", "").strip()
        phone = request.form.get("phone", "").strip()
        med = request.form.get("med_name", "").strip()
        dose = request.form.get("dosage", "").strip()
        appt = request.form.get("next_appt", "").strip()
        c.execute(
            "INSERT INTO ai_reminders (tenant_id, mrn, patient_name, phone, med_name, dosage, next_appt, lang, status, created_at) VALUES (?,?,?,?,?,?,?,?,?,?)",
            (tenant_id, mrn, pname, phone, med, dose, appt, lang, "Active", datetime.now().strftime("%Y-%m-%d %H:%M"))
        )
        conn.commit()
        autogreet = build_rem_voice({"patient_name": pname, "med_name": med, "dosage": dose, "next_appt": appt, "status": "Active"}, lang)
    elif request.args.get("greet") == "1":
        autogreet = LANG_META[lang]["greet"]

    c.execute("SELECT * FROM ai_reminders WHERE tenant_id=? ORDER BY id DESC LIMIT 30", (tenant_id,))
    raw_rows = c.fetchall()
    rows = []
    for r in raw_rows:
        d = {k: r[k] for k in r.keys()}
        d["spoken"] = build_rem_voice(d, lang)
        rows.append(d)
    conn.close()

    return render_template_string(
        REM_HTML,
        lang=lang,
        m=LANG_META[lang],
        all_langs=LANG_META,
        rows=rows,
        autogreet=autogreet
    )

@tibeb_reminder_bp.route("/ai_reminders/missed/<int:rem_id>")
def mark_missed(rem_id):
    if "user" not in session:
        return redirect(url_for("login"))
    lang = request.args.get("lang", "am")
    conn = get_local_db()
    c = conn.cursor()
    c.execute("UPDATE ai_reminders SET status='Missed - Doctor Alert' WHERE id=?", (rem_id,))
    conn.commit()
    conn.close()
    return redirect(url_for("tibeb_reminder.ai_reminders", lang=lang))
