import os
import asyncio
import hashlib
from datetime import datetime
from flask import Blueprint, request, redirect, session, render_template_string, Response, jsonify

try:
    import edge_tts
except ImportError:
    edge_tts = None

try:
    from gtts import gTTS
except ImportError:
    gTTS = None

from app import get_db, log_action

tts_bp = Blueprint("tts_bp", __name__)
tibeb_ai_bp = Blueprint("tibeb_ai_bp", __name__)
tibeb_reminder_bp = Blueprint("tibeb_reminder_bp", __name__)

VOICE_MAP = {
    "am": "am-ET-MekdesNeural",
    "ti": "am-ET-MekdesNeural",
    "so": "so-SO-UbaxNeural",
    "om": "so-SO-UbaxNeural",
    "aa": "so-SO-UbaxNeural",
    "ar": "ar-SA-ZariyahNeural",
    "en": "en-US-AriaNeural"
}

AUDIO_CACHE_DIR = os.path.join(os.getcwd(), "tts_cache")
os.makedirs(AUDIO_CACHE_DIR, exist_ok=True)

async def _synth_edge(text, voice, out_path):
    communicate = edge_tts.Communicate(text, voice, rate="-5%")
    await communicate.save(out_path)

@tts_bp.route("/api/speak", methods=["POST"])
def api_speak():
    data = request.get_json(silent=True) or {}
    text = (data.get("text") or "").strip()
    lang = (data.get("lang") or "am").strip().lower()
    if not text:
        return jsonify({"error": "No text"}), 400

    # Clean apostrophes for smoother Cushitic TTS pronunciation
    clean_text = text.replace("'", " ").replace("’", " ")
    voice = VOICE_MAP.get(lang, "am-ET-MekdesNeural")
    cache_key = hashlib.md5(f"{lang}:{voice}:{clean_text}".encode("utf-8")).hexdigest()
    out_path = os.path.join(AUDIO_CACHE_DIR, f"{cache_key}.mp3")

    if not os.path.exists(out_path) or os.path.getsize(out_path) == 0:
        generated = False
        if edge_tts:
            try:
                asyncio.run(_synth_edge(clean_text, voice, out_path))
                if os.path.exists(out_path) and os.path.getsize(out_path) > 0:
                    generated = True
            except Exception:
                pass
            if not generated:
                for fallback_voice in ["so-SO-UbaxNeural", "sw-KE-ZuriNeural", "am-ET-MekdesNeural", "en-US-AriaNeural"]:
                    try:
                        asyncio.run(_synth_edge(clean_text, fallback_voice, out_path))
                        if os.path.exists(out_path) and os.path.getsize(out_path) > 0:
                            generated = True
                            break
                    except Exception:
                        continue
        if not generated and gTTS:
            try:
                g_lang = "sw" if lang in ("om", "so", "aa") else ("am" if lang in ("am", "ti") else ("ar" if lang == "ar" else "en"))
                tts = gTTS(text=clean_text, lang=g_lang)
                tts.save(out_path)
                if os.path.exists(out_path) and os.path.getsize(out_path) > 0:
                    generated = True
            except Exception:
                pass

    if os.path.exists(out_path) and os.path.getsize(out_path) > 0:
        with open(out_path, "rb") as f:
            audio_bytes = f.read()
        return Response(audio_bytes, mimetype="audio/mpeg")
    return jsonify({"error": "TTS unavailable"}), 503

LANG_UI = {
    "am": {
        "dir": "ltr", "name": "አማርኛ (Amharic)",
        "greet": "እንኳን ወደ ጥበብ ቢኒ ኤአይ ሆስፒታል በደህና መጡ። አማርኛ ተመርጧል።",
        "title": "ጥበብ BiniAI — ባለ 7 ቋንቋ የAI ሆስፒታል እና ላብራቶሪ",
        "back": "← ወደ ዳሽቦርድ", "h1": "🔬 የAI ላብራቶሪ እና 10 ስፔሻሊስቶች",
        "mrn": "MRN", "pname": "የታካሚ ስም", "symptoms": "ምልክቶች / ማስታወሻ",
        "res": "የምርመራ ውጤት", "ref": "መደበኛ መጠን",
        "btn": "+ በAI ተንትን እና መዝግብ", "listen": "🔊 ድምፅ ስማ",
        "normal": "✅ መደበኛ", "abnormal": "⚠️ ትኩረት የሚሻ"
    },
    "en": {
        "dir": "ltr", "name": "English",
        "greet": "Welcome to Tibeb BiniAI Hospital. English language selected.",
        "title": "Tibeb BiniAI — 7-Language AI Hospital & Lab",
        "back": "← Dashboard", "h1": "🔬 AI Lab & 10 Specialists",
        "mrn": "MRN", "pname": "Patient Name", "symptoms": "Symptoms / Notes",
        "res": "Result Value", "ref": "Ref Range",
        "btn": "+ Analyze & Save with AI", "listen": "🔊 Listen",
        "normal": "✅ Normal", "abnormal": "⚠️ Attention Needed"
    },
    "om": {
        "dir": "ltr", "name": "Afaan Oromoo",
        "greet": "Baga gara Hospitaala Tibeb BiniAI nagaan dhuftan. Afaan Oromoo filatameera.",
        "title": "Tibeb BiniAI — Hospitaala AI fi Laaboraatoorii (Afaan 7)",
        "back": "← Daashboordii", "h1": "🔬 Laaboraatoorii AI fi Ispeeshaalistoota 10",
        "mrn": "MRN", "pname": "Maqaa Dhukkubsataa", "symptoms": "Mallattoolee Dhukkubaa",
        "res": "Bu aa Qorannoo", "ref": "Sadarkaa Idilee",
        "btn": "+ AI n Xiinxali", "listen": "🔊 Dhaggeeffadhu",
        "normal": "✅ Idilee", "abnormal": "⚠️ Xiyyeeffannoo Barbaada"
    },
    "so": {
        "dir": "ltr", "name": "Af-Soomaali",
        "greet": "Ku soo dhawow Isbitaalka Tibeb BiniAI. Af-Soomaali ayaa la doortay.",
        "title": "Tibeb BiniAI — Isbitaalka AI iyo Shaybaarka (7 Luqadood)",
        "back": "← Dashboard", "h1": "🔬 Shaybaarka AI iyo 10 Takhasus",
        "mrn": "MRN", "pname": "Magaca Bukaanka", "symptoms": "Calaamadaha Xanuunka",
        "res": "Natiijada", "ref": "Heerka Caadiga",
        "btn": "+ Ku Falanqee AI", "listen": "🔊 Dhagayso",
        "normal": "✅ Caadi", "abnormal": "⚠️ Fiiro Gaar ah"
    },
    "ti": {
        "dir": "ltr", "name": "ትግርኛ (Tigrinya)",
        "greet": "እንቋዕ ናብ ሆስፒታል ጥበብ ቢኒ ኤአይ ብደሓን መጻእኩም። ትግርኛ ተመሪጹ ኣሎ።",
        "title": "ጥበብ BiniAI — ብ7 ቋንቋታት ዝሰርሕ ሆስፒታል AI",
        "back": "← ዳሽቦርድ", "h1": "🔬 ላብራቶሪ AI ከምኡውን 10 ስፔሻሊስት",
        "mrn": "MRN", "pname": "ስም ሕሙም", "symptoms": "ምልክታት ሕማም",
        "res": "ውጽኢት መርመራ", "ref": "ንቡር መጠን",
        "btn": "+ ብAI ተንትን", "listen": "🔊 ስማዕ",
        "normal": "✅ ንቡር", "abnormal": "⚠️ ቆላሕታ ዘድልዮ"
    },
    "aa": {
        "dir": "ltr", "name": "Qafar af (አፋርኛ)",
        "greet": "Tibeb BiniAI Hospitaalak nagay tamteenih. Qafar af doorimeh.",
        "title": "Tibeb BiniAI — AI Hospitaal kee Laaboraatoorii (7 Af)",
        "back": "← Daashboordi", "h1": "🔬 AI Laaboraatoorii kee 10 Experti",
        "mrn": "MRN", "pname": "Biyaakita Migaaq", "symptoms": "Biyaak Astaata",
        "res": "Fokkaaqo Xalu", "ref": "Caadi Caddo",
        "btn": "+ AI-lluk Fokkaaq", "listen": "🔊 Oobbi",
        "normal": "✅ Caadi", "abnormal": "⚠️ Fayyaale"
    },
    "ar": {
        "dir": "rtl", "name": "العربية",
        "greet": "مرحباً بكم في مستشفى طيبب بيني للذكاء الاصطناعي. تم اختيار اللغة العربية.",
        "title": "طيبب BiniAI — المستشفى والمختبر الذكي بـ 7 لغات",
        "back": "→ الرئيسية", "h1": "🔬 المختبر الذكي و 10 تخصصات طبية",
        "mrn": "MRN", "pname": "اسم المريض", "symptoms": "الأعراض والملاحظات",
        "res": "نتيجة الفحص", "ref": "المعدل الطبيعي",
        "btn": "+ تحليل بالذكاء الاصطناعي", "listen": "🔊 استماع",
        "normal": "✅ طبيعي", "abnormal": "⚠️ يتطلب عناية"
    }
}

SPECIALTIES = [
    ("1. Emergency & ICU (ድንገተኛ እና ጽኑ ህሙማን)", "8 - 12 Specialists", "AI Vital Signs Early Warning"),
    ("2. Internal Medicine (የውስጥ ደዌ)", "10 - 15 Specialists", "NCD Tracking & Drug Check"),
    ("3. General & Specialized Surgery (ቀዶ ጥገና)", "8 - 14 Surgeons", "Pre/Post-Op Risk AI"),
    ("4. OB/GYN & Pediatrics (እናቶችና ህጻናት)", "10 - 16 Specialists", "Maternal & Neonatal AI"),
    ("5. Radiology & Imaging (ራዲዮሎጂ)", "4 - 6 Radiologists", "Medical Image Anomaly AI"),
    ("6. Clinical Pathology & Lab (ላብራቶሪ)", "3 - 5 Pathologists", "Auto-Verification AI"),
    ("7. Anesthesiology (ሰመመን)", "5 - 8 Anesthesiologists", "Oxygen & ECG Monitoring"),
    ("8. Ophthalmology, ENT & Derm (ዓይን/ጆሮ/ቆዳ)", "6 - 9 Specialists", "Retinal & Skin AI"),
    ("9. Neurology & Psychiatry (ነርቭ እና አእምሮ)", "4 - 6 Specialists", "Neuro-Cognitive AI"),
    ("10. General Practitioners (ጠቅላላ ሐኪሞች)", "15 - 25 Doctors", "Symptom Checker & Queue")
]

LAB_TESTS = [
    "Hematology: CBC (Complete Blood Count)", "Hematology: ESR / PT / INR",
    "Chemistry: LFT (ALT, AST, Bilirubin)", "Chemistry: RFT (Creatinine, Urea)",
    "Chemistry: FBS / RBS / HbA1c", "Chemistry: Lipid Profile / Troponin",
    "Hormones: Thyroid (TSH, Free T3/T4)", "Microbiology: Blood/Urine Culture & GeneXpert TB",
    "Serology: HIV / HBsAg / HCV / Widal / H. Pylori", "Parasitology: Blood Film (Malaria) & Urinalysis"
]

def build_spoken_lab(lang, pname, test, res, flag, symptoms=""):
    is_abn = (flag == "Abnormal")
    sym_part = f" {symptoms}." if symptoms else ""
    if lang == "om":
        st = "sadarkaa idilee ol waan ta eef xiyyeeffannoo cimaa barbaada" if is_abn else "bu aan qorannoo idilee fi nagaa dha"
        return f"Dhukkubsataa {pname}. Qorannoon {test} bu aan isaa {res} dha. Kun {st}.{sym_part}"
    if lang == "so":
        st = "natiijadu waa mid aan caadi ahayn oo u baahan fiiro gaar ah" if is_abn else "natiijadu waa caadi"
        return f"Bukaanka {pname}. Baaritaanka {test} natiijadiisu waa {res}. {st}.{sym_part}"
    if lang == "ti":
        st = "ውጽኢቱ ካብ ንቡር ወጻኢ ስለዝኾነ ቆላሕታ የድልዮ" if is_abn else "ውጽኢቱ ንቡር እዩ"
        return f"ሕሙም {pname}። መርመራ {test} ውጽኢቱ {res} እዩ። {st}።{sym_part}"
    if lang == "aa":
        st = "fokkaaqo xalu fayyaale" if is_abn else "fokkaaqo xalu caadi"
        return f"Biyaakita {pname}. Fokkaaqo {test} xalu {res}. {st}.{sym_part}"
    if lang == "ar":
        st = "النتيجة غير طبيعية وتتطلب عناية طبية" if is_abn else "النتيجة طبيعية"
        return f"المريض {pname}. فحص {test} النتيجة {res}. {st}.{sym_part}"
    if lang == "en":
        st = "The result is abnormal and requires clinical attention" if is_abn else "The result is within normal limits"
        return f"Patient {pname}. Test {test}, result is {res}. {st}.{sym_part}"
    st = "ውጤቱ ከመደበኛ በላይ ስለሆነ የሐኪም ትኩረት ያስፈልገዋል" if is_abn else "ውጤቱ መደበኛ ነው"
    return f"ታካሚ {pname}። የምርመራ አይነት {test}፣ ውጤቱ {res} ነው። {st}።{sym_part}"

def ensure_addon_tables(db):
    db.execute("""
        CREATE TABLE IF NOT EXISTS ai_lab_orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tenant_id INTEGER DEFAULT 1,
            mrn TEXT, patient_name TEXT, specialty TEXT,
            lab_category TEXT, test_name TEXT, result_val TEXT,
            ref_range TEXT, ai_flag TEXT, created_at TEXT
        )
    """)
    db.execute("""
        CREATE TABLE IF NOT EXISTS ai_med_reminders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tenant_id INTEGER DEFAULT 1,
            mrn TEXT, patient_name TEXT, phone TEXT, doctor_name TEXT,
            med_name TEXT, schedule TEXT, duration_days INTEGER DEFAULT 7,
            patient_msg TEXT, doctor_msg TEXT, status TEXT DEFAULT 'Active',
            created_at TEXT
        )
    """)
    db.execute("""
        CREATE TABLE IF NOT EXISTS ai_appointments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tenant_id INTEGER DEFAULT 1,
            mrn TEXT, patient_name TEXT, phone TEXT, doctor_name TEXT,
            department TEXT, appt_date TEXT, appt_time TEXT,
            patient_msg TEXT, doctor_msg TEXT, status TEXT DEFAULT 'Scheduled',
            created_at TEXT
        )
    """)
    db.commit()

SPEAKER_SCRIPT = """
<div id="ttsStatus" style="position:fixed;bottom:16px;right:16px;background:#0284c7;color:#fff;padding:10px 16px;border-radius:8px;font-size:13px;font-weight:bold;display:none;z-index:9999;box-shadow:0 4px 12px rgba(0,0,0,0.4);">🔊 Speaking...</div>
<audio id="tibebAudio" style="display:none;"></audio>
<script>
const CURRENT_LANG = "{{ lang }}";
const AUTO_SPEAK_TEXT = {{ auto_speak_text | tojson }};

async function speakText(text, lang) {
    if (!text) return;
    lang = lang || CURRENT_LANG || 'am';
    const status = document.getElementById('ttsStatus');
    const audioEl = document.getElementById('tibebAudio');
    if (status) {
        status.style.display = 'block';
        status.innerText = '🔊 ድምፅ በማንበብ ላይ (' + lang.toUpperCase() + ')...';
    }
    try {
        const res = await fetch('/api/speak', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({text: text, lang: lang})
        });
        if (res.ok) {
            const blob = await res.blob();
            if (blob.size > 100) {
                const url = URL.createObjectURL(blob);
                audioEl.src = url;
                audioEl.onended = () => { if (status) status.style.display = 'none'; };
                await audioEl.play();
                return;
            }
        }
    } catch (e) {}

    if ('speechSynthesis' in window) {
        window.speechSynthesis.cancel();
        const u = new SpeechSynthesisUtterance(text);
        u.lang = (lang === 'ar') ? 'ar-SA' : (lang === 'am' || lang === 'ti') ? 'am-ET' : 'en-US';
        u.onend = () => { if (status) status.style.display = 'none'; };
        window.speechSynthesis.speak(u);
    } else if (status) {
        status.style.display = 'none';
    }
}

window.addEventListener('DOMContentLoaded', () => {
    if (AUTO_SPEAK_TEXT) {
        setTimeout(() => speakText(AUTO_SPEAK_TEXT, CURRENT_LANG), 400);
    }
});
</script>
"""

AI_HOSPITAL_HTML = """
<!DOCTYPE html>
<html lang="{{ lang }}" dir="{{ t['dir'] }}">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{ t['title'] }}</title>
    <style>
        body { font-family: 'Segoe UI', sans-serif; background: #0b1120; color: #f8fafc; margin: 0; }
        header { background: #1e293b; padding: 14px 20px; display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; border-bottom: 1px solid #334155; gap: 8px; }
        header h1 { margin: 0; font-size: 16px; color: #38bdf8; }
        .langs a { color: #e2e8f0; text-decoration: none; padding: 6px 10px; border-radius: 6px; background: #0f172a; border: 1px solid #334155; font-size: 12px; margin: 2px; display: inline-block; }
        .langs a.active { background: #0284c7; color: #fff; font-weight: bold; border-color: #38bdf8; }
        .container { max-width: 1200px; margin: 20px auto; padding: 0 16px; }
        .panel { background: #1e293b; padding: 18px; border-radius: 12px; border: 1px solid #334155; margin-bottom: 20px; }
        form { display: grid; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr)); gap: 10px; margin-bottom: 15px; }
        input, select { padding: 10px; border-radius: 6px; border: 1px solid #475569; background: #0f172a; color: #fff; width: 100%; box-sizing: border-box; }
        button { padding: 10px 14px; background: #16a34a; color: #fff; border: none; border-radius: 6px; cursor: pointer; font-weight: bold; }
        .btn-voice { background: #0284c7; padding: 6px 10px; font-size: 12px; }
        table { width: 100%; border-collapse: collapse; font-size: 13px; }
        th, td { padding: 9px; text-align: start; border-bottom: 1px solid #334155; }
        th { color: #94a3b8; background: #0f172a; }
    </style>
</head>
<body>
    <header>
        <h1>{{ t['title'] }}</h1>
        <div class="langs">
            {% for code, info in all_langs.items() %}
            <a href="/ai_hospital?lang={{ code }}&greet=1" class="{{ 'active' if lang == code else '' }}">{{ info['name'] }}</a>
            {% endfor %}
        </div>
        <a href="/dashboard" style="background:#475569;color:#fff;padding:7px 12px;border-radius:6px;text-decoration:none;font-size:12px;">{{ t['back'] }}</a>
    </header>
    <div class="container">
        <div class="panel">
            <h2 style="margin-top:0;color:#38bdf8;font-size:16px;">{{ t['h1'] }}</h2>
            <form method="POST" action="/add_ai_lab">
                <input type="text" name="mrn" placeholder="{{ t['mrn'] }} (P-101)" required>
                <input type="text" name="patient_name" placeholder="{{ t['pname'] }}" required>
                <select name="specialty">{% for s in specialties %}<option value="{{ s[0] }}">{{ s[0] }}</option>{% endfor %}</select>
                <select name="test_name">{% for tst in lab_tests %}<option value="{{ tst }}">{{ tst }}</option>{% endfor %}</select>
                <input type="text" name="result_val" placeholder="{{ t['res'] }}" required>
                <input type="text" name="ref_range" placeholder="{{ t['ref'] }}" required>
                <input type="text" name="symptoms" placeholder="{{ t['symptoms'] }}">
                <button type="submit">{{ t['btn'] }}</button>
            </form>
            <table>
                <tr><th>MRN</th><th>{{ t['pname'] }}</th><th>Test</th><th>{{ t['res'] }}</th><th>AI Status</th><th>Voice ({{ lang.upper() }})</th></tr>
                {% for r in records %}
                <tr>
                    <td>{{ r['mrn'] }}</td>
                    <td>{{ r['patient_name'] }}</td>
                    <td>{{ r['test_name'] }}</td>
                    <td>{{ r['result_val'] }}</td>
                    <td style="color:{{ '#f87171' if r['ai_flag'] == 'Abnormal' else '#4ade80' }};font-weight:bold;">
                        {{ t['abnormal'] if r['ai_flag'] == 'Abnormal' else t['normal'] }}
                    </td>
                    <td>
                        <button type="button" class="btn-voice" data-msg="{{ r['spoken_msg'] }}" onclick="speakText(this.dataset.msg, '{{ lang }}')">{{ t['listen'] }}</button>
                    </td>
                </tr>
                {% endfor %}
            </table>
        </div>
        <div class="panel">
            <h2 style="margin-top:0;color:#38bdf8;font-size:16px;">10 International Medical Specialties</h2>
            <table>
                <tr><th>Specialty</th><th>Staffing</th><th>AI Clinical Role</th></tr>
                {% for s in specialties %}
                <tr><td><strong>{{ s[0] }}</strong></td><td style="color:#4ade80;">{{ s[1] }}</td><td>{{ s[2] }}</td></tr>
                {% endfor %}
            </table>
        </div>
    </div>
    """ + SPEAKER_SCRIPT + """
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

    auto_speak = session.pop("auto_speak", None)
    if not auto_speak and request.args.get("greet") == "1":
        auto_speak = LANG_UI[lang]["greet"]

    db = get_db()
    ensure_addon_tables(db)
    rows = db.execute("SELECT * FROM ai_lab_orders WHERE tenant_id = ? ORDER BY id DESC LIMIT 25", (tenant_id,)).fetchall()
    db.close()

    records = []
    for r in rows:
        item = {k: r[k] for k in r.keys()}
        item["spoken_msg"] = build_spoken_lab(lang, item["patient_name"], item["test_name"], item["result_val"], item["ai_flag"], item.get("lab_category", ""))
        records.append(item)

    return render_template_string(
        AI_HOSPITAL_HTML,
        t=LANG_UI[lang],
        lang=lang,
        all_langs=LANG_UI,
        specialties=SPECIALTIES,
        lab_tests=LAB_TESTS,
        records=records,
        auto_speak_text=auto_speak
    )

@tibeb_ai_bp.route("/add_ai_lab", methods=["POST"])
def add_ai_lab():
    if "user" not in session:
        return redirect("/")
    tenant_id = session.get("tenant_id", 1)
    lang = session.get("lang", "am")
    pname = request.form.get("patient_name", "").strip()
    test_name = request.form.get("test_name", "").strip()
    res = request.form.get("result_val", "").strip()
    symptoms = request.form.get("symptoms", "").strip()
    flag = "Abnormal" if any(k in res.lower() for k in ["positive", "reactive", "high", "critical"]) else "Normal"

    db = get_db()
    ensure_addon_tables(db)
    db.execute(
        "INSERT INTO ai_lab_orders (tenant_id, mrn, patient_name, specialty, lab_category, test_name, result_val, ref_range, ai_flag, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (tenant_id, request.form.get("mrn"), pname, request.form.get("specialty"), symptoms, test_name, res, request.form.get("ref_range"), flag, datetime.now().strftime("%Y-%m-%d %H:%M"))
    )
    db.commit()
    db.close()

    session["auto_speak"] = build_spoken_lab(lang, pname, test_name, res, flag, symptoms)
    log_action(session["user"], f"AI Lab: {test_name} ({flag})", tenant_id)
    return redirect("/ai_hospital")

def gen_msgs(lang, pname, dname, med, sched, adate="", atime="", is_appt=False):
    if not is_appt:
        m = {
            "am": (f"ጤና ይስጥልኝ {pname}፣ መድኃኒትዎን {med} በ{sched} መውሰድዎን አይርሱ።", f"ዶ/ር {dname}፦ ለታካሚ {pname} የታዘዘው {med} ክትትል ተጀምሯል።"),
            "om": (f"Akkam {pname}, qoricha keessan {med} sa aatii {sched} fudhachuu hin dagatinaa.", f"Dr. {dname}: Hordoffiin qoricha {med} dhukkubsataa {pname} jalqabameera."),
            "so": (f"Salaan {pname}, ha illoobin inaad qaadato daawadaada {med} waqtiga {sched}.", f"Dr. {dname}: Dabagalka daawada {med} ee bukaanka {pname} waa la bilaabay."),
            "ti": (f"ሰላም {pname}፣ መድሓኒትኩም {med} ብ{sched} ምውሳድ ኣይትረስዑ።", f"ዶ/ር {dname}፦ ንሕሙም {pname} ዝተኣዘዘ {med} ክትትል ተጀሚሩ ኣሎ።"),
            "aa": (f"Nagay {pname}, ku dawaa {med} {sched} takkem ma hawween.", f"Dr. {dname}: Biyaakita {pname} dawaa {med} kataysi qimbimeh."),
            "ar": (f"مرحباً {pname}، يرجى تذكر تناول دوائك {med} في {sched}.", f"د. {dname}: تم تفعيل متابعة الدواء {med} للمريض {pname}."),
            "en": (f"Hello {pname}, reminder to take your medication {med} {sched}.", f"Dr. {dname}: Tracking started for {pname} ({med}).")
        }
    else:
        m = {
            "am": (f"ውድ {pname}፣ ከዶ/ር {dname} ጋር በ {adate} በ {atime} ቀጠሮ አለዎት።", f"ዶ/ር {dname}፦ ታካሚ {pname} በ {adate} በ {atime} ቀጠሮ ተይዞለታል።"),
            "om": (f"Kabajamoo {pname}, Dr. {dname} waliin gaafa {adate} sa aatii {atime} beellama qabdu.", f"Dr. {dname}: Dhukkubsataan {pname} gaafa {adate} beellama qaba."),
            "so": (f"Mudane {pname}, waxaad ballan la leedahay Dr. {dname} taariikhda {adate} saacadda {atime}.", f"Dr. {dname}: Bukaanka {pname} wuxuu ballan leeyahay {adate}."),
            "ti": (f"ዝኸበርኩም {pname}፣ ምስ ዶ/ር {dname} ዕለት {adate} ሰዓት {atime} ቆጸራ ኣለኩም።", f"ዶ/ር {dname}፦ ሕሙም {pname} ዕለት {adate} ቆጸራ ተታሒዙሉ ኣሎ።"),
            "aa": (f"Konnabah {pname}, Dr. {dname} lih {adate} {atime} ballan lito.", f"Dr. {dname}: Biyaakita {pname} {adate} ballan lih."),
            "ar": (f"عزيزي {pname}، لديك موعد طبي مع د. {dname} بتاريخ {adate} الساعة {atime}.", f"د. {dname}: تم حجز موعد للمريض {pname} بتاريخ {adate}."),
            "en": (f"Dear {pname}, you have an appointment with Dr. {dname} on {adate} at {atime}.", f"Dr. {dname}: Patient {pname} scheduled on {adate} at {atime}.")
        }
    return m.get(lang, m["am"])

REMINDER_HTML = """
<!DOCTYPE html>
<html lang="{{ lang }}" dir="{{ t['dir'] }}">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Tibeb BiniAI — Reminders</title>
    <style>
        body { font-family: 'Segoe UI', sans-serif; background: #0b1120; color: #f8fafc; margin: 0; }
        header { background: #1e293b; padding: 14px 20px; display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; border-bottom: 1px solid #334155; gap: 8px; }
        header h1 { margin: 0; font-size: 16px; color: #38bdf8; }
        .langs a { color: #e2e8f0; text-decoration: none; padding: 6px 10px; border-radius: 6px; background: #0f172a; border: 1px solid #334155; font-size: 12px; margin: 2px; display: inline-block; }
        .langs a.active { background: #0284c7; color: #fff; font-weight: bold; }
        .container { max-width: 1200px; margin: 20px auto; padding: 0 16px; }
        .panel { background: #1e293b; padding: 18px; border-radius: 12px; border: 1px solid #334155; margin-bottom: 20px; }
        form { display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 10px; margin-bottom: 15px; }
        input { padding: 10px; border-radius: 6px; border: 1px solid #475569; background: #0f172a; color: #fff; width: 100%; box-sizing: border-box; }
        button { padding: 10px 14px; background: #16a34a; color: #fff; border: none; border-radius: 6px; cursor: pointer; font-weight: bold; }
        .btn-voice { background: #0284c7; padding: 5px 9px; font-size: 11px; margin-top: 5px; }
        table { width: 100%; border-collapse: collapse; font-size: 13px; }
        th, td { padding: 9px; text-align: start; border-bottom: 1px solid #334155; }
        th { color: #94a3b8; background: #0f172a; }
    </style>
</head>
<body>
    <header>
        <h1>💊 Tibeb BiniAI — AI Reminders ({{ t['name'] }})</h1>
        <div class="langs">
            {% for code, info in all_langs.items() %}
            <a href="/ai_reminders?lang={{ code }}&greet=1" class="{{ 'active' if lang == code else '' }}">{{ info['name'] }}</a>
            {% endfor %}
        </div>
        <a href="/dashboard" style="background:#475569;color:#fff;padding:7px 12px;border-radius:6px;text-decoration:none;font-size:12px;">{{ t['back'] }}</a>
    </header>
    <div class="container">
        <div class="panel">
            <h2 style="margin-top:0;color:#38bdf8;font-size:16px;">💊 Medication Reminder</h2>
            <form method="POST" action="/add_med_reminder">
                <input type="text" name="mrn" placeholder="MRN" required>
                <input type="text" name="patient_name" placeholder="Patient Name" required>
                <input type="text" name="phone" placeholder="Phone (09...)" required>
                <input type="text" name="doctor_name" placeholder="Doctor Name" required>
                <input type="text" name="med_name" placeholder="Medication" required>
                <input type="text" name="schedule" placeholder="Schedule (8 hrs)" required>
                <button type="submit">+ Save & Speak</button>
            </form>
            <table>
                <tr><th>Patient</th><th>Medication</th><th>Patient Message ({{ lang.upper() }})</th><th>Doctor Alert</th></tr>
                {% for m in meds %}
                <tr>
                    <td><strong>{{ m['mrn'] }}</strong> - {{ m['patient_name'] }}</td>
                    <td>{{ m['med_name'] }} ({{ m['schedule'] }})</td>
                    <td>
                        <div>{{ m['patient_msg'] }}</div>
                        <button type="button" class="btn-voice" data-msg="{{ m['patient_msg'] }}" onclick="speakText(this.dataset.msg, '{{ lang }}')">{{ t['listen'] }}</button>
                    </td>
                    <td>{{ m['doctor_msg'] }}</td>
                </tr>
                {% endfor %}
            </table>
        </div>
        <div class="panel">
            <h2 style="margin-top:0;color:#38bdf8;font-size:16px;">📅 Appointment Reminder</h2>
            <form method="POST" action="/add_appt_reminder">
                <input type="text" name="mrn" placeholder="MRN" required>
                <input type="text" name="patient_name" placeholder="Patient Name" required>
                <input type="text" name="phone" placeholder="Phone" required>
                <input type="text" name="doctor_name" placeholder="Doctor Name" required>
                <input type="date" name="appt_date" required>
                <input type="time" name="appt_time" required>
                <button type="submit" style="background:#0284c7;">+ Save Appointment</button>
            </form>
            <table>
                <tr><th>Patient</th><th>Date / Time</th><th>Patient Message ({{ lang.upper() }})</th><th>Doctor Alert</th></tr>
                {% for a in appts %}
                <tr>
                    <td><strong>{{ a['mrn'] }}</strong> - {{ a['patient_name'] }}</td>
                    <td>{{ a['appt_date'] }} @ {{ a['appt_time'] }}</td>
                    <td>
                        <div>{{ a['patient_msg'] }}</div>
                        <button type="button" class="btn-voice" data-msg="{{ a['patient_msg'] }}" onclick="speakText(this.dataset.msg, '{{ lang }}')">{{ t['listen'] }}</button>
                    </td>
                    <td>{{ a['doctor_msg'] }}</td>
                </tr>
                {% endfor %}
            </table>
        </div>
    </div>
    """ + SPEAKER_SCRIPT + """
</body>
</html>
"""

@tibeb_reminder_bp.route("/ai_reminders")
def ai_reminders_page():
    if "user" not in session:
        return redirect("/")
    lang = request.args.get("lang") or session.get("lang", "am")
    if lang not in LANG_UI:
        lang = "am"
    session["lang"] = lang
    tenant_id = session.get("tenant_id", 1)

    auto_speak = session.pop("auto_speak", None)
    if not auto_speak and request.args.get("greet") == "1":
        auto_speak = LANG_UI[lang]["greet"]

    db = get_db()
    ensure_addon_tables(db)
    meds = db.execute("SELECT * FROM ai_med_reminders WHERE tenant_id = ? ORDER BY id DESC LIMIT 20", (tenant_id,)).fetchall()
    appts = db.execute("SELECT * FROM ai_appointments WHERE tenant_id = ? ORDER BY id DESC LIMIT 20", (tenant_id,)).fetchall()
    db.close()

    return render_template_string(
        REMINDER_HTML,
        t=LANG_UI[lang],
        lang=lang,
        all_langs=LANG_UI,
        meds=meds,
        appts=appts,
        auto_speak_text=auto_speak
    )

@tibeb_reminder_bp.route("/add_med_reminder", methods=["POST"])
def add_med_reminder():
    if "user" not in session:
        return redirect("/")
    tenant_id = session.get("tenant_id", 1)
    lang = session.get("lang", "am")
    pname = request.form.get("patient_name", "").strip()
    dname = request.form.get("doctor_name", "").strip()
    med = request.form.get("med_name", "").strip()
    sched = request.form.get("schedule", "").strip()
    p_msg, d_msg = gen_msgs(lang, pname, dname, med, sched, is_appt=False)

    db = get_db()
    ensure_addon_tables(db)
    db.execute(
        "INSERT INTO ai_med_reminders (tenant_id, mrn, patient_name, phone, doctor_name, med_name, schedule, duration_days, patient_msg, doctor_msg, status, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (tenant_id, request.form.get("mrn"), pname, request.form.get("phone"), dname, med, sched, 7, p_msg, d_msg, "Active", datetime.now().strftime("%Y-%m-%d %H:%M"))
    )
    db.commit()
    db.close()
    session["auto_speak"] = p_msg
    return redirect("/ai_reminders")

@tibeb_reminder_bp.route("/add_appt_reminder", methods=["POST"])
def add_appt_reminder():
    if "user" not in session:
        return redirect("/")
    tenant_id = session.get("tenant_id", 1)
    lang = session.get("lang", "am")
    pname = request.form.get("patient_name", "").strip()
    dname = request.form.get("doctor_name", "").strip()
    adate = request.form.get("appt_date", "")
    atime = request.form.get("appt_time", "")
    p_msg, d_msg = gen_msgs(lang, pname, dname, "", "", adate, atime, is_appt=True)

    db = get_db()
    ensure_addon_tables(db)
    db.execute(
        "INSERT INTO ai_appointments (tenant_id, mrn, patient_name, phone, doctor_name, department, appt_date, appt_time, patient_msg, doctor_msg, status, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (tenant_id, request.form.get("mrn"), pname, request.form.get("phone"), dname, "OPD", adate, atime, p_msg, d_msg, "Scheduled", datetime.now().strftime("%Y-%m-%d %H:%M"))
    )
    db.commit()
    db.close()
    session["auto_speak"] = p_msg
    return redirect("/ai_reminders")
