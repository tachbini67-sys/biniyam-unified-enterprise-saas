# ==============================================================================
# ጥበብ BiniAI (Tibeb BiniAI v6.0) - ባለ 7 ቋንቋ Neural Voice, AI Lab & Reminders
# 7 ቋንቋዎች: አማርኛ, Afaan Oromoo, Qafaraf (አፋርኛ), Soomaali, ትግርኛ, العربية, English
# Includes tts_bp + tibeb_ai_bp + tibeb_reminder_bp (100% Compatible with app.py)
# ==============================================================================

import os
import io
import re
import asyncio
import traceback
import urllib.parse
import urllib.request
import json
from datetime import datetime
from flask import Blueprint, request, session, redirect, render_template_string, Response, jsonify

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

LANG_UI = {
    "am": {
        "dir": "ltr",
        "title": "ጥበብ BiniAI — ባለ 7 ቋንቋ ላብራቶሪ እና 10 ስፔሻሊስቶች",
        "rem_title": "ጥበብ BiniAI — የመድኃኒት እና የቀጠሮ AI መልእክት አስተላላፊ",
        "back": "← ወደ ዳሽቦርድ",
        "lab_t": "🔬 በAI የሚመራ ላብራቶሪ (10 ስፔሻሊስቶች)",
        "rem_t": "💊 የመድኃኒት እና የቀጠሮ AI መልእክት",
        "speak": "🔊 ድምፅ ስማ",
        "high": "⚠️ ከመደበኛ በላይ",
        "ok": "✅ መደበኛ",
        "mrn": "የታካሚ MRN",
        "pname": "የታካሚ ሙሉ ስም",
        "res": "ውጤት (ለምሳሌ 185 ወይም Positive)",
        "ref": "መደበኛ መጠን (70-110)",
        "btn": "+ በAI ተንትን"
    },
    "om": {
        "dir": "ltr",
        "title": "Tibeb BiniAI — Laaboraatoorii AI fi Ispeeshaalistoota 10 (Afaan 7)",
        "rem_title": "Tibeb BiniAI — Hordoffii Qorichaa fi Beellamaa AI",
        "back": "← Daashboordii",
        "lab_t": "🔬 Laaboraatoorii AI fi Ispeeshaalistoota 10",
        "rem_t": "💊 Hordoffii Qorichaa fi Beellamaa",
        "speak": "🔊 Dhaggeeffadhu",
        "high": "⚠️ Idilee Ol",
        "ok": "✅ Idilee",
        "mrn": "Lakkoofsa MRN",
        "pname": "Maqaa Dhukkubsataa",
        "res": "Bu'aa Qorannoo",
        "ref": "Sadarkaa Idilee",
        "btn": "+ AI'n Xiinxali"
    },
    "aa": {
        "dir": "ltr",
        "title": "Tibeb BiniAI — Qafaraf AI Laaboraatoorii kee 10 Experti",
        "rem_title": "Tibeb BiniAI — Diwa kee Beellam AI Farmo",
        "back": "← Daashboordii",
        "lab_t": "🔬 Qafaraf AI Laaboraatoorii kee 10 Experti",
        "rem_t": "💊 Diwa kee Beellam Katayyu",
        "speak": "🔊 Oobbi (Voice)",
        "high": "⚠️ Qadigaak Daga",
        "ok": "✅ Qadiga (Normal)",
        "mrn": "Biyaakita MRN",
        "pname": "Biyaakita Migaaq",
        "res": "Fokkaaqo Xalu",
        "ref": "Qadiga Caddi",
        "btn": "+ AI-lluk Fokkaaq"
    },
    "so": {
        "dir": "ltr",
        "title": "Tibeb BiniAI — Shaybaarka AI & 10 Takhasus (7 Luqadood)",
        "rem_title": "Tibeb BiniAI — Xasuusiyaha Daawada & Ballanta",
        "back": "← Dashboard",
        "lab_t": "🔬 Shaybaarka AI & 10 Takhasus",
        "rem_t": "💊 Dabagalka Daawada & Ballanta",
        "speak": "🔊 Dhageyso",
        "high": "⚠️ Aan Caadi Ahayn",
        "ok": "✅ Caadi",
        "mrn": "Aqoonsiga MRN",
        "pname": "Magaca Bukaanka",
        "res": "Natiijada Baaritaanka",
        "ref": "Heerka Caadiga ah",
        "btn": "+ Ku Falanqee AI"
    },
    "ti": {
        "dir": "ltr",
        "title": "ጥበብ BiniAI — ብ7 ቋንቋታት ላብራቶሪ 10 ስፔሻሊስትን",
        "rem_title": "ጥበብ BiniAI — መዘኻኸሪ መድሓኒትን ቆጸራን",
        "back": "← ዳሽቦርድ",
        "lab_t": "🔬 ላብራቶሪ AI 10 ስፔሻሊስትን",
        "rem_t": "💊 ክትትል መድሓኒትን ቆጸራን",
        "speak": "🔊 ድምጺ ስማዕ",
        "high": "⚠️ ካብ ንቡር ወጻኢ",
        "ok": "✅ ንቡር",
        "mrn": "መለለዪ MRN",
        "pname": "ምሉእ ስም ሕሙም",
        "res": "ውጽኢት መርመራ",
        "ref": "ንቡር መጠን",
        "btn": "+ ብAI ተንትን"
    },
    "ar": {
        "dir": "rtl",
        "title": "طيبب BiniAI — المختبر الذكي و 10 تخصصات (7 لغات)",
        "rem_title": "طيبب BiniAI — تذكير الأدوية والمواعيد الذكي",
        "back": "→ لوحة التحكم",
        "lab_t": "🔬 المختبر الذكي و 10 تخصصات طبية",
        "rem_t": "💊 متابعة الأدوية والمواعيد",
        "speak": "🔊 استمع",
        "high": "⚠️ غير طبيعي",
        "ok": "✅ طبيعي",
        "mrn": "رقم الملف MRN",
        "pname": "اسم المريض",
        "res": "نتيجة الفحص",
        "ref": "المعدل الطبيعي",
        "btn": "+ تحليل بالذكاء الاصطناعي"
    },
    "en": {
        "dir": "ltr",
        "title": "Tibeb BiniAI — 7-Lang AI Lab & 10 Specialists",
        "rem_title": "Tibeb BiniAI — AI Medication & Appointment Alerts",
        "back": "← Dashboard",
        "lab_t": "🔬 AI Lab & 10 Medical Specialists",
        "rem_t": "💊 AI Medication & Appointment Tracker",
        "speak": "🔊 Listen",
        "high": "⚠️ Abnormal",
        "ok": "✅ Normal",
        "mrn": "Patient MRN",
        "pname": "Patient Full Name",
        "res": "Result Value",
        "ref": "Reference Range",
        "btn": "+ Analyze with AI"
    }
}

SPECIALTIES = [
    ("1. Emergency & ICU (ድንገተኛ እና ጽኑ ህሙማን)", "8-12 Specialists", "AI Vital Signs Early Warning"),
    ("2. Internal Medicine (የውስጥ ደዌ)", "10-15 Specialists", "NCD & Drug Interaction AI"),
    ("3. General & Specialized Surgery (ቀዶ ጥገና)", "8-14 Surgeons", "Pre/Post-Op Risk Analytics"),
    ("4. OB/GYN & Pediatrics (እናቶችና ህጻናት)", "10-16 Specialists", "Maternal & Neonatal Growth AI"),
    ("5. Radiology & Imaging (ራዲዮሎጂ)", "4-6 Radiologists", "AI Medical Image Screening"),
    ("6. Clinical Pathology & Lab (ላብራቶሪ)", "3-5 Pathologists", "AI Lab Auto-Verification"),
    ("7. Anesthesiology (ሰመመን)", "5-8 Anesthesiologists", "Real-Time Oxygen & ECG AI"),
    ("8. Ophthalmology, ENT & Dermatology", "6-9 Specialists", "AI Retinal & Skin Screening"),
    ("9. Neurology & Psychiatry (ነርቭና አእምሮ)", "4-6 Specialists", "Neuro-Cognitive Assessment AI"),
    ("10. General Practitioners - GPs (OPD)", "15-25 Doctors", "AI Symptom & Queue Routing")
]

LAB_TESTS = [
    "Hematology: CBC (Complete Blood Count)", "Hematology: ESR / PT / INR",
    "Chemistry: LFT (ALT, AST, Bilirubin)", "Chemistry: RFT (Creatinine, Urea)",
    "Chemistry: FBS / RBS / HbA1c", "Chemistry: Lipid Profile & Troponin",
    "Hormones: Thyroid (TSH, Free T3/T4)", "Hormones: Beta-hCG, Vitamin D & B12",
    "Microbiology: Blood / Urine Culture", "Microbiology: GeneXpert (TB)",
    "Serology: HIV 1/2, HBsAg, HCV", "Serology: Widal, H. Pylori, CRP",
    "Parasitology: Urinalysis & Stool", "Parasitology: Blood Film (Malaria)",
    "Molecular & Blood Bank: PCR & ABO/Rh"
]

def row_to_dict(row):
    if isinstance(row, dict):
        return row
    try:
        return dict(row)
    except Exception:
        pass
    try:
        return {k: row[k] for k in row.keys()}
    except Exception:
        return {}

def zero_dep_translate(text, target_lang):
    if not text:
        return text
    has_geez = bool(re.search(r'[\u1200-\u137F]', text))
    gt_map = {"am": "am", "om": "om", "ti": "ti", "so": "so", "aa": "so", "ar": "ar", "en": "en"}
    dest = gt_map.get(target_lang, target_lang)

    need_trans = (has_geez and target_lang != "am") or (not has_geez and target_lang in ("am", "ti", "ar"))
    if not need_trans:
        return text

    try:
        q = urllib.parse.quote(text)
        url = f"https://translate.googleapis.com/translate_a/single?client=gtx&sl=auto&tl={dest}&dt=t&q={q}"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=4) as resp:
            raw = json.loads(resp.read().decode("utf-8"))
            translated = "".join(part[0] for part in raw[0] if part and part[0])
            if translated:
                return translated
    except Exception:
        pass
    return text

def phonetic_east_african(text, lang):
    if lang in ("om", "aa", "so"):
        t = text.replace("'", " ")
        t = re.sub(r'\b[Qq]', 'K', t)
        t = t.replace("q", "k").replace("dh", "d").replace("Dh", "D")
        t = t.replace("aa", "a").replace("ee", "e").replace("ii", "i").replace("oo", "o").replace("uu", "u")
        return t
    return text

def build_spoken_lab_text(lang, patient_name, test_name, result_val, ai_flag):
    clean_test = str(test_name or "").split(":")[-1].strip()
    is_abn = (ai_flag == "Abnormal")
    sentences = {
        "am": (
            f"ጤና ይስጥልኝ፣ የታካሚ {patient_name} የላብራቶሪ ውጤት። የምርመራው አይነት {clean_test} ሲሆን ውጤቱ {result_val} ነው። "
            + ("ማሳሰቢያ፣ ውጤቱ ከመደበኛ በላይ ስለሆነ የዶክተር ክትትል ያስፈልገዋል።" if is_abn else "ውጤቱ መደበኛ ነው።")
        ),
        "om": (
            f"Akkam, bu'aa qorannoo laaboraatoorii dhukkubsataa {patient_name}. Gosti qorannoo {clean_test}, bu'aan isaa {result_val} dha. "
            + ("Hubachiisa, bu'aan kun idilee ol waan ta'eef xiyyeeffannoo doktoraa barbaada." if is_abn else "Bu'aan kun idilee dha.")
        ),
        "aa": (
            f"Maacisse, biyaakita {patient_name} laaboraatoorii fokkaaqo xalu. Fokkaaqo {clean_test} kinni, xalu {result_val} kinni. "
            + ("Kassiisi, ta xalu qadigaak daga yanimih sababatah doktoor katayyu faxximta." if is_abn else "Ta xalu qadiga kinni.")
        ),
        "so": (
            f"Salaan, natiijada shaybaarka ee bukaanka {patient_name}. Nooca baaritaanku waa {clean_test}, natiijaduna waa {result_val}. "
            + ("Digniin, natiijadu waa mid aan caadi ahayn oo u baahan la talinta dhakhtarka." if is_abn else "Natiijadu waa mid caadi ah.")
        ),
        "ti": (
            f"ሰላም፣ ውጽኢት መርመራ ላብራቶሪ ሕሙም {patient_name}። ዓይነት መርመራ {clean_test}፣ ውጽኢቱ ድማ {result_val} እዩ። "
            + ("መጠንቀቕታ፣ እዚ ውጽኢት ካብ ንቡር ወጻኢ ስለዝኾነ ቆላሕታ ዶክተር የድልዮ።" if is_abn else "እዚ ውጽኢት ንቡር እዩ።")
        ),
        "ar": (
            f"مرحباً، نتيجة المختبر للمريض {patient_name}. نوع الفحص هو {clean_test} والنتيجة هي {result_val}. "
            + ("تنبيه، النتيجة غير طبيعية وتتطلب مراجعة الطبيب فوراً." if is_abn else "النتيجة طبيعية والحمد لله.")
        ),
        "en": (
            f"Hello, laboratory report for patient {patient_name}. Test performed is {clean_test}, and the result is {result_val}. "
            + ("Alert, this result is abnormal and requires clinical attention." if is_abn else "The result is within normal limits.")
        )
    }
    return sentences.get(lang, sentences["am"])

async def _edge_stream(text, voice):
    communicate = edge_tts.Communicate(text, voice)
    buf = bytearray()
    async for chunk in communicate.stream():
        if chunk["type"] == "audio":
            buf.extend(chunk["data"])
    return bytes(buf)

def _synthesize_mp3(text, lang):
    translated = zero_dep_translate(text, lang)
    spoken_text = phonetic_east_african(translated, lang)

    voice_chains = {
        "am": ["am-ET-MekdesNeural", "am-ET-AmehaNeural"],
        "ti": ["am-ET-MekdesNeural", "am-ET-AmehaNeural"],
        "so": ["so-SO-UbaxNeural", "en-KE-AsiliaNeural", "sw-KE-ZuriNeural", "id-ID-GadisNeural"],
        "om": ["en-KE-AsiliaNeural", "sw-KE-ZuriNeural", "id-ID-GadisNeural", "en-NG-EzinneNeural"],
        "aa": ["en-KE-AsiliaNeural", "sw-KE-ZuriNeural", "id-ID-GadisNeural", "en-NG-EzinneNeural"],
        "ar": ["ar-SA-ZariyahNeural", "ar-EG-SalmaNeural"],
        "en": ["en-US-AriaNeural", "en-GB-SoniaNeural"]
    }
    candidates = voice_chains.get(lang, ["en-US-AriaNeural"]) + ["en-KE-AsiliaNeural", "en-US-AriaNeural"]

    if edge_tts:
        for v in candidates:
            try:
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                mp3_bytes = loop.run_until_complete(_edge_stream(spoken_text, v))
                loop.close()
                if mp3_bytes and len(mp3_bytes) > 100:
                    return mp3_bytes, v
            except Exception:
                continue

    if gTTS:
        gtts_chains = {
            "am": ["am"], "ti": ["am"], "so": ["sw", "id", "en"],
            "om": ["sw", "id", "en"], "aa": ["sw", "id", "en"],
            "ar": ["ar"], "en": ["en"]
        }
        for tl in gtts_chains.get(lang, ["en"]):
            try:
                mp3_fp = io.BytesIO()
                tts = gTTS(text=spoken_text, lang=tl, slow=False)
                tts.write_to_fp(mp3_fp)
                mp3_fp.seek(0)
                data = mp3_fp.read()
                if data and len(data) > 100:
                    return data, f"gtts-{tl}"
            except Exception:
                continue
    return None, None

def _handle_speak_request():
    if request.method == "POST":
        data = request.get_json(silent=True) or {}
        text = str(data.get("text", "")).strip()
        lang = str(data.get("lang", "am")).strip()
    else:
        text = request.args.get("text", "").strip()
        lang = request.args.get("lang", "am").strip()

    if not text:
        return "No text", 400

    mp3_bytes, voice_used = _synthesize_mp3(text, lang)
    if mp3_bytes and len(mp3_bytes) > 100:
        resp = Response(mp3_bytes, mimetype="audio/mpeg")
        resp.headers["X-Voice-Used"] = voice_used or "neural"
        return resp
    return "Audio unavailable", 503

@tibeb_ai_bp.route("/api/speak", methods=["GET", "POST"])
def speak_natural():
    return _handle_speak_request()

@tts_bp.route("/api/tts", methods=["GET", "POST"])
@tts_bp.route("/tts", methods=["GET", "POST"])
def speak_tts_alias():
    return _handle_speak_request()

VOICE_JS = """
<audio id="tibebAudioPlayer" style="display:none;"></audio>
<div id="tibebFloatingSpeaker" style="position:fixed;bottom:20px;right:20px;background:#0f172a;border:2px solid #0284c7;border-radius:14px;padding:12px 16px;box-shadow:0 10px 25px rgba(0,0,0,0.6);z-index:9999;min-width:240px;">
    <div style="font-size:12px;font-weight:bold;color:#38bdf8;margin-bottom:8px;">🔊 ጥበብ AI ድምጽ (7 ቋንቋዎች)</div>
    <select id="tibebLangSelect" style="width:100%;padding:7px;border-radius:6px;background:#1e293b;color:#fff;border:1px solid #475569;margin-bottom:8px;font-size:12px;">
        <option value="am" {{ 'selected' if lang=='am' else '' }}>አማርኛ (Amharic)</option>
        <option value="om" {{ 'selected' if lang=='om' else '' }}>Afaan Oromoo (ኦሮምኛ)</option>
        <option value="ti" {{ 'selected' if lang=='ti' else '' }}>ትግርኛ (Tigrinya)</option>
        <option value="so" {{ 'selected' if lang=='so' else '' }}>Soomaali (ሶማሊኛ)</option>
        <option value="aa" {{ 'selected' if lang=='aa' else '' }}>Qafar af (አፋርኛ)</option>
        <option value="ar" {{ 'selected' if lang=='ar' else '' }}>العربية (አረብኛ)</option>
        <option value="en" {{ 'selected' if lang=='en' else '' }}>English (እንግሊዝኛ)</option>
    </select>
    <input type="text" id="tibebCustomText" placeholder="ማንኛውንም ጽሑፍ እዚህ ጻፍ..." style="width:100%;padding:7px;border-radius:6px;background:#1e293b;color:#fff;border:1px solid #475569;margin-bottom:8px;font-size:12px;box-sizing:border-box;">
    <button type="button" onclick="speakSelectedOrDefault()" style="width:100%;padding:8px;background:#0284c7;color:#fff;border:none;border-radius:6px;font-weight:bold;cursor:pointer;font-size:12px;">
        አንብብ (Speak)
    </button>
    <div id="voiceBanner" style="font-size:11px;color:#4ade80;margin-top:6px;display:none;"></div>
</div>

<script>
const DEFAULT_GREETINGS = {
    am: "ጤና ይስጥልኝ፣ ይህ የጥበብ ቢኒ AI ባለ ሰባት ቋንቋ የህክምና እና የላብራቶሪ ድምፅ አገልግሎት ነው።",
    om: "Akkam, kun tajaajila sagalee yaalaa fi laaboraatoorii Tibeb Bini AI afaan torbaan hojjetu dha.",
    ti: "ሰላም፣ እዚ ብሸውዓተ ቋንቋታት ዝሰርሕ ናይ ጥበብ ቢኒ AI ሕክምናን ላብራቶርን ድምጺ እዩ።",
    so: "Salaan, kani waa adeegga codka caafimaadka iyo shaybaarka ee Tibeb Bini AI oo ku hadla todoba luqadood.",
    aa: "Maacisse, tah Tibeb BiniAI malcina afak taamita qaafiyat kee laaboraatoorii xongolo kinni.",
    ar: "مرحباً، هذه خدمة الصوت الذكي للمختبر والمستشفى من طيبب بيني AI بسبع لغات.",
    en: "Hello, this is the Tibeb Bini AI seven-language clinical and laboratory voice assistant."
};

function showVoiceStatus(msg, isErr) {
    const b = document.getElementById('voiceBanner');
    b.style.color = isErr ? '#f87171' : '#4ade80';
    b.textContent = msg;
    b.style.display = 'block';
    clearTimeout(window._vTimer);
    window._vTimer = setTimeout(() => { b.style.display = 'none'; }, 4000);
}

function browserSpeak(text, lang) {
    if (!('speechSynthesis' in window)) {
        showVoiceStatus('Browser speech unavailable.', true);
        return;
    }
    window.speechSynthesis.cancel();
    const utter = new SpeechSynthesisUtterance(text);
    const voices = window.speechSynthesis.getVoices();
    const targetPrefixes = {
        'am': ['am-ET', 'am'],
        'ti': ['am-ET', 'am'],
        'ar': ['ar-SA', 'ar-EG', 'ar'],
        'so': ['so-SO', 'sw-KE', 'en-KE', 'en-NG', 'en'],
        'om': ['sw-KE', 'en-KE', 'en-NG', 'id-ID', 'en'],
        'aa': ['sw-KE', 'en-KE', 'en-NG', 'id-ID', 'en'],
        'en': ['en-US', 'en-GB', 'en']
    }[lang] || ['en'];

    let chosen = null;
    for (const pref of targetPrefixes) {
        chosen = voices.find(v => v.lang && v.lang.toLowerCase().startsWith(pref.toLowerCase()));
        if (chosen) break;
    }
    if (chosen) utter.voice = chosen;
    utter.lang = targetPrefixes[0];
    utter.rate = 0.95;
    showVoiceStatus('🔊 Speaking (' + lang.toUpperCase() + ')...', false);
    window.speechSynthesis.speak(utter);
}

if ('speechSynthesis' in window) {
    window.speechSynthesis.getVoices();
    window.speechSynthesis.onvoiceschanged = () => window.speechSynthesis.getVoices();
}

async function speakText(text, lang) {
    showVoiceStatus('⏳ Loading ' + lang.toUpperCase() + ' Voice...', false);
    try {
        const res = await fetch('/api/speak', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ text: text, lang: lang })
        });
        if (!res.ok) throw new Error('Server audio fallback');
        const blob = await res.blob();
        if (!blob || blob.size < 100) throw new Error('Empty audio');
        const audio = document.getElementById('tibebAudioPlayer');
        audio.pause();
        audio.src = URL.createObjectURL(blob);
        audio.onplaying = () => showVoiceStatus('🔊 Playing ' + lang.toUpperCase() + ' Neural Voice', false);
        await audio.play();
    } catch (err) {
        browserSpeak(text, lang);
    }
}

function speakSelectedOrDefault() {
    const lang = document.getElementById('tibebLangSelect').value;
    const customInput = document.getElementById('tibebCustomText').value.trim();
    const selectedText = window.getSelection().toString().trim();
    let textToRead = customInput || selectedText || DEFAULT_GREETINGS[lang] || DEFAULT_GREETINGS.am;
    speakText(textToRead, lang);
}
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
        body { font-family: 'Segoe UI', sans-serif; background: #0b1120; color: #f8fafc; margin: 0; padding-bottom: 160px; }
        header { background: #1e293b; padding: 15px 25px; display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; border-bottom: 1px solid #334155; gap: 10px; }
        header h1 { margin: 0; font-size: 18px; color: #38bdf8; }
        .langs a { color: #fff; text-decoration: none; padding: 5px 9px; border-radius: 5px; background: #0f172a; font-size: 12px; margin: 2px; display: inline-block; border: 1px solid #334155; }
        .langs a.act { background: #0284c7; font-weight: bold; border-color: #38bdf8; }
        .container { max-width: 1220px; margin: 20px auto; padding: 0 20px; }
        .panel { background: #1e293b; padding: 20px; border-radius: 12px; border: 1px solid #334155; margin-bottom: 20px; }
        .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 10px; margin-bottom: 15px; }
        input, select { padding: 10px; border-radius: 6px; border: 1px solid #475569; background: #0f172a; color: #fff; width: 100%; box-sizing: border-box; }
        button { padding: 10px 16px; background: #16a34a; color: #fff; border: none; border-radius: 6px; cursor: pointer; font-weight: bold; }
        table { width: 100%; border-collapse: collapse; font-size: 13px; }
        th, td { padding: 10px; text-align: start; border-bottom: 1px solid #334155; }
        th { color: #94a3b8; }
        .vbtn { background: #0284c7; padding: 5px 10px; font-size: 12px; border-radius: 5px; }
        .vbtn:hover { background: #0369a1; }
    </style>
</head>
<body>
    <header>
        <h1>{{ t['title'] }}</h1>
        <div class="langs">
            <a href="/ai_hospital?lang=am" class="{{ 'act' if lang=='am' else '' }}">አማርኛ</a>
            <a href="/ai_hospital?lang=om" class="{{ 'act' if lang=='om' else '' }}">Afaan Oromoo</a>
            <a href="/ai_hospital?lang=aa" class="{{ 'act' if lang=='aa' else '' }}">Qafaraf (አፋርኛ)</a>
            <a href="/ai_hospital?lang=so" class="{{ 'act' if lang=='so' else '' }}">Soomaali</a>
            <a href="/ai_hospital?lang=ti" class="{{ 'act' if lang=='ti' else '' }}">ትግርኛ</a>
            <a href="/ai_hospital?lang=ar" class="{{ 'act' if lang=='ar' else '' }}">العربية</a>
            <a href="/ai_hospital?lang=en" class="{{ 'act' if lang=='en' else '' }}">English</a>
            <a href="/dashboard" style="background:#475569;">{{ t['back'] }}</a>
        </div>
    </header>
    <div class="container">
        <div class="panel">
            <h2>{{ t['lab_t'] }}</h2>
            <form method="POST" action="/add_ai_lab" class="grid">
                <input type="text" name="mrn" placeholder="{{ t['mrn'] }} (P-101)" required>
                <input type="text" name="patient_name" placeholder="{{ t['pname'] }}" required>
                <select name="specialty">{% for s in specs %}<option>{{ s[0] }}</option>{% endfor %}</select>
                <select name="test_name">{% for tst in tests %}<option>{{ tst }}</option>{% endfor %}</select>
                <input type="text" name="result_val" placeholder="{{ t['res'] }}" required>
                <input type="text" name="ref_range" placeholder="{{ t['ref'] }}" required>
                <select name="ai_flag"><option value="Normal">{{ t['ok'] }}</option><option value="Abnormal">{{ t['high'] }}</option></select>
                <button type="submit">{{ t['btn'] }}</button>
            </form>
            <table>
                <tr><th>MRN</th><th>Patient</th><th>Test</th><th>Result</th><th>Ref</th><th>AI Status</th><th>Voice ({{ lang.upper() }})</th></tr>
                {% for r in records %}
                <tr>
                    <td>{{ r.get('mrn', '') }}</td><td>{{ r.get('patient_name', '') }}</td><td>{{ r.get('test_name', '') }}</td>
                    <td>{{ r.get('result_val', '') }}</td><td>{{ r.get('ref_range', '') }}</td>
                    <td style="color:{{ '#f87171' if r.get('ai_flag')=='Abnormal' else '#4ade80' }};font-weight:bold;">
                        {{ t['high'] if r.get('ai_flag')=='Abnormal' else t['ok'] }}
                    </td>
                    <td>
                        <button type="button" class="vbtn" data-msg="{{ r.get('spoken_msg', '') }}" onclick="speakText(this.dataset.msg, '{{ lang }}')">{{ t['speak'] }}</button>
                    </td>
                </tr>
                {% endfor %}
            </table>
        </div>
        <div class="panel">
            <h2>10 International Medical Specialties</h2>
            <table>
                <tr><th>Specialty</th><th>Staffing</th><th>AI Role</th></tr>
                {% for s in specs %}<tr><td><strong>{{ s[0] }}</strong></td><td style="color:#4ade80;">{{ s[1] }}</td><td>{{ s[2] }}</td></tr>{% endfor %}
            </table>
        </div>
    </div>
    """ + VOICE_JS + """
</body>
</html>
"""

@tibeb_ai_bp.route("/ai_hospital")
def ai_hospital_page():
    try:
        if "user" not in session: return redirect("/")
        lang = request.args.get("lang") or session.get("lang", "am")
        if lang not in LANG_UI: lang = "am"
        session["lang"] = lang
        tid = session.get("tenant_id", 1)
        from app import get_db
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
        raw_records = db.execute("SELECT * FROM ai_lab_orders WHERE tenant_id = ? ORDER BY id DESC LIMIT 25", (tid,)).fetchall()
        db.close()

        records = []
        for r in raw_records:
            item = row_to_dict(r)
            item["spoken_msg"] = build_spoken_lab_text(lang, item.get("patient_name", ""), item.get("test_name", ""), item.get("result_val", ""), item.get("ai_flag", "Normal"))
            records.append(item)

        return render_template_string(AI_HOSPITAL_HTML, t=LANG_UI[lang], lang=lang, specs=SPECIALTIES, tests=LAB_TESTS, records=records)
    except Exception:
        return f"<pre style='background:#111;color:#f87171;padding:20px;'>{traceback.format_exc()}</pre>", 500

@tibeb_ai_bp.route("/add_ai_lab", methods=["POST"])
def add_ai_lab():
    try:
        if "user" not in session: return redirect("/")
        tid = session.get("tenant_id", 1)
        res = request.form.get("result_val", "").strip()
        flag = "Abnormal" if any(k in res.lower() for k in ["positive", "reactive", "high", "critical"]) else request.form.get("ai_flag", "Normal")
        from app import get_db, log_action
        db = get_db()
        db.execute(
            "INSERT INTO ai_lab_orders (tenant_id, mrn, patient_name, specialty, lab_category, test_name, result_val, ref_range, ai_flag, created_at) VALUES (?,?,?,?,?,?,?,?,?,?)",
            (tid, request.form.get("mrn"), request.form.get("patient_name"), request.form.get("specialty"), "General", request.form.get("test_name"), res, request.form.get("ref_range"), flag, datetime.now().strftime("%Y-%m-%d %H:%M"))
        )
        db.commit()
        db.close()
        log_action(session["user"], f"AI Lab: {request.form.get('test_name')}", tid)
        return redirect("/ai_hospital")
    except Exception:
        return f"<pre style='background:#111;color:#f87171;padding:20px;'>{traceback.format_exc()}</pre>", 500

def gen_msgs(lang, p, d, med, sch, dt="", tm="", appt=False):
    if not appt:
        m = {
            "am": (f"ጤና ይስጥልኝ {p}፣ መድኃኒትዎን ({med}) {sch} መውሰድዎን አይርሱ። — ጥበብ BiniAI", f"ዶ/ር {d}፦ ለታካሚ {p} የታዘዘው {med} ({sch}) ክትትል ተጀምሯል።"),
            "om": (f"Akkam {p}, qoricha keessan ({med}) {sch} fudhachuu hin dagatinaa. — Tibeb BiniAI", f"Dr. {d}: Hordoffiin qoricha {med} ({sch}) dhukkubsataa {p}'f jalqabameera."),
            "aa": (f"Maacisse {p}, ku diwa ({med}) {sch} taaqabuh ma hawin. — Tibeb BiniAI", f"Dr. {d}: Biyaakita {p} diwa ({med}) {sch} katayyu qimbise."),
            "so": (f"Salaan {p}, ha illoobin inaad qaadato daawadaada ({med}) {sch}. — Tibeb BiniAI", f"Dr. {d}: Dabagalka daawada {med} ee bukaanka {p} waa la bilaabay."),
            "ti": (f"ሰላም {p}፣ መድሓኒትኩም ({med}) {sch} ምውሳድ ኣይትረስዑ። — ጥበብ BiniAI", f"ዶ/ር {d}፦ ንሕሙም {p} ዝተኣዘዘ {med} ({sch}) ክትትል ተጀሚሩ ኣሎ።"),
            "ar": (f"مرحباً {p}، يرجى تذكر تناول دوائك ({med}) {sch}. — طيبب BiniAI", f"د. {d}: تم تفعيل متابعة الدواء {med} للمريض {p}."),
            "en": (f"Hello {p}, reminder to take your medication ({med}) {sch}. — Tibeb BiniAI", f"Dr. {d}: Adherence tracking started for {p} ({med}).")
        }
    else:
        m = {
            "am": (f"ውድ {p}፣ ከዶ/ር {d} ጋር በ {dt} ከሰዓት {tm} የህክምና ቀጠሮ አለዎት። — ጥበብ BiniAI", f"ዶ/ር {d}፦ ታካሚ {p} በ {dt} በ {tm} ቀጠሮ ተይዞለታል።"),
            "om": (f"Kabajamoo {p}, Dr. {d} waliin gaafa {dt} sa'aatii {tm} beellama qabdu. — Tibeb BiniAI", f"Dr. {d}: Dhukkubsataan {p} gaafa {dt} sa'aatii {tm} beellama qaba."),
            "aa": (f"Maacisse {p}, Dr. {d} lih {dt} saaqat {tm} beellam litoh. — Tibeb BiniAI", f"Dr. {d}: Biyaakita {p} {dt} saaqat {tm} beellam yabbukeme."),
            "so": (f"Mudane {p}, waxaad ballan la leedahay Dr. {d} taariikhda {dt} saacadda {tm}.", f"Dr. {d}: Bukaanka {p} wuxuu ballan leeyahay {dt} saacadda {tm}."),
            "ti": (f"ዝኸበርኩም {p}፣ ምስ ዶ/ር {d} ዕለት {dt} ሰዓት {tm} ቆጸራ ኣለኩም። — ጥበብ BiniAI", f"ዶ/ር {d}፦ ሕሙም {p} ዕለት {dt} ሰዓት {tm} ቆጸራ ተታሒዙሉ ኣሎ።"),
            "ar": (f"عزيزي {p}، لديك موعد طبي مع د. {d} بتاريخ {dt} الساعة {tm}.", f"د. {d}: موعد للمريض {p} بتاريخ {dt} الساعة {tm}."),
            "en": (f"Dear {p}, you have an appointment with Dr. {d} on {dt} at {tm}.", f"Dr. {d}: Appointment scheduled for {p} on {dt} at {tm}.")
        }
    return m.get(lang, m["am"])

REMINDER_HTML = """
<!DOCTYPE html>
<html lang="{{ lang }}" dir="{{ t['dir'] }}">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{ t['rem_title'] }}</title>
    <style>
        body { font-family: 'Segoe UI', sans-serif; background: #0b1120; color: #f8fafc; margin: 0; padding-bottom: 160px; }
        header { background: #1e293b; padding: 15px 25px; display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; border-bottom: 1px solid #334155; gap: 10px; }
        header h1 { margin: 0; font-size: 18px; color: #38bdf8; }
        .langs a { color: #fff; text-decoration: none; padding: 5px 9px; border-radius: 5px; background: #0f172a; font-size: 12px; margin: 2px; display: inline-block; border: 1px solid #334155; }
        .langs a.act { background: #0284c7; font-weight: bold; }
        .container { max-width: 1220px; margin: 20px auto; padding: 0 20px; }
        .panel { background: #1e293b; padding: 20px; border-radius: 12px; border: 1px solid #334155; margin-bottom: 20px; }
        .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr)); gap: 10px; margin-bottom: 15px; }
        input, select { padding: 10px; border-radius: 6px; border: 1px solid #475569; background: #0f172a; color: #fff; width: 100%; box-sizing: border-box; }
        button { padding: 10px 16px; background: #16a34a; color: #fff; border: none; border-radius: 6px; cursor: pointer; font-weight: bold; }
        table { width: 100%; border-collapse: collapse; font-size: 13px; }
        th, td { padding: 10px; text-align: start; border-bottom: 1px solid #334155; }
        .vbtn { background: #0284c7; padding: 4px 8px; font-size: 11px; border-radius: 4px; margin-top: 4px; }
        .sm { padding: 4px 8px; border-radius: 4px; text-decoration: none; font-size: 11px; color: #fff; display: inline-block; }
    </style>
</head>
<body>
    <header>
        <h1>{{ t['rem_title'] }}</h1>
        <div class="langs">
            <a href="/ai_reminders?lang=am" class="{{ 'act' if lang=='am' else '' }}">አማርኛ</a>
            <a href="/ai_reminders?lang=om" class="{{ 'act' if lang=='om' else '' }}">Afaan Oromoo</a>
            <a href="/ai_reminders?lang=aa" class="{{ 'act' if lang=='aa' else '' }}">Qafaraf (አፋርኛ)</a>
            <a href="/ai_reminders?lang=so" class="{{ 'act' if lang=='so' else '' }}">Soomaali</a>
            <a href="/ai_reminders?lang=ti" class="{{ 'act' if lang=='ti' else '' }}">ትግርኛ</a>
            <a href="/ai_reminders?lang=ar" class="{{ 'act' if lang=='ar' else '' }}">العربية</a>
            <a href="/ai_reminders?lang=en" class="{{ 'act' if lang=='en' else '' }}">English</a>
            <a href="/dashboard" style="background:#475569;">{{ t['back'] }}</a>
        </div>
    </header>
    <div class="container">
        <div class="panel">
            <h2>💊 Medication Adherence & Voice Alert</h2>
            <form method="POST" action="/add_med_reminder" class="grid">
                <input type="text" name="mrn" placeholder="MRN" required>
                <input type="text" name="patient_name" placeholder="Patient Name" required>
                <input type="text" name="phone" placeholder="Phone (09...)" required>
                <input type="text" name="doctor_name" placeholder="Doctor Name" required>
                <input type="text" name="med_name" placeholder="Medication (e.g. Amoxicillin 500mg)" required>
                <input type="text" name="schedule" placeholder="Schedule (በየ8 ሰዓቱ)" required>
                <input type="number" name="duration_days" value="7" required>
                <button type="submit">+ Save & Notify</button>
            </form>
            <table>
                <tr><th>Patient</th><th>Medication</th><th>Patient Message ({{ lang.upper() }})</th><th>Doctor Alert</th><th>Action</th></tr>
                {% for m in meds %}
                <tr>
                    <td>{{ m.get('mrn', '') }} - {{ m.get('patient_name', '') }}</td>
                    <td>{{ m.get('med_name', '') }} ({{ m.get('schedule', '') }})</td>
                    <td>
                        {{ m.get('dyn_p_msg', '') }}<br>
                        <button type="button" class="vbtn" data-msg="{{ m.get('dyn_p_msg', '') }}" onclick="speakText(this.dataset.msg, '{{ lang }}')">{{ t['speak'] }}</button>
                    </td>
                    <td>{{ m.get('dyn_d_msg', '') }}</td>
                    <td>
                        <div style="font-weight:bold;color:{{ '#f87171' if 'Missed' in m.get('status', '') else '#4ade80' }};">{{ m.get('status', '') }}</div>
                        <a href="/med_status/{{ m.get('id', 0) }}/taken" class="sm" style="background:#059669;">✓ Taken</a>
                        <a href="/med_status/{{ m.get('id', 0) }}/missed" class="sm" style="background:#dc2626;">⚠️ Missed</a>
                    </td>
                </tr>
                {% endfor %}
            </table>
        </div>
        <div class="panel">
            <h2>📅 Appointment Tracker & Voice Alert</h2>
            <form method="POST" action="/add_appt_reminder" class="grid">
                <input type="text" name="mrn" placeholder="MRN" required>
                <input type="text" name="patient_name" placeholder="Patient Name" required>
                <input type="text" name="phone" placeholder="Phone" required>
                <input type="text" name="doctor_name" placeholder="Doctor Name" required>
                <select name="department"><option>OPD / Internal Medicine</option><option>MCH / Pediatrics</option><option>Surgery</option></select>
                <input type="date" name="appt_date" required>
                <input type="time" name="appt_time" required>
                <button type="submit" style="background:#0284c7;">+ Schedule Appointment</button>
            </form>
            <table>
                <tr><th>Patient</th><th>Date & Time</th><th>Patient Message ({{ lang.upper() }})</th><th>Doctor Alert</th></tr>
                {% for a in appts %}
                <tr>
                    <td>{{ a.get('mrn', '') }} - {{ a.get('patient_name', '') }}</td>
                    <td>{{ a.get('appt_date', '') }} @ {{ a.get('appt_time', '') }}</td>
                    <td>
                        {{ a.get('dyn_p_msg', '') }}<br>
                        <button type="button" class="vbtn" data-msg="{{ a.get('dyn_p_msg', '') }}" onclick="speakText(this.dataset.msg, '{{ lang }}')">{{ t['speak'] }}</button>
                    </td>
                    <td>{{ a.get('dyn_d_msg', '') }}</td>
                </tr>
                {% endfor %}
            </table>
        </div>
    </div>
    """ + VOICE_JS + """
</body>
</html>
"""

@tibeb_reminder_bp.route("/ai_reminders")
def ai_reminders_page():
    try:
        if "user" not in session: return redirect("/")
        lang = request.args.get("lang") or session.get("lang", "am")
        if lang not in LANG_UI: lang = "am"
        session["lang"] = lang
        tid = session.get("tenant_id", 1)
        from app import get_db
        db = get_db()
        raw_meds = db.execute("SELECT * FROM ai_med_reminders WHERE tenant_id = ? ORDER BY id DESC LIMIT 20", (tid,)).fetchall()
        raw_appts = db.execute("SELECT * FROM ai_appointments WHERE tenant_id = ? ORDER BY id DESC LIMIT 20", (tid,)).fetchall()
        db.close()

        meds = []
        for m in raw_meds:
            item = row_to_dict(m)
            p_msg, d_msg = gen_msgs(lang, item.get("patient_name", ""), item.get("doctor_name", ""), item.get("med_name", ""), item.get("schedule", ""), appt=False)
            item["dyn_p_msg"] = p_msg
            item["dyn_d_msg"] = d_msg
            meds.append(item)

        appts = []
        for a in raw_appts:
            item = row_to_dict(a)
            p_msg, d_msg = gen_msgs(lang, item.get("patient_name", ""), item.get("doctor_name", ""), "", "", item.get("appt_date", ""), item.get("appt_time", ""), appt=True)
            item["dyn_p_msg"] = p_msg
            item["dyn_d_msg"] = d_msg
            appts.append(item)

        return render_template_string(REMINDER_HTML, t=LANG_UI[lang], lang=lang, meds=meds, appts=appts)
    except Exception:
        return f"<pre style='background:#111;color:#f87171;padding:20px;'>{traceback.format_exc()}</pre>", 500

@tibeb_reminder_bp.route("/add_med_reminder", methods=["POST"])
def add_med_reminder():
    if "user" not in session: return redirect("/")
    tid = session.get("tenant_id", 1)
    lang = session.get("lang", "am")
    p, d, med, sch = request.form.get("patient_name"), request.form.get("doctor_name"), request.form.get("med_name"), request.form.get("schedule")
    pm, dm = gen_msgs(lang, p, d, med, sch, appt=False)
    from app import get_db, log_action
    db = get_db()
    db.execute(
        "INSERT INTO ai_med_reminders (tenant_id, mrn, patient_name, phone, doctor_name, med_name, schedule, duration_days, patient_msg, doctor_msg, status, created_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
        (tid, request.form.get("mrn"), p, request.form.get("phone"), d, med, sch, int(request.form.get("duration_days", 7)), pm, dm, "Active (Notified)", datetime.now().strftime("%Y-%m-%d %H:%M"))
    )
    db.commit()
    db.close()
    log_action(session["user"], f"Med Reminder: {med}", tid)
    return redirect("/ai_reminders")

@tibeb_reminder_bp.route("/med_status/<int:mid>/<string:st>")
def update_med_status(mid, st):
    if "user" not in session: return redirect("/")
    tid = session.get("tenant_id", 1)
    from app import get_db
    db = get_db()
    r = db.execute("SELECT * FROM ai_med_reminders WHERE id = ? AND tenant_id = ?", (mid, tid)).fetchone()
    if r:
        r_dict = row_to_dict(r)
        status = "Taken (ተወስዷል)" if st == "taken" else "Missed Dose (Alert Sent)"
        alert = f"✓ ዶ/ር {r_dict.get('doctor_name', '')}፦ {r_dict.get('patient_name', '')} መድኃኒቱን ወስዷል።" if st == "taken" else f"⚠️ አስቸኳይ ለዶ/ር {r_dict.get('doctor_name', '')}፦ {r_dict.get('patient_name', '')} ({r_dict.get('phone', '')}) መድኃኒቱን አልወሰደም!"
        db.execute("UPDATE ai_med_reminders SET status = ?, doctor_msg = ? WHERE id = ?", (status, alert, mid))
        db.commit()
    db.close()
    return redirect("/ai_reminders")

@tibeb_reminder_bp.route("/add_appt_reminder", methods=["POST"])
def add_appt_reminder():
    if "user" not in session: return redirect("/")
    tid = session.get("tenant_id", 1)
    lang = session.get("lang", "am")
    p, d, dt, tm = request.form.get("patient_name"), request.form.get("doctor_name"), request.form.get("appt_date"), request.form.get("appt_time")
    pm, dm = gen_msgs(lang, p, d, "", "", dt, tm, appt=True)
    from app import get_db, log_action
    db = get_db()
    db.execute(
        "INSERT INTO ai_appointments (tenant_id, mrn, patient_name, phone, doctor_name, department, appt_date, appt_time, patient_msg, doctor_msg, status, created_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
        (tid, request.form.get("mrn"), p, request.form.get("phone"), d, request.form.get("department"), dt, tm, pm, dm, "Scheduled (Notified)", datetime.now().strftime("%Y-%m-%d %H:%M"))
    )
    db.commit()
    db.close()
    log_action(session["user"], f"Appt Reminder: {p}", tid)
    return redirect("/ai_reminders")
