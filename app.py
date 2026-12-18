import os
import sqlite3
from datetime import datetime
from flask import (
    Flask,
    render_template,
    render_template_string,
    request,
    redirect,
    url_for,
    flash,
    jsonify,
)

# 1. ከ tibeb_addons.py ውስጥ Blueprints ማስገባት (Safe Import)
TIBEB_MODULES_STATUS = {
    "tibeb_ai_bp": False,
    "tibeb_reminder_bp": False,
    "tts_bp": False,
}

tibeb_ai_bp = None
tibeb_reminder_bp = None
tts_bp = None

try:
    from tibeb_addons import tibeb_ai_bp as _ai_bp
    tibeb_ai_bp = _ai_bp
    TIBEB_MODULES_STATUS["tibeb_ai_bp"] = True
except Exception as e:
    print(f"[tibeb_addons] tibeb_ai_bp import warning: {e}")

try:
    from tibeb_addons import tibeb_reminder_bp as _rem_bp
    tibeb_reminder_bp = _rem_bp
    TIBEB_MODULES_STATUS["tibeb_reminder_bp"] = True
except Exception as e:
    print(f"[tibeb_addons] tibeb_reminder_bp import warning: {e}")

try:
    from tibeb_addons import tts_bp as _tts_bp
    tts_bp = _tts_bp
    TIBEB_MODULES_STATUS["tts_bp"] = True
except Exception as e:
    print(f"[tibeb_addons] tts_bp import warning: {e}")

# 2. Flask መተግበሪያ ማዋቀር
app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "biniai_enterprise_v6_secret_2026")
DB_PATH = os.environ.get("DB_PATH", "bini_enterprise.db")

# 3. Blueprints ማስመዝገብ
if tibeb_ai_bp is not None:
    app.register_blueprint(tibeb_ai_bp)

if tibeb_reminder_bp is not None:
    app.register_blueprint(tibeb_reminder_bp)

if tts_bp is not None:
    app.register_blueprint(tts_bp)


def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            category TEXT NOT NULL DEFAULT 'Enterprise',
            price REAL NOT NULL DEFAULT 0.0,
            stock INTEGER NOT NULL DEFAULT 10,
            description TEXT DEFAULT '',
            created_at TEXT NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_name TEXT NOT NULL,
            phone TEXT NOT NULL,
            product_name TEXT NOT NULL,
            quantity INTEGER NOT NULL DEFAULT 1,
            total_price REAL NOT NULL DEFAULT 0.0,
            address TEXT DEFAULT '',
            status TEXT NOT NULL DEFAULT 'Pending',
            created_at TEXT NOT NULL
        )
        """
    )

    cur.execute("SELECT COUNT(*) AS cnt FROM products")
    if cur.fetchone()["cnt"] == 0:
        now_str = datetime.utcnow().isoformat()
        seed_products = [
            (
                "BINIAI Enterprise v6.0 Core",
                "SaaS",
                45000.0,
                25,
                "Unified enterprise suite with AI, reminders, and TTS.",
                now_str,
            ),
            (
                "Bini Fleet & Procurement Module",
                "Logistics",
                22000.0,
                40,
                "Tender evaluation, CPO tracking, and executive reporting.",
                now_str,
            ),
            (
                "Tibeb Voice & TTS Addon",
                "AI Addon",
                9500.0,
                100,
                "Amharic/English speech synthesis integration.",
                now_str,
            ),
        ]
        cur.executemany(
            """
            INSERT INTO products (name, category, price, stock, description, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            seed_products,
        )

    conn.commit()
    conn.close()


init_db()


# 4. Fallback HTML Templates (ሙሉ ታጎች ያላቸው)
FALLBACK_INDEX_HTML = """<!DOCTYPE html>
<html lang="am">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>BINIAI Enterprise v6.0</title>
  <style>
    body { font-family: system-ui, -apple-system, sans-serif; margin: 0; background: #0f172a; color: #f8fafc; }
    header { background: #1e293b; padding: 16px 24px; display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid #334155; }
    main { max-width: 1040px; margin: 24px auto; padding: 0 16px; }
    .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 16px; }
    .card { background: #1e293b; border: 1px solid #334155; border-radius: 10px; padding: 18px; }
    .btn { background: #2563eb; color: #fff; border: none; padding: 10px 14px; border-radius: 6px; cursor: pointer; text-decoration: none; display: inline-block; }
    input, select, textarea { width: 100%; padding: 8px 10px; margin: 6px 0 12px; border-radius: 6px; border: 1px solid #475569; background: #0f172a; color: #f8fafc; box-sizing: border-box; }
    .flash { padding: 10px 14px; border-radius: 6px; margin-bottom: 14px; background: #14532d; color: #dcfce7; }
    .badges span { display: inline-block; padding: 4px 10px; border-radius: 999px; font-size: 12px; margin-left: 6px; background: #334155; }
  </style>
</head>
<body>
  <header>
    <div><strong>BINIAI Enterprise v6.0</strong> — Unified SaaS</div>
    <div class="badges">
      <span>AI: {{ 'ON' if status.tibeb_ai_bp else 'OFF' }}</span>
      <span>Reminders: {{ 'ON' if status.tibeb_reminder_bp else 'OFF' }}</span>
      <span>TTS: {{ 'ON' if status.tts_bp else 'OFF' }}</span>
      <a class="btn" href="{{ url_for('admin_dashboard') }}">Admin</a>
    </div>
  </header>
  <main>
    {% with messages = get_flashed_messages(with_categories=true) %}
      {% if messages %}
        {% for category, message in messages %}
          <div class="flash">{{ message }}</div>
        {% endfor %}
      {% endif %}
    {% endwith %}

    <h2>ምርቶች እና አገልግሎቶች</h2>
    <div class="grid">
      {% for p in products %}
        <div class="card">
          <h3>{{ p['name'] }}</h3>
          <p>{{ p['description'] }}</p>
          <p><strong>ዋጋ:</strong> {{ p['price'] }} ETB | <strong>ስቶክ:</strong> {{ p['stock'] }}</p>
        </div>
      {% endfor %}
    </div>

    <h2 style="margin-top: 28px;">ትዕዛዝ ያስገቡ (/place_order)</h2>
    <form class="card" method="POST" action="{{ url_for('place_order') }}">
      <label>የደንበኛ ስም</label>
      <input type="text" name="customer_name" required />
      <label>ስልክ ቁጥር</label>
      <input type="text" name="phone" required />
      <label>ምርት ይምረጡ</label>
      <select name="product_name" required>
        {% for p in products %}
          <option value="{{ p['name'] }}">{{ p['name'] }} ({{ p['price'] }} ETB)</option>
        {% endfor %}
      </select>
      <label>ብዛት</label>
      <input type="number" name="quantity" value="1" min="1" required />
      <label>አድራሻ</label>
      <textarea name="address" rows="2"></textarea>
      <button class="btn" type="submit">ትዕዛዝ ላክ</button>
    </form>
  </main>
</body>
</html>
"""

FALLBACK_ADMIN_HTML = """<!DOCTYPE html>
<html lang="am">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>BINIAI Admin Dashboard</title>
  <style>
    body { font-family: system-ui, -apple-system, sans-serif; margin: 0; background: #0f172a; color: #f8fafc; }
    header { background: #1e293b; padding: 16px 24px; display: flex; justify-content: space-between; align-items: center; }
    main { max-width: 1080px; margin: 24px auto; padding: 0 16px; }
    table { width: 100%; border-collapse: collapse; background: #1e293b; border-radius: 8px; overflow: hidden; }
    th, td { padding: 12px; border-bottom: 1px solid #334155; text-align: left; font-size: 14px; }
    a.btn { background: #2563eb; color: #fff; padding: 8px 12px; border-radius: 6px; text-decoration: none; }
    .flash { padding: 10px 14px; border-radius: 6px; margin-bottom: 14px; background: #1d4ed8; }
  </style>
</head>
<body>
  <header>
    <div><strong>BINIAI Admin Dashboard</strong> — ጠቅላላ ሽያጭ: {{ total_sales }} ETB</div>
    <a class="btn" href="{{ url_for('index') }}">ወደ መነሻ</a>
  </header>
  <main>
    {% with messages = get_flashed_messages(with_categories=true) %}
      {% if messages %}
        {% for category, message in messages %}
          <div class="flash">{{ message }}</div>
        {% endfor %}
      {% endif %}
    {% endwith %}

    <h2>የትዕዛዞች ዝርዝር</h2>
    <table>
      <thead>
        <tr>
          <th>#</th>
          <th>ደንበኛ</th>
          <th>ስልክ</th>
          <th>ምርት</th>
          <th>ብዛት</th>
          <th>ጠቅላላ</th>
          <th>ሁኔታ</th>
          <th>ማስተካከያ</th>
        </tr>
      </thead>
      <tbody>
        {% for o in orders %}
          <tr>
            <td>{{ o['id'] }}</td>
            <td>{{ o['customer_name'] }}</td>
            <td>{{ o['phone'] }}</td>
            <td>{{ o['product_name'] }}</td>
            <td>{{ o['quantity'] }}</td>
            <td>{{ o['total_price'] }}</td>
            <td>{{ o['status'] }}</td>
            <td>
              <form method="POST" action="{{ url_for('update_order_status', order_id=o['id']) }}" style="display:flex; gap:6px;">
                <select name="status">
                  <option value="Pending" {% if o['status'] == 'Pending' %}selected{% endif %}>Pending</option>
                  <option value="Confirmed" {% if o['status'] == 'Confirmed' %}selected{% endif %}>Confirmed</option>
                  <option value="Delivered" {% if o['status'] == 'Delivered' %}selected{% endif %}>Delivered</option>
                  <option value="Cancelled" {% if o['status'] == 'Cancelled' %}selected{% endif %}>Cancelled</option>
                </select>
                <button type="submit">Save</button>
              </form>
            </td>
          </tr>
        {% endfor %}
      </tbody>
    </table>
  </main>
</body>
</html>
"""


# 5. Routes
@app.route("/")
def index():
    conn = get_db_connection()
    products = conn.execute("SELECT * FROM products ORDER BY id DESC").fetchall()
    conn.close()

    template_path = os.path.join(app.root_path, "templates", "Bini_Ecommerce_v1.html")
    if os.path.exists(template_path):
        return render_template(
            "Bini_Ecommerce_v1.html",
            products=products,
            status=TIBEB_MODULES_STATUS,
        )
    return render_template_string(
        FALLBACK_INDEX_HTML,
        products=products,
        status=TIBEB_MODULES_STATUS,
    )


@app.route("/place_order", methods=["POST"])
def place_order():
    customer_name = request.form.get("customer_name", "").strip()
    phone = request.form.get("phone", "").strip()
    product_name = request.form.get("product_name", "").strip()
    address = request.form.get("address", "").strip()

    try:
        quantity = max(1, int(request.form.get("quantity", 1)))
    except ValueError:
        quantity = 1

    conn = get_db_connection()
    product = conn.execute(
        "SELECT price FROM products WHERE name = ? LIMIT 1",
        (product_name,),
    ).fetchone()
    unit_price = float(product["price"]) if product else 0.0

    raw_total = request.form.get("total_price")
    try:
        total_price = float(raw_total) if raw_total not in (None, "") else unit_price * quantity
    except ValueError:
        total_price = unit_price * quantity

    if not customer_name or not phone or not product_name:
        conn.close()
        flash("እባክዎ ስም፣ ስልክ እና ምርት በትክክል ይሙሉ።", "error")
        return redirect(url_for("index"))

    now_str = datetime.utcnow().isoformat()
    conn.execute(
        """
        INSERT INTO orders (customer_name, phone, product_name, quantity, total_price, address, status, created_at)
        VALUES (?, ?, ?, ?, ?, ?, 'Pending', ?)
        """,
        (customer_name, phone, product_name, quantity, total_price, address, now_str),
    )
    conn.commit()
    conn.close()

    flash("ትዕዛዝዎ በተሳካ ሁኔታ ተመዝግቧል!", "success")
    return redirect(url_for("index"))


@app.route("/admin")
def admin_dashboard():
    conn = get_db_connection()
    orders = conn.execute("SELECT * FROM orders ORDER BY id DESC").fetchall()
    products = conn.execute("SELECT * FROM products ORDER BY id DESC").fetchall()
    conn.close()

    total_sales = sum(
        float(o["total_price"]) for o in orders if o["status"] != "Cancelled"
    )

    template_path = os.path.join(app.root_path, "templates", "admin.html")
    if os.path.exists(template_path):
        return render_template(
            "admin.html",
            orders=orders,
            products=products,
            total_sales=total_sales,
            status=TIBEB_MODULES_STATUS,
        )
    return render_template_string(
        FALLBACK_ADMIN_HTML,
        orders=orders,
        products=products,
        total_sales=total_sales,
        status=TIBEB_MODULES_STATUS,
    )


@app.route("/admin/update_status/<int:order_id>", methods=["POST"])
def update_order_status(order_id):
    new_status = request.form.get("status", "Pending")
    conn = get_db_connection()
    conn.execute(
        "UPDATE orders SET status = ? WHERE id = ?",
        (new_status, order_id),
    )
    conn.commit()
    conn.close()
    flash(f"የትዕዛዝ #{order_id} ሁኔታ ወደ {new_status} ተቀይሯል።", "info")
    return redirect(url_for("admin_dashboard"))


@app.route("/api/status")
def api_status():
    routes = sorted(
        [
            f"{rule.rule} [{','.join(sorted(rule.methods - {'HEAD', 'OPTIONS'}))}]"
            for rule in app.url_map.iter_rules()
        ]
    )
    return jsonify(
        {
            "app": "BINIAI Enterprise v6.0",
            "modules": TIBEB_MODULES_STATUS,
            "routes_count": len(routes),
            "routes": routes,
        }
    )


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
