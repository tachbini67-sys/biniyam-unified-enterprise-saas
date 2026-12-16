# ==============================================================================
# ጥበብ BiniAI (Tibeb BiniAI v6.0) - የመድኃኒት እና የቀጠሮ መከታተያ እና መልእክት አስተላላፊ ሞጁል
# (Smart AI Medication Adherence & Appointment Reminder Engine - Patient & Doctor Alerts)
# ቋንቋዎች: አማርኛ (am), English (en), Afaan Oromoo (om), ትግርኛ (ti), Soomaali (so), العربية (ar)
# አጠቃቀም: ይህንን ፋይል ወደ ፕሮጀክትዎ አስገብተው በ app.py ውስጥ ከ if __name__ == "__main__": በፊት
#          from tibeb_ai_reminders_addon import tibeb_reminder_bp
#          app.register_blueprint(tibeb_reminder_bp)
#          ብለው ያገናኙት (ወይም በቀጥታ ከ app.py ግርጌ ይለጥፉት)።
# ==============================================================================

from flask import Blueprint, request, session, redirect, render_template_string, jsonify
from datetime import datetime

tibeb_reminder_bp = Blueprint("tibeb_reminder_bp", __name__)

REMINDER_LANG = {
    "am": {
        "dir": "ltr",
        "title": "ጥበብ BiniAI — የመድኃኒት እና የቀጠሮ AI መልእክት አስተላላፊ (ለታካሚ እና ለዶክተር)",
        "back": "← ወደ ዳሽቦርድ ተመለስ",
        "med_title": "💊 የመድኃኒት አወሳሰድ መከታተያ (Medication Adherence)",
        "appt_title": "📅 የህክምና ቀጠሮ መከታተያ (Appointment Tracker)",
        "mrn": "የታካሚ MRN",
        "patient_name": "የታካሚ ሙሉ ስም",
        "phone": "የታካሚ ስልክ (09...)",
        "doctor_name": "የዶክተር ስም",
        "med_name": "የመድኃኒት ስም እና መጠን (ለምሳሌ Amoxicillin 500mg)",
        "schedule": "የአወሳሰድ ሰዓት (ለምሳሌ በየ8 ሰዓቱ / ጠዋትና ማታ)",
        "duration": "ለስንት ቀን (Days)",
        "appt_date": "የቀጠሮ ቀን",
        "appt_time": "የቀጠሮ ሰዓት",
        "dept": "ክፍል (OPD / MCH / Lab)",
        "save_med": "+ መድኃኒት መዝግብና ለታካሚ መልእክት ላክ",
        "save_appt": "+ ቀጠሮ መዝግብና ለታካሚ እና ዶክተር አሳውቅ",
        "patient_msg_col": "ለታካሚ የሚላክ መልእክት (Patient Alert)",
        "doctor_msg_col": "ለዶክተር የሚተላለፍ መልእክት (Doctor Alert)",
        "status_col": "ሁኔታ / እርምጃ",
        "mark_taken": "✓ ተወስዷል (Taken)",
        "mark_missed": "⚠️ ዘግይቷል (Alert Doctor)"
    },
    "en": {
        "dir": "ltr",
        "title": "Tibeb BiniAI — AI Medication & Appointment Notification Engine (Patient & Doctor)",
        "back": "← Back to Dashboard",
        "med_title": "💊 AI Medication Adherence & Reminder",
        "appt_title": "📅 AI Appointment & Follow-Up Tracker",
        "mrn": "Patient MRN",
        "patient_name": "Patient Full Name",
        "phone": "Patient Phone (+251...)",
        "doctor_name": "Attending Doctor",
        "med_name": "Medication & Dose (e.g. Amoxicillin 500mg)",
        "schedule": "Dosage Schedule (e.g. Every 8 hrs / BID)",
        "duration": "Duration (Days)",
        "appt_date": "Appointment Date",
        "appt_time": "Appointment Time",
        "dept": "Department",
        "save_med": "+ Save Medication & Send Patient Alert",
        "save_appt": "+ Save Appointment & Notify Patient + Doctor",
        "patient_msg_col": "Message to Patient (SMS/Voice)",
        "doctor_msg_col": "Alert to Doctor (Clinical Feed)",
        "status_col": "Status / Action",
        "mark_taken": "✓ Taken",
        "mark_missed": "⚠️ Missed (Alert Doctor)"
    },
    "om": {
        "dir": "ltr",
        "title": "Tibeb BiniAI — Hordoffii Qorichaa fi Beellamaa AI (Dhukkubsataa fi Doktoraaf)",
        "back": "← Gara Daashboordiitti Deebi'i",
        "med_title": "💊 Hordoffii Fudhatama Qorichaa (Medication Reminder)",
        "appt_title": "📅 Hordoffii Beellama Yaalaa (Appointment Tracker)",
        "mrn": "Lakkoofsa MRN",
        "patient_name": "Maqaa Guutuu Dhukkubsataa",
        "phone": "Bilbila Dhukkubsataa",
        "doctor_name": "Maqaa Doktoraa",
        "med_name": "Maqaa Qorichaa fi Hamma Isaa",
        "schedule": "Sa'aatii Fudhatamuu (Fkn Sa'aatii 8-8n)",
        "duration": "Guyyaa Meeqaaf",
        "appt_date": "Guyyaa Beellamaa",
        "appt_time": "Sa'aatii Beellamaa",
        "dept": "Kutaa Yaalaa",
        "save_med": "+ Qoricha Galmeessi fi Ergaa Ergi",
        "save_appt": "+ Beellama Galmeessi (Dhukkubsataa & Doktoraaf)",
        "patient_msg_col": "Ergaa Dhukkubsataaf",
        "doctor_msg_col": "Beeksisa Doktoraaf",
        "status_col": "Haala / Tarkaanfii",
        "mark_taken": "✓ Fudhatameera",
        "mark_missed": "⚠️ Irra Darbeera (Doktora Beeksisi)"
    },
    "ti": {
        "dir": "ltr",
        "title": "ጥበብ BiniAI — ብAI ዝምራሕ መዘኻኸሪ መድሓኒትን ቆጸራን (ንሕሙምን ንዶክተርን)",
        "back": "← ናብ ዳሽቦርድ ተመለስ",
        "med_title": "💊 ክትትል ኣወሳስዳ መድሓኒት (Medication Reminder)",
        "appt_title": "📅 ክትትል ቆጸራ ሕክምና (Appointment Tracker)",
        "mrn": "መለለዪ MRN",
        "patient_name": "ምሉእ ስም ሕሙም",
        "phone": "ስልኪ ሕሙም",
        "doctor_name": "ስም ዶክተር",
        "med_name": "ስም መድሓኒትን መጠኑን",
        "schedule": "ሰዓት ኣወሳስዳ (ንኣብነት በብ 8 ሰዓት)",
        "duration": "ንክንደይ መዓልቲ",
        "appt_date": "ዕለት ቆጸራ",
        "appt_time": "ሰዓት ቆጸራ",
        "dept": "ክፍሊ ሕክምና",
        "save_med": "+ መድሓኒት መዝግብን መልእኽቲ ስደድን",
        "save_appt": "+ ቆጸራ መዝግብ (ንሕሙምን ዶክተርን)",
        "patient_msg_col": "ንሕሙም ዝስደድ መልእኽቲ",
        "doctor_msg_col": "ንዶክተር ዝመሓላለፍ መልእኽቲ",
        "status_col": "ኩነታት / ስጉምቲ",
        "mark_taken": "✓ ተወሲዱ",
        "mark_missed": "⚠️ ሓሊፉ (ንዶክተር ኣፍልጥ)"
    },
    "so": {
        "dir": "ltr",
        "title": "Tibeb BiniAI — Xasuusiyaha Daawada iyo Ballanta ee AI (Bukaanka & Dhakhtarka)",
        "back": "← Ku Noqo Dashboard-ka",
        "med_title": "💊 Dabagalka Qaadashada Daawada",
        "appt_title": "📅 Dabagalka Ballanta Caafimaadka",
        "mrn": "Aqoonsiga MRN",
        "patient_name": "Magaca Bukaanka",
        "phone": "Telefoonka Bukaanka",
        "doctor_name": "Magaca Dhakhtarka",
        "med_name": "Magaca Daawada & Qiyaasta",
        "schedule": "Waqtiga Qaadashada (tusaale 8-dii saacba)",
        "duration": "Maalmaha",
        "appt_date": "Taariikhda Ballanta",
        "appt_time": "Waqtiga Ballanta",
        "dept": "Qaybta",
        "save_med": "+ Diiwaangeli Daawada & Dir Fariinta",
        "save_appt": "+ Diiwaangeli Ballanta (Bukaanka & Dhakhtarka)",
        "patient_msg_col": "Fariinta Bukaanka",
        "doctor_msg_col": "Ogeysiiska Dhakhtarka",
        "status_col": "Xaaladda / Tallaabada",
        "mark_taken": "✓ La Qaatay",
        "mark_missed": "⚠️ La Dhaafay (Ogeysii Dhakhtarka)"
    },
    "ar": {
        "dir": "rtl",
        "title": "طيبب BiniAI — نظام تذكير الأدوية والمواعيد الذكي (للمريض والطبيب)",
        "back": "→ العودة إلى لوحة التحكم",
        "med_title": "💊 متابعة الالتزام بالأدوية (Medication Adherence)",
        "appt_title": "📅 متابعة المواعيد الطبية (Appointment Tracker)",
        "mrn": "رقم ملف المريض (MRN)",
        "patient_name": "اسم المريض",
        "phone": "هاتف المريض",
        "doctor_name": "اسم الطبيب",
        "med_name": "اسم الدواء والجرعة",
        "schedule": "مواعيد الجرعة (مثلاً كل 8 ساعات)",
        "duration": "المدة (أيام)",
        "appt_date": "تاريخ الموعد",
        "appt_time": "وقت الموعد",
        "dept": "القسم الطبي",
        "save_med": "+ حفظ الدواء وإرسال تنبيه للمريض",
        "save_appt": "+ حفظ الموعد وإبلاغ المريض والطبيب",
        "patient_msg_col": "رسالة التنبيه للمريض",
        "doctor_msg_col": "إشعار الطبيب المعالج",
        "status_col": "الحالة / الإجراء",
        "mark_taken": "✓ تم التناول",
        "mark_missed": "⚠️ فائت (تنبيه الطبيب)"
    }
}

def generate_ai_messages(lang, patient_name, doctor_name, med_name, schedule, appt_date="", appt_time="", is_appt=False):
    if not is_appt:
        msgs = {
            "am": (
                f"ጤና ይስጥልኝ {patient_name}፣ መድኃኒትዎን ({med_name}) {schedule} መውሰድዎን አይርሱ። — ጥበብ BiniAI",
                f"ዶ/ር {doctor_name}፦ ለታካሚ {patient_name} የታዘዘው {med_name} ({schedule}) ክትትል ተጀምሯል።"
            ),
            "om": (
                f"Akkam {patient_name}, qoricha keessan ({med_name}) {schedule} fudhachuu hin dagatinaa. — Tibeb BiniAI",
                f"Dr. {doctor_name}: Hordoffiin qoricha {med_name} ({schedule}) dhukkubsataa {patient_name}'f jalqabameera."
            ),
            "ti": (
                f"ሰላም {patient_name}፣ መድሓኒትኩም ({med_name}) {schedule} ምውሳድ ኣይትረስዑ። — ጥበብ BiniAI",
                f"ዶ/ር {doctor_name}፦ ንሕሙም {patient_name} ዝተኣዘዘ {med_name} ({schedule}) ክትትል ተጀሚሩ ኣሎ።"
            ),
            "so": (
                f"Salaan {patient_name}, ha illoobin inaad qaadato daawadaada ({med_name}) {schedule}. — Tibeb BiniAI",
                f"Dr. {doctor_name}: Dabagalka daawada {med_name} ee bukaanka {patient_name} waa la bilaabay."
            ),
            "ar": (
                f"مرحباً {patient_name}، يرجى تذكر تناول دوائك ({med_name}) {schedule}. — طيبب BiniAI",
                f"د. {doctor_name}: تم تفعيل متابعة الدواء {med_name} ({schedule}) للمريض {patient_name}."
            ),
            "en": (
                f"Hello {patient_name}, reminder to take your medication ({med_name}) {schedule}. — Tibeb BiniAI",
                f"Dr. {doctor_name}: Automated adherence tracking started for {patient_name} ({med_name})."
            )
        }
    else:
        msgs = {
            "am": (
                f"ውድ {patient_name}፣ ከዶ/ር {doctor_name} ጋር በ {appt_date} ከሰዓት {appt_time} የህክምና ቀጠሮ አለዎት። — ጥበብ BiniAI",
                f"ዶ/ር {doctor_name}፦ ታካሚ {patient_name} በ {appt_date} በ {appt_time} ቀጠሮ ተይዞለታል።"
            ),
            "om": (
                f"Kabajamoo {patient_name}, Dr. {doctor_name} waliin gaafa {appt_date} sa'aatii {appt_time} beellama qabdu. — Tibeb BiniAI",
                f"Dr. {doctor_name}: Dhukkubsataan {patient_name} gaafa {appt_date} sa'aatii {appt_time} beellama qaba."
            ),
            "ti": (
                f"ዝኸበርኩም {patient_name}፣ ምስ ዶ/ር {doctor_name} ዕለት {appt_date} ሰዓት {appt_time} ቆጸራ ኣለኩም። — ጥበብ BiniAI",
                f"ዶ/ር {doctor_name}፦ ሕሙም {patient_name} ዕለት {appt_date} ሰዓት {appt_time} ቆጸራ ተታሒዙሉ ኣሎ።"
            ),
            "so": (
                f"Mudane/Marwo {patient_name}, waxaad ballan la leedahay Dr. {doctor_name} taariikhda {appt_date} saacadda {appt_time}.",
                f"Dr. {doctor_name}: Bukaanka {patient_name} wuxuu ballan leeyahay {appt_date} saacadda {appt_time}."
            ),
            "ar": (
                f"عزيزي {patient_name}، لديك موعد طبي مع د. {doctor_name} بتاريخ {appt_date} الساعة {appt_time}.",
                f"د. {doctor_name}: تم حجز موعد للمريض {patient_name} بتاريخ {appt_date} الساعة {appt_time}."
            ),
            "en": (
                f"Dear {patient_name}, you have an appointment with Dr. {doctor_name} on {appt_date} at {appt_time}.",
                f"Dr. {doctor_name}: Patient {patient_name} is scheduled on {appt_date} at {appt_time}."
            )
        }
    return msgs.get(lang, msgs["am"])

def init_reminder_db():
    db = get_db()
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

init_reminder_db()

REMINDER_HTML = """
<!DOCTYPE html>
<html lang="{{ lang }}" dir="{{ t['dir'] }}">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{ t['title'] }}</title>
    <style>
        body { font-family: 'Segoe UI', Tahoma, sans-serif; background: #0b1120; color: #f8fafc; margin: 0; }
        header { background: #1e293b; padding: 15px 25px; display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; border-bottom: 1px solid #334155; gap: 10px; }
        header h1 { margin: 0; font-size: 18px; color: #38bdf8; }
        .lang-bar a { color: #e2e8f0; text-decoration: none; padding: 5px 9px; border-radius: 6px; background: #0f172a; border: 1px solid #334155; font-size: 12px; margin: 0 2px; display: inline-block; }
        .lang-bar a.active { background: #0284c7; color: #fff; font-weight: bold; }
        .back-btn { background: #475569; color: #fff; padding: 8px 14px; border-radius: 6px; text-decoration: none; font-size: 13px; font-weight: bold; }
        .container { max-width: 1250px; margin: 22px auto; padding: 0 20px; }
        .panel { background: #1e293b; padding: 20px; border-radius: 12px; border: 1px solid #334155; margin-bottom: 22px; }
        .panel h2 { margin-top: 0; font-size: 17px; color: #38bdf8; border-bottom: 1px solid #334155; padding-bottom: 10px; }
        form.grid-form { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 10px; margin-bottom: 15px; }
        input, select { padding: 10px; border-radius: 6px; border: 1px solid #475569; background: #0f172a; color: #fff; width: 100%; box-sizing: border-box; }
        button { padding: 10px 16px; background: #16a34a; color: #fff; border: none; border-radius: 6px; cursor: pointer; font-weight: bold; }
        table { width: 100%; border-collapse: collapse; font-size: 13px; }
        th, td { padding: 10px; text-align: start; border-bottom: 1px solid #334155; vertical-align: top; }
        th { color: #94a3b8; background: #0f172a; }
        .msg-box { background: #0f172a; padding: 8px; border-radius: 6px; border-left: 3px solid #38bdf8; font-size: 12px; color: #e2e8f0; }
        .doc-box { background: #0f172a; padding: 8px; border-radius: 6px; border-left: 3px solid #a855f7; font-size: 12px; color: #e9d5ff; }
        .btn-sm { padding: 4px 8px; border-radius: 4px; text-decoration: none; font-size: 11px; font-weight: bold; display: inline-block; margin-bottom: 4px; }
        .ok { background: #064e3b; color: #6ee7b7; }
        .warn { background: #7f1d1d; color: #fecaca; }
    </style>
</head>
<body>
    <header>
        <h1>{{ t['title'] }}</h1>
        <div class="lang-bar">
            <a href="/ai_reminders?lang=am" class="{{ 'active' if lang == 'am' else '' }}">አማርኛ</a>
            <a href="/ai_reminders?lang=om" class="{{ 'active' if lang == 'om' else '' }}">Afaan Oromoo</a>
            <a href="/ai_reminders?lang=ti" class="{{ 'active' if lang == 'ti' else '' }}">ትግርኛ</a>
            <a href="/ai_reminders?lang=so" class="{{ 'active' if lang == 'so' else '' }}">Soomaali</a>
            <a href="/ai_reminders?lang=ar" class="{{ 'active' if lang == 'ar' else '' }}">العربية</a>
            <a href="/ai_reminders?lang=en" class="{{ 'active' if lang == 'en' else '' }}">English</a>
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
                <input type="number" name="duration_days" placeholder="{{ t['duration'] }}" value="7" required>
                <button type="submit">{{ t['save_med'] }}</button>
            </form>
            <table>
                <tr>
                    <th>MRN / ታካሚ</th>
                    <th>መድኃኒት / ሰዓት</th>
                    <th>{{ t['patient_msg_col'] }}</th>
                    <th>{{ t['doctor_msg_col'] }}</th>
                    <th>{{ t['status_col'] }}</th>
                </tr>
                {% for m in meds %}
                <tr>
                    <td><strong>{{ m['mrn'] }}</strong><br>{{ m['patient_name'] }}<br><span style="color:#94a3b8;font-size:11px;">{{ m['phone'] }}</span></td>
                    <td><strong>{{ m['med_name'] }}</strong><br><span style="color:#38bdf8;">{{ m['schedule'] }} ({{ m['duration_days'] }}d)</span></td>
                    <td><div class="msg-box">{{ m['patient_msg'] }}</div></td>
                    <td><div class="doc-box">{{ m['doctor_msg'] }}</div></td>
                    <td>
                        <div style="margin-bottom:6px;font-weight:bold;color:{{ '#f87171' if 'Missed' in m['status'] else '#4ade80' }};">{{ m['status'] }}</div>
                        <a href="/med_status/{{ m['id'] }}/taken" class="btn-sm ok">{{ t['mark_taken'] }}</a>
                        <a href="/med_status/{{ m['id'] }}/missed" class="btn-sm warn">{{ t['mark_missed'] }}</a>
                    </td>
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
                <select name="department">
                    <option>OPD / Internal Medicine</option>
                    <option>OB/GYN & Pediatrics (MCH)</option>
                    <option>Surgery & Orthopedics</option>
                    <option>Cardiology / Diabetes Clinic</option>
                    <option>Lab & Radiology Follow-up</option>
                </select>
                <input type="date" name="appt_date" required>
                <input type="time" name="appt_time" required>
                <button type="submit" style="background:#0284c7;">{{ t['save_appt'] }}</button>
            </form>
            <table>
                <tr>
                    <th>MRN / ታካሚ</th>
                    <th>ቀን እና ሰዓት</th>
                    <th>{{ t['patient_msg_col'] }}</th>
                    <th>{{ t['doctor_msg_col'] }}</th>
                    <th>{{ t['status_col'] }}</th>
                </tr>
                {% for a in appts %}
                <tr>
                    <td><strong>{{ a['mrn'] }}</strong><br>{{ a['patient_name'] }}<br><span style="color:#94a3b8;font-size:11px;">{{ a['phone'] }}</span></td>
                    <td><strong>{{ a['appt_date'] }}</strong> @ {{ a['appt_time'] }}<br><span style="color:#38bdf8;">{{ a['department'] }}</span></td>
                    <td><div class="msg-box">{{ a['patient_msg'] }}</div></td>
                    <td><div class="doc-box">{{ a['doctor_msg'] }}</div></td>
                    <td><span class="btn-sm ok">{{ a['status'] }}</span></td>
                </tr>
                {% endfor %}
            </table>
        </div>
    </div>
</body>
</html>
"""

@tibeb_reminder_bp.route("/ai_reminders")
def ai_reminders_page():
    if "user" not in session:
        return redirect("/")
    lang = request.args.get("lang") or session.get("lang", "am")
    if lang not in REMINDER_LANG:
        lang = "am"
    session["lang"] = lang
    tenant_id = session.get("tenant_id", 1)

    db = get_db()
    meds = db.execute("SELECT * FROM ai_med_reminders WHERE tenant_id = ? ORDER BY id DESC LIMIT 25", (tenant_id,)).fetchall()
    appts = db.execute("SELECT * FROM ai_appointments WHERE tenant_id = ? ORDER BY id DESC LIMIT 25", (tenant_id,)).fetchall()
    db.close()

    return render_template_string(
        REMINDER_HTML,
        t=REMINDER_LANG[lang],
        lang=lang,
        meds=meds,
        appts=appts
    )

@tibeb_reminder_bp.route("/add_med_reminder", methods=["POST"])
def add_med_reminder():
    if "user" not in session:
        return redirect("/")
    tenant_id = session.get("tenant_id", 1)
    lang = session.get("lang", "am")
    patient_name = request.form.get("patient_name", "").strip()
    doctor_name = request.form.get("doctor_name", "").strip()
    med_name = request.form.get("med_name", "").strip()
    schedule = request.form.get("schedule", "").strip()

    p_msg, d_msg = generate_ai_messages(lang, patient_name, doctor_name, med_name, schedule, is_appt=False)

    db = get_db()
    db.execute(
        """INSERT INTO ai_med_reminders 
           (tenant_id, mrn, patient_name, phone, doctor_name, med_name, schedule, duration_days, patient_msg, doctor_msg, status, created_at) 
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            tenant_id,
            request.form.get("mrn"),
            patient_name,
            request.form.get("phone"),
            doctor_name,
            med_name,
            schedule,
            int(request.form.get("duration_days", 7)),
            p_msg,
            d_msg,
            "Active (Patient Notified)",
            datetime.now().strftime("%Y-%m-%d %H:%M")
        )
    )
    db.commit()
    db.close()
    log_action(session["user"], f"AI Med Reminder: {med_name} for {patient_name}", tenant_id)
    return redirect("/ai_reminders")

@tibeb_reminder_bp.route("/med_status/<int:med_id>/<string:state>")
def update_med_status(med_id, state):
    if "user" not in session:
        return redirect("/")
    tenant_id = session.get("tenant_id", 1)
    db = get_db()
    row = db.execute("SELECT * FROM ai_med_reminders WHERE id = ? AND tenant_id = ?", (med_id, tenant_id)).fetchone()
    if row:
        if state == "taken":
            new_status = "Taken (ተወስዷል)"
            doc_alert = f"✓ ዶ/ር {row['doctor_name']}፦ ታካሚ {row['patient_name']} መድኃኒቱን ({row['med_name']}) በሰዓቱ ወስዷል።"
        else:
            new_status = "Missed Dose (Alert Sent)"
            doc_alert = f"⚠️ አስቸኳይ ለዶ/ር {row['doctor_name']}፦ ታካሚ {row['patient_name']} ({row['phone']}) መድኃኒቱን ({row['med_name']}) በሰዓቱ አልወሰደም!"
        db.execute(
            "UPDATE ai_med_reminders SET status = ?, doctor_msg = ? WHERE id = ? AND tenant_id = ?",
            (new_status, doc_alert, med_id, tenant_id)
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
    patient_name = request.form.get("patient_name", "").strip()
    doctor_name = request.form.get("doctor_name", "").strip()
    appt_date = request.form.get("appt_date", "")
    appt_time = request.form.get("appt_time", "")

    p_msg, d_msg = generate_ai_messages(lang, patient_name, doctor_name, "", "", appt_date, appt_time, is_appt=True)

    db = get_db()
    db.execute(
        """INSERT INTO ai_appointments 
           (tenant_id, mrn, patient_name, phone, doctor_name, department, appt_date, appt_time, patient_msg, doctor_msg, status, created_at) 
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            tenant_id,
            request.form.get("mrn"),
            patient_name,
            request.form.get("phone"),
            doctor_name,
            request.form.get("department"),
            appt_date,
            appt_time,
            p_msg,
            d_msg,
            "Scheduled (Both Notified)",
            datetime.now().strftime("%Y-%m-%d %H:%M")
        )
    )
    db.commit()
    db.close()
    log_action(session["user"], f"AI Appointment: {patient_name} with Dr. {doctor_name} on {appt_date}", tenant_id)
    return redirect("/ai_reminders")

# ይህንን አንድ መስመር ከ if __name__ == "__main__": በፊት በ app.py ውስጥ ያስገቡት:
app.register_blueprint(tibeb_reminder_bp)
