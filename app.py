import sqlite3
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, jsonify

app = Flask(__name__, template_folder='.')
DB_NAME = 'biniyam_saas.db'

def get_db_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()

    # 1. Pharmacy Inventory Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS pharmacy (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            category TEXT NOT NULL,
            price REAL NOT NULL,
            stock INTEGER NOT NULL
        )
    ''')

    # 2. Laboratory Tests Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS laboratory (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            test_name TEXT NOT NULL,
            department TEXT NOT NULL,
            price REAL NOT NULL,
            turnaround_time TEXT NOT NULL
        )
    ''')

    # 3. Doctors Directory & Count Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS doctors (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            specialty TEXT NOT NULL,
            status TEXT NOT NULL,
            consultation_fee REAL NOT NULL
        )
    ''')

    # 4. Unified Orders & Bookings Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_name TEXT NOT NULL,
            phone TEXT NOT NULL,
            service_type TEXT NOT NULL,
            item_name TEXT NOT NULL,
            quantity INTEGER DEFAULT 1,
            total_price REAL NOT NULL,
            status TEXT DEFAULT 'Pending',
            created_at TEXT NOT NULL
        )
    ''')

    # Seed initial data if empty
    if cursor.execute('SELECT COUNT(*) FROM pharmacy').fetchone()[0] == 0:
        cursor.executemany('INSERT INTO pharmacy (name, category, price, stock) VALUES (?, ?, ?, ?)', [
            ('Amoxicillin 500mg', 'Antibiotic', 180.0, 120),
            ('Paracetamol 500mg', 'Pain Relief', 65.0, 300),
            ('Vitamin C 1000mg', 'Supplement', 250.0, 85),
            ('Omeprazole 20mg', 'Gastrointestinal', 140.0, 95)
        ])

    if cursor.execute('SELECT COUNT(*) FROM laboratory').fetchone()[0] == 0:
        cursor.executemany('INSERT INTO laboratory (test_name, department, price, turnaround_time) VALUES (?, ?, ?, ?)', [
            ('Complete Blood Count (CBC)', 'Hematology', 350.0, '45 Mins'),
            ('Blood Glucose (FBS/RBS)', 'Biochemistry', 150.0, '20 Mins'),
            ('Malaria & Typhoid Panel', 'Microbiology', 280.0, '30 Mins'),
            ('Lipid Profile & Liver Function', 'Clinical Chemistry', 850.0, '2 Hours')
        ])

    if cursor.execute('SELECT COUNT(*) FROM doctors').fetchone()[0] == 0:
        cursor.executemany('INSERT INTO doctors (full_name, specialty, status, consultation_fee) VALUES (?, ?, ?, ?)', [
            ('Dr. Biniyam Tachbele', 'Chief Medical Director & Internal Medicine', 'Available', 500.0),
            ('Dr. Selamawit Bekele', 'Senior Pharmacist & Clinical Specialist', 'Available', 350.0),
            ('Dr. Dawit Mekonnen', 'Head of Laboratory & Pathology', 'Available', 400.0),
            ('Dr. Hiwot Tadesse', 'Pediatrician', 'On Duty', 450.0),
            ('Dr. Samuel Girma', 'General Surgeon', 'Available', 600.0)
        ])

    conn.commit()
    conn.close()

@app.route('/')
def index():
    conn = get_db_connection()
    pharmacy_items = conn.execute('SELECT * FROM pharmacy').fetchall()
    lab_tests = conn.execute('SELECT * FROM laboratory').fetchall()
    doctors = conn.execute('SELECT * FROM doctors').fetchall()
    orders = conn.execute('SELECT * FROM orders ORDER BY id DESC').fetchall()
    conn.close()

    stats = {
        'doctors_count': len(doctors),
        'available_doctors': sum(1 for d in doctors if d['status'] == 'Available'),
        'pharmacy_count': len(pharmacy_items),
        'lab_count': len(lab_tests),
        'orders_count': len(orders),
        'total_revenue': sum(o['total_price'] for o in orders)
    }

    return render_template(
        'Bini_Ecommerce_v1.html',
        pharmacy=pharmacy_items,
        laboratory=lab_tests,
        doctors=doctors,
        orders=orders,
        stats=stats
    )

@app.route('/place_order', methods=['POST'])
def place_order():
    customer_name = request.form.get('customer_name')
    phone = request.form.get('phone')
    service_type = request.form.get('service_type')
    item_name = request.form.get('item_name')
    quantity = int(request.form.get('quantity', 1))
    unit_price = float(request.form.get('unit_price', 0))
    total_price = unit_price * quantity
    created_at = datetime.now().strftime('%Y-%m-%d %H:%M')

    conn = get_db_connection()
    conn.execute('''
        INSERT INTO orders (customer_name, phone, service_type, item_name, quantity, total_price, status, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    ''', (customer_name, phone, service_type, item_name, quantity, total_price, 'Confirmed', created_at))

    if service_type == 'Pharmacy':
        conn.execute('UPDATE pharmacy SET stock = MAX(0, stock - ?) WHERE name = ?', (quantity, item_name))

    conn.commit()
    conn.close()
    return redirect(url_for('index'))

@app.route('/admin/add_doctor', methods=['POST'])
def add_doctor():
    full_name = request.form.get('full_name')
    specialty = request.form.get('specialty')
    status = request.form.get('status', 'Available')
    consultation_fee = float(request.form.get('consultation_fee', 400))

    conn = get_db_connection()
    conn.execute('INSERT INTO doctors (full_name, specialty, status, consultation_fee) VALUES (?, ?, ?, ?)',
                 (full_name, specialty, status, consultation_fee))
    conn.commit()
    conn.close()
    return redirect(url_for('index'))

@app.route('/admin/add_pharmacy', methods=['POST'])
def add_pharmacy():
    name = request.form.get('name')
    category = request.form.get('category')
    price = float(request.form.get('price', 0))
    stock = int(request.form.get('stock', 10))

    conn = get_db_connection()
    conn.execute('INSERT INTO pharmacy (name, category, price, stock) VALUES (?, ?, ?, ?)',
                 (name, category, price, stock))
    conn.commit()
    conn.close()
    return redirect(url_for('index'))

@app.route('/admin/add_lab', methods=['POST'])
def add_lab():
    test_name = request.form.get('test_name')
    department = request.form.get('department')
    price = float(request.form.get('price', 0))
    turnaround_time = request.form.get('turnaround_time', '30 Mins')

    conn = get_db_connection()
    conn.execute('INSERT INTO laboratory (test_name, department, price, turnaround_time) VALUES (?, ?, ?, ?)',
                 (test_name, department, price, turnaround_time))
    conn.commit()
    conn.close()
    return redirect(url_for('index'))

@app.route('/admin/complete_order/<int:order_id>', methods=['POST'])
def complete_order(order_id):
    conn = get_db_connection()
    conn.execute("UPDATE orders SET status = 'Completed' WHERE id = ?", (order_id,))
    conn.commit()
    conn.close()
    return redirect(url_for('index'))

if __name__ == '__main__':
    init_db()
    app.run(debug=True, host='0.0.0.0', port=5000)