from flask import Flask, request, jsonify, render_template_string
import sqlite3

app = Flask(__name__)
DB_NAME = "hospital_shop.db"

def init_db():
    with sqlite3.connect(DB_NAME) as conn:
        c = conn.cursor()
        # Hospital Modules
        c.execute('''CREATE TABLE IF NOT EXISTS patients (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        name TEXT NOT NULL, age INTEGER, phone TEXT)''')
        c.execute('''CREATE TABLE IF NOT EXISTS doctors (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        name TEXT NOT NULL, specialty TEXT)''')
        c.execute('''CREATE TABLE IF NOT EXISTS appointments (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        patient_id INTEGER, doctor_id INTEGER, date TEXT,
                        FOREIGN KEY(patient_id) REFERENCES patients(id),
                        FOREIGN KEY(doctor_id) REFERENCES doctors(id))''')
        # Shop / Pharmacy Module
        c.execute('''CREATE TABLE IF NOT EXISTS shop_items (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        item_name TEXT NOT NULL, price REAL, stock INTEGER)''')
        c.execute('''CREATE TABLE IF NOT EXISTS shop_orders (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        patient_id INTEGER, item_id INTEGER, quantity INTEGER, total REAL,
                        FOREIGN KEY(patient_id) REFERENCES patients(id),
                        FOREIGN KEY(item_id) REFERENCES shop_items(id))''')
        conn.commit()

@app.route("/")
def index():
    return render_template_string("""
    <h2>Hospital & Pharmacy Shop API Running</h2>
    <ul>
        <li><b>POST /patients</b> - Register a patient</li>
        <li><b>POST /shop/items</b> - Add medicine/supplies to shop</li>
        <li><b>POST /shop/buy</b> - Sell item to a patient & deduct stock</li>
        <li><b>GET /shop/items</b> - View shop inventory</li>
    </ul>
    """)

@app.route("/patients", methods=["GET", "POST"])
def manage_patients():
    with sqlite3.connect(DB_NAME) as conn:
        c = conn.cursor()
        if request.method == "POST":
            data = request.json
            c.execute("INSERT INTO patients (name, age, phone) VALUES (?, ?, ?)",
                      (data["name"], data["age"], data["phone"]))
            conn.commit()
            return jsonify({"status": "Patient added", "id": c.lastrowid}), 201
        c.execute("SELECT * FROM patients")
        return jsonify(c.fetchall())

@app.route("/shop/items", methods=["GET", "POST"])
def manage_items():
    with sqlite3.connect(DB_NAME) as conn:
        c = conn.cursor()
        if request.method == "POST":
            data = request.json
            c.execute("INSERT INTO shop_items (item_name, price, stock) VALUES (?, ?, ?)",
                      (data["item_name"], data["price"], data["stock"]))
            conn.commit()
            return jsonify({"status": "Item added", "id": c.lastrowid}), 201
        c.execute("SELECT * FROM shop_items")
        return jsonify(c.fetchall())

@app.route("/shop/buy", methods=["POST"])
def buy_item():
    data = request.json
    patient_id, item_id, qty = data["patient_id"], data["item_id"], data["quantity"]
    
    with sqlite3.connect(DB_NAME) as conn:
        c = conn.cursor()
        c.execute("SELECT price, stock FROM shop_items WHERE id = ?", (item_id,))
        item = c.fetchone()
        
        if not item:
            return jsonify({"error": "Item not found"}), 404
        price, stock = item
        if stock < qty:
            return jsonify({"error": "Insufficient stock"}), 400
            
        total = price * qty
        c.execute("UPDATE shop_items SET stock = stock - ? WHERE id = ?", (qty, item_id))
        c.execute("INSERT INTO shop_orders (patient_id, item_id, quantity, total) VALUES (?, ?, ?, ?)",
                  (patient_id, item_id, qty, total))
        conn.commit()
        return jsonify({"status": "Order complete", "total_billed": total}), 201

if __name__ == "__main__":
    init_db()
    app.run(debug=True, port=8000)
