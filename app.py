import os
import sqlite3
from datetime import datetime
from functools import wraps
from flask import (
    Flask,
    flash,
    g,
    redirect,
    render_template,
    render_template_string,
    request,
    session,
    url_for,
)

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "bini-ecommerce-secret-key-2026")
DATABASE = "ecommerce.db"

# Admin Credentials
ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "admin123"


# ---------------------------------------------------------------------------
# Database Helpers
# ---------------------------------------------------------------------------
def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(exception):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    with sqlite3.connect(DATABASE) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                customer_name TEXT NOT NULL,
                phone TEXT NOT NULL,
                address TEXT NOT NULL,
                product_name TEXT NOT NULL,
                quantity INTEGER NOT NULL DEFAULT 1,
                total_price REAL NOT NULL DEFAULT 0.0,
                notes TEXT,
                status TEXT NOT NULL DEFAULT 'Pending',
                created_at TEXT NOT NULL
            )
            """
        )
        conn.commit()


# ---------------------------------------------------------------------------
# Auth Decorator
# ---------------------------------------------------------------------------
def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get("admin_logged_in"):
            return redirect(url_for("admin_login"))
        return f(*args, **kwargs)

    return decorated_function


# ---------------------------------------------------------------------------
# Public Storefront Routes
# ---------------------------------------------------------------------------
@app.route("/")
def index():
    return render_template("Bini_Ecommerce_v1.html")


@app.route("/place_order", methods=["POST"])
def place_order():
    # Supports both standard HTML form posts and JSON fetch/AJAX requests
    data = request.get_json(silent=True) or request.form

    customer_name = data.get("customer_name", "").strip()
    phone = data.get("phone", "").strip()
    address = data.get("address", "").strip()
    product_name = data.get("product_name", "General Order").strip()
    notes = data.get("notes", "").strip()

    try:
        quantity = int(data.get("quantity", 1))
    except (ValueError, TypeError):
        quantity = 1

    try:
        total_price = float(data.get("total_price", 0.0))
    except (ValueError, TypeError):
        total_price = 0.0

    if not customer_name or not phone:
        if request.is_json:
            return {"status": "error", "message": "Name and phone are required."}, 400
        flash("Please provide your name and phone number.", "error")
        return redirect(url_for("index"))

    created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    db = get_db()
    cursor = db.execute(
        """
        INSERT INTO orders (
            customer_name, phone, address, product_name,
            quantity, total_price, notes, status, created_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, 'Pending', ?)
        """,
        (
            customer_name,
            phone,
            address,
            product_name,
            quantity,
            total_price,
            notes,
            created_at,
        ),
    )
    db.commit()
    order_id = cursor.lastrowid

    if request.is_json:
        return {
            "status": "success",
            "message": "Order placed successfully!",
            "order_id": order_id,
        }, 201

    flash(f"Order #{order_id} placed successfully! We will contact you shortly.", "success")
    return redirect(url_for("index"))


# ---------------------------------------------------------------------------
# Admin Routes & Built-in Templates
# ---------------------------------------------------------------------------
LOGIN_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Admin Login - Bini E-Commerce</title>
    <style>
        body { font-family: system-ui, -apple-system, sans-serif; background: #f3f4f6; display: flex; justify-content: center; align-items: center; height: 100vh; margin: 0; }
        .card { background: white; padding: 2rem; border-radius: 8px; box-shadow: 0 4px 6px rgba(0,0,0,0.1); width: 100%; max-width: 360px; }
        h2 { margin-top: 0; color: #111827; text-align: center; }
        .form-group { margin-bottom: 1rem; }
        label { display: block; margin-bottom: 0.5rem; color: #374151; font-size: 0.9rem; }
        input { width: 100%; padding: 0.6rem; border: 1px solid #d1d5db; border-radius: 4px; box-sizing: border-box; }
        button { width: 100%; padding: 0.7rem; background: #2563eb; color: white; border: none; border-radius: 4px; font-weight: 600; cursor: pointer; }
        button:hover { background: #1d4ed8; }
        .error { background: #fee2e2; color: #b91c1c; padding: 0.6rem; border-radius: 4px; margin-bottom: 1rem; font-size: 0.85rem; text-align: center; }
        .back { display: block; text-align: center; margin-top: 1rem; color: #6b7280; text-decoration: none; font-size: 0.85rem; }
    </style>
</head>
<body>
    <div class="card">
        <h2>Admin Login</h2>
        {% if error %}<div class="error">{{ error }}</div>{% endif %}
        <form method="POST" action="{{ url_for('admin_login') }}">
            <div class="form-group">
                <label>Username</label>
                <input type="text" name="username" required autofocus>
            </div>
            <div class="form-group">
                <label>Password</label>
                <input type="password" name="password" required>
            </div>
            <button type="submit">Sign In</button>
        </form>
        <a href="{{ url_for('index') }}" class="back">&larr; Back to Store</a>
    </div>
</body>
</html>
"""

DASHBOARD_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Admin Dashboard - Bini E-Commerce</title>
    <style>
        body { font-family: system-ui, -apple-system, sans-serif; background: #f9fafb; margin: 0; padding: 2rem; color: #111827; }
        .header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 1.5rem; }
        .stats { display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 1rem; margin-bottom: 2rem; }
        .stat-card { background: white; padding: 1.25rem; border-radius: 8px; box-shadow: 0 1px 3px rgba(0,0,0,0.1); }
        .stat-card h3 { margin: 0; font-size: 0.85rem; color: #6b7280; text-transform: uppercase; }
        .stat-card p { margin: 0.5rem 0 0; font-size: 1.5rem; font-weight: 700; }
        table { width: 100%; border-collapse: collapse; background: white; border-radius: 8px; overflow: hidden; box-shadow: 0 1px 3px rgba(0,0,0,0.1); }
        th, td { padding: 0.85rem 1rem; text-align: left; border-bottom: 1px solid #e5e7eb; font-size: 0.9rem; }
        th { background: #f3f4f6; font-weight: 600; color: #374151; }
        .badge { padding: 0.25rem 0.6rem; border-radius: 999px; font-size: 0.75rem; font-weight: 600; }
        .Pending { background: #fef3c7; color: #92400e; }
        .Confirmed { background: #dbeafe; color: #1e40af; }
        .Delivered { background: #d1fae5; color: #065f46; }
        .Cancelled { background: #fee2e2; color: #991b1b; }
        .btn { padding: 0.4rem 0.75rem; border: none; border-radius: 4px; cursor: pointer; font-size: 0.8rem; text-decoration: none; }
        .btn-logout { background: #ef4444; color: white; }
        .btn-store { background: #e5e7eb; color: #111827; margin-right: 0.5rem; }
        .btn-del { background: #fee2e2; color: #b91c1c; }
        select { padding: 0.3rem; border-radius: 4px; border: 1px solid #d1d5db; }
    </style>
</head>
<body>
    <div class="header">
        <h1>Orders Dashboard</h1>
        <div>
            <a href="{{ url_for('index') }}" class="btn btn-store">View Storefront</a>
            <a href="{{ url_for('admin_logout') }}" class="btn btn-logout">Logout</a>
        </div>
    </div>

    <div class="stats">
        <div class="stat-card">
            <h3>Total Orders</h3>
            <p>{{ orders|length }}</p>
        </div>
        <div class="stat-card">
            <h3>Pending Orders</h3>
            <p>{{ pending_count }}</p>
        </div>
        <div class="stat-card">
            <h3>Total Revenue</h3>
            <p>{{ "%.2f"|format(total_revenue) }} ETB</p>
        </div>
    </div>

    <table>
        <thead>
            <tr>
                <th>ID</th>
                <th>Date</th>
                <th>Customer</th>
                <th>Phone & Address</th>
                <th>Product (Qty)</th>
                <th>Total</th>
                <th>Status</th>
                <th>Actions</th>
            </tr>
        </thead>
        <tbody>
            {% for order in orders %}
            <tr>
                <td>#{{ order.id }}</td>
                <td>{{ order.created_at }}</td>
                <td><strong>{{ order.customer_name }}</strong><br><small>{{ order.notes }}</small></td>
                <td>{{ order.phone }}<br><small>{{ order.address }}</small></td>
                <td>{{ order.product_name }} (x{{ order.quantity }})</td>
                <td>{{ "%.2f"|format(order.total_price) }}</td>
                <td><span class="badge {{ order.status }}">{{ order.status }}</span></td>
                <td>
                    <form method="POST" action="{{ url_for('update_order_status', order_id=order.id) }}" style="display:inline;">
                        <select name="status" onchange="this.form.submit()">
                            {% for st in ['Pending', 'Confirmed', 'Delivered', 'Cancelled'] %}
                            <option value="{{ st }}" {% if order.status == st %}selected{% endif %}>{{ st }}</option>
                            {% endfor %}
                        </select>
                    </form>
                    <form method="POST" action="{{ url_for('delete_order', order_id=order.id) }}" style="display:inline;" onsubmit="return confirm('Delete order #{{ order.id }}?');">
                        <button type="submit" class="btn btn-del">Delete</button>
                    </form>
                </td>
            </tr>
            {% else %}
            <tr>
                <td colspan="8" style="text-align:center; padding: 2rem; color: #6b7280;">No orders placed yet.</td>
            </tr>
            {% endfor %}
        </tbody>
    </table>
</body>
</html>
"""


@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    error = None
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()
        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            session["admin_logged_in"] = True
            return redirect(url_for("admin_dashboard"))
        error = "Invalid username or password."
    return render_template_string(LOGIN_HTML, error=error)


@app.route("/admin/logout")
def admin_logout():
    session.pop("admin_logged_in", None)
    return redirect(url_for("admin_login"))


@app.route("/admin")
@admin_required
def admin_dashboard():
    db = get_db()
    orders = db.execute("SELECT * FROM orders ORDER BY id DESC").fetchall()
    pending_count = sum(1 for o in orders if o["status"] == "Pending")
    total_revenue = sum(o["total_price"] for o in orders if o["status"] != "Cancelled")
    return render_template_string(
        DASHBOARD_HTML,
        orders=orders,
        pending_count=pending_count,
        total_revenue=total_revenue,
    )


@app.route("/admin/order/<int:order_id>/status", methods=["POST"])
@admin_required
def update_order_status(order_id):
    new_status = request.form.get("status", "Pending")
    if new_status in {"Pending", "Confirmed", "Delivered", "Cancelled"}:
        db = get_db()
        db.execute("UPDATE orders SET status = ? WHERE id = ?", (new_status, order_id))
        db.commit()
    return redirect(url_for("admin_dashboard"))


@app.route("/admin/order/<int:order_id>/delete", methods=["POST"])
@admin_required
def delete_order(order_id):
    db = get_db()
    db.execute("DELETE FROM orders WHERE id = ?", (order_id,))
    db.commit()
    return redirect(url_for("admin_dashboard"))


# ---------------------------------------------------------------------------
# Entry Point
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=5000, debug=True)