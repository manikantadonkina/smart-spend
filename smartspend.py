from flask import Flask, render_template, request, redirect, url_for, jsonify, flash
from datetime import datetime, date
import sqlite3
import os
import calendar

app = Flask(__name__)
app.secret_key = "expense-tracker-fyp-secret"
DB_PATH = os.path.join(os.path.dirname(__file__), "instance", "expenses.db")

CATEGORIES = [
    "Groceries & Essentials",
    "Electronics & Gadgets",
    "Clothing & Fashion",
    "Food & Dining",
    "Bills & Utilities",
    "Travel & Transport",
    "Health & Personal Care",
    "Entertainment",
]

PLATFORMS = ["Amazon", "Flipkart", "BigBasket", "Myntra"]


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = get_db()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS profile (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            name TEXT NOT NULL DEFAULT 'Employee',
            monthly_salary REAL NOT NULL DEFAULT 0,
            salary_day INTEGER NOT NULL DEFAULT 1
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS budgets (
            category TEXT PRIMARY KEY,
            monthly_limit REAL NOT NULL DEFAULT 0
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_group TEXT NOT NULL,
            name TEXT NOT NULL,
            category TEXT NOT NULL,
            platform TEXT NOT NULL,
            price REAL NOT NULL,
            image_emoji TEXT DEFAULT '🛍️',
            description TEXT DEFAULT ''
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS cart (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL DEFAULT 1,
            FOREIGN KEY (product_id) REFERENCES products(id)
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item_name TEXT NOT NULL,
            category TEXT NOT NULL,
            amount REAL NOT NULL,
            source TEXT NOT NULL CHECK (source IN ('online', 'offline')),
            platform TEXT,
            payment_mode TEXT,
            expense_date TEXT NOT NULL,
            notes TEXT DEFAULT '',
            created_at TEXT NOT NULL
        )
    """)

    conn.commit()

    # Seed profile if empty
    cur.execute("SELECT COUNT(*) as c FROM profile")
    if cur.fetchone()["c"] == 0:
        cur.execute(
            "INSERT INTO profile (id, name, monthly_salary, salary_day) VALUES (1, 'Employee', 30000, 1)"
        )
        conn.commit()

    # Seed budgets if empty
    cur.execute("SELECT COUNT(*) as c FROM budgets")
    if cur.fetchone()["c"] == 0:
        defaults = {
            "Groceries & Essentials": 6000,
            "Electronics & Gadgets": 4000,
            "Clothing & Fashion": 2500,
            "Food & Dining": 3500,
            "Bills & Utilities": 4000,
            "Travel & Transport": 2000,
            "Health & Personal Care": 1500,
            "Entertainment": 1500,
        }
        for cat, limit in defaults.items():
            cur.execute(
                "INSERT INTO budgets (category, monthly_limit) VALUES (?, ?)",
                (cat, limit),
            )
        conn.commit()

    # Seed products if empty
    cur.execute("SELECT COUNT(*) as c FROM products")
    if cur.fetchone()["c"] == 0:
        seed_products(cur)
        conn.commit()

    conn.close()


def seed_products(cur):
    # Each product_group represents the SAME real-world item listed across
    # multiple platforms at different prices -> powers "cheaper alternative" detection
    catalog = [
        # (group, name, category, [(platform, price, emoji), ...], description)
        ("rice-5kg", "India Gate Basmati Rice 5kg", "Groceries & Essentials",
         [("Amazon", 549, "🍚"), ("BigBasket", 499, "🍚"), ("Flipkart", 575, "🍚")],
         "Premium aged basmati rice, 5kg pack"),
        ("atta-10kg", "Aashirvaad Whole Wheat Atta 10kg", "Groceries & Essentials",
         [("BigBasket", 459, "🌾"), ("Amazon", 489, "🌾"), ("Flipkart", 499, "🌾")],
         "Whole wheat flour, stone-ground, 10kg"),
        ("oil-1l", "Fortune Sunflower Oil 1L", "Groceries & Essentials",
         [("BigBasket", 145, "🛢️"), ("Amazon", 159, "🛢️"), ("Flipkart", 152, "🛢️")],
         "Refined sunflower cooking oil, 1 litre"),
        ("earbuds", "boAt Airdopes 141 Wireless Earbuds", "Electronics & Gadgets",
         [("Flipkart", 1299, "🎧"), ("Amazon", 1499, "🎧")],
         "Bluetooth 5.0 TWS earbuds, 42hr playback"),
        ("phone-charger", "Anker 65W GaN Fast Charger", "Electronics & Gadgets",
         [("Amazon", 2199, "🔌"), ("Flipkart", 2349, "🔌")],
         "Compact GaN charger, USB-C PD 65W"),
        ("power-bank", "Mi Power Bank 20000mAh", "Electronics & Gadgets",
         [("Flipkart", 1799, "🔋"), ("Amazon", 1899, "🔋")],
         "20000mAh, 18W fast charging power bank"),
        ("tshirt", "Levi's Cotton Crew Neck T-Shirt", "Clothing & Fashion",
         [("Myntra", 799, "👕"), ("Amazon", 899, "👕"), ("Flipkart", 849, "👕")],
         "100% cotton regular fit tee"),
        ("sneakers", "Puma Running Sneakers", "Clothing & Fashion",
         [("Myntra", 2499, "👟"), ("Flipkart", 2699, "👟"), ("Amazon", 2799, "👟")],
         "Lightweight running shoes with mesh upper"),
        ("backpack", "Wildcraft Laptop Backpack 30L", "Clothing & Fashion",
         [("Amazon", 1399, "🎒"), ("Flipkart", 1299, "🎒")],
         "Water-resistant 30L backpack, fits 15.6\" laptop"),
        ("biryani-kit", "Ready-to-cook Hyderabadi Biryani Kit", "Food & Dining",
         [("BigBasket", 249, "🍛"), ("Amazon", 279, "🍛")],
         "Pre-marinated biryani kit, serves 2"),
        ("coffee", "Nescafe Gold Instant Coffee 200g", "Food & Dining",
         [("BigBasket", 549, "☕"), ("Amazon", 579, "☕"), ("Flipkart", 565, "☕")],
         "Rich aroma instant coffee, 200g jar"),
        ("led-bulb", "Philips 9W LED Bulb (Pack of 4)", "Bills & Utilities",
         [("Amazon", 399, "💡"), ("Flipkart", 419, "💡")],
         "Cool daylight LED bulbs, energy efficient"),
        ("extension-board", "Goldmedal 6-Socket Extension Board", "Bills & Utilities",
         [("Flipkart", 549, "🔌"), ("Amazon", 599, "🔌")],
         "Surge-protected extension board with switch"),
        ("travel-pillow", "Memory Foam Travel Neck Pillow", "Travel & Transport",
         [("Amazon", 399, "🧳"), ("Flipkart", 349, "🧳")],
         "Ergonomic memory foam neck support pillow"),
        ("duffel-bag", "American Tourister Duffel Bag", "Travel & Transport",
         [("Flipkart", 1199, "🧳"), ("Amazon", 1349, "🧳")],
         "40L foldable travel duffel bag"),
        ("face-wash", "Cetaphil Gentle Skin Cleanser 250ml", "Health & Personal Care",
         [("Amazon", 549, "🧴"), ("BigBasket", 525, "🧴"), ("Flipkart", 560, "🧴")],
         "Dermatologist recommended gentle cleanser"),
        ("multivitamin", "HealthKart Multivitamin Tablets (60ct)", "Health & Personal Care",
         [("BigBasket", 449, "💊"), ("Amazon", 479, "💊")],
         "Daily multivitamin with zinc and vitamin C"),
        ("bluetooth-speaker", "JBL Go 3 Portable Speaker", "Entertainment",
         [("Amazon", 2799, "🔊"), ("Flipkart", 2649, "🔊")],
         "Portable waterproof Bluetooth speaker"),
        ("board-game", "Settlers of Catan Board Game", "Entertainment",
         [("Amazon", 2199, "🎲"), ("Flipkart", 2349, "🎲")],
         "Classic strategy board game, 3-4 players"),
        ("novel", "Atomic Habits - Paperback", "Entertainment",
         [("Amazon", 399, "📖"), ("Flipkart", 379, "📖")],
         "Bestselling self-improvement book by James Clear"),
    ]

    for group, name, category, listings, desc in catalog:
        for platform, price, emoji in listings:
            cur.execute(
                """INSERT INTO products
                   (product_group, name, category, platform, price, image_emoji, description)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (group, name, category, platform, price, emoji, desc),
            )


# ---------- Helper functions ----------

def get_profile():
    conn = get_db()
    profile = conn.execute("SELECT * FROM profile WHERE id = 1").fetchone()
    conn.close()
    return dict(profile)


def get_budgets():
    conn = get_db()
    rows = conn.execute("SELECT * FROM budgets").fetchall()
    conn.close()
    return {row["category"]: row["monthly_limit"] for row in rows}


def month_bounds(year, month):
    first = date(year, month, 1)
    last_day = calendar.monthrange(year, month)[1]
    last = date(year, month, last_day)
    return first.isoformat(), last.isoformat()


def get_monthly_summary(year, month):
    start, end = month_bounds(year, month)
    conn = get_db()
    rows = conn.execute(
        """SELECT category, source, SUM(amount) as total, COUNT(*) as cnt
           FROM expenses
           WHERE expense_date BETWEEN ? AND ?
           GROUP BY category, source""",
        (start, end),
    ).fetchall()

    total_row = conn.execute(
        "SELECT COALESCE(SUM(amount),0) as total FROM expenses WHERE expense_date BETWEEN ? AND ?",
        (start, end),
    ).fetchone()

    online_row = conn.execute(
        "SELECT COALESCE(SUM(amount),0) as total FROM expenses WHERE expense_date BETWEEN ? AND ? AND source='online'",
        (start, end),
    ).fetchone()

    offline_row = conn.execute(
        "SELECT COALESCE(SUM(amount),0) as total FROM expenses WHERE expense_date BETWEEN ? AND ? AND source='offline'",
        (start, end),
    ).fetchone()

    conn.close()

    category_totals = {cat: 0 for cat in CATEGORIES}
    for row in rows:
        category_totals[row["category"]] = category_totals.get(row["category"], 0) + row["total"]

    return {
        "total_spent": total_row["total"],
        "online_spent": online_row["total"],
        "offline_spent": offline_row["total"],
        "category_totals": category_totals,
    }


def get_yearly_summary(year):
    conn = get_db()
    monthly = []
    for m in range(1, 13):
        start, end = month_bounds(year, m)
        row = conn.execute(
            "SELECT COALESCE(SUM(amount),0) as total FROM expenses WHERE expense_date BETWEEN ? AND ?",
            (start, end),
        ).fetchone()
        monthly.append(row["total"])
    conn.close()
    return monthly


def find_cheaper_alternatives(product_id):
    conn = get_db()
    product = conn.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
    if not product:
        conn.close()
        return None, []
    alternatives = conn.execute(
        """SELECT * FROM products WHERE product_group = ? AND id != ? ORDER BY price ASC""",
        (product["product_group"], product_id),
    ).fetchall()
    conn.close()
    cheaper = [dict(a) for a in alternatives if a["price"] < product["price"]]
    return dict(product), cheaper


# ---------- Context processor ----------

@app.context_processor
def inject_cart_count():
    conn = get_db()
    row = conn.execute("SELECT COALESCE(SUM(quantity),0) as c FROM cart").fetchone()
    conn.close()
    return {"cart_count_global": row["c"]}


# ---------- Routes ----------

@app.route("/")
def dashboard():
    today = date.today()
    year, month = today.year, today.month
    profile = get_profile()
    budgets = get_budgets()
    summary = get_monthly_summary(year, month)
    yearly = get_yearly_summary(year)

    remaining = profile["monthly_salary"] - summary["total_spent"]
    spent_pct = (summary["total_spent"] / profile["monthly_salary"] * 100) if profile["monthly_salary"] > 0 else 0

    category_data = []
    for cat in CATEGORIES:
        spent = summary["category_totals"].get(cat, 0)
        limit = budgets.get(cat, 0)
        pct = (spent / limit * 100) if limit > 0 else 0
        category_data.append({
            "category": cat,
            "spent": spent,
            "limit": limit,
            "pct": min(pct, 100),
            "over": spent > limit and limit > 0,
        })

    conn = get_db()
    recent = conn.execute(
        "SELECT * FROM expenses ORDER BY expense_date DESC, id DESC LIMIT 6"
    ).fetchall()
    conn.close()

    return render_template(
        "dashboard.html",
        profile=profile,
        summary=summary,
        remaining=remaining,
        spent_pct=round(spent_pct, 1),
        category_data=category_data,
        yearly=yearly,
        month_name=calendar.month_name[month],
        year=year,
        recent=[dict(r) for r in recent],
    )


@app.route("/store")
def store():
    category_filter = request.args.get("category", "")
    conn = get_db()
    if category_filter:
        products = conn.execute(
            "SELECT * FROM products WHERE category = ? ORDER BY product_group, price ASC",
            (category_filter,),
        ).fetchall()
    else:
        products = conn.execute("SELECT * FROM products ORDER BY product_group, price ASC").fetchall()

    cart_count_row = conn.execute("SELECT COALESCE(SUM(quantity),0) as c FROM cart").fetchone()
    conn.close()

    # group by product_group, attach cheapest-flag
    grouped = {}
    for p in products:
        p = dict(p)
        grouped.setdefault(p["product_group"], []).append(p)

    groups = []
    for group_key, items in grouped.items():
        items_sorted = sorted(items, key=lambda x: x["price"])
        cheapest_id = items_sorted[0]["id"]
        for item in items_sorted:
            item["is_cheapest"] = item["id"] == cheapest_id
        groups.append(items_sorted)

    return render_template(
        "store.html",
        groups=groups,
        categories=CATEGORIES,
        active_category=category_filter,
        cart_count=cart_count_row["c"],
    )


@app.route("/cart/add/<int:product_id>", methods=["POST"])
def add_to_cart(product_id):
    conn = get_db()
    existing = conn.execute("SELECT * FROM cart WHERE product_id = ?", (product_id,)).fetchone()
    if existing:
        conn.execute("UPDATE cart SET quantity = quantity + 1 WHERE product_id = ?", (product_id,))
    else:
        conn.execute("INSERT INTO cart (product_id, quantity) VALUES (?, 1)", (product_id,))
    conn.commit()
    conn.close()
    flash("Added to cart", "success")
    return redirect(request.referrer or url_for("store"))


@app.route("/cart")
def view_cart():
    conn = get_db()
    items = conn.execute(
        """SELECT cart.id as cart_id, cart.quantity, products.*
           FROM cart JOIN products ON cart.product_id = products.id"""
    ).fetchall()
    conn.close()

    cart_items = []
    total = 0
    for item in items:
        item = dict(item)
        item["subtotal"] = item["price"] * item["quantity"]
        total += item["subtotal"]
        _, cheaper = find_cheaper_alternatives(item["id"])
        item["cheaper_alternatives"] = cheaper
        cart_items.append(item)

    return render_template("cart.html", cart_items=cart_items, total=total)


@app.route("/cart/update/<int:cart_id>", methods=["POST"])
def update_cart(cart_id):
    qty = int(request.form.get("quantity", 1))
    conn = get_db()
    if qty <= 0:
        conn.execute("DELETE FROM cart WHERE id = ?", (cart_id,))
    else:
        conn.execute("UPDATE cart SET quantity = ? WHERE id = ?", (qty, cart_id))
    conn.commit()
    conn.close()
    return redirect(url_for("view_cart"))


@app.route("/cart/remove/<int:cart_id>", methods=["POST"])
def remove_from_cart(cart_id):
    conn = get_db()
    conn.execute("DELETE FROM cart WHERE id = ?", (cart_id,))
    conn.commit()
    conn.close()
    return redirect(url_for("view_cart"))


@app.route("/checkout", methods=["POST"])
def checkout():
    conn = get_db()
    items = conn.execute(
        """SELECT cart.quantity, products.*
           FROM cart JOIN products ON cart.product_id = products.id"""
    ).fetchall()

    today_iso = date.today().isoformat()
    now_iso = datetime.now().isoformat()

    for item in items:
        for _ in range(item["quantity"]):
            conn.execute(
                """INSERT INTO expenses
                   (item_name, category, amount, source, platform, payment_mode, expense_date, notes, created_at)
                   VALUES (?, ?, ?, 'online', ?, 'Online Checkout', ?, ?, ?)""",
                (item["name"], item["category"], item["price"], item["platform"],
                 today_iso, f"Purchased via mock store ({item['platform']})", now_iso),
            )

    conn.execute("DELETE FROM cart")
    conn.commit()
    conn.close()
    flash("Order placed! Expenses logged automatically.", "success")
    return redirect(url_for("order_success"))


@app.route("/order-success")
def order_success():
    return render_template("order_success.html")


@app.route("/expenses")
def expenses_list():
    filter_source = request.args.get("source", "")
    filter_category = request.args.get("category", "")
    filter_month = request.args.get("month", "")

    query = "SELECT * FROM expenses WHERE 1=1"
    params = []
    if filter_source:
        query += " AND source = ?"
        params.append(filter_source)
    if filter_category:
        query += " AND category = ?"
        params.append(filter_category)
    if filter_month:
        query += " AND expense_date LIKE ?"
        params.append(f"{filter_month}%")
    query += " ORDER BY expense_date DESC, id DESC"

    conn = get_db()
    rows = conn.execute(query, params).fetchall()
    conn.close()

    total = sum(r["amount"] for r in rows)

    return render_template(
        "expenses.html",
        expenses=[dict(r) for r in rows],
        categories=CATEGORIES,
        filter_source=filter_source,
        filter_category=filter_category,
        filter_month=filter_month,
        total=total,
    )


@app.route("/expenses/add", methods=["GET", "POST"])
def add_expense():
    if request.method == "POST":
        conn = get_db()
        conn.execute(
            """INSERT INTO expenses
               (item_name, category, amount, source, platform, payment_mode, expense_date, notes, created_at)
               VALUES (?, ?, ?, 'offline', NULL, ?, ?, ?, ?)""",
            (
                request.form["item_name"],
                request.form["category"],
                float(request.form["amount"]),
                request.form["payment_mode"],
                request.form["expense_date"],
                request.form.get("notes", ""),
                datetime.now().isoformat(),
            ),
        )
        conn.commit()
        conn.close()
        flash("Offline expense added", "success")
        return redirect(url_for("expenses_list"))

    return render_template("add_expense.html", categories=CATEGORIES, today=date.today().isoformat())


@app.route("/expenses/delete/<int:expense_id>", methods=["POST"])
def delete_expense(expense_id):
    conn = get_db()
    conn.execute("DELETE FROM expenses WHERE id = ?", (expense_id,))
    conn.commit()
    conn.close()
    flash("Expense deleted", "success")
    return redirect(url_for("expenses_list"))


@app.route("/analytics")
def analytics():
    year = int(request.args.get("year", date.today().year))
    yearly = get_yearly_summary(year)

    profile = get_profile()
    yearly_total = sum(yearly)
    yearly_salary = profile["monthly_salary"] * 12

    conn = get_db()
    cat_rows = conn.execute(
        """SELECT category, SUM(amount) as total FROM expenses
           WHERE expense_date LIKE ? GROUP BY category""",
        (f"{year}%",),
    ).fetchall()
    conn.close()

    category_yearly = {cat: 0 for cat in CATEGORIES}
    for row in cat_rows:
        category_yearly[row["category"]] = row["total"]

    return render_template(
        "analytics.html",
        yearly=yearly,
        year=year,
        month_names=list(calendar.month_abbr)[1:],
        yearly_total=yearly_total,
        yearly_salary=yearly_salary,
        category_yearly=category_yearly,
        profile=profile,
    )


@app.route("/settings", methods=["GET", "POST"])
def settings():
    if request.method == "POST":
        conn = get_db()
        conn.execute(
            "UPDATE profile SET name = ?, monthly_salary = ?, salary_day = ? WHERE id = 1",
            (
                request.form["name"],
                float(request.form["monthly_salary"]),
                int(request.form["salary_day"]),
            ),
        )
        for cat in CATEGORIES:
            key = f"budget_{cat}"
            if key in request.form:
                conn.execute(
                    "UPDATE budgets SET monthly_limit = ? WHERE category = ?",
                    (float(request.form[key]), cat),
                )
        conn.commit()
        conn.close()
        flash("Settings updated", "success")
        return redirect(url_for("settings"))

    profile = get_profile()
    budgets = get_budgets()
    return render_template("settings.html", profile=profile, budgets=budgets, categories=CATEGORIES)


@app.route("/export/csv")
def export_csv():
    import csv
    import io
    from flask import Response

    conn = get_db()
    rows = conn.execute("SELECT * FROM expenses ORDER BY expense_date DESC").fetchall()
    conn.close()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Date", "Item", "Category", "Amount", "Source", "Platform", "Payment Mode", "Notes"])
    for r in rows:
        writer.writerow([r["expense_date"], r["item_name"], r["category"], r["amount"],
                          r["source"], r["platform"] or "-", r["payment_mode"] or "-", r["notes"]])

    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment;filename=expenses_export.csv"},
    )


if __name__ == "__main__":
    init_db()
    app.run(debug=True, host="0.0.0.0", port=5000)
