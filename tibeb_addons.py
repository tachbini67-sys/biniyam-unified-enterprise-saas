import asyncio
import os
import edge_tts
from flask import Blueprint, request, jsonify, send_file

tts_bp = Blueprint('tts_bp', __name__)

VOICE_MAP = {
    "am": "am-ET-MekdesNeural",       # አማርኛ
    "so": "so-SO-UbaxNeural",         # ሶማሊኛ
    "ar": "ar-SA-ZariyahNeural",      # ዓረብኛ
    "en": "en-US-JennyNeural",        # እንግሊዝኛ
    "om": "am-ET-MekdesNeural",       # አፋን ኦሮሞ
    "ti": "am-ET-AmehaNeural",        # ትግርኛ
    "aa": "so-SO-UbaxNeural"          # አፋርኛ
}

async def _generate_speech(text, voice, output_file):
    communicate = edge_tts.Communicate(text, voice, rate="-5%", pitch="+0Hz")
    await communicate.save(output_file)

@tts_bp.route('/api/speak', methods=['POST'])
def speak():
    data = request.json
    text = data.get("text", "")
    lang = data.get("lang", "am")

    if not text:
        return jsonify({"error": "ምንም ጽሑፍ አልተላከም"}), 400

    voice = VOICE_MAP.get(lang, "am-ET-MekdesNeural")
    os.makedirs("static/audio", exist_ok=True)
    output_path = f"static/audio/tibeb_voice_{lang}.mp3"

    try:
        asyncio.run(_generate_speech(text, voice, output_path))
        return send_file(output_path, mimetype="audio/mpeg")
    except Exception as e:
        return jsonify({"error": str(e)}), 500