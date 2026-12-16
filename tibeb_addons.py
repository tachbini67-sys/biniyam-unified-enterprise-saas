from flask import Blueprint, request, session, redirect, render_template_string
from datetime import datetime

tibeb_ai_bp = Blueprint("tibeb_ai_bp", __name__)
tibeb_reminder_bp = Blueprint("tibeb_reminder_bp", __name__)

def init_addon_tables():
    db = get_db()
    db.execute("CREATE TABLE IF NOT EXISTS ai_lab_orders (id INTEGER PRIMARY KEY AUTOINCREMENT, tenant_id INTEGER DEFAULT 1, mrn TEXT, patient_name TEXT, specialty TEXT, lab_category TEXT, test_name TEXT, result_val TEXT, ref_range TEXT, ai_flag TEXT, created_at TEXT)")
    db.execute("CREATE TABLE IF NOT EXISTS ai_med_reminders (id INTEGER PRIMARY KEY AUTOINCREMENT, tenant_id INTEGER DEFAULT 1, mrn TEXT, patient_name TEXT, phone TEXT, doctor_name TEXT, med_name TEXT, schedule TEXT, duration_days INTEGER DEFAULT 7, patient_msg TEXT, doctor_msg TEXT, status TEXT DEFAULT 'Active', created_at TEXT)")
    db.execute("CREATE TABLE IF NOT EXISTS ai_appointments (id INTEGER PRIMARY KEY AUTOINCREMENT, tenant_id INTEGER DEFAULT 1, mrn TEXT, patient_name TEXT, phone TEXT, doctor_name TEXT, department TEXT, appt_date TEXT, appt_time TEXT, patient_msg TEXT, doctor_msg TEXT, status TEXT DEFAULT 'Scheduled', created_at TEXT)")
    db.commit()
    db.close()

init_addon_tables()

LANG_UI = {
    "am": {"dir": "ltr", "tts": "am-ET", "back": "← ወደ ዳሽቦርድ", "lab_t": "🔬 ጥበብ BiniAI — ባለ 6 ቋንቋ ላብራቶሪ እና 10 ስፔሻሊስቶች", "rem_t": "💊 ጥበብ BiniAI — የመድኃኒት እና የቀጠሮ መልእክት (በድምፅ እና በጽሑፍ)", "speak": "🔊 በድምፅ ስማ", "high": "⚠️ ከመደበኛ በላይ", "ok": "✅ መደበኛ"},
    "en": {"dir": "ltr", "tts": "en-US", "back": "← Dashboard", "lab_t": "🔬 Tibeb BiniAI — 6-Lang AI Lab & 10 Specialists", "rem_t": "💊 Tibeb BiniAI — Medication & Appointment Voice Alerts", "speak": "🔊 Listen", "high": "⚠️ Abnormal", "ok": "✅ Normal"},
    "om": {"dir": "ltr", "tts": "om-ET", "back": "← Daashboordii", "lab_t": "🔬 Tibeb BiniAI — Laaboraatoorii AI fi Ispeeshaalistoota 10", "rem_t": "💊 Tibeb BiniAI — Ergaa Qorichaa fi Beellamaa (Sagaleen)", "speak": "🔊 Dhaggeeffadhu", "high": "⚠️ Idilee Ol", "ok": "✅ Idilee"},
    "ti": {"dir": "ltr", "tts": "ti-ET", "back": "← ዳሽቦርድ", "lab_t": "🔬 ጥበብ BiniAI — ብ6 ቋንቋታት ላብራቶሪን 10 ስፔሻሊስትን", "rem_t": "💊 ጥበብ BiniAI — መዘኻኸሪ መድሓኒትን ቆጸራን (ብድምጺ)", "speak": "🔊 ብድምጺ ስማዕ", "high": "⚠️ ካብ ንቡር ወጻኢ", "ok": "✅ ንቡር"},
    "so": {"dir": "ltr", "tts": "so-SO", "back": "← Dashboard", "lab_t": "🔬 Tibeb BiniAI — Shaybaarka AI & 10 Takhasus", "rem_t": "💊 Tibeb BiniAI — Xasuusiyaha Daawada & Ballanta", "speak": "🔊 Dhageyso", "high": "⚠️ Aan Caadi Ahayn", "ok": "✅ Caadi"},
    "ar": {"dir": "rtl", "tts": "ar-SA", "back": "→ لوحة التحكم", "lab_t": "🔬 طيبب BiniAI — المختبر الذكي و 10 تخصصات طبية", "rem_t": "💊 طيبب BiniAI — تنبيهات الأدوية والمواعيد الصوتية", "speak": "🔊 استمع", "high": "⚠️ غير طبيعي", "ok": "✅ طبيعي"}
}

SPECIALTIES = [
    ("1. Emergency & ICU (ድንገተኛ እና ጽኑ ህሙማን)", "8-12 Specialists", "AI Vital Signs Early Warning"),
    ("2. Internal Medicine (የውስጥ ደዌ)", "10-15 Specialists", "NCD & Drug Interaction AI"),
    ("3. General & Specialized Surgery (ቀዶ ጥገና)", "8-14 Surgeons", "Pre/Post-Op Risk Analytics"),
    ("4. OB/GYN & Pediatrics (እናቶችና ህጻናት)", "10-16 Specialists", "Maternal & Neonatal Growth AI"),
    ("5. Radiology & Imaging (ራዲዮሎጂ)", "4-6 Radiologists", "AI Medical Image Detection"),
    ("6. Clinical Pathology & Lab (ፓቶሎጂ እና ላብራቶሪ)", "3-5 Pathologists", "AI Lab Auto-Verification"),
    ("7. Anesthesiology (ሰመመን)", "5-8 Specialists", "Intraoperative Oxygen/ECG AI"),
    ("8. Ophthalmology, ENT & Dermatology (ዓይን፣ ጆሮ፣ ቆዳ)", "6-9 Specialists", "Retinal & Skin Screening AI"),
    ("9. Neurology & Psychiatry (ነርቭ እና አእምሮ)", "4-6 Specialists", "Neuro-Cognitive Assessment AI"),
    ("10. General Practitioners - GPs (ጠቅላላ ሐኪሞች)", "15-25 Doctors", "AI Symptom & Queue Triage")
]

LAB_TESTS = [
    "Hematology: CBC (Complete Blood Count)", "Hematology: ESR & PT/INR",
    "Chemistry: LFT (ALT, AST, Bilirubin)", "Chemistry: RFT (Creatinine, Urea)",
    "Chemistry: FBS / RBS / HbA1c", "Chemistry: Lipid Profile & Troponin",
    "Hormones: Thyroid (TSH, T3, T4)", "Hormones: Beta-hCG, FSH, LH, Vit D",
    "Microbiology: Blood & Urine Culture", "Microbiology: GeneXpert (TB) & Gram Stain",
    "Serology: HIV 1/2, HBsAg, Anti-HCV", "Serology: Widal, Weil-Felix, H. Pylori, CRP",
    "Parasitology: Urinalysis, Stool, Blood Film (Malaria)", "Molecular/Bank: RT-PCR & Blood Group (ABO/Rh)"
]

VOICE_JS = '''
<script>
function speakText(text, langCode) {
    if ('speechSynthesis' in window) {
        window.speechSynthesis.cancel();
        const u = new SpeechSynthesisUtterance(text);
        u.lang = langCode;
        u.rate = 0.95;
        window.speechSynthesis.speak(u);
    } else {
        alert("Browser does not support voice synthesis.");
    }
}
</script>
'''

LAB_HTML = '''<!DOCTYPE html>
<html lang="{{ lang }}" dir="{{ t['dir'] }}">
<head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0"><title>{{ t['lab_t'] }}</title>
<style>
body{font-family:'Segoe UI',sans-serif;background:#0b1120;color:#f8fafc;margin:0}
header{background:#1e293b;padding:14px 22px;display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;border-bottom:1px solid #334155;gap:10px}
.langs a{color:#e2e8f0;text-decoration:none;padding:5px 9px;border-radius:6px;background:#0f172a;border:1px solid #334155;font-size:12px;margin:2px;display:inline-block}
.langs a.active{background:#0284c7;color:#fff;font-weight:bold}
.container{max-width:1200px;margin:20px auto;padding:0 18px}
.panel{background:#1e293b;padding:18px;border-radius:12px;border:1px solid #334155;margin-bottom:20px}
form.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:10px;margin-bottom:15px}
input,select{padding:10px;border-radius:6px;border:1px solid #475569;background:#0f172a;color:#fff}
button{padding:10px 16px;background:#16a34a;color:#fff;border:none;border-radius:6px;cursor:pointer;font-weight:bold}
table{width:100%;border-collapse:collapse;font-size:13px}th,td{padding:9px;border-bottom:1px solid #334155;text-align:start}
</style>''' + VOICE_JS + '''</head>
<body>
<header><h2 style="margin:0;font-size:17px;color:#38bdf8">{{ t['lab_t'] }}</h2>
<div class="langs">
{% for code, name in [('am','አማርኛ'),('om','Afaan Oromoo'),('ti','ትግርኛ'),('so','Soomaali'),('ar','العربية'),('en','English')] %}
<a href="/ai_hospital?lang={{ code }}" class="{{ 'active' if lang==code else '' }}">{{ name }}</a>
{% endfor %}
</div><a href="/dashboard" style="background:#475569;color:#fff;padding:7px 12px;border-radius:6px;text-decoration:none;font-size:12px">{{ t['back'] }}</a></header>
<div class="container">
<div class="panel">
<form method="POST" action="/add_ai_lab" class="grid">
<input type="text" name="mrn" placeholder="MRN (P-101)" required>
<input type="text" name="patient_name" placeholder="Patient Name" required>
<select name="specialty">{% for s in specs %}<option value="{{ s[0] }}">{{ s[0] }}</option>{% endfor %}</select>
<select name="test_name">{% for tst in tests %}<option value="{{ tst }}">{{ tst }}</option>{% endfor %}</select>
<input type="text" name="result_val" placeholder="Result (e.g. 185 or Positive)" required>
<input type="text" name="ref_range" placeholder="Ref Range (e.g. 70-110)" required>
<select name="ai_flag"><option value="Normal">{{ t['ok'] }}</option><option value="Abnormal">{{ t['high'] }}</option></select>
<button type="submit">+ Analyze with AI</button>
</form>
<table><tr><th>MRN</th><th>Patient</th><th>Test</th><th>Result</th><th>Ref</th><th>AI Status</th><th>Voice</th></tr>
{% for r in records %}
<tr><td>{{ r['mrn'] }}</td><td>{{ r['patient_name'] }}</td><td><b>{{ r['test_name'] }}</b></td><td>{{ r['result_val'] }}</td><td>{{ r['ref_range'] }}</td>
<td style="color:{{ '#f87171' if r['ai_flag']=='Abnormal' else '#4ade80' }}">{{ t['high'] if r['ai_flag']=='Abnormal' else t['ok'] }}</td>
<td><button type="button" style="padding:4px 8px;font-size:11px;background:#0284c7" onclick="speakText('{{ r['patient_name'] }}, {{ r['test_name'] }}, {{ r['result_val'] }}', '{{ t['tts'] }}')">{{ t['speak'] }}</button></td></tr>
{% endfor %}
</table></div>
<div class="panel"><h3 style="margin-top:0;color:#38bdf8">10 International Medical Specialties</h3>
<table><tr><th>Specialty</th><th>Staffing</th><th>AI Role</th></tr>
{% for s in specs %}<tr><td><b>{{ s[0] }}</b></td><td style="color:#4ade80">{{ s[1] }}</td><td>{{ s[2] }}</td></tr>{% endfor %}
</table></div></div></body></html>'''

REM_HTML = '''<!DOCTYPE html>
<html lang="{{ lang }}" dir="{{ t['dir'] }}">
<head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0"><title>{{ t['rem_t'] }}</title>
<style>
body{font-family:'Segoe UI',sans-serif;background:#0b1120;color:#f8fafc;margin:0}
header{background:#1e293b;padding:14px 22px;display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;border-bottom:1px solid #334155;gap:10px}
.langs a{color:#e2e8f0;text-decoration:none;padding:5px 9px;border-radius:6px;background:#0f172a;border:1px solid #334155;font-size:12px;margin:2px;display:inline-block}
.langs a.active{background:#0284c7;color:#fff;font-weight:bold}
.container{max-width:1200px;margin:20px auto;padding:0 18px}
.panel{background:#1e293b;padding:18px;border-radius:12px;border:1px solid #334155;margin-bottom:20px}
form.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:10px;margin-bottom:15px}
input,select{padding:10px;border-radius:6px;border:1px solid #475569;background:#0f172a;color:#fff}
button{padding:10px 16px;background:#16a34a;color:#fff;border:none;border-radius:6px;cursor:pointer;font-weight:bold}
table{width:100%;border-collapse:collapse;font-size:13px}th,td{padding:9px;border-bottom:1px solid #334155;text-align:start}
</style>''' + VOICE_JS + '''</head>
<body>
<header><h2 style="margin:0;font-size:17px;color:#38bdf8">{{ t['rem_t'] }}</h2>
<div class="langs">
{% for code, name in [('am','አማርኛ'),('om','Afaan Oromoo'),('ti','ትግርኛ'),('so','Soomaali'),('ar','العربية'),('en','English')] %}
<a href="/ai_reminders?lang={{ code }}" class="{{ 'active' if lang==code else '' }}">{{ name }}</a>
{% endfor %}
</div><a href="/dashboard" style="background:#475569;color:#fff;padding:7px 12px;border-radius:6px;text-decoration:none;font-size:12px">{{ t['back'] }}</a></header>
<div class="container">
<div class="panel"><h3 style="margin-top:0;color:#38bdf8">💊 Medication Adherence & Voice Alert</h3>
<form method="POST" action="/add_med_reminder" class="grid">
<input type="text" name="mrn" placeholder="MRN" required>
<input type="text" name="patient_name" placeholder="Patient Name" required>
<input type="text" name="phone" placeholder="Phone (09...)" required>
<input type="text" name="doctor_name" placeholder="Doctor Name" required>
<input type="text" name="med_name" placeholder="Medicine & Dose" required>
<input type="text" name="schedule" placeholder="Schedule (Every 8 hrs)" required>
<button type="submit">+ Send Med Alert</button>
</form>
<table><tr><th>Patient</th><th>Medicine</th><th>Patient Message</th><th>Doctor Alert</th><th>Status</th></tr>
{% for m in meds %}
<tr><td><b>{{ m['patient_name'] }}</b><br>{{ m['phone'] }}</td><td>{{ m['med_name'] }} ({{ m['schedule'] }})</td>
<td>{{ m['patient_msg'] }} <br><button type="button" style="padding:4px 8px;font-size:11px;background:#0284c7;margin-top:4px" onclick="speakText('{{ m['patient_msg'] }}', '{{ t['tts'] }}')">{{ t['speak'] }}</button></td>
<td style="color:#e9d5ff">{{ m['doctor_msg'] }}</td>
<td>{{ m['status'] }} <a href="/med_status/{{ m['id'] }}/missed" style="color:#f87171;font-size:11px">[Missed!]</a></td></tr>
{% endfor %}
</table></div>
<div class="panel"><h3 style="margin-top:0;color:#38bdf8">📅 Appointment Voice Tracker</h3>
<form method="POST" action="/add_appt_reminder" class="grid">
<input type="text" name="mrn" placeholder="MRN" required>
<input type="text" name="patient_name" placeholder="Patient Name" required>
<input type="text" name="phone" placeholder="Phone" required>
<input type="text" name="doctor_name" placeholder="Doctor Name" required>
<input type="date" name="appt_date" required><input type="time" name="appt_time" required>
<button type="submit" style="background:#0284c7">+ Notify Appointment</button>
</form>
<table><tr><th>Patient</th><th>Date/Time</th><th>Patient Voice Message</th><th>Doctor Notice</th></tr>
{% for a in appts %}
<tr><td><b>{{ a['patient_name'] }}</b></td><td>{{ a['appt_date'] }} {{ a['appt_time'] }}</td>
<td>{{ a['patient_msg'] }} <br><button type="button" style="padding:4px 8px;font-size:11px;background:#0284c7;margin-top:4px" onclick="speakText('{{ a['patient_msg'] }}', '{{ t['tts'] }}')">{{ t['speak'] }}</button></td>
<td style="color:#e9d5ff">{{ a['doctor_msg'] }}</td></tr>
{% endfor %}
</table></div></div></body></html>'''

def build_msg(lang, p, d, med="", sch="", dt="", tm="", appt=False):
    if not appt:
        m = {
            "am": (f"ጤና ይስጥልኝ {p}፣ መድኃኒትዎን {med} {sch} መውሰድዎን አይርሱ።", f"ዶ/ር {d}፦ ለታካሚ {p} {med} ክትትል ተጀምሯል።"),
            "om": (f"Akkam {p}, qoricha keessan {med} {sch} fudhachuu hin dagatinaa.", f"Dr. {d}: Hordoffiin qoricha {med} dhukkubsataa {p}'f jalqabameera."),
            "ti": (f"ሰላም {p}፣ መድሓኒትኩም {med} {sch} ምውሳድ ኣይትረስዑ።", f"ዶ/ር {d}፦ ንሕሙም {p} {med} ክትትል ተጀሚሩ ኣሎ።"),
            "so": (f"Salaan {p}, ha illoobin inaad qaadato daawadaada {med} {sch}.", f"Dr. {d}: Dabagalka daawada {med} ee {p} waa la bilaabay."),
            "ar": (f"مرحباً {p}، يرجى تذكر تناول دوائك {med} {sch}.", f"د. {d}: تم تفعيل متابعة الدواء {med} للمريض {p}."),
            "en": (f"Hello {p}, reminder to take your medication {med} {sch}.", f"Dr. {d}: Tracking started for {p} ({med}).")
        }
    else:
        m = {
            "am": (f"ውድ {p}፣ ከዶ/ር {d} ጋር በ {dt} ሰዓት {tm} ቀጠሮ አለዎት።", f"ዶ/ር {d}፦ ታካሚ {p} በ {dt} {tm} ቀጠሮ አለው።"),
            "om": (f"Kabajamoo {p}, Dr. {d} waliin gaafa {dt} sa'aatii {tm} beellama qabdu.", f"Dr. {d}: {p} gaafa {dt} {tm} beellama qaba."),
            "ti": (f"ዝኸበርኩም {p}፣ ምስ ዶ/ር {d} ዕለት {dt} ሰዓት {tm} ቆጸራ ኣለኩም።", f"ዶ/ር {d}፦ ሕሙም {p} ዕለት {dt} {tm} ቆጸራ ኣለዎ።"),
            "so": (f"Mudane {p}, waxaad ballan la leedahay Dr. {d} {dt} saacadda {tm}.", f"Dr. {d}: Bukaanka {p} ballan {dt} {tm}."),
            "ar": (f"عزيزي {p}، لديك موعد مع د. {d} بتاريخ {dt} الساعة {tm}.", f"د. {d}: موعد المريض {p} بتاريخ {dt} {tm}."),
            "en": (f"Dear {p}, you have an appointment with Dr. {d} on {dt} at {tm}.", f"Dr. {d}: Patient {p} scheduled on {dt} at {tm}.")
        }
    return m.get(lang, m["am"])

@tibeb_ai_bp.route("/ai_hospital")
def ai_hospital():
    if "user" not in session: return redirect("/")
    lang = request.args.get("lang") or session.get("lang", "am")
    if lang not in LANG_UI: lang = "am"
    session["lang"] = lang
    db = get_db()
    recs = db.execute("SELECT * FROM ai_lab_orders WHERE tenant_id = ? ORDER BY id DESC LIMIT 25", (session.get("tenant_id", 1),)).fetchall()
    db.close()
    return render_template_string(LAB_HTML, t=LANG_UI[lang], lang=lang, specs=SPECIALTIES, tests=LAB_TESTS, records=recs)

@tibeb_ai_bp.route("/add_ai_lab", methods=["POST"])
def add_ai_lab():
    if "user" not in session: return redirect("/")
    val = request.form.get("result_val", "").strip()
    flag = "Abnormal" if any(k in val.lower() for k in ["positive", "reactive", "high"]) else request.form.get("ai_flag", "Normal")
    db = get_db()
    db.execute("INSERT INTO ai_lab_orders (tenant_id, mrn, patient_name, specialty, test_name, result_val, ref_range, ai_flag, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
               (session.get("tenant_id", 1), request.form.get("mrn"), request.form.get("patient_name"), request.form.get("specialty"), request.form.get("test_name"), val, request.form.get("ref_range"), flag, datetime.now().strftime("%Y-%m-%d %H:%M")))
    db.commit()
    db.close()
    return redirect("/ai_hospital")

@tibeb_reminder_bp.route("/ai_reminders")
def ai_reminders():
    if "user" not in session: return redirect("/")
    lang = request.args.get("lang") or session.get("lang", "am")
    if lang not in LANG_UI: lang = "am"
    session["lang"] = lang
    tid = session.get("tenant_id", 1)
    db = get_db()
    meds = db.execute("SELECT * FROM ai_med_reminders WHERE tenant_id = ? ORDER BY id DESC LIMIT 20", (tid,)).fetchall()
    appts = db.execute("SELECT * FROM ai_appointments WHERE tenant_id = ? ORDER BY id DESC LIMIT 20", (tid,)).fetchall()
    db.close()
    return render_template_string(REM_HTML, t=LANG_UI[lang], lang=lang, meds=meds, appts=appts)

@tibeb_reminder_bp.route("/add_med_reminder", methods=["POST"])
def add_med_reminder():
    if "user" not in session: return redirect("/")
    lang = session.get("lang", "am")
    p, d, med, sch = request.form.get("patient_name"), request.form.get("doctor_name"), request.form.get("med_name"), request.form.get("schedule")
    pm, dm = build_msg(lang, p, d, med, sch)
    db = get_db()
    db.execute("INSERT INTO ai_med_reminders (tenant_id, mrn, patient_name, phone, doctor_name, med_name, schedule, patient_msg, doctor_msg, status, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
               (session.get("tenant_id", 1), request.form.get("mrn"), p, request.form.get("phone"), d, med, sch, pm, dm, "Active", datetime.now().strftime("%Y-%m-%d %H:%M")))
    db.commit()
    db.close()
    return redirect("/ai_reminders")

@tibeb_reminder_bp.route("/med_status/<int:mid>/<state>")
def med_status(mid, state):
    if "user" not in session: return redirect("/")
    db = get_db()
    r = db.execute("SELECT * FROM ai_med_reminders WHERE id = ?", (mid,)).fetchone()
    if r and state == "missed":
        alert = f"⚠️ አስቸኳይ ለዶ/ር {r['doctor_name']}፦ ታካሚ {r['patient_name']} ({r['phone']}) {r['med_name']} አልወሰደም!"
        db.execute("UPDATE ai_med_reminders SET status = 'Missed!', doctor_msg = ? WHERE id = ?", (alert, mid))
        db.commit()
    db.close()
    return redirect("/ai_reminders")

@tibeb_reminder_bp.route("/add_appt_reminder", methods=["POST"])
def add_appt_reminder():
    if "user" not in session: return redirect("/")
    lang = session.get("lang", "am")
    p, d, dt, tm = request.form.get("patient_name"), request.form.get("doctor_name"), request.form.get("appt_date"), request.form.get("appt_time")
    pm, dm = build_msg(lang, p, d, dt=dt, tm=tm, appt=True)
    db = get_db()
    db.execute("INSERT INTO ai_appointments (tenant_id, mrn, patient_name, phone, doctor_name, appt_date, appt_time, patient_msg, doctor_msg, status, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
               (session.get("tenant_id", 1), request.form.get("mrn"), p, request.form.get("phone"), d, dt, tm, pm, dm, "Scheduled", datetime.now().strftime("%Y-%m-%d %H:%M")))
    db.commit()
    db.close()
    return redirect("/ai_reminders")
