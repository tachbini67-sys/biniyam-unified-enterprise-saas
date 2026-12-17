import io
import os
import json
import asyncio
from datetime import datetime
from flask import Blueprint, render_template_string, request, redirect, session, Response, jsonify

try:
    import edge_tts
except ImportError:
    edge_tts = None

try:
    from gtts import gTTS
except ImportError:
    gTTS = None

tibeb_ai_bp = Blueprint("tibeb_ai_bp", __name__)
tibeb_reminder_bp = Blueprint("tibeb_reminder_bp", __name__)
tts_bp = Blueprint("tts_bp", __name__)

def _get_db():
    from app import get_db
    return get_db()

def _log_action(username, action, tenant_id=1):
    try:
        from app import log_action
        log_action(username, action, tenant_id)
    except Exception:
        pass

def _row_to_dict(r):
    if r is None:
        return {}
    if isinstance(r, dict):
        return r
    return {k: r[k] for k in r.keys()}

def _ensure_tables():
    try:
        db = _get_db()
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
                status TEXT DEFAULT 'Active',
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
                status TEXT DEFAULT 'Scheduled',
                created_at TEXT
            )
        """)
        db.commit()
        db.close()
    except Exception:
        pass

# ==============================================================================
# 1. 7-LANGUAGE NEURAL VOICE ENGINE (DIRECT NATIVE TEXT, NO BROKEN TRANSLITERATION)
# ==============================================================================
EDGE_VOICE_MAP = {
    "am": "am-ET-MekdesNeural",
    "ti": "am-ET-MekdesNeural",
    "en": "en-US-AriaNeural",
    "om": "sw-KE-ZuriNeural",
    "aa": "sw-KE-ZuriNeural",
    "so": "so-SO-UbaxNeural",
    "ar": "ar-SA-ZariyahNeural"
}

GTTS_LANG_MAP = {
    "am": "am",
    "ti": "am",
    "en": "en",
    "om": "sw",
    "aa": "sw",
    "so": "so",
    "ar": "ar"
}

async def _edge_speak_bytes(text, voice):
    communicate = edge_tts.Communicate(text, voice)
    out = io.BytesIO()
    async for chunk in communicate.stream():
        if chunk["type"] == "audio":
            out.write(chunk["data"])
    return out.getvalue()

@tts_bp.route("/api/speak", methods=["POST"])
def api_speak():
    data = request.get_json(silent=True) or {}
    text = (data.get("text") or "").strip()
    lang = (data.get("lang") or "am").strip().lower()
    if lang not in EDGE_VOICE_MAP:
        lang = "am"
    if not text:
        return jsonify({"error": "No text"}), 400

    # Keep concise for fast, reliable audio generation
    text = text[:350]
    audio_bytes = b""

    # 1. Try Microsoft Edge Neural TTS
    if edge_tts:
        primary_voice = EDGE_VOICE_MAP[lang]
        voices_to_try = [primary_voice]
        if primary_voice != "sw-KE-ZuriNeural" and lang in ("om", "aa", "so"):
            voices_to_try.append("sw-KE-ZuriNeural")
        if primary_voice != "en-US-AriaNeural":
            voices_to_try.append("en-US-AriaNeural")

        for v in voices_to_try:
            try:
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                audio_bytes = loop.run_until_complete(_edge_speak_bytes(text, v))
                loop.close()
                if audio_bytes and len(audio_bytes) > 100:
                    return Response(audio_bytes, mimetype="audio/mpeg")
            except Exception:
                continue

    # 2. Fallback to gTTS
    if gTTS:
        try:
            g_lang = GTTS_LANG_MAP.get(lang, "en")
            tts = gTTS(text=text, lang=g_lang, slow=False)
            buf = io.BytesIO()
            tts.write_to_fp(buf)
            buf.seek(0)
            audio_bytes = buf.read()
            if audio_bytes and len(audio_bytes) > 100:
                return Response(audio_bytes, mimetype="audio/mpeg")
        except Exception:
            pass

    return jsonify({"error": "TTS unavailable"}), 503

# ==============================================================================
# 2. 7-LANGUAGE DICTIONARY & GREETINGS (LIKE DIRE DAWA REFERRAL & SMART HOSPITAL)
# ==============================================================================
LANG_DATA = {
    "am": {
        "dir": "ltr",
        "name": "አማርኛ (Amharic)",
        "greeting": "ጤና ይስጥልኝ! ወደ ጥበብ ቢኒ AI ስማርት ሆስፒታል እንኳን በደህና መጡ። ቋንቋ ተመርጧል፣ የታካሚውን መረጃ ያስገቡ።",
        "title": "ጥበብ BiniAI — ስማርት ሆስፒታል፣ የህክምና ምክር እና ላብራቶሪ (7 ቋንቋዎች)",
        "back": "← ወደ ዳሽቦርድ ተመለስ",
        "select_lang": "1. ቋንቋ ይምረጡ (7 Neural Voices) / Select Language",
        "mrn": "የታካሚ መለያ (MRN)",
        "full_name": "ሙሉ ስም / Full Name (ምሳሌ፡ አበበ ከበደ)",
        "age": "ዕድሜ / Age",
        "gender": "ጾታ / Gender",
        "phone": "ስልክ ቁጥር / Phone (+2519...)",
        "symptoms": "የህመም ምልክቶች / Symptoms (ምሳሌ፡ ራስ ምታት፣ ትኩሳት፣ ሳል...)",
        "specialty": "የህክምና ዘርፍ / Specialty",
        "test_name": "የላብራቶሪ ምርመራ / Lab Test",
        "result_val": "የምርመራ ውጤት / Result (ምሳሌ፡ Positive ወይም 185 mg/dL)",
        "ref_range": "መደበኛ መጠን / Ref Range (70 - 110)",
        "ai_flag": "የAI ግምገማ",
        "normal": "መደበኛ (Normal)",
        "abnormal": "⚠️ ትኩረት የሚሻ (Abnormal)",
        "submit_btn": "+ በAI ተንትን እና መዝግብ",
        "speak_btn": "🔊 በድምፅ ስማ",
        "table_title": "የተመዘገቡ የታካሚዎች AI ምርመራ እና ትንተና",
        "ai_advice_normal": "ጤና ይስጥልኝ {name}። የምርመራዎ ({test}) ውጤት {res} ሲሆን በመደበኛ ደረጃ ላይ ይገኛል። የዶክተርዎን መመሪያ ይከተሉ።",
        "ai_advice_abnormal": "አስቸኳይ ማሳሰቢያ ለታካሚ {name}። የምርመራዎ ({test}) ውጤት {res} ከመደበኛው በላይ ስለሆነ እባክዎ ወዲያውኑ ዶክተርዎን ያማክሩ።"
    },
    "en": {
        "dir": "ltr",
        "name": "English",
        "greeting": "Welcome to Tibeb BiniAI Smart Referral Hospital. English voice is active. Please enter patient details.",
        "title": "Tibeb BiniAI — Smart Hospital, AI Triage & Lab Center (7 Languages)",
        "back": "← Back to Dashboard",
        "select_lang": "1. Select Language (7 Neural Voices)",
        "mrn": "Patient MRN",
        "full_name": "Full Name (e.g. Abebe Kebede)",
        "age": "Age",
        "gender": "Gender",
        "phone": "Phone (+2519...)",
        "symptoms": "Symptoms (e.g. Fever, Headache, Cough...)",
        "specialty": "Medical Specialty",
        "test_name": "Laboratory Test",
        "result_val": "Result Value (e.g. Positive or 185 mg/dL)",
        "ref_range": "Reference Range (70 - 110)",
        "ai_flag": "AI Evaluation",
        "normal": "Normal",
        "abnormal": "⚠️ Abnormal / Alert",
        "submit_btn": "+ Analyze & Record with AI",
        "speak_btn": "🔊 Listen (Voice)",
        "table_title": "Recorded Patient AI Evaluations & Lab Results",
        "ai_advice_normal": "Hello {name}. Your laboratory result for {test} is {res}, which is within the normal range. Stay healthy.",
        "ai_advice_abnormal": "Attention {name}. Your laboratory result for {test} is {res}, which requires immediate doctor consultation."
    },
    "om": {
        "dir": "ltr",
        "name": "Afaan Oromoo",
        "greeting": "Akkam jirtu! Baga gara Hospitaala Ismaartii Tibeb BiniAI nagaan dhuftan. Afaan Oromoo filatameera, odeeffannoo dhukkubsataa galchaa.",
        "title": "Tibeb BiniAI — Hospitaala Ismaartii fi Laaboraatoorii AI (Afaan 7)",
        "back": "← Gara Daashboordiitti Deebi'i",
        "select_lang": "1. Afaan Filadhu (7 Neural Voices)",
        "mrn": "Lakkoofsa MRN",
        "full_name": "Maqaa Guutuu (Fkn: Abdiisaa Caalaa)",
        "age": "Umurii",
        "gender": "Saala",
        "phone": "Bilbila (+2519...)",
        "symptoms": "Mallattoo Dhukkubaa (Fkn: Mataa bowwuu, hoo'a qaamaa...)",
        "specialty": "Damee Yaalaa",
        "test_name": "Gosa Qorannoo",
        "result_val": "Bu'aa Qorannoo (Fkn: Positive ykn 185 mg/dL)",
        "ref_range": "Sadarkaa Idilee (70 - 110)",
        "ai_flag": "Madaallii AI",
        "normal": "Idilee (Normal)",
        "abnormal": "⚠️ Xiyyeeffannoo Barbaada",
        "submit_btn": "+ AI'n Xiinxali fi Galmeessi",
        "speak_btn": "🔊 Dhaggeeffadhu",
        "table_title": "Bu'aawwan Qorannoo AI Galmaa'an",
        "ai_advice_normal": "Akkam {name}. Bu'aan qorannoo keessanii {test} {res} yoo ta'u sadarkaa idilee irra jira. Gorsa doktoraa hordofaa.",
        "ai_advice_abnormal": "Hubachiisa ariifachiisaa {name}'f. Bu'aan qorannoo {test} {res} idilee ol waan ta'eef dafaa doktora mariisisaa."
    },
    "so": {
        "dir": "ltr",
        "name": "Af-Soomaali",
        "greeting": "Salaan! Ku soo dhawaada Isbitaalka Casriga ah ee Tibeb BiniAI. Af-Soomaali ayaa la doortay, fadlan geli xogta bukaanka.",
        "title": "Tibeb BiniAI — Isbitaalka Casriga ah iyo Shaybaarka AI (7 Luqadood)",
        "back": "← Ku Noqo Dashboard-ka",
        "select_lang": "1. Dooro Luqadda (7 Neural Voices)",
        "mrn": "Aqoonsiga MRN",
        "full_name": "Magaca Buuxa (Tusaale: Axmed Cali)",
        "age": "Da'da",
        "gender": "Jinsiga",
        "phone": "Telefoonka (+2519...)",
        "symptoms": "Calaamadaha Xanuunka (Tusaale: Qandho, madax xanuun...)",
        "specialty": "Takhasuska Caafimaadka",
        "test_name": "Baaritaanka Shaybaarka",
        "result_val": "Natiijada Baaritaanka (Positive ama 185 mg/dL)",
        "ref_range": "Heerka Caadiga ah (70 - 110)",
        "ai_flag": "Qiimaynta AI",
        "normal": "Caadi (Normal)",
        "abnormal": "⚠️ U Baahan Fiiro Gaar ah",
        "submit_btn": "+ Ku Falanqee AI & Diiwaangeli",
        "speak_btn": "🔊 Dhagayso",
        "table_title": "Natiijooyinka Shaybaarka AI ee Diiwaangashan",
        "ai_advice_normal": "Salaan {name}. Natiijada baaritaankaaga {test} waa {res}, waana heer caadi ah. La soco talada dhakhtarka.",
        "ai_advice_abnormal": "Digniin degdeg ah {name}. Natiijada baaritaanka {test} waa {res}, fadlan si degdeg ah ula tasho dhakhtarkaaga."
    },
    "ti": {
        "dir": "ltr",
        "name": "ትግርኛ (Tigrinya)",
        "greeting": "ሰላም! ናብ ጥበብ ቢኒ AI ስማርት ሆስፒታል እንቋዕ ብደሓን መጻእኩም። ቋንቋ ትግርኛ ተመሪጹ ኣሎ፣ ሓበሬታ ሕሙም የእትዉ።",
        "title": "ጥበብ BiniAI — ስማርት ሆስፒታልን ላብራቶርን AI (7 ቋንቋታት)",
        "back": "← ናብ ዳሽቦርድ ተመለስ",
        "select_lang": "1. ቋንቋ ምረጽ (7 Neural Voices)",
        "mrn": "መለለዪ MRN",
        "full_name": "ምሉእ ስም (ንኣብነት፡ ሃይለ ገብረ)",
        "age": "ዕድመ",
        "gender": "ጾታ",
        "phone": "ስልኪ (+2519...)",
        "symptoms": "ምልክታት ሕማም (ንኣብነት፡ ረስኒ፣ ሕማም ርእሲ...)",
        "specialty": "ዓውዲ ሕክምና",
        "test_name": "መርመራ ላብራቶሪ",
        "result_val": "ውጽኢት መርመራ (Positive ወይ 185 mg/dL)",
        "ref_range": "ንቡር መጠን (70 - 110)",
        "ai_flag": "ገምጋም AI",
        "normal": "ንቡር (Normal)",
        "abnormal": "⚠️ ቆላሕታ ዘድልዮ",
        "submit_btn": "+ ብAI ተንትንን መዝግብን",
        "speak_btn": "🔊 ብድምጺ ስማዕ",
        "table_title": "ዝተመዝገቡ ውጽኢታት ላብራቶሪ AI",
        "ai_advice_normal": "ሰላም {name}። ውጽኢት መርመራኹም {test} {res} ኮይኑ ኣብ ንቡር ደረጃ ይርከብ። ምኽሪ ሓኪምኩም ተኸታተሉ።",
        "ai_advice_abnormal": "ህጹጽ መተሓሳሰቢ ንሕሙም {name}። ውጽኢት መርመራ {test} {res} ካብ ንቡር ወጻኢ ስለዝኾነ ብቕልጡፍ ሓኪምኩም ተወከሱ።"
    },
    "aa": {
        "dir": "ltr",
        "name": "Qafar af (Afar)",
        "greeting": "Nabad! Tibeb BiniAI Smart Hospital fan nagaa gexxeenih. Qafar af doorimeh, biyaakita oyti culus.",
        "title": "Tibeb BiniAI — Smart Hospital kee AI Laaboraatoori (7 Afitte)",
        "back": "← Daashboordi fan gac",
        "select_lang": "1. Af Doorit (7 Neural Voices)",
        "mrn": "MRN Lamma",
        "full_name": "Migaq Inkih (Ceedo: Ali Mohamed)",
        "age": "Karma",
        "gender": "Say/Lab",
        "phone": "Bilbila (+2519...)",
        "symptoms": "Biyaak Astooti (Ceedo: Moyya biyaak, niqna...)",
        "specialty": "Qaafiyat Exxa",
        "test_name": "Laab Fokkaaqo",
        "result_val": "Fokkaaqo Xalu (Positive hinnay 185 mg/dL)",
        "ref_range": "Qaada Caddo (70 - 110)",
        "ai_flag": "AI Cisaab",
        "normal": "Qaada (Normal)",
        "abnormal": "⚠️ Meesi / Tuxxiq",
        "submit_btn": "+ AI-lluk Fokkaaq",
        "speak_btn": "🔊 Oobbi (Voice)",
        "table_title": "AI Laaboraatoori Xalu",
        "ai_advice_normal": "Nabad {name}. Ku fokkaaqo xalu {test} {res} kinni, qaada caddol yan. Doktor fayla kataat.",
        "ai_advice_abnormal": "Sissik meesi {name}-h. Ku fokkaaqo xalu {test} {res} qaada caddok daga kinni, sissikuk doktor tablen."
    },
    "ar": {
        "dir": "rtl",
        "name": "العربية (Arabic)",
        "greeting": "مرحباً بكم في مستشفى طيبب بيني الذكي. تم تفعيل اللغة العربية، يرجى إدخال بيانات المريض.",
        "title": "طيبب BiniAI — المستشفى الذكي والمختبر بـ 7 لغات",
        "back": "→ العودة إلى لوحة التحكم",
        "select_lang": "1. اختر اللغة (7 Neural Voices)",
        "mrn": "رقم ملف المريض (MRN)",
        "full_name": "الاسم الكامل (مثال: أحمد علي)",
        "age": "العمر",
        "gender": "الجنس",
        "phone": "رقم الهاتف (+2519...)",
        "symptoms": "الأعراض (مثال: حمى، صداع، سعال...)",
        "specialty": "التخصص الطبي",
        "test_name": "الفحص المخبري",
        "result_val": "نتيجة الفحص (Positive أو 185 mg/dL)",
        "ref_range": "المعدل الطبيعي (70 - 110)",
        "ai_flag": "تقييم الذكاء الاصطناعي",
        "normal": "طبيعي (Normal)",
        "abnormal": "⚠️ غير طبيعي / تنبيه",
        "submit_btn": "+ تحليل وتسجيل بالذكاء الاصطناعي",
        "speak_btn": "🔊 استمع (صوت)",
        "table_title": "نتائج المختبر المسجلة بالذكاء الاصطناعي",
        "ai_advice_normal": "مرحباً {name}. نتيجة فحص {test} هي {res} وهي ضمن المعدل الطبيعي. نتمنى لك الصحة.",
        "ai_advice_abnormal": "تنبيه عاجل للمريض {name}. نتيجة فحص {test} هي {res} وتتطلب مراجعة الطبيب فوراً."
    }
}

SPECIALTIES_DATA = [
    ("1. Emergency & ICU (ድንገተኛ እና ጽኑ ህሙማን)", "8 - 12 Specialists", "AI Vital Signs Early Warning & Triage"),
    ("2. Internal Medicine (የውስጥ ደዌ)", "10 - 15 Specialists", "NCD Tracking & AI Drug-Interaction Check"),
    ("3. General & Specialized Surgery (ቀዶ ጥገና)", "8 - 14 Surgeons", "Pre/Post-Op Risk & Recovery Analytics"),
    ("4. OB/GYN & Pediatrics (የእናቶችና ህጻናት)", "10 - 16 Specialists", "ANC Maternal Risk & Neonatal Growth AI"),
    ("5. Radiology & Imaging (ራዲዮሎጂ)", "4 - 6 Radiologists", "AI Medical Image Anomaly Detection"),
    ("6. Clinical Pathology & Lab (ላብራቶሪ)", "3 - 5 Pathologists", "AI Lab Auto-Verification & Pattern Alert"),
    ("7. Anesthesiology (ሰመመን)", "5 - 8 Anesthesiologists", "Real-Time Intraoperative Oxygen & ECG AI"),
    ("8. Ophthalmology, ENT & Dermatology", "6 - 9 Specialists", "AI Retinal & Dermoscopic Image Screening"),
    ("9. Neurology & Psychiatry (ነርቭ እና አእምሮ)", "4 - 6 Specialists", "Neuro-Cognitive & Behavioral Assessment AI"),
    ("10. General Practitioners - GPs (ጠቅላላ ሐኪሞች)", "15 - 25 Doctors", "AI Symptom Checker & Smart Queue Routing")
]

LAB_TESTS = [
    "Hematology: CBC (Complete Blood Count)",
    "Hematology: ESR & Coagulation (PT/INR)",
    "Chemistry: FBS / RBS / HbA1c (Diabetes)",
    "Chemistry: LFT (ALT, AST, Bilirubin)",
    "Chemistry: RFT (Creatinine, Urea)",
    "Chemistry: Lipid Profile & Troponin",
    "Infectious: Malaria (Blood Film / RDT)",
    "Infectious: HIV 1/2, HBsAg, HCV",
    "Infectious: Widal, Weil-Felix, H. Pylori",
    "Microbiology: GeneXpert TB & Cultures",
    "Hormones: Thyroid (TSH, T3, T4) & Beta-hCG",
    "Urinalysis & Stool Microscopy"
]

# ==============================================================================
# 3. HTML TEMPLATE (MODELED AFTER DIRE DAWA REFERRAL & SMART HOSPITAL UI)
# ==============================================================================
AI_HOSPITAL_HTML = """
<!DOCTYPE html>
<html lang="{{ lang }}" dir="{{ t['dir'] }}">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{ t['title'] }}</title>
    <style>
        body { font-family: 'Segoe UI', Tahoma, sans-serif; background: #0b1120; color: #f8fafc; margin: 0; }
        header { background: #1e293b; padding: 14px 24px; display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; border-bottom: 1px solid #334155; gap: 10px; }
        header h1 { margin: 0; font-size: 18px; color: #38bdf8; }
        .back-btn { background: #475569; color: #fff; padding: 8px 14px; border-radius: 6px; text-decoration: none; font-size: 13px; font-weight: bold; }
        .container { max-width: 1180px; margin: 22px auto; padding: 0 18px; }
        .panel { background: #1e293b; padding: 22px; border-radius: 12px; border: 1px solid #334155; margin-bottom: 22px; }
        .panel h2 { margin-top: 0; font-size: 16px; color: #38bdf8; border-bottom: 1px solid #334155; padding-bottom: 10px; }
        .lang-grid { display: flex; flex-wrap: wrap; gap: 10px; margin-bottom: 20px; }
        .lang-pill { padding: 10px 18px; border-radius: 8px; border: 1px solid #475569; background: #0f172a; color: #e2e8f0; text-decoration: none; font-weight: bold; font-size: 14px; cursor: pointer; transition: 0.2s; }
        .lang-pill:hover { border-color: #38bdf8; }
        .lang-pill.active { background: #0284c7; color: #fff; border-color: #38bdf8; box-shadow: 0 0 12px rgba(2,132,199,0.5); }
        .form-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(230px, 1fr)); gap: 14px; }
        .field label { display: block; font-size: 12px; color: #94a3b8; margin-bottom: 5px; font-weight: bold; }
        input, select, textarea { width: 100%; padding: 11px; border-radius: 8px; border: 1px solid #475569; background: #0f172a; color: #fff; box-sizing: border-box; font-size: 14px; }
        .btn-submit { width: 100%; padding: 13px; background: #16a34a; color: #fff; border: none; border-radius: 8px; font-weight: bold; font-size: 15px; cursor: pointer; margin-top: 14px; }
        .btn-submit:hover { background: #15803d; }
        .btn-voice { background: #0284c7; color: #fff; border: none; padding: 7px 12px; border-radius: 6px; cursor: pointer; font-weight: bold; font-size: 12px; }
        .btn-voice:hover { background: #0369a1; }
        table { width: 100%; border-collapse: collapse; font-size: 13px; margin-top: 12px; }
        th, td { padding: 11px; text-align: start; border-bottom: 1px solid #334155; vertical-align: middle; }
        th { color: #94a3b8; background: #0f172a; }
        .badge-alert { background: #7f1d1d; color: #fecaca; padding: 4px 8px; border-radius: 5px; font-weight: bold; }
        .badge-ok { background: #064e3b; color: #6ee7b7; padding: 4px 8px; border-radius: 5px; font-weight: bold; }
        #voiceToast { position: fixed; bottom: 20px; right: 20px; background: #0284c7; color: #fff; padding: 12px 18px; border-radius: 10px; font-size: 13px; font-weight: bold; box-shadow: 0 8px 20px rgba(0,0,0,0.5); display: none; z-index: 9999; }
    </style>
</head>
<body>
    <header>
        <h1>🏥 {{ t['title'] }}</h1>
        <div>
            <a href="/ai_reminders?lang={{ lang }}" class="back-btn" style="background:#059669;margin-right:6px;">💊 AI Reminders</a>
            <a href="/dashboard" class="back-btn">{{ t['back'] }}</a>
        </div>
    </header>

    <div class="container">
        <div class="panel">
            <h2>{{ t['select_lang'] }}</h2>
            <div class="lang-grid">
                <a href="/ai_hospital?lang=am&greet=1" class="lang-pill {{ 'active' if lang == 'am' else '' }}">አማርኛ (Amharic)</a>
                <a href="/ai_hospital?lang=en&greet=1" class="lang-pill {{ 'active' if lang == 'en' else '' }}">English</a>
                <a href="/ai_hospital?lang=om&greet=1" class="lang-pill {{ 'active' if lang == 'om' else '' }}">Afaan Oromoo</a>
                <a href="/ai_hospital?lang=so&greet=1" class="lang-pill {{ 'active' if lang == 'so' else '' }}">Af-Soomaali</a>
                <a href="/ai_hospital?lang=ti&greet=1" class="lang-pill {{ 'active' if lang == 'ti' else '' }}">ትግርኛ (Tigrinya)</a>
                <a href="/ai_hospital?lang=aa&greet=1" class="lang-pill {{ 'active' if lang == 'aa' else '' }}">Qafar af (Afar)</a>
                <a href="/ai_hospital?lang=ar&greet=1" class="lang-pill {{ 'active' if lang == 'ar' else '' }}">العربية (Arabic)</a>
                <button type="button" class="btn-voice" style="padding:10px 16px;" onclick="speakText({{ t['greeting']|tojson }}, '{{ lang }}')">🔊 {{ t['speak_btn'] }}</button>
            </div>

            <form method="POST" action="/add_ai_lab">
                <input type="hidden" name="lang" value="{{ lang }}">
                <div class="form-grid">
                    <div class="field">
                        <label>{{ t['mrn'] }}</label>
                        <input type="text" name="mrn" placeholder="P-101" required>
                    </div>
                    <div class="field">
                        <label>{{ t['full_name'] }}</label>
                        <input type="text" name="patient_name" placeholder="..." required>
                    </div>
                    <div class="field">
                        <label>{{ t['age'] }} & {{ t['gender'] }}</label>
                        <div style="display:flex;gap:8px;">
                            <input type="number" name="age" placeholder="30" value="30" style="width:45%;">
                            <select name="gender" style="width:55%;">
                                <option value="Male">Male / ወንድ</option>
                                <option value="Female">Female / ሴት</option>
                            </select>
                        </div>
                    </div>
                    <div class="field">
                        <label>{{ t['phone'] }}</label>
                        <input type="text" name="phone" placeholder="+2519...">
                    </div>
                    <div class="field">
                        <label>{{ t['specialty'] }}</label>
                        <select name="specialty">
                            {% for sp in specialties %}
                            <option value="{{ sp[0] }}">{{ sp[0] }}</option>
                            {% endfor %}
                        </select>
                    </div>
                    <div class="field">
                        <label>{{ t['test_name'] }}</label>
                        <select name="test_name">
                            {% for tst in lab_tests %}
                            <option value="{{ tst }}">{{ tst }}</option>
                            {% endfor %}
                        </select>
                    </div>
                    <div class="field">
                        <label>{{ t['result_val'] }}</label>
                        <input type="text" name="result_val" placeholder="Positive / 185 mg/dL" required>
                    </div>
                    <div class="field">
                        <label>{{ t['ref_range'] }}</label>
                        <input type="text" name="ref_range" value="70 - 110" required>
                    </div>
                </div>
                <div class="field" style="margin-top:12px;">
                    <label>{{ t['symptoms'] }}</label>
                    <input type="text" name="symptoms" placeholder="...">
                </div>
                <button type="submit" class="btn-submit">{{ t['submit_btn'] }}</button>
            </form>
        </div>

        <div class="panel">
            <h2>{{ t['table_title'] }}</h2>
            <table>
                <tr>
                    <th>MRN</th>
                    <th>{{ t['full_name'] }}</th>
                    <th>{{ t['test_name'] }}</th>
                    <th>{{ t['result_val'] }}</th>
                    <th>{{ t['ai_flag'] }}</th>
                    <th>Voice ({{ lang.upper() }})</th>
                </tr>
                {% for r in records %}
                <tr>
                    <td><strong>{{ r['mrn'] }}</strong></td>
                    <td>{{ r['patient_name'] }}</td>
                    <td>{{ r['test_name'] }}</td>
                    <td>{{ r['result_val'] }} <span style="color:#94a3b8;font-size:11px;">({{ r['ref_range'] }})</span></td>
                    <td>
                        {% if r['ai_flag'] == 'Abnormal' %}
                        <span class="badge-alert">{{ t['abnormal'] }}</span>
                        {% else %}
                        <span class="badge-ok">{{ t['normal'] }}</span>
                        {% endif %}
                    </td>
                    <td>
                        <button type="button" class="btn-voice" onclick="speakText({{ r['spoken_msg']|tojson }}, '{{ lang }}')">{{ t['speak_btn'] }}</button>
                    </td>
                </tr>
                {% endfor %}
            </table>
        </div>
    </div>

    <div id="voiceToast">🔊 Speaking...</div>
    <audio id="ttsPlayer"></audio>

    <script>
        function speakText(text, lang) {
            const toast = document.getElementById("voiceToast");
            toast.innerText = "🔊 Speaking (" + lang.toUpperCase() + ")...";
            toast.style.display = "block";

            fetch("/api/speak", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ text: text, lang: lang })
            })
            .then(res => {
                if (!res.ok) throw new Error("Server TTS fallback");
                return res.blob();
            })
            .then(blob => {
                const url = URL.createObjectURL(blob);
                const player = document.getElementById("ttsPlayer");
                player.src = url;
                player.onended = () => { toast.style.display = "none"; };
                player.play().catch(() => {
                    toast.style.display = "none";
                    browserFallback(text, lang);
                });
            })
            .catch(() => {
                toast.style.display = "none";
                browserFallback(text, lang);
            });
        }

        function browserFallback(text, lang) {
            if (!("speechSynthesis" in window)) return;
            window.speechSynthesis.cancel();
            const u = new SpeechSynthesisUtterance(text);
            const map = { am: "am-ET", ti: "am-ET", en: "en-US", om: "sw-KE", aa: "sw-KE", so: "so-SO", ar: "ar-SA" };
            u.lang = map[lang] || "en-US";
            window.speechSynthesis.speak(u);
        }

        {% if auto_speak %}
        window.addEventListener("load", () => {
            setTimeout(() => {
                speakText({{ auto_speak|tojson }}, "{{ lang }}");
            }, 400);
        });
        {% endif %}
    </script>
</body>
</html>
"""

@tibeb_ai_bp.route("/ai_hospital")
def ai_hospital_page():
    if "user" not in session:
        return redirect("/")
    _ensure_tables()
    lang = request.args.get("lang") or session.get("lang", "am")
    if lang not in LANG_DATA:
        lang = "am"
    session["lang"] = lang
    t = LANG_DATA[lang]
    tenant_id = session.get("tenant_id", 1)

    db = _get_db()
    rows = db.execute("SELECT * FROM ai_lab_orders WHERE tenant_id = ? ORDER BY id DESC LIMIT 25", (tenant_id,)).fetchall()
    db.close()

    records = []
    for r in rows:
        d = _row_to_dict(r)
        template = t["ai_advice_abnormal"] if d.get("ai_flag") == "Abnormal" else t["ai_advice_normal"]
        d["spoken_msg"] = template.format(
            name=d.get("patient_name", ""),
            test=d.get("test_name", ""),
            res=d.get("result_val", "")
        )
        records.append(d)

    auto_speak = None
    if request.args.get("greet") == "1":
        auto_speak = t["greeting"]
    elif session.get("last_ai_spoken"):
        auto_speak = session.pop("last_ai_spoken")

    return render_template_string(
        AI_HOSPITAL_HTML,
        t=t,
        lang=lang,
        specialties=SPECIALTIES_DATA,
        lab_tests=LAB_TESTS,
        records=records,
        auto_speak=auto_speak
    )

@tibeb_ai_bp.route("/add_ai_lab", methods=["POST"])
def add_ai_lab():
    if "user" not in session:
        return redirect("/")
    _ensure_tables()
    tenant_id = session.get("tenant_id", 1)
    lang = request.form.get("lang") or session.get("lang", "am")
    if lang not in LANG_DATA:
        lang = "am"
    session["lang"] = lang
    t = LANG_DATA[lang]

    patient_name = request.form.get("patient_name", "").strip()
    test_name = request.form.get("test_name", "").strip()
    result_val = request.form.get("result_val", "").strip()
    ref_range = request.form.get("ref_range", "70 - 110").strip()

    ai_flag = "Normal"
    if any(k in result_val.lower() for k in ["positive", "pos", "reactive", "high", "critical", "185", "200", "300"]):
        ai_flag = "Abnormal"

    db = _get_db()
    db.execute(
        """INSERT INTO ai_lab_orders 
           (tenant_id, mrn, patient_name, specialty, lab_category, test_name, result_val, ref_range, ai_flag, created_at) 
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            tenant_id,
            request.form.get("mrn", "P-101"),
            patient_name,
            request.form.get("specialty", "General"),
            "AI Lab",
            test_name,
            result_val,
            ref_range,
            ai_flag,
            datetime.now().strftime("%Y-%m-%d %H:%M")
        )
    )
    db.commit()
    db.close()

    template = t["ai_advice_abnormal"] if ai_flag == "Abnormal" else t["ai_advice_normal"]
    session["last_ai_spoken"] = template.format(name=patient_name, test=test_name, res=result_val)
    _log_action(session["user"], f"AI Lab ({lang}): {test_name} for {patient_name}", tenant_id)
    return redirect(f"/ai_hospital?lang={lang}")

# ==============================================================================
# 4. 7-LANGUAGE MEDICATION & APPOINTMENT REMINDERS
# ==============================================================================
REMINDER_HTML = """
<!DOCTYPE html>
<html lang="{{ lang }}" dir="{{ t['dir'] }}">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Tibeb BiniAI — AI Reminders (7 Languages)</title>
    <style>
        body { font-family: 'Segoe UI', Tahoma, sans-serif; background: #0b1120; color: #f8fafc; margin: 0; }
        header { background: #1e293b; padding: 14px 24px; display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; border-bottom: 1px solid #334155; gap: 10px; }
        header h1 { margin: 0; font-size: 18px; color: #38bdf8; }
        .back-btn { background: #475569; color: #fff; padding: 8px 14px; border-radius: 6px; text-decoration: none; font-size: 13px; font-weight: bold; }
        .container { max-width: 1180px; margin: 22px auto; padding: 0 18px; }
        .panel { background: #1e293b; padding: 20px; border-radius: 12px; border: 1px solid #334155; margin-bottom: 20px; }
        .lang-grid { display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 16px; }
        .lang-pill { padding: 8px 14px; border-radius: 8px; border: 1px solid #475569; background: #0f172a; color: #e2e8f0; text-decoration: none; font-weight: bold; font-size: 13px; }
        .lang-pill.active { background: #0284c7; color: #fff; border-color: #38bdf8; }
        .grid-form { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 10px; margin-bottom: 14px; }
        input, select { padding: 10px; border-radius: 6px; border: 1px solid #475569; background: #0f172a; color: #fff; width: 100%; box-sizing: border-box; }
        button { padding: 10px 16px; background: #16a34a; color: #fff; border: none; border-radius: 6px; cursor: pointer; font-weight: bold; }
        table { width: 100%; border-collapse: collapse; font-size: 13px; }
        th, td { padding: 10px; text-align: start; border-bottom: 1px solid #334155; }
        th { color: #94a3b8; background: #0f172a; }
    </style>
</head>
<body>
    <header>
        <h1>💊 Tibeb BiniAI — AI Medication & Appointment Alerts (7 Languages)</h1>
        <div>
            <a href="/ai_hospital?lang={{ lang }}" class="back-btn" style="background:#0284c7;margin-right:6px;">🔬 AI Lab</a>
            <a href="/dashboard" class="back-btn">{{ t['back'] }}</a>
        </div>
    </header>
    <div class="container">
        <div class="panel">
            <div class="lang-grid">
                <a href="/ai_reminders?lang=am" class="lang-pill {{ 'active' if lang == 'am' else '' }}">አማርኛ</a>
                <a href="/ai_reminders?lang=en" class="lang-pill {{ 'active' if lang == 'en' else '' }}">English</a>
                <a href="/ai_reminders?lang=om" class="lang-pill {{ 'active' if lang == 'om' else '' }}">Afaan Oromoo</a>
                <a href="/ai_reminders?lang=so" class="lang-pill {{ 'active' if lang == 'so' else '' }}">Af-Soomaali</a>
                <a href="/ai_reminders?lang=ti" class="lang-pill {{ 'active' if lang == 'ti' else '' }}">ትግርኛ</a>
                <a href="/ai_reminders?lang=aa" class="lang-pill {{ 'active' if lang == 'aa' else '' }}">Qafar af</a>
                <a href="/ai_reminders?lang=ar" class="lang-pill {{ 'active' if lang == 'ar' else '' }}">العربية</a>
            </div>
            <form method="POST" action="/add_med_reminder" class="grid-form">
                <input type="hidden" name="lang" value="{{ lang }}">
                <input type="text" name="mrn" placeholder="MRN (P-101)" required>
                <input type="text" name="patient_name" placeholder="{{ t['full_name'] }}" required>
                <input type="text" name="phone" placeholder="{{ t['phone'] }}" required>
                <input type="text" name="doctor_name" placeholder="Doctor Name" required>
                <input type="text" name="med_name" placeholder="Medication (e.g. Amoxicillin 500mg)" required>
                <input type="text" name="schedule" placeholder="Every 8 Hours" required>
                <button type="submit">+ Save & Generate Voice Alert</button>
            </form>
            <table>
                <tr><th>MRN</th><th>Patient</th><th>Medication</th><th>AI Message ({{ lang.upper() }})</th><th>Voice</th></tr>
                {% for m in meds %}
                <tr>
                    <td>{{ m['mrn'] }}</td>
                    <td>{{ m['patient_name'] }}</td>
                    <td>{{ m['med_name'] }} ({{ m['schedule'] }})</td>
                    <td>{{ m['patient_msg'] }}</td>
                    <td><button type="button" style="background:#0284c7;" onclick="speakMed({{ m['patient_msg']|tojson }}, '{{ lang }}')">🔊 {{ t['speak_btn'] }}</button></td>
                </tr>
                {% endfor %}
            </table>
        </div>
    </div>
    <audio id="medPlayer"></audio>
    <script>
        function speakMed(text, lang) {
            fetch("/api/speak", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ text: text, lang: lang })
            })
            .then(r => r.blob())
            .then(b => {
                const p = document.getElementById("medPlayer");
                p.src = URL.createObjectURL(b);
                p.play();
            });
        }
    </script>
</body>
</html>
"""

def _gen_med_msg(lang, patient, med, sched):
    msgs = {
        "am": f"ጤና ይስጥልኝ {patient}፣ መድኃኒትዎን {med} {sched} መውሰድዎን አይርሱ።",
        "en": f"Hello {patient}, please remember to take your medication {med} {sched}.",
        "om": f"Akkam {patient}, qoricha keessan {med} {sched} fudhachuu hin dagatinaa.",
        "so": f"Salaan {patient}, ha illoobin inaad qaadato daawadaada {med} {sched}.",
        "ti": f"ሰላም {patient}፣ መድሓኒትኩም {med} {sched} ምውሳድ ኣይትረስዑ።",
        "aa": f"Nabad {patient}, ku daawa {med} {sched} taqabem ma hawween.",
        "ar": f"مرحباً {patient}، يرجى تذكر تناول دوائك {med} {sched}."
    }
    return msgs.get(lang, msgs["am"])

@tibeb_reminder_bp.route("/ai_reminders")
def ai_reminders_page():
    if "user" not in session:
        return redirect("/")
    _ensure_tables()
    lang = request.args.get("lang") or session.get("lang", "am")
    if lang not in LANG_DATA:
        lang = "am"
    session["lang"] = lang
    tenant_id = session.get("tenant_id", 1)

    db = _get_db()
    rows = db.execute("SELECT * FROM ai_med_reminders WHERE tenant_id = ? ORDER BY id DESC LIMIT 20", (tenant_id,)).fetchall()
    db.close()

    meds = [_row_to_dict(r) for r in rows]
    return render_template_string(REMINDER_HTML, t=LANG_DATA[lang], lang=lang, meds=meds)

@tibeb_reminder_bp.route("/add_med_reminder", methods=["POST"])
def add_med_reminder():
    if "user" not in session:
        return redirect("/")
    _ensure_tables()
    tenant_id = session.get("tenant_id", 1)
    lang = request.form.get("lang") or session.get("lang", "am")
    patient = request.form.get("patient_name", "").strip()
    med = request.form.get("med_name", "").strip()
    sched = request.form.get("schedule", "").strip()
    msg = _gen_med_msg(lang, patient, med, sched)

    db = _get_db()
    db.execute(
        """INSERT INTO ai_med_reminders 
           (tenant_id, mrn, patient_name, phone, doctor_name, med_name, schedule, duration_days, patient_msg, doctor_msg, status, created_at) 
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            tenant_id,
            request.form.get("mrn", "P-101"),
            patient,
            request.form.get("phone", ""),
            request.form.get("doctor_name", "Doctor"),
            med,
            sched,
            7,
            msg,
            f"Doctor Alert: {patient} ({med})",
            "Active",
            datetime.now().strftime("%Y-%m-%d %H:%M")
        )
    )
    db.commit()
    db.close()
    return redirect(f"/ai_reminders?lang={lang}")
