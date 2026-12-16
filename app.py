import sqlite3
import datetime
import json
from flask import Flask, request, jsonify, render_template_string, redirect, url_for

app = Flask(__name__)
DB_NAME = "bini_ai_hospital.db"

def get_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    c = conn.cursor()
    # Table for AI Hospital Consultations / Lab Requests
    c.execute("""
        CREATE TABLE IF NOT EXISTS consultations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_name TEXT NOT NULL,
            age INTEGER,
            gender TEXT,
            language TEXT NOT NULL,
            specialist TEXT NOT NULL,
            symptoms TEXT NOT NULL,
            lab_tests TEXT,
            ai_assessment TEXT,
            created_at TEXT NOT NULL
        )
    """)
    # Table for Medication & Appointment Reminders
    c.execute("""
        CREATE TABLE IF NOT EXISTS reminders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_name TEXT NOT NULL,
            phone_or_email TEXT NOT NULL,
            reminder_type TEXT NOT NULL,
            title TEXT NOT NULL,
            dosage_or_doctor TEXT,
            schedule_date TEXT NOT NULL,
            schedule_time TEXT NOT NULL,
            language TEXT DEFAULT 'am',
            status TEXT DEFAULT 'Pending',
            created_at TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()

init_db()

# ---------------------------------------------------------------------------
# TRANSLATIONS & DATA FOR 6 LANGUAGES & 10 SPECIALISTS
# ---------------------------------------------------------------------------
TRANSLATIONS = {
    "am": {
        "name": "አማርኛ (Amharic)",
        "hospital_title": "ቢኒ AI ሆስፒታል እና ላብራቶሪ",
        "hospital_sub": "ባለ 6 ቋንቋ ዘመናዊ የAI ምርመራ እና የ10 ስፔሻሊስቶች ማዕከል",
        "nav_hospital": "🏥 AI ሆስፒታል (/ai_hospital)",
        "nav_reminders": "⏰ የመድኃኒት እና ቀጠሮ አስታዋሽ (/ai_reminders)",
        "select_lang": "ቋንቋ ይምረጡ",
        "select_spec": "ስፔሻሊስት ሐኪም ይምረጡ (10 ስፔሻሊስቶች)",
        "patient_name": "የታካሚ ሙሉ ስም",
        "age": "ዕድሜ",
        "gender": "ፆታ",
        "male": "ወንድ",
        "female": "ሴት",
        "symptoms": "የሕመም ምልክቶችን እዚህ ይጻፉ...",
        "lab_section": "የAI ላብራቶሪ ምርመራዎች (Lab Tests)",
        "analyze_btn": "በAI መርምር እና መዝግብ",
        "result_title": "የAI ሕክምና እና ላብራቶሪ ትንተና ውጤት",
        "recent_cases": "የቅርብ ጊዜ የምርመራ መዝገቦች"
    },
    "en": {
        "name": "English",
        "hospital_title": "Bini AI Hospital & Laboratory",
        "hospital_sub": "6-Language Smart AI Diagnostics & 10 Specialists Center",
        "nav_hospital": "🏥 AI Hospital (/ai_hospital)",
        "nav_reminders": "⏰ Med & Appointment Reminders (/ai_reminders)",
        "select_lang": "Select Language",
        "select_spec": "Choose Specialist (10 Specialists)",
        "patient_name": "Patient Full Name",
        "age": "Age",
        "gender": "Gender",
        "male": "Male",
        "female": "Female",
        "symptoms": "Describe symptoms in detail...",
        "lab_section": "AI Laboratory Tests",
        "analyze_btn": "Run AI Diagnosis & Save",
        "result_title": "AI Clinical & Laboratory Assessment",
        "recent_cases": "Recent Consultation Records"
    },
    "om": {
        "name": "Afaan Oromoo",
        "hospital_title": "Hospitaala fi Laaboraatoorii Bini AI",
        "hospital_sub": "Giddugala Qorannoo AI Afaan 6 fi Ispeeshaalistoota 10",
        "nav_hospital": "🏥 Hospitaala AI (/ai_hospital)",
        "nav_reminders": "⏰ Yaadachiisa Qorichaa (/ai_reminders)",
        "select_lang": "Afaan Filadhu",
        "select_spec": "Ispeeshaalistii Filadhu (10)",
        "patient_name": "Maqaa Guutuu Dhukkubsataa",
        "age": "Umurii",
        "gender": "Saala",
        "male": "Dhiira",
        "female": "Dhalaa",
        "symptoms": "Mallattoolee dhukkubaa barreessi...",
        "lab_section": "Qorannoo Laaboraatoorii AI",
        "analyze_btn": "AI'n Qoradhu & Galmeessi",
        "result_title": "Bu'aa Qorannoo AI fi Laaboraatoorii",
        "recent_cases": "Galmeewwan Qorannoo Dhiyoo"
    },
    "ti": {
        "name": "ትግርኛ (Tigrinya)",
        "hospital_title": "ቢኒ AI ሆስፒታልን ላብራቶሪን",
        "hospital_sub": "ብ6 ቋንቋታት ዝሰርሕ ዘመናዊ AI ምርመራን 10 ስፔሻሊስታትን",
        "nav_hospital": "🏥 AI ሆስፒታል (/ai_hospital)",
        "nav_reminders": "⏰ መዘኻኸሪ መድሓኒትን ቆጸራን (/ai_reminders)",
        "select_lang": "ቋንቋ ምረጹ",
        "select_spec": "ስፔሻሊስት ሓኪም ምረጹ (10)",
        "patient_name": "ምሉእ ስም ሕሙም",
        "age": "ዕድመ",
        "gender": "ጾታ",
        "male": "ተባዕታይ",
        "female": "ኣንስተይቲ",
        "symptoms": "ምልክታት ሕማም ኣብዚ ጸሓፉ...",
        "lab_section": "ናይ AI ላብራቶሪ ምርመራታት",
        "analyze_btn": "ብAI መርምርን መዝግብን",
        "result_title": "ውጽኢት ትንተና AI ሕክምናን ላብራቶሪን",
        "recent_cases": "ናይ ቀረባ እዋን መዝገባት ምርመራ"
    },
    "so": {
        "name": "Soomaali (Somali)",
        "hospital_title": "Isbitaalka & Shaybaarka Bini AI",
        "hospital_sub": "Xarunta Baaritaanka AI ee 6-da Luqadood & 10 Takhasusle",
        "nav_hospital": "🏥 Isbitaalka AI (/ai_hospital)",
        "nav_reminders": "⏰ Xasuusiyaha Daawada (/ai_reminders)",
        "select_lang": "Dooro Luqadda",
        "select_spec": "Dooro Takhasusle (10)",
        "patient_name": "Magaca Bukaanka oo Buuxa",
        "age": "Da'da",
        "gender": "Jinsiga",
        "male": "Lab",
        "female": "Dheddig",
        "symptoms": "Halkan ku qor calaamadaha xanuunka...",
        "lab_section": "Baaritaannada Shaybaarka AI",
        "analyze_btn": "Ku Baar AI & Keydi",
        "result_title": "Natiijada Baaritaanka AI & Shaybaarka",
        "recent_cases": "Diiwaannada Baaritaanka ee Ugu Dambeeyay"
    },
    "ar": {
        "name": "العربية (Arabic)",
        "hospital_title": "مستشفى ومختبر بيني للذكاء الاصطناعي",
        "hospital_sub": "مركز التشخيص الذكي بـ 6 لغات و 10 أخصائيين",
        "nav_hospital": "🏥 مستشفى AI (/ai_hospital)",
        "nav_reminders": "⏰ تذكير الأدوية والمواعيد (/ai_reminders)",
        "select_lang": "اختر اللغة",
        "select_spec": "اختر الطبيب الأخصائي (10)",
        "patient_name": "الاسم الكامل للمريض",
        "age": "العمر",
        "gender": "الجنس",
        "male": "ذكر",
        "female": "أنثى",
        "symptoms": "اكتب أعراض المرض هنا بالتفصيل...",
        "lab_section": "فحوصات المختبر الذكية",
        "analyze_btn": "تحليل وحفظ بالذكاء الاصطناعي",
        "result_title": "نتيجة التقييم الطبي والمخبري",
        "recent_cases": "سجلات الاستشارات الحديثة"
    }
}

SPECIALISTS = [
    {"id": "general", "icon": "🩺", "en": "General Practitioner", "am": "ጠቅላላ ሐኪም", "om": "Hakima Waliigalaa", "ti": "ሓፈሻዊ ሓኪም", "so": "Dhakhtarka Guud", "ar": "طبيب عام"},
    {"id": "cardio", "icon": "❤️", "en": "Cardiologist (Heart)", "am": "የልብ ስፔሻሊስት", "om": "Ispeeshaalistii Onnee", "ti": "ስፔሻሊስት ልቢ", "so": "Takhasuska Wadnaha", "ar": "أخصائي أمراض القلب"},
    {"id": "neuro", "icon": "🧠", "en": "Neurologist (Brain & Nerves)", "am": "የነርቭ እና አንጎል ስፔሻሊስት", "om": "Ispeeshaalistii Sammuu", "ti": "ስፔሻሊስት መትኒ", "so": "Takhasuska Maskaxda", "ar": "أخصائي الأعصاب والدماغ"},
    {"id": "peds", "icon": "👶", "en": "Pediatrician (Children)", "am": "የሕፃናት ስፔሻሊስት", "om": "Ispeeshaalistii Daa'immanii", "ti": "ስፔሻሊስት ህጻናት", "so": "Takhasuska Carruurta", "ar": "أخصائي طب الأطفال"},
    {"id": "obgyn", "icon": "🤰", "en": "OB/GYN (Women's Health)", "am": "የማህፀን እና ፅንስ ስፔሻሊስት", "om": "Ispeeshaalistii Dubartootaa", "ti": "ስፔሻሊስት ማህጸንን ሕርስን", "so": "Takhasuska Haweenka", "ar": "أخصائي النساء والتوليد"},
    {"id": "derma", "icon": "🧴", "en": "Dermatologist (Skin)", "am": "የቆዳ ስፔሻሊስት", "om": "Ispeeshaalistii Gogaa", "ti": "ስፔሻሊስት ቆርበት", "so": "Takhasuska Maqaarka", "ar": "أخصائي الأمراض الجلدية"},
    {"id": "ortho", "icon": "🦴", "en": "Orthopedist (Bones & Joints)", "am": "የአጥንት ስፔሻሊስት", "om": "Ispeeshaalistii Lafee", "ti": "ስፔሻሊስት ዓጽሚ", "so": "Takhasuska Lafaha", "ar": "أخصائي العظام والمفاصل"},
    {"id": "gastro", "icon": "🫁", "en": "Internal Medicine & Gastro", "am": "የውስጥ ደዌ ስፔሻሊስት", "om": "Ispeeshaalistii Keessoo", "ti": "ስፔሻሊስት ውሽጣዊ ሕማማት", "so": "Takhasuska Xubnaha Gudaha", "ar": "أخصائي الباطنية والجهاز الهضمي"},
    {"id": "ophtha", "icon": "👁️", "en": "Ophthalmologist (Eye)", "am": "የዓይን ስፔሻሊስት", "om": "Ispeeshaalistii Ijaa", "ti": "ስፔሻሊስት ዓይኒ", "so": "Takhasuska Indhaha", "ar": "أخصائي طب العيون"},
    {"id": "ent", "icon": "👂", "en": "ENT Specialist (Ear, Nose, Throat)", "am": "የጆሮ፣ አፍንጫ እና ጉሮሮ ስፔሻሊስት", "om": "Ispeeshaalistii Gurraa fi Funyaanii", "ti": "ስፔሻሊስት እዝኒ፣ ኣፍንጫን ጎሮሮን", "so": "Takhasuska Dhegaha & Sanka", "ar": "أخصائي أنف وأذن وحنجرة"}
]

LAB_TESTS = [
    "CBC (Complete Blood Count / ሙሉ የደም ምርመራ)",
    "Blood Glucose / FBS (የስኳር መጠን)",
    "Lipid Profile (የኮሌስትሮል ምርመራ)",
    "Liver Function Test / LFT (የጉበት ምርመራ)",
    "Renal Function Test / RFT (የኩላሊት ምርመራ)",
    "Urinalysis (የሽንት ምርመራ)",
    "Malaria & Typhoid Rapid Test (የወባ እና ታይፎይድ)",
    "ECG / Echocardiogram (የልብ ምት እና ራጅ)"
]

def generate_ai_clinical_response(lang, spec_id, patient_name, age, gender, symptoms, selected_labs):
    spec_obj = next((s for s in SPECIALISTS if s["id"] == spec_id), SPECIALISTS[0])
    spec_name = spec_obj.get(lang, spec_obj["en"])
    labs_str = ", ".join(selected_labs) if selected_labs else "None selected"

    if lang == "am":
        return (
            f"👤 ታካሚ: {patient_name} (ዕድሜ: {age}, ፆታ: {gender})\n"
            f"🩺 የተመረጠ ስፔሻሊስት: {spec_name}\n"
            f"🔬 የታዘዙ/የተመረጡ የላብራቶሪ ምርመራዎች: {labs_str}\n"
            f"📋 የAI ክሊኒካዊ ግምገማ: በተገለጹት ምልክቶች ('{symptoms}') መሠረት፣ "
            f"የመጀመሪያ ደረጃ የAI ትንተና በ{spec_name} ክፍል ክትትል እንዲደረግ ይመክራል። "
            f"የላብራቶሪ ውጤቶች እስኪጠናቀቁ ድረስ በቂ ውሃ መጠጣት እና እረፍት ማድረግ ይመከራል። "
            f"⚠️ ማሳሰቢያ፡ ይህ የAI ረዳት ትንተና ነው፤ ለመጨረሻ ውሳኔ ሐኪምዎን ያማክሩ።"
        )
    elif lang == "om":
        return (
            f"👤 Dhukkubsataa: {patient_name} (Umurii: {age}, Saala: {gender})\n"
            f"🩺 Ispeeshaalistii: {spec_name}\n"
            f"🔬 Qorannoo Laaboraatoorii: {labs_str}\n"
            f"📋 Xiinxala AI: Mallattoolee ibsaman ('{symptoms}') irratti hundaa'uun, "
            f"hordoffiin {spec_name} jalatti akka taasifamu ni gorfama. "
            f"⚠️ Hubachiisa: Kun gargaarsa qorannoo AI ti; murtoo dhumaa ogeessa fayyaa mari'adhaa."
        )
    elif lang == "ti":
        return (
            f"👤 ሕሙም: {patient_name} (ዕድመ: {age}, ጾታ: {gender})\n"
            f"🩺 ስፔሻሊስት: {spec_name}\n"
            f"🔬 ላብራቶሪ ምርመራታት: {labs_str}\n"
            f"📋 ትንተና AI: ብመሰረት ዝተገልጹ ምልክታት ('{symptoms}')፣ ብ{spec_name} ክትትል ክግበር ይምከር። "
            f"⚠️ መተሓሳሰቢ፡ እዚ ናይ AI ሓገዝ እዩ፤ ንናይ መወዳእታ ውሳነ ምስ ሓኪምኩም ተማኸሩ።"
        )
    elif lang == "so":
        return (
            f"👤 Bukaanka: {patient_name} (Da'da: {age}, Jinsiga: {gender})\n"
            f"🩺 Takhasusle: {spec_name}\n"
            f"🔬 Shaybaarka: {labs_str}\n"
            f"📋 Qiimeynta AI: Iyada oo lagu saleynayo calaamadaha ('{symptoms}'), waxaa lagula talinayaa la-tashiga {spec_name}. "
            f"⚠️ Fiiro gaar ah: Tani waa kaaliyaha AI; la tasho dhakhtar rasmi ah."
        )
    elif lang == "ar":
        return (
            f"👤 المريض: {patient_name} (العمر: {age}، الجنس: {gender})\n"
            f"🩺 الأخصائي: {spec_name}\n"
            f"🔬 الفحوصات المخبرية: {labs_str}\n"
            f"📋 التقييم الذكي: بناءً على الأعراض المذكورة ('{symptoms}')، يُنصح بالمتابعة مع {spec_name}. "
            f"⚠️ تنبيه: هذا تحليل مساعد بالذكاء الاصطناعي؛ يرجى مراجعة الطبيب المختص."
        )
    else:
        return (
            f"👤 Patient: {patient_name} (Age: {age}, Gender: {gender})\n"
            f"🩺 Assigned Specialist: {spec_name}\n"
            f"🔬 Requested Lab Tests: {labs_str}\n"
            f"📋 AI Clinical Assessment: Based on reported symptoms ('{symptoms}'), "
            f"initial AI triage recommends evaluation by {spec_name} alongside the selected lab panels. "
            f"Maintain hydration and rest while awaiting lab confirmation. "
            f"⚠️ Disclaimer: AI-assisted triage only; consult a licensed physician for final diagnosis."
        )

# ---------------------------------------------------------------------------
# EMBEDDED HTML TEMPLATES (ZERO EXTERNAL FILES REQUIRED)
# ---------------------------------------------------------------------------
BASE_STYLE = """
<style>
  :root {
    --primary: #0f766e;
    --primary-dark: #115e59;
    --accent: #0284c7;
    --bg: #f0fdfa;
    --card: #ffffff;
    --text: #1e293b;
    --muted: #64748b;
    --border: #cbd5e1;
  }
  * { box-sizing: border-box; font-family: 'Segoe UI', system-ui, -apple-system, sans-serif; }
  body { margin: 0; background: var(--bg); color: var(--text); line-height: 1.5; }
  header {
    background: linear-gradient(135deg, #0f766e, #0369a1);
    color: white; padding: 1.2rem 2rem;
    display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center;
    box-shadow: 0 4px 12px rgba(0,0,0,0.1);
  }
  header h1 { margin: 0; font-size: 1.5rem; }
  header p { margin: 0.2rem 0 0; font-size: 0.9rem; opacity: 0.9; }
  nav { display: flex; gap: 0.75rem; margin-top: 0.5rem; }
  nav a {
    color: white; text-decoration: none; padding: 0.5rem 1rem;
    border-radius: 8px; background: rgba(255,255,255,0.15); font-weight: 600;
    transition: 0.2s;
  }
  nav a:hover, nav a.active { background: white; color: var(--primary-dark); }
  .container { max-width: 1150px; margin: 1.5rem auto; padding: 0 1rem; }
  .grid { display: grid; grid-template-columns: 1.2fr 1fr; gap: 1.5rem; }
  @media (max-width: 850px) { .grid { grid-template-columns: 1fr; } }
  .card {
    background: var(--card); border-radius: 14px; padding: 1.5rem;
    box-shadow: 0 4px 15px rgba(15, 118, 110, 0.08); border: 1px solid #e2e8f0;
  }
  h2 { margin-top: 0; color: var(--primary-dark); font-size: 1.2rem; border-bottom: 2px solid #ccfbf1; padding-bottom: 0.5rem; }
  .lang-bar { display: flex; flex-wrap: wrap; gap: 0.4rem; margin-bottom: 1rem; }
  .lang-btn {
    padding: 0.4rem 0.75rem; border-radius: 20px; border: 1px solid var(--primary);
    background: white; color: var(--primary); text-decoration: none; font-size: 0.85rem; font-weight: 600;
  }
  .lang-btn.active { background: var(--primary); color: white; }
  label { display: block; font-weight: 600; margin: 0.75rem 0 0.3rem; font-size: 0.9rem; }
  input, select, textarea {
    width: 100%; padding: 0.65rem; border: 1px solid var(--border);
    border-radius: 8px; font-size: 0.95rem;
  }
  .row-3 { display: grid; grid-template-columns: 2fr 1fr 1fr; gap: 0.6rem; }
  .spec-grid {
    display: grid; grid-template-columns: repeat(2, 1fr); gap: 0.5rem; margin-top: 0.4rem;
  }
  .spec-option {
    display: flex; align-items: center; gap: 0.4rem; padding: 0.5rem;
    border: 1px solid var(--border); border-radius: 8px; cursor: pointer; font-size: 0.85rem;
    background: #f8fafc;
  }
  .spec-option input { width: auto; margin: 0; }
  .lab-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 0.4rem; }
  .lab-item {
    display: flex; align-items: center; gap: 0.4rem; font-size: 0.83rem;
    background: #f1f5f9; padding: 0.4rem 0.6rem; border-radius: 6px;
  }
  .lab-item input { width: auto; margin: 0; }
  button.btn-primary {
    margin-top: 1.2rem; width: 100%; padding: 0.85rem; border: none; border-radius: 10px;
    background: var(--primary); color: white; font-size: 1rem; font-weight: 700; cursor: pointer;
  }
  button.btn-primary:hover { background: var(--primary-dark); }
  .result-box {
    background: #ecfdf5; border-left: 5px solid #10b981; padding: 1rem;
    border-radius: 8px; white-space: pre-line; font-size: 0.92rem; margin-bottom: 1rem;
  }
  .record-item {
    border: 1px solid #e2e8f0; border-radius: 10px; padding: 0.85rem; margin-bottom: 0.75rem;
    background: #fafafa;
  }
  .badge {
    display: inline-block; padding: 0.2rem 0.55rem; border-radius: 999px;
    font-size: 0.75rem; font-weight: 700; background: #dbeafe; color: #1e40af;
  }
  .badge-sent { background: #dcfce7; color: #166534; }
  .badge-pending { background: #fef3c7; color: #92400e; }
  .action-btn {
    padding: 0.35rem 0.7rem; border-radius: 6px; border: none; cursor: pointer;
    font-size: 0.8rem; font-weight: 600; text-decoration: none; display: inline-block;
  }
  .btn-send { background: #0284c7; color: white; }
  .btn-del { background: #fee2e2; color: #b91c1c; }
</style>
"""

HOSPITAL_HTML = """
<!DOCTYPE html>
<html lang="{{ lang }}" dir="{{ 'rtl' if lang == 'ar' else 'ltr' }}">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{{ t.hospital_title }}</title>
  """ + BASE_STYLE + """
</head>
<body>
  <header>
    <div>
      <h1>{{ t.hospital_title }}</h1>
      <p>{{ t.hospital_sub }}</p>
    </div>
    <nav>
      <a href="/ai_hospital?lang={{ lang }}" class="active">{{ t.nav_hospital }}</a>
      <a href="/ai_reminders?lang={{ lang }}">{{ t.nav_reminders }}</a>
    </nav>
  </header>

  <div class="container">
    <div class="lang-bar">
      {% for code, info in translations.items() %}
        <a href="/ai_hospital?lang={{ code }}" class="lang-btn {{ 'active' if code == lang else '' }}">{{ info.name }}</a>
      {% endfor %}
    </div>

    <div class="grid">
      <div class="card">
        <h2>🩺 {{ t.select_spec }}</h2>
        <form method="POST" action="/ai_hospital?lang={{ lang }}">
          <div class="row-3">
            <div>
              <label>{{ t.patient_name }}</label>
              <input type="text" name="patient_name" required placeholder="Abebe Kebede">
            </div>
            <div>
              <label>{{ t.age }}</label>
              <input type="number" name="age" min="0" max="120" value="30" required>
            </div>
            <div>
              <label>{{ t.gender }}</label>
              <select name="gender">
                <option value="{{ t.male }}">{{ t.male }}</option>
                <option value="{{ t.female }}">{{ t.female }}</option>
              </select>
            </div>
          </div>

          <label>{{ t.select_spec }}</label>
          <div class="spec-grid">
            {% for sp in specialists %}
              <label class="spec-option">
                <input type="radio" name="specialist" value="{{ sp.id }}" {{ 'checked' if loop.first else '' }}>
                <span>{{ sp.icon }} {{ sp[lang] }}</span>
              </label>
            {% endfor %}
          </div>

          <label>{{ t.symptoms }}</label>
          <textarea name="symptoms" rows="3" required placeholder="{{ t.symptoms }}"></textarea>

          <label>🔬 {{ t.lab_section }}</label>
          <div class="lab-grid">
            {% for lab in lab_tests %}
              <label class="lab-item">
                <input type="checkbox" name="lab_tests" value="{{ lab }}">
                <span>{{ lab }}</span>
              </label>
            {% endfor %}
          </div>

          <button type="submit" class="btn-primary">⚡ {{ t.analyze_btn }}</button>
        </form>
      </div>

      <div class="card">
        <h2>📋 {{ t.result_title }}</h2>
        {% if latest_result %}
          <div class="result-box">{{ latest_result }}</div>
        {% endif %}

        <h2>🗂️ {{ t.recent_cases }}</h2>
        {% for row in records %}
          <div class="record-item">
            <div style="display:flex; justify-content:space-between; align-items:center;">
              <strong>{{ row.patient_name }} ({{ row.age }} / {{ row.gender }})</strong>
              <span class="badge">{{ row.language.upper() }} • {{ row.specialist }}</span>
            </div>
            <p style="margin:0.4rem 0; font-size:0.88rem;"><strong>Symptoms:</strong> {{ row.symptoms }}</p>
            {% if row.lab_tests %}
              <p style="margin:0.2rem 0; font-size:0.82rem; color:#0f766e;"><strong>Labs:</strong> {{ row.lab_tests }}</p>
            {% endif %}
            <details style="margin-top:0.4rem; font-size:0.85rem;">
              <summary style="cursor:pointer; color:#0369a1; font-weight:600;">View AI Report ({{ row.created_at }})</summary>
              <div style="margin-top:0.4rem; white-space:pre-line; background:#fff; padding:0.6rem; border-radius:6px;">{{ row.ai_assessment }}</div>
            </details>
          </div>
        {% else %}
          <p style="color:var(--muted);">No consultations recorded yet.</p>
        {% endfor %}
      </div>
    </div>
  </div>
</body>
</html>
"""

REMINDERS_HTML = """
<!DOCTYPE html>
<html lang="{{ lang }}">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Bini AI Reminders - መድኃኒት እና ቀጠሮ</title>
  """ + BASE_STYLE + """
</head>
<body>
  <header>
    <div>
      <h1>⏰ የመድኃኒት እና የቀጠሮ መልእክት አስተላላፊ (AI Reminders)</h1>
      <p>Automated Medication & Hospital Appointment Notification Center</p>
    </div>
    <nav>
      <a href="/ai_hospital?lang={{ lang }}">🏥 AI ሆስፒታል (/ai_hospital)</a>
      <a href="/ai_reminders?lang={{ lang }}" class="active">⏰ መድኃኒት እና ቀጠሮ (/ai_reminders)</a>
    </nav>
  </header>

  <div class="container">
    {% if flash_msg %}
      <div class="result-box">✅ {{ flash_msg }}</div>
    {% endif %}

    <div class="grid">
      <div class="card">
        <h2>➕ አዲስ የመድኃኒት ወይም የቀጠሮ መልእክት መዝግብ</h2>
        <form method="POST" action="/ai_reminders?lang={{ lang }}">
          <label>የታካሚ ስም (Patient Name)</label>
          <input type="text" name="patient_name" required placeholder="ለምሳሌ፦ ቢንያም አበበ">

          <label>ስልክ ቁጥር ወይም ኢሜይል (Phone / SMS / Email)</label>
          <input type="text" name="phone_or_email" required placeholder="+251 911 000000">

          <div style="display:grid; grid-template-columns:1fr 1fr; gap:0.6rem;">
            <div>
              <label>የመልእክት ዓይነት (Type)</label>
              <select name="reminder_type">
                <option value="Medication (መድኃኒት)">💊 የመድኃኒት ሰዓት (Medication)</option>
                <option value="Appointment (የሐኪም ቀጠሮ)">📅 የሐኪም ቀጠሮ (Appointment)</option>
                <option value="Lab Result (የላብራቶሪ ውጤት)">🔬 የላብራቶሪ ውጤት (Lab Follow-up)</option>
              </select>
            </div>
            <div>
              <label>የመልእክት ቋንቋ (Language)</label>
              <select name="msg_lang">
                <option value="am">አማርኛ (Amharic)</option>
                <option value="en">English</option>
                <option value="om">Afaan Oromoo</option>
                <option value="ti">ትግርኛ (Tigrinya)</option>
                <option value="so">Soomaali</option>
                <option value="ar">العربية</option>
              </select>
            </div>
          </div>

          <label>የመድኃኒቱ ስም ወይም የቀጠሮው ርዕስ (Title)</label>
          <input type="text" name="title" required placeholder="ለምሳሌ፦ Amoxicillin 500mg / የልብ ስፔሻሊስት ቀጠሮ">

          <label>መጠን / የሐኪም ስም (Dosage or Doctor Name)</label>
          <input type="text" name="dosage_or_doctor" placeholder="ለምሳሌ፦ በቀን 3 ጊዜ ከምግብ በኋላ / ዶ/ር ሳሙኤል">

          <div style="display:grid; grid-template-columns:1fr 1fr; gap:0.6rem;">
            <div>
              <label>ቀን (Date)</label>
              <input type="date" name="schedule_date" required value="{{ today }}">
            </div>
            <div>
              <label>ሰዓት (Time)</label>
              <input type="time" name="schedule_time" required value="08:00">
            </div>
          </div>

          <button type="submit" class="btn-primary">💾 መልእክቱን መዝግብ እና አዘጋጅ</button>
        </form>
      </div>

      <div class="card">
        <h2>📨 የተመዘገቡ አስታዋሾች እና መልእክት ማስተላለፊያ</h2>
        {% for rem in reminders %}
          <div class="record-item">
            <div style="display:flex; justify-content:space-between; align-items:center;">
              <strong>{{ rem.patient_name }} ({{ rem.phone_or_email }})</strong>
              <span class="badge {{ 'badge-sent' if rem.status == 'Sent' else 'badge-pending' }}">
                {{ rem.status }}
              </span>
            </div>
            <p style="margin:0.35rem 0; font-size:0.9rem;">
              <strong>{{ rem.reminder_type }}:</strong> {{ rem.title }}
              {% if rem.dosage_or_doctor %} — <em>{{ rem.dosage_or_doctor }}</em>{% endif %}
            </p>
            <p style="margin:0.2rem 0 0.6rem; font-size:0.82rem; color:var(--muted);">
              🗓️ {{ rem.schedule_date }} | ⏰ {{ rem.schedule_time }} | 🌐 {{ rem.language.upper() }}
            </p>
            <div style="display:flex; gap:0.5rem;">
              <a href="/ai_reminders/send/{{ rem.id }}?lang={{ lang }}" class="action-btn btn-send">📤 አሁኑኑ መልእክት ላክ (Send Now)</a>
              <a href="/ai_reminders/delete/{{ rem.id }}?lang={{ lang }}" class="action-btn btn-del">🗑️ ሰርዝ</a>
            </div>
          </div>
        {% else %}
          <p style="color:var(--muted);">እስካሁን የተመዘገበ የመድኃኒት ወይም የቀጠሮ አስታዋሽ የለም።</p>
        {% endfor %}
      </div>
    </div>
  </div>
</body>
</html>
"""

# ---------------------------------------------------------------------------
# ROUTES
# ---------------------------------------------------------------------------
@app.route("/")
def index():
    return redirect(url_for("ai_hospital"))

@app.route("/ai_hospital", methods=["GET", "POST"])
def ai_hospital():
    lang = request.args.get("lang", "am")
    if lang not in TRANSLATIONS:
        lang = "am"

    latest_result = None
    conn = get_db()

    if request.method == "POST":
        patient_name = request.form.get("patient_name", "").strip()
        age = request.form.get("age", 0)
        gender = request.form.get("gender", "")
        specialist = request.form.get("specialist", "general")
        symptoms = request.form.get("symptoms", "").strip()
        selected_labs = request.form.getlist("lab_tests")
        labs_joined = ", ".join(selected_labs)

        ai_report = generate_ai_clinical_response(
            lang, specialist, patient_name, age, gender, symptoms, selected_labs
        )
        latest_result = ai_report

        conn.execute(
            """
            INSERT INTO consultations (patient_name, age, gender, language, specialist, symptoms, lab_tests, ai_assessment, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                patient_name,
                age,
                gender,
                lang,
                specialist,
                symptoms,
                labs_joined,
                ai_report,
                datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
            ),
        )
        conn.commit()

    records = conn.execute("SELECT * FROM consultations ORDER BY id DESC LIMIT 15").fetchall()
    conn.close()

    return render_template_string(
        HOSPITAL_HTML,
        lang=lang,
        t=TRANSLATIONS[lang],
        translations=TRANSLATIONS,
        specialists=SPECIALISTS,
        lab_tests=LAB_TESTS,
        latest_result=latest_result,
        records=records,
    )

@app.route("/ai_reminders", methods=["GET", "POST"])
def ai_reminders():
    lang = request.args.get("lang", "am")
    flash_msg = request.args.get("msg", "")
    conn = get_db()

    if request.method == "POST":
        patient_name = request.form.get("patient_name", "").strip()
        phone_or_email = request.form.get("phone_or_email", "").strip()
        reminder_type = request.form.get("reminder_type", "Medication")
        title = request.form.get("title", "").strip()
        dosage_or_doctor = request.form.get("dosage_or_doctor", "").strip()
        schedule_date = request.form.get("schedule_date", "")
        schedule_time = request.form.get("schedule_time", "")
        msg_lang = request.form.get("msg_lang", "am")

        conn.execute(
            """
            INSERT INTO reminders (patient_name, phone_or_email, reminder_type, title, dosage_or_doctor, schedule_date, schedule_time, language, status, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'Pending', ?)
            """,
            (
                patient_name,
                phone_or_email,
                reminder_type,
                title,
                dosage_or_doctor,
                schedule_date,
                schedule_time,
                msg_lang,
                datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
            ),
        )
        conn.commit()
        flash_msg = f"ለ {patient_name} የ '{title}' አስታዋሽ በተሳካ ሁኔታ ተመዝግቧል።"

    reminders = conn.execute("SELECT * FROM reminders ORDER BY schedule_date ASC, schedule_time ASC").fetchall()
    conn.close()

    return render_template_string(
        REMINDERS_HTML,
        lang=lang,
        reminders=reminders,
        flash_msg=flash_msg,
        today=datetime.date.today().isoformat(),
    )

@app.route("/ai_reminders/send/<int:rem_id>")
def send_reminder(rem_id):
    lang = request.args.get("lang", "am")
    conn = get_db()
    rem = conn.execute("SELECT * FROM reminders WHERE id = ?", (rem_id,)).fetchone()
    msg = ""
    if rem:
        conn.execute("UPDATE reminders SET status = 'Sent' WHERE id = ?", (rem_id,))
        conn.commit()
        msg = f"መልእክቱ ለ {rem['patient_name']} ({rem['phone_or_email']}) ተልኳል! [{rem['title']} @ {rem['schedule_time']}]"
    conn.close()
    return redirect(url_for("ai_reminders", lang=lang, msg=msg))

@app.route("/ai_reminders/delete/<int:rem_id>")
def delete_reminder(rem_id):
    lang = request.args.get("lang", "am")
    conn = get_db()
    conn.execute("DELETE FROM reminders WHERE id = ?", (rem_id,))
    conn.commit()
    conn.close()
    return redirect(url_for("ai_reminders", lang=lang, msg="አስታዋሹ ተሰርዟል።"))

@app.route("/api/status")
def api_status():
    conn = get_db()
    c_count = conn.execute("SELECT COUNT(*) FROM consultations").fetchone()[0]
    r_count = conn.execute("SELECT COUNT(*) FROM reminders").fetchone()[0]
    conn.close()
    return jsonify({
        "status": "running",
        "routes": ["/ai_hospital", "/ai_reminders"],
        "languages": list(TRANSLATIONS.keys()),
        "specialists_count": len(SPECIALISTS),
        "total_consultations": c_count,
        "total_reminders": r_count
    })

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
