"""Small demo site. All data is dummy data."""
import sqlite3
from flask import Flask, render_template, request

app = Flask(__name__)

# In-memory dummy database
db = sqlite3.connect(":memory:", check_same_thread=False)
db.execute("CREATE TABLE products (name TEXT, price INTEGER)")
db.executemany("INSERT INTO products VALUES (?, ?)",
               [("Rice Seeds", 120), ("Wheat Seeds", 100),
                ("Drip Kit", 900), ("Sprayer", 450)])

DUMMY_USER, DUMMY_PASS = "demo", "demo123"  # fake, for the demo only


@app.get("/")
def home():
    return render_template("home.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    message, code = "", 200
    if request.method == "POST":
        if (request.form.get("username") == DUMMY_USER
                and request.form.get("password") == DUMMY_PASS):
            message = "Login successful"
        else:
            message, code = "Invalid username or password", 401
    return render_template("login.html", message=message), code


@app.get("/search")
def search():
    q = request.args.get("q", "")
    rows = []
    if q:
        # Parameterised query: input is treated as data, never as SQL
        rows = db.execute("SELECT name, price FROM products WHERE name LIKE ?",
                          (f"%{q}%",)).fetchall()
    return render_template("search.html", q=q, rows=rows)
