from flask import Flask, render_template, request, redirect
import sqlite3
import os
from datetime import datetime

template_dir = os.path.join(os.getcwd(), "templates")
app = Flask(__name__, template_folder=template_dir)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

def get_db():
    return sqlite3.connect(os.path.join(BASE_DIR, "database.db"))

PRODUCTS = ["Greeting Card", "Visiting Card", "Wedding Card", "Poster", "Banner"]
STATUSES = ["Pending", "In Progress", "Completed"]

# Dashboard
@app.route("/")
def dashboard():
    db = get_db()

    total_orders = db.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
    completed = db.execute("SELECT COUNT(*) FROM orders WHERE status='Completed'").fetchone()[0]
    pending = db.execute("SELECT COUNT(*) FROM orders WHERE status='Pending'").fetchone()[0]
    revenue = db.execute("SELECT SUM(total) FROM orders").fetchone()[0]

    db.close()

    return render_template("dashboard.html",
                           total=total_orders,
                           completed=completed,
                           pending=pending,
                           revenue=revenue or 0)

# Add Order
@app.route("/add_order", methods=["GET", "POST"])
def add_order():
    error = ""

    if request.method == "POST":
        name = request.form.get("name")
        product = request.form.get("product")
        qty = request.form.get("qty")
        price = request.form.get("price")

        if not name or not product or not qty or not price:
            error = "All fields are required"
        elif int(qty) <= 0 or int(price) <= 0:
            error = "Qty and Price must be positive"
        else:
            total = int(qty) * int(price)

            db = get_db()
            db.execute("""
                INSERT INTO orders (customer_name, product, qty, price, total, status, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (name, product, qty, price, total, "Pending",
                  datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
            db.commit()
            db.close()
            return redirect("/orders")

    return render_template("add_order.html", products=PRODUCTS, error=error)

# View Orders
@app.route("/orders")
def orders():
    search = request.args.get("search", "")
    status_filter = request.args.get("status", "")

    query = "SELECT * FROM orders WHERE 1=1"
    params = []

    if search:
        query += " AND customer_name LIKE ?"
        params.append(f"%{search}%")

    if status_filter:
        query += " AND status=?"
        params.append(status_filter)

    db = get_db()
    data = db.execute(query, params).fetchall()
    db.close()

    return render_template("orders.html",
                           orders=data,
                           search=search,
                           status_filter=status_filter,
                           statuses=STATUSES)

# Update Status
@app.route("/update_status/<int:id>", methods=["POST"])
def update_status(id):
    new_status = request.form.get("status")

    db = get_db()
    db.execute("UPDATE orders SET status=? WHERE id=?", (new_status, id))
    db.commit()
    db.close()

    return redirect("/orders")

# Delete Order
@app.route("/delete/<int:id>")
def delete(id):
    db = get_db()
    db.execute("DELETE FROM orders WHERE id=?", (id,))
    db.commit()
    db.close()

    return redirect("/orders")

if __name__ == "__main__":
    app.run()