"""Demo farm store. All data is dummy data."""
import math
import sqlite3
from flask import Flask, render_template, request

app = Flask(__name__)

# (name, category, brand, price in Rs, emoji used as the product picture)
PRODUCTS = [
    ("Rice Seeds", "Seeds", "GreenGrow", 120, "🌾"),
    ("Wheat Seeds", "Seeds", "GreenGrow", 100, "🌾"),
    ("Tomato Seeds", "Seeds", "AgriStar", 80, "🍅"),
    ("Pumpkin Seeds", "Seeds", "FarmPro", 95, "🎃"),
    ("Watermelon Seeds", "Seeds", "AgriStar", 150, "🍉"),
    ("Pea Seeds", "Seeds", "GreenGrow", 70, "🫛"),
    ("Organic Compost", "Fertilizers", "GreenGrow", 450, "🪴"),
    ("Growth Booster", "Fertilizers", "FarmPro", 620, "🧪"),
    ("Nitrogen Mix", "Fertilizers", "AgriStar", 380, "🧪"),
    ("Sulphur Plus", "Fertilizers", "FarmPro", 1750, "🧪"),
    ("Neem Pest Spray", "Pesticides", "GreenGrow", 225, "🛡️"),
    ("Weed Control", "Pesticides", "AgriStar", 190, "🛡️"),
    ("Fungus Guard", "Pesticides", "FarmPro", 340, "🛡️"),
    ("Drip Irrigation Kit", "Tools", "AgriStar", 900, "💧"),
    ("Hand Sprayer", "Tools", "FarmPro", 450, "🧴"),
    ("Garden Spade", "Tools", "GreenGrow", 260, "⛏️"),
    ("Pruning Shears", "Tools", "FarmPro", 310, "✂️"),
    ("Soil Test Kit", "Tools", "AgriStar", 520, "🔬"),
]
CATEGORIES = ["Seeds", "Fertilizers", "Pesticides", "Tools"]
BRANDS = ["GreenGrow", "FarmPro", "AgriStar"]
PER_PAGE = 6

db = sqlite3.connect(":memory:", check_same_thread=False)
db.execute("CREATE TABLE products (name TEXT, category TEXT, brand TEXT, "
           "price INTEGER, icon TEXT)")
db.executemany("INSERT INTO products VALUES (?, ?, ?, ?, ?)", PRODUCTS)

DUMMY_USER, DUMMY_PASS = "demo", "demo123"  # fake, for the demo only


@app.context_processor
def shared():
    return {"categories": CATEGORIES}


@app.get("/")
def home():
    latest = db.execute("SELECT name, category, brand, price, icon "
                        "FROM products ORDER BY rowid DESC LIMIT 4").fetchall()
    return render_template("home.html", latest=latest)


@app.route("/login", methods=["GET", "POST"])
def login():
    message, ok, code = "", False, 200
    if request.method == "POST":
        if (request.form.get("username") == DUMMY_USER
                and request.form.get("password") == DUMMY_PASS):
            message, ok = "Login successful", True
        else:
            message, code = "Invalid username or password", 401
    return render_template("login.html", message=message, ok=ok), code


@app.get("/search")
def search():
    q = request.args.get("q", "").strip()
    cats = [c for c in request.args.getlist("category") if c in CATEGORIES]
    brands = [b for b in request.args.getlist("brand") if b in BRANDS]
    min_p = request.args.get("min", type=int)
    max_p = request.args.get("max", type=int)
    page = max(request.args.get("page", 1, type=int), 1)

    # Every user value goes in as a parameter (?), never into the SQL text
    where, params = [], []
    if q:
        where.append("name LIKE ?")
        params.append(f"%{q}%")
    if cats:
        where.append("category IN (%s)" % ",".join("?" * len(cats)))
        params += cats
    if brands:
        where.append("brand IN (%s)" % ",".join("?" * len(brands)))
        params += brands
    if min_p is not None:
        where.append("price >= ?")
        params.append(min_p)
    if max_p is not None:
        where.append("price <= ?")
        params.append(max_p)
    clause = (" WHERE " + " AND ".join(where)) if where else ""

    total = db.execute("SELECT COUNT(*) FROM products" + clause, params).fetchone()[0]
    pages = max(math.ceil(total / PER_PAGE), 1)
    page = min(page, pages)
    rows = db.execute(
        "SELECT name, category, brand, price, icon FROM products" + clause +
        " ORDER BY name LIMIT ? OFFSET ?",
        params + [PER_PAGE, (page - 1) * PER_PAGE]).fetchall()

    keep = {"q": q, "min": min_p, "max": max_p, "category": cats, "brand": brands}
    keep = {k: v for k, v in keep.items() if v not in ("", None, [])}
    return render_template("search.html", q=q, rows=rows, total=total, page=page,
                           pages=pages, cats=cats, brands=brands, all_brands=BRANDS,
                           min_p=min_p, max_p=max_p, keep=keep)
