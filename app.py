from flask import Flask, request, redirect, url_for, render_template_string, jsonify
import sqlite3
from datetime import datetime
import os

app = Flask(__name__)
DB_NAME = 'biniyam_saas.db'

def init_db():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    # የሱቅ እቃዎች ሰንጠረዥ
    c.execute('''
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            description TEXT,
            price REAL NOT NULL
        )
    ''')
    # የሽያጭ እና የክፍያ ማረጋገጫ (FT Ref) ሰንጠረዥ
    c.execute('''
        CREATE TABLE IF NOT EXISTS sales (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            service_type TEXT NOT NULL, -- 'Shop' ወይም 'Hospital'
            item_name TEXT NOT NULL,
            amount REAL NOT NULL,
            customer_name TEXT,
            payment_method TEXT NOT NULL, -- 'Telebirr', 'CBE', 'Cash'
            ft_ref TEXT UNIQUE,
            status TEXT DEFAULT 'Verified',
            created_at TEXT NOT NULL
        )
    ''')
    # መነሻ እቃዎች ከሌሉ እንዲጨምር
    c.execute('SELECT COUNT(*) FROM products')
    if c.fetchone()[0] == 0:
        sample_products = [
            ('Enterprise Cloud POS', 'የሱቅ ሽያጭ እና የእቃ ክምችት መቆጣጠሪያ ሲስተም', 4500.0),
            ('Smart Barcode Scanner', 'ፈጣን የእቃ መለያ እና ባርኮድ አንባቢ መሳሪያ', 6800.0),
            ('Tibeb BiniAI Hospital License', 'የሆስፒታል እና ክሊኒክ ሙሉ አስተዳደር ሲስተም', 12000.0)
        ]
        c.executemany('INSERT INTO products (name, description, price) VALUES (?, ?, ?)', sample_products)
    conn.commit()
    conn.close()

init_db()

# ---------------------------------------------------------
# HTML ቴምፕሌቶች (ያልተቆረጡ እና ሙሉ)
# ---------------------------------------------------------

BASE_HEAD = '''
<!DOCTYPE html>
<html lang="am">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>ቢኒ ኢ-ኮሜርስ | ሱቅ እና ሆስፒታል ሲስተም</title>
    <style>
        :root { --primary: #0f172a; --accent: #16a34a; --blue: #2563eb; --bg: #f1f5f9; }
        body { font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; margin: 0; background: var(--bg); color: #1e293b; }
        nav { background: var(--primary); color: white; padding: 15px 30px; display: flex; justify-content: space-between; align-items: center; }
        nav a { color: #cbd5e1; text-decoration: none; margin-left: 20px; font-weight: 500; }
        nav a:hover { color: white; }
        .brand { font-size: 1.3rem; font-weight: bold; color: white; }
        .hero { background: linear-gradient(135deg, #0f172a, #1e293b); color: white; text-align: center; padding: 40px 20px; }
        .container { max-width: 1100px; margin: 25px auto; padding: 0 20px; }
        .card { background: white; padding: 20px; border-radius: 10px; box-shadow: 0 2px 6px rgba(0,0,0,0.08); margin-bottom: 20px; }
        .form-row { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 15px; align-items: end; }
        input, select, button { width: 100%; padding: 10px; border: 1px solid #cbd5e1; border-radius: 6px; box-sizing: border-box; font-size: 0.95rem; }
        .btn-green { background: var(--accent); color: white; border: none; cursor: pointer; font-weight: bold; }
        .btn-green:hover { background: #15803d; }
        .btn-blue { background: var(--blue); color: white; border: none; cursor: pointer; font-weight: bold; text-decoration: none; display: inline-block; text-align: center; padding: 10px 15px; border-radius: 6px; }
        .btn-blue:hover { background: #1d4ed8; }
        .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 20px; }
        .price { font-size: 1.25rem; font-weight: bold; color: var(--primary); margin: 10px 0; }
        .stats-badge { background: var(--blue); color: white; padding: 8px 16px; border-radius: 20px; font-weight: bold; font-size: 0.9rem; }
        .header-bar { display: flex; justify-content: space-between; align-items: center; margin-bottom: 15px; flex-wrap: wrap; gap: 10px; }
        table { width: 100%; border-collapse: collapse; margin-top: 10px; }
        th, td { padding: 12px; text-align: left; border-bottom: 1px solid #e2e8f0; }
        th { background: #f8fafc; }
        footer { text-align: center; padding: 20px; color: #64748b; font-size: 0.85rem; margin-top: 40px; }
        
        /* Modal Styling */
        .modal { display: none; position: fixed; z-index: 1000; left: 0; top: 0; width: 100%; height: 100%; background: rgba(0,0,0,0.5); }
        .modal-content { background: white; margin: 10% auto; padding: 25px; border-radius: 10px; width: 90%; max-width: 450px; box-shadow: 0 5px 15px rgba(0,0,0,0.3); }
        .close { float: right; font-size: 24px; font-weight: bold; cursor: pointer; }
        
        @media print {
            nav, .no-print, footer { display: none !important; }
            body { background: white; }
            .card { box-shadow: none; border: 1px solid #000; }
        }
    </style>
</head>
<body>
    <nav class="no-print">
        <div class="brand">ቢኒ ኢ-ኮሜርስ እና ሱቅ</div>
        <div>
            <a href="/">ሱቅ (Shop)</a>
            <a href="/hospital">ጥበብ ቢኒ ኤአይ (Hospital)</a>
            <a href="/sales">የክፍያ ማረጋገጫ እና ሪፖርት</a>
        </div>
    </nav>
'''

BASE_FOOT = '''
    <footer class="no-print">
        © 2018 ዓ.ም (2026) ቢኒያም ታችበሌ በቀለ ቴክኖሎጂ — ድሬዳዋ፣ ኢትዮጵያ። መብቱ በህግ የተጠበቀ ነው።
    </footer>
</body>
</html>
'''

# ---------------------------------------------------------
# መስመሮች (Routes)
# ---------------------------------------------------------

@app.route('/')
def index():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    products = c.execute('SELECT * FROM products ORDER BY id DESC').fetchall()
    stats = c.execute('SELECT COUNT(*) as cnt, COALESCE(SUM(amount), 0) as total FROM sales').fetchone()
    conn.close()

    template = BASE_HEAD + '''
    <div class="hero no-print">
        <h1>ቢኒያም የተዋሃደ የድርጅት ሲስተም (Unified Enterprise SaaS)</h1>
        <p>የሱቅ እቃዎች መመዝገቢያ፣ ሽያጭ (POS) እና የጥበብ ቢኒ ኤአይ ሆስፒታል ሲስተም በአንድ ላይ።</p>
    </div>

    <div class="container">
        <div class="card no-print">
            <h2>➕ አዲስ እቃ ወደ ሱቅ መመዝገቢያ</h2>
            <form action="/add_product" method="POST" class="form-row">
                <div>
                    <label>የእቃው ስም</label>
                    <input