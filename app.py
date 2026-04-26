import os
import sqlite3
import hashlib
import secrets
from datetime import datetime
from functools import wraps

from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    session,
    flash,
    g,
    jsonify,
)

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", secrets.token_hex(32))
DATABASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "store.db")


# ─── Database helpers ───────────────────────────────────────────────────────


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@app.teardown_appcontext
def close_db(exc):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    db = sqlite3.connect(DATABASE)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")

    db.executescript(
        """
        CREATE TABLE IF NOT EXISTS categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            description TEXT,
            icon TEXT DEFAULT '🌿',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            description TEXT,
            price REAL NOT NULL,
            old_price REAL,
            category_id INTEGER,
            image_url TEXT,
            stock INTEGER DEFAULT 0,
            unit TEXT DEFAULT 'جرام',
            weight TEXT DEFAULT '100 جرام',
            is_featured INTEGER DEFAULT 0,
            is_active INTEGER DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (category_id) REFERENCES categories(id)
        );

        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            phone TEXT,
            password_hash TEXT NOT NULL,
            address TEXT,
            city TEXT,
            is_admin INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            total REAL NOT NULL,
            status TEXT DEFAULT 'pending',
            customer_name TEXT,
            customer_phone TEXT,
            customer_address TEXT,
            customer_city TEXT,
            notes TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id)
        );

        CREATE TABLE IF NOT EXISTS order_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL,
            price REAL NOT NULL,
            FOREIGN KEY (order_id) REFERENCES orders(id),
            FOREIGN KEY (product_id) REFERENCES products(id)
        );
    """
    )
    db.commit()
    db.close()


def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()


# ─── Auth decorators ────────────────────────────────────────────────────────


def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            flash("يرجى تسجيل الدخول أولاً", "warning")
            return redirect(url_for("login"))
        return f(*args, **kwargs)

    return decorated


def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session or not session.get("is_admin"):
            flash("غير مصرح لك بالوصول", "danger")
            return redirect(url_for("login"))
        return f(*args, **kwargs)

    return decorated


# ─── Context processor ──────────────────────────────────────────────────────


@app.context_processor
def inject_cart_count():
    cart = session.get("cart", {})
    count = sum(item["quantity"] for item in cart.values())
    return {"cart_count": count}


@app.context_processor
def inject_categories():
    try:
        db = get_db()
        categories = db.execute("SELECT * FROM categories ORDER BY name").fetchall()
        return {"all_categories": categories}
    except Exception:
        return {"all_categories": []}


# ─── Public routes ──────────────────────────────────────────────────────────


@app.route("/")
def index():
    db = get_db()
    featured = db.execute(
        """SELECT p.*, c.name as category_name
           FROM products p
           LEFT JOIN categories c ON p.category_id = c.id
           WHERE p.is_featured = 1 AND p.is_active = 1
           LIMIT 8"""
    ).fetchall()
    categories = db.execute("SELECT * FROM categories ORDER BY name").fetchall()
    latest = db.execute(
        """SELECT p.*, c.name as category_name
           FROM products p
           LEFT JOIN categories c ON p.category_id = c.id
           WHERE p.is_active = 1
           ORDER BY p.created_at DESC
           LIMIT 8"""
    ).fetchall()
    return render_template(
        "index.html", featured=featured, categories=categories, latest=latest
    )


@app.route("/products")
def products():
    db = get_db()
    category_id = request.args.get("category")
    search = request.args.get("search", "")
    sort = request.args.get("sort", "newest")

    query = """SELECT p.*, c.name as category_name
               FROM products p
               LEFT JOIN categories c ON p.category_id = c.id
               WHERE p.is_active = 1"""
    params = []

    if category_id:
        query += " AND p.category_id = ?"
        params.append(category_id)
    if search:
        query += " AND (p.name LIKE ? OR p.description LIKE ?)"
        params.extend([f"%{search}%", f"%{search}%"])

    if sort == "price_low":
        query += " ORDER BY p.price ASC"
    elif sort == "price_high":
        query += " ORDER BY p.price DESC"
    elif sort == "name":
        query += " ORDER BY p.name ASC"
    else:
        query += " ORDER BY p.created_at DESC"

    products_list = db.execute(query, params).fetchall()
    categories = db.execute("SELECT * FROM categories ORDER BY name").fetchall()

    active_category = None
    if category_id:
        active_category = db.execute(
            "SELECT * FROM categories WHERE id = ?", (category_id,)
        ).fetchone()

    return render_template(
        "products.html",
        products=products_list,
        categories=categories,
        active_category=active_category,
        search=search,
        sort=sort,
    )


@app.route("/product/<int:product_id>")
def product_detail(product_id):
    db = get_db()
    product = db.execute(
        """SELECT p.*, c.name as category_name
           FROM products p
           LEFT JOIN categories c ON p.category_id = c.id
           WHERE p.id = ?""",
        (product_id,),
    ).fetchone()
    if not product:
        flash("المنتج غير موجود", "danger")
        return redirect(url_for("products"))

    related = db.execute(
        """SELECT p.*, c.name as category_name
           FROM products p
           LEFT JOIN categories c ON p.category_id = c.id
           WHERE p.category_id = ? AND p.id != ? AND p.is_active = 1
           LIMIT 4""",
        (product["category_id"], product_id),
    ).fetchall()
    return render_template("product_detail.html", product=product, related=related)


# ─── Cart routes ────────────────────────────────────────────────────────────


@app.route("/cart")
def cart():
    cart_data = session.get("cart", {})
    db = get_db()
    items = []
    total = 0
    for pid, item in cart_data.items():
        product = db.execute("SELECT * FROM products WHERE id = ?", (pid,)).fetchone()
        if product:
            subtotal = product["price"] * item["quantity"]
            items.append(
                {"product": product, "quantity": item["quantity"], "subtotal": subtotal}
            )
            total += subtotal
    return render_template("cart.html", items=items, total=total)


@app.route("/cart/add/<int:product_id>", methods=["POST"])
def add_to_cart(product_id):
    db = get_db()
    product = db.execute(
        "SELECT * FROM products WHERE id = ? AND is_active = 1", (product_id,)
    ).fetchone()
    if not product:
        flash("المنتج غير متاح", "danger")
        return redirect(url_for("products"))

    quantity = int(request.form.get("quantity", 1))
    cart = session.get("cart", {})
    pid = str(product_id)

    if pid in cart:
        cart[pid]["quantity"] += quantity
    else:
        cart[pid] = {"quantity": quantity}

    if cart[pid]["quantity"] > product["stock"]:
        cart[pid]["quantity"] = product["stock"]
        flash(f"الكمية المتاحة من {product['name']} هي {product['stock']} فقط", "warning")

    session["cart"] = cart
    flash(f"تم إضافة {product['name']} إلى السلة", "success")

    next_url = request.form.get("next") or request.referrer or url_for("products")
    return redirect(next_url)


@app.route("/cart/update/<int:product_id>", methods=["POST"])
def update_cart(product_id):
    quantity = int(request.form.get("quantity", 0))
    cart = session.get("cart", {})
    pid = str(product_id)

    if quantity <= 0:
        cart.pop(pid, None)
    else:
        db = get_db()
        product = db.execute("SELECT stock FROM products WHERE id = ?", (product_id,)).fetchone()
        if product and quantity > product["stock"]:
            quantity = product["stock"]
        cart[pid] = {"quantity": quantity}

    session["cart"] = cart
    return redirect(url_for("cart"))


@app.route("/cart/remove/<int:product_id>")
def remove_from_cart(product_id):
    cart = session.get("cart", {})
    cart.pop(str(product_id), None)
    session["cart"] = cart
    flash("تم إزالة المنتج من السلة", "info")
    return redirect(url_for("cart"))


# ─── Checkout ───────────────────────────────────────────────────────────────


@app.route("/checkout", methods=["GET", "POST"])
def checkout():
    cart_data = session.get("cart", {})
    if not cart_data:
        flash("السلة فارغة", "warning")
        return redirect(url_for("products"))

    db = get_db()

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        phone = request.form.get("phone", "").strip()
        address = request.form.get("address", "").strip()
        city = request.form.get("city", "").strip()
        notes = request.form.get("notes", "").strip()

        if not all([name, phone, address, city]):
            flash("يرجى ملء جميع الحقول المطلوبة", "danger")
            return redirect(url_for("checkout"))

        items = []
        total = 0
        for pid, item in cart_data.items():
            product = db.execute("SELECT * FROM products WHERE id = ?", (pid,)).fetchone()
            if product:
                subtotal = product["price"] * item["quantity"]
                items.append({"product_id": int(pid), "quantity": item["quantity"], "price": product["price"]})
                total += subtotal

        user_id = session.get("user_id")
        cursor = db.execute(
            """INSERT INTO orders (user_id, total, customer_name, customer_phone,
               customer_address, customer_city, notes)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (user_id, total, name, phone, address, city, notes),
        )
        order_id = cursor.lastrowid

        for item in items:
            db.execute(
                "INSERT INTO order_items (order_id, product_id, quantity, price) VALUES (?, ?, ?, ?)",
                (order_id, item["product_id"], item["quantity"], item["price"]),
            )
            db.execute(
                "UPDATE products SET stock = stock - ? WHERE id = ?",
                (item["quantity"], item["product_id"]),
            )

        db.commit()
        session["cart"] = {}
        flash(f"تم إرسال طلبك بنجاح! رقم الطلب: #{order_id}", "success")
        return redirect(url_for("order_success", order_id=order_id))

    items = []
    total = 0
    for pid, item in cart_data.items():
        product = db.execute("SELECT * FROM products WHERE id = ?", (pid,)).fetchone()
        if product:
            subtotal = product["price"] * item["quantity"]
            items.append({"product": product, "quantity": item["quantity"], "subtotal": subtotal})
            total += subtotal

    user = None
    if "user_id" in session:
        user = db.execute("SELECT * FROM users WHERE id = ?", (session["user_id"],)).fetchone()

    return render_template("checkout.html", items=items, total=total, user=user)


@app.route("/order/success/<int:order_id>")
def order_success(order_id):
    db = get_db()
    order = db.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
    if not order:
        return redirect(url_for("index"))
    items = db.execute(
        """SELECT oi.*, p.name as product_name, p.image_url
           FROM order_items oi
           JOIN products p ON oi.product_id = p.id
           WHERE oi.order_id = ?""",
        (order_id,),
    ).fetchall()
    return render_template("order_success.html", order=order, items=items)


# ─── Auth routes ────────────────────────────────────────────────────────────


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")
        db = get_db()
        user = db.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        if user and user["password_hash"] == hash_password(password):
            session["user_id"] = user["id"]
            session["user_name"] = user["name"]
            session["is_admin"] = bool(user["is_admin"])
            flash(f"مرحباً {user['name']}!", "success")
            if user["is_admin"]:
                return redirect(url_for("admin_dashboard"))
            return redirect(url_for("index"))
        flash("بيانات الدخول غير صحيحة", "danger")
    return render_template("login.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        phone = request.form.get("phone", "").strip()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm_password", "")

        if not all([name, email, password]):
            flash("يرجى ملء جميع الحقول المطلوبة", "danger")
            return redirect(url_for("register"))

        if password != confirm:
            flash("كلمة المرور غير متطابقة", "danger")
            return redirect(url_for("register"))

        db = get_db()
        existing = db.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
        if existing:
            flash("البريد الإلكتروني مسجل بالفعل", "danger")
            return redirect(url_for("register"))

        db.execute(
            "INSERT INTO users (name, email, phone, password_hash) VALUES (?, ?, ?, ?)",
            (name, email, phone, hash_password(password)),
        )
        db.commit()
        flash("تم إنشاء الحساب بنجاح! يمكنك تسجيل الدخول الآن", "success")
        return redirect(url_for("login"))
    return render_template("register.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("تم تسجيل الخروج بنجاح", "info")
    return redirect(url_for("index"))


# ─── User orders ────────────────────────────────────────────────────────────


@app.route("/my-orders")
@login_required
def my_orders():
    db = get_db()
    orders = db.execute(
        """SELECT * FROM orders WHERE user_id = ? ORDER BY created_at DESC""",
        (session["user_id"],),
    ).fetchall()
    return render_template("my_orders.html", orders=orders)


# ─── Admin routes ───────────────────────────────────────────────────────────


@app.route("/admin")
@admin_required
def admin_dashboard():
    db = get_db()
    stats = {
        "products": db.execute("SELECT COUNT(*) FROM products").fetchone()[0],
        "orders": db.execute("SELECT COUNT(*) FROM orders").fetchone()[0],
        "users": db.execute("SELECT COUNT(*) FROM users WHERE is_admin = 0").fetchone()[0],
        "revenue": db.execute(
            "SELECT COALESCE(SUM(total), 0) FROM orders WHERE status = 'completed'"
        ).fetchone()[0],
        "pending_orders": db.execute(
            "SELECT COUNT(*) FROM orders WHERE status = 'pending'"
        ).fetchone()[0],
    }
    recent_orders = db.execute(
        """SELECT o.*, u.name as user_name
           FROM orders o
           LEFT JOIN users u ON o.user_id = u.id
           ORDER BY o.created_at DESC LIMIT 10"""
    ).fetchall()
    return render_template("admin/dashboard.html", stats=stats, recent_orders=recent_orders)


@app.route("/admin/products")
@admin_required
def admin_products():
    db = get_db()
    products_list = db.execute(
        """SELECT p.*, c.name as category_name
           FROM products p
           LEFT JOIN categories c ON p.category_id = c.id
           ORDER BY p.created_at DESC"""
    ).fetchall()
    categories = db.execute("SELECT * FROM categories ORDER BY name").fetchall()
    return render_template("admin/products.html", products=products_list, categories=categories)


@app.route("/admin/products/add", methods=["POST"])
@admin_required
def admin_add_product():
    db = get_db()
    db.execute(
        """INSERT INTO products (name, description, price, old_price, category_id,
           image_url, stock, unit, weight, is_featured)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            request.form["name"],
            request.form.get("description", ""),
            float(request.form["price"]),
            float(request.form.get("old_price") or 0) or None,
            int(request.form["category_id"]) if request.form.get("category_id") else None,
            request.form.get("image_url", ""),
            int(request.form.get("stock", 0)),
            request.form.get("unit", "جرام"),
            request.form.get("weight", "100 جرام"),
            1 if request.form.get("is_featured") else 0,
        ),
    )
    db.commit()
    flash("تم إضافة المنتج بنجاح", "success")
    return redirect(url_for("admin_products"))


@app.route("/admin/products/edit/<int:product_id>", methods=["GET", "POST"])
@admin_required
def admin_edit_product(product_id):
    db = get_db()
    if request.method == "POST":
        db.execute(
            """UPDATE products SET name=?, description=?, price=?, old_price=?,
               category_id=?, image_url=?, stock=?, unit=?, weight=?,
               is_featured=?, is_active=?
               WHERE id=?""",
            (
                request.form["name"],
                request.form.get("description", ""),
                float(request.form["price"]),
                float(request.form.get("old_price") or 0) or None,
                int(request.form["category_id"]) if request.form.get("category_id") else None,
                request.form.get("image_url", ""),
                int(request.form.get("stock", 0)),
                request.form.get("unit", "جرام"),
                request.form.get("weight", "100 جرام"),
                1 if request.form.get("is_featured") else 0,
                1 if request.form.get("is_active") else 0,
                product_id,
            ),
        )
        db.commit()
        flash("تم تحديث المنتج بنجاح", "success")
        return redirect(url_for("admin_products"))

    product = db.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
    categories = db.execute("SELECT * FROM categories ORDER BY name").fetchall()
    return render_template("admin/edit_product.html", product=product, categories=categories)


@app.route("/admin/products/delete/<int:product_id>", methods=["POST"])
@admin_required
def admin_delete_product(product_id):
    db = get_db()
    db.execute("UPDATE products SET is_active = 0 WHERE id = ?", (product_id,))
    db.commit()
    flash("تم حذف المنتج", "info")
    return redirect(url_for("admin_products"))


@app.route("/admin/orders")
@admin_required
def admin_orders():
    db = get_db()
    status_filter = request.args.get("status", "")
    query = """SELECT o.*, u.name as user_name
               FROM orders o LEFT JOIN users u ON o.user_id = u.id"""
    params = []
    if status_filter:
        query += " WHERE o.status = ?"
        params.append(status_filter)
    query += " ORDER BY o.created_at DESC"
    orders = db.execute(query, params).fetchall()
    return render_template("admin/orders.html", orders=orders, status_filter=status_filter)


@app.route("/admin/orders/<int:order_id>")
@admin_required
def admin_order_detail(order_id):
    db = get_db()
    order = db.execute(
        """SELECT o.*, u.name as user_name, u.email as user_email
           FROM orders o LEFT JOIN users u ON o.user_id = u.id
           WHERE o.id = ?""",
        (order_id,),
    ).fetchone()
    if not order:
        flash("الطلب غير موجود", "danger")
        return redirect(url_for("admin_orders"))
    items = db.execute(
        """SELECT oi.*, p.name as product_name, p.image_url
           FROM order_items oi JOIN products p ON oi.product_id = p.id
           WHERE oi.order_id = ?""",
        (order_id,),
    ).fetchall()
    return render_template("admin/order_detail.html", order=order, items=items)


@app.route("/admin/orders/<int:order_id>/status", methods=["POST"])
@admin_required
def admin_update_order_status(order_id):
    status = request.form.get("status")
    db = get_db()
    db.execute("UPDATE orders SET status = ? WHERE id = ?", (status, order_id))
    db.commit()
    status_labels = {
        "pending": "قيد الانتظار",
        "confirmed": "مؤكد",
        "shipped": "تم الشحن",
        "completed": "مكتمل",
        "cancelled": "ملغي",
    }
    flash(f"تم تحديث حالة الطلب إلى: {status_labels.get(status, status)}", "success")
    return redirect(url_for("admin_order_detail", order_id=order_id))


@app.route("/admin/categories", methods=["GET", "POST"])
@admin_required
def admin_categories():
    db = get_db()
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        description = request.form.get("description", "").strip()
        icon = request.form.get("icon", "🌿").strip()
        if name:
            db.execute(
                "INSERT INTO categories (name, description, icon) VALUES (?, ?, ?)",
                (name, description, icon),
            )
            db.commit()
            flash("تم إضافة التصنيف بنجاح", "success")
    categories = db.execute("SELECT * FROM categories ORDER BY name").fetchall()
    return render_template("admin/categories.html", categories=categories)


# ─── Initialize DB on start ────────────────────────────────────────────────

init_db()

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
