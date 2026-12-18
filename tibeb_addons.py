import sqlite3
from flask import Blueprint, request, jsonify, render_template_string
from datetime import datetime

# Flask Blueprint መፍጠር (ከዋናው app.py ጋር ለማዋሃድ)
tibeb_bp = Blueprint('tibeb_addons', __name__)
DB_NAME = "biniai_enterprise.db"  # በ app.py የምትጠቀመውን የDB ስም እዚህ መቀየር ትችላለህ

def get_db_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn

def init_tibeb_tables():
    """የዶክተሮች እና የላብራቶሪ ሰንጠረዦችን (Tables) በSQLite ውስጥ መፍጠር"""
    conn = get_db_connection()
    cursor = conn.cursor()

    # 1. የዶክተሮች መመዝገቢያ ሰንጠረዥ
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS doctors (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            specialty TEXT NOT NULL,
            license_number TEXT UNIQUE NOT NULL,
            phone TEXT,
            email TEXT,
            status TEXT DEFAULT 'Active',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # 2. የላብራቶሪ ምርመራዎች (Catalog / Templates) ሰንጠረዥ
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS lab_tests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            test_code TEXT UNIQUE NOT NULL,
            test_name TEXT NOT NULL,
            category TEXT NOT NULL,
            price REAL DEFAULT 0.0,
            normal_range TEXT
        )
    ''')

    # 3. የታካሚዎች የላብራቶሪ ትዕዛዝ እና ውጤት ሰንጠረዥ
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS lab_orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_name TEXT NOT NULL,
            doctor_id INTEGER,
            test_id INTEGER NOT NULL,
            result_value TEXT,
            status TEXT DEFAULT 'Pending',
            ordered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (doctor_id) REFERENCES doctors (id),
            FOREIGN KEY (test_id) REFERENCES lab_tests (id)
        )
    ''')

    # ነባሪ (Default) የላብራቶሪ ምርመራዎችን ማስገባት (ባዶ ከሆነ ብቻ)
    default_tests = [
        ('CBC-01', 'Complete Blood Count (CBC)', 'Hematology', 350.0, 'WBC: 4.5-11.0'),
        ('FBS-02', 'Fasting Blood Sugar (FBS)', 'Chemistry', 150.0, '70-100 mg/dL'),
        ('LIP-03', 'Lipid Profile', 'Chemistry', 500.0, 'Total Chol < 200 mg/dL'),
        ('URI-04', 'Urinalysis (U/A)', 'Microscopy', 120.0, 'Negative'),
        ('TFT-05', 'Thyroid Function Test (TSH)', 'Hormones', 650.0, '0.4-4.0 mIU/L')
    ]
    cursor.executemany('''
        INSERT OR IGNORE INTO lab_tests (test_code, test_name, category, price, normal_range)
        VALUES (?, ?, ?, ?, ?)
    ''', default_tests)

    conn.commit()
    conn.close()

# --- API Routes: ዶክተሮች ---

@tibeb_bp.route('/api/doctors', methods=['GET'])
def list_doctors():
    conn = get_db_connection()
    doctors = conn.execute('SELECT * FROM doctors ORDER BY id DESC').fetchall()
    conn.close()
    return jsonify([dict(doc) for doc in doctors])

@tibeb_bp.route('/api/doctors/register', methods=['POST'])
def register_doctor():
    data = request.get_json() or request.form
    full_name = data.get('full_name')
    specialty = data.get('specialty')
    license_number = data.get('license_number')
    phone = data.get('phone', '')
    email = data.get('email', '')

    if not all([full_name, specialty, license_number]):
        return jsonify({'error': 'እባክህ ስም፣ ስፔሻሊቲ እና የፍቃድ ቁጥር አስገባ!'}), 400

    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO doctors (full_name, specialty, license_number, phone, email)
            VALUES (?, ?, ?, ?, ?)
        ''', (full_name, specialty, license_number, phone, email))
        conn.commit()
        new_id = cursor.lastrowid
        conn.close()
        return jsonify({'message': 'ዶክተሩ በተሳካ ሁኔታ ተመዝግቧል', 'id': new_id}), 201
    except sqlite3.IntegrityError:
        return jsonify({'error': 'ይህ የፍቃድ ቁጥር (License Number) ቀድሞ ተመዝግቧል!'}), 409

# --- API Routes: ላብራቶሪ ምርመራዎች ---

@tibeb_bp.route('/api/lab/tests', methods=['GET'])
def list_lab_tests():
    conn = get_db_connection()
    tests = conn.execute('SELECT * FROM lab_tests ORDER BY category, test_name').fetchall()
    conn.close()
    return jsonify([dict(t) for t in tests])

@tibeb_bp.route('/api/lab/tests/add', methods=['POST'])
def add_lab_test():
    data = request.get_json() or request.form
    try:
        conn = get_db_connection()
        conn.execute('''
            INSERT INTO lab_tests (test_code, test_name, category, price, normal_range)
            VALUES (?, ?, ?, ?, ?)
        ''', (
            data.get('test_code'),
            data.get('test_name'),
            data.get('category', 'General'),
            float(data.get('price', 0.0)),
            data.get('normal_range', 'N/A')
        ))
        conn.commit()
        conn.close()
        return jsonify({'message': 'አዲስ የላብራቶሪ ምርመራ ታክሏል'}), 201
    except Exception as e:
        return jsonify({'error': str(e)}), 400

@tibeb_bp.route('/api/lab/orders', methods=['GET', 'POST'])
def manage_lab_orders():
    conn = get_db_connection()
    if request.method == 'POST':
        data = request.get_json() or request.form
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO lab_orders (patient_name, doctor_id, test_id, result_value, status)
            VALUES (?, ?, ?, ?, ?)
        ''', (
            data.get('patient_name'),
            data.get('doctor_id'),
            data.get('test_id'),
            data.get('result_value', ''),
            data.get('status', 'Pending')
        ))
        conn.commit()
        order_id = cursor.lastrowid
        conn.close()
        return jsonify({'message': 'የላብራቶሪ ትዕዛዝ ተፈጥሯል', 'order_id': order_id}), 201

    orders = conn.execute('''
        SELECT o.id, o.patient_name, d.full_name AS doctor_name, t.test_name,
               o.result_value, t.normal_range, o.status, o.ordered_at
        FROM lab_orders o
        LEFT JOIN doctors d ON o.doctor_id = d.id
        JOIN lab_tests t ON o.test_id = t.id
        ORDER BY o.ordered_at DESC
    ''').fetchall()
    conn.close()
    return jsonify([dict(row) for row in orders])

# --- ቀላል Dashboard (በብራውዘር ለመሞከር) ---

@tibeb_bp.route('/tibeb-admin')
def tibeb_dashboard():
    html = """
    <!DOCTYPE html>
    <html lang="am">
    <head>
        <meta charset="UTF-8">
        <title>BINIAI Enterprise v6.0 - Tibeb Addons</title>
        <style>
            body { font-family: sans-serif; margin: 24px; background: #f4f6f9; color: #222; }
            .card { background: #fff; padding: 20px; border-radius: 8px; box-shadow: 0 2px 5px rgba(0,0,0,0.08); margin-bottom: 20px; }
            h2 { color: #1a73e8; margin-top: 0; }
            code { background: #eee; padding: 2px 6px; border-radius: 4px; }
        </style>
    </head>
    <body>
        <div class="card">
            <h2>BINIAI Enterprise v6.0 — Tibeb Addons ንቁ ነው!</h2>
            <p>ይህ ሞጁል የዶክተሮች መመዝገቢያ እና ተጨማሪ የላብራቶሪ ምርመራዎችን ያቀርባል።</p>
            <ul>
                <li>ዶክተሮችን ለማየት: <code>GET /api/doctors</code></li>
                <li>ዶክተር ለመመዝገብ: <code>POST /api/doctors/register</code></li>
                <li>የላብራቶሪ ዓይነቶች: <code>GET /api/lab/tests</code></li>
                <li>የላብራቶሪ ትዕዛዞች: <code>GET / POST /api/lab/orders</code></li>
            </ul>
        </div>
    </body>
    </html>
    """
    return render_template_string(html)

# ፋይሉ ሲጠራ ሰንጠረዦቹ በራሳቸው እንዲፈጠሩ
init_tibeb_tables()