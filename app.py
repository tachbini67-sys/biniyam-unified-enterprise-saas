import sqlite3
import os
from datetime import datetime
from flask import Flask, request, jsonify, render_template_string, redirect, url_for

app = Flask(__name__)
DB_NAME = "biniai_saas.db"

def init_db():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute(
        "CREATE TABLE IF NOT EXISTS payments ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT, "
        "receipt_no TEXT UNIQUE, "
        "customer_name TEXT, "
        "phone TEXT, "
        "service_name TEXT, "
        "amount REAL, "
        "payment_method TEXT, "
        "tx_ref TEXT, "
        "status TEXT, "
        "created_at TEXT)"
    )
    conn.commit()
    conn.close()

init_db()

HTML_INDEX = (
    "<!DOCTYPE html>"
    "<html lang='am'>"
    "<head>"
    "<meta charset='UTF-8'>"
    "<meta name='viewport' content='width=device-width, initial-scale=1.0'>"
    "<title>BINIAI Unified Enterprise SaaS</title>"
    "<style>"
    "body { font-family: Arial, sans-serif; background: #f4f6f9; margin: 0; padding: 20px; color: #333; }"
    ".container { max-width: 900px; margin: auto; background: #fff; padding: 25px; border-radius: 10px; box-shadow: 0 4px 12px rgba(0,0,0,0.1); }"
    "h1, h2 { color: #0b5ed7; margin-top: 0; }"
    "label { display: block; margin-top: 12px; font-weight: bold; }"
    "input, select { width: 100%; padding: 10px; margin-top: 5px; border: 1px solid #ccc; border-radius: 6px; box-sizing: border-box; }"
    "button { margin-top: 18px; padding: 12px 20px; background: #0b5ed7; color: #fff; border: none; border-radius: 6px; cursor: pointer; font-size: 16px; width: 100%; }"
    "button:hover { background: #094db1; }"
    "table { width: 100%; border-collapse: collapse; margin-top: 25px; font-size: 14px; }"
    "th, td { border: 1px solid #ddd; padding: 10px; text-align: left; }"
    "th { background: #0b5ed7; color: #fff; }"
    ".badge { padding: 4px 8px; border-radius: 4px; font-size: 12px; color: #fff; background: #198754; }"
    ".print-btn { background: #198754; color: #fff; padding: 6px 10px; text-decoration: none; border-radius: 4px; font-size: 13px; }"
    "</style>"
    "</head>"
    "<body>"
    "<div class='container'>"
    "<h1>BINIAI Unified Enterprise SaaS</h1>"
    "<p>የቴሌብር እና የባንክ ክፍያ ማረጋገጫ እና የደረሰኝ ማውጫ ስርዓት</p>"
    "<hr>"
    "<h2>አዲስ ክፍያ መመዝገብ እና ማረጋገጥ</h2>"
    "<form action='/submit_payment' method='POST'>"
    "<label>የደንበኛ ሙሉ ስም</label>"
    "<input type='text' name='customer_name' placeholder='ምሳሌ፡ አበበ ከበደ' required>"
    "<label>ስልክ ቁጥር</label>"
    "<input type='text' name='phone' placeholder='09xxxxxxxx' required>"
    "<label>የአገልግሎት አይነት / እቃ</label>"
    "<input type='text' name='service_name' placeholder='ምሳሌ፡ SaaS ወርሃዊ ክፍያ' required>"
    "<label>የገንዘብ መጠን (በብር)</label>"
    "<input type='number' step='0.01' name='amount' placeholder='1500' required>"
    "<label>የክፍያ ዘዴ</label>"
    "<select name='payment_method' required>"
    "<option value='Telebirr'>ቴሌብር (Telebirr)</option>"
    "<option value='CBE'>የኢትዮጵያ ንግድ ባንክ (CBE)</option>"
    "<option value='Awash Bank'>አዋሽ ባንክ</option>"
    "<option value='Dashen Bank'>ዳሽን ባንክ</option>"
    "<option value='Abyssinia Bank'>አቢሲኒያ ባንክ</option>"
    "</select>"
    "<label>የክፍያ ማረጋገጫ ቁጥር (Transaction Reference / ID)</label>"
    "<input type='text' name='tx_ref' placeholder='ምሳሌ፡ TX123456789' required>"
    "<button type='submit'>ክፍያ አረጋግጥ እና ደረሰኝ አውጣ</button>"
    "</form>"
    "<h2>የቅርብ ጊዜ ክፍያዎች</h2>"
    "<table>"
    "<tr><th>ደረሰኝ ቁ.</th><th>ደንበኛ</th><th>መጠን (ብር)</th><th>ዘዴ</th><th>ማረጋገጫ ቁ.</th><th>ሁኔታ</th><th>ደረሰኝ</th></tr>"
    "{% for p in payments %}"
    "<tr>"
    "<td>{{ p[1] }}</td>"
    "<td>{{ p[2] }}</td>"
    "<td>{{ p[5] }}</td>"
    "<td>{{ p[6] }}</td>"
    "<td>{{ p[7] }}</td>"
    "<td><span class='badge'>{{ p[8] }}</span></td>"
    "<td><a class='print-btn' href='/receipt/{{ p[0] }}'>ደረሰኝ እይ / አትም</a></td>"
    "</tr>"
    "{% endfor %}"
    "</table>"
    "</div>"
    "</body>"
    "</html>"
)

HTML_RECEIPT = (
    "<!DOCTYPE html>"
    "<html lang='am'>"
    "<head>"
    "<meta charset='UTF-8'>"
    "<title>ደረሰኝ - {{ p[1] }}</title>"
    "<style>"
    "body { font-family: Arial, sans-serif; background: #eee; padding: 20px; }"
    ".receipt-box { max-width: 500px; margin: auto; background: #fff; padding: 25px; border: 1px solid #ccc; border-radius: 8px; }"
    ".header { text-align: center; border-bottom: 2px dashed #333; padding-bottom: 12px; margin-bottom: 15px; }"
    ".row { display: flex; justify-content: space-between; margin: 10px 0; font-size: 15px; }"
    ".total { font-weight: bold; font-size: 18px; border-top: 2px dashed #333; padding-top: 10px; margin-top: 15px; }"
    ".actions { text-align: center; margin-top: 20px; }"
    ".btn { padding: 10px 18px; margin: 5px; border: none; border-radius: 5px; cursor: pointer; font-size: 15px; text-decoration: none; display: inline-block; }"
    ".btn-print { background: #198754; color: #fff; }"
    ".btn-back { background: #6c757d; color: #fff; }"
    "@media print { .actions { display: none; } body { background: #fff; padding: 0; } .receipt-box { border: none; } }"
    "</style>"
    "</head>"
    "<body>"
    "<div class='receipt-box'>"
    "<div class='header'>"
    "<h2>BINIAI Unified Enterprise SaaS</h2>"
    "<p>ኦፊሴላዊ የክፍያ ደረሰኝ</p>"
    "</div>"
    "<div class='row'><span>የደረሰኝ ቁጥር:</span><span><b>{{ p[1] }}</b></span></div>"
    "<div class='row'><span>ቀን እና ሰዓት:</span><span>{{ p[9] }}</span></div>"
    "<div class='row'><span>የደንበኛ ስም:</span><span>{{ p[2] }}</span></div>"
    "<div class='row'><span>ስልክ ቁጥር:</span><span>{{ p[3] }}</span></div>"
    "<div class='row'><span>አገልግሎት:</span><span>{{ p[4] }}</span></div>"
    "<div class='row'><span>የክፍያ ዘዴ:</span><span>{{ p[6] }}</span></div>"
    "<div class='row'><span>ማረጋገጫ ቁ. (Ref):</span><span>{{ p[7] }}</span></div>"
    "<div class='row'><span>ሁኔታ:</span><span>{{ p[8] }}</span></div>"
    "<div class='row total'><span>ጠቅላላ የተከፈለ:</span><span>{{ p[5] }} ብር</span></div>"
    "<div class='actions'>"
    "<button class='btn btn-print' onclick='window.print()'>በአንድ ክሊክ አትም (Print)</button>"
    "<a class='btn btn-back' href='/'>ወደ ዋናው ገጽ ተመለስ</a>"
    "</div>"
    "</div>"
    "</body>"
    "</html>"
)

@app.route("/")
def index():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT * FROM payments ORDER BY id DESC")
    payments = c.fetchall()
    conn.close()
    return render_template_string(HTML_INDEX, payments=payments)

@app.route("/submit_payment", methods=["POST"])
def submit_payment():
    customer_name = request.form.get("customer_name", "").strip()
    phone = request.form.get
