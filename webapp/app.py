import os
import psycopg
from psycopg.rows import dict_row
from datetime import datetime
from functools import wraps
from pathlib import Path

from flask import Flask, request, redirect, url_for, session, flash, render_template_string, abort
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-before-deploying")
DATABASE_URL = os.environ.get("DATABASE_URL")
ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD")

BASE = """
<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{{ title }} · Smart Billing</title>
<style>
:root{--navy:#14213d;--blue:#2563eb;--bg:#f4f7fb;--ink:#182235;--muted:#718096;--line:#e6ebf2;--white:#fff;--green:#059669}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px Inter,system-ui,Segoe UI,sans-serif}
a{text-decoration:none;color:inherit}.layout{display:flex;min-height:100vh}.side{width:240px;background:var(--navy);color:#fff;padding:26px 18px;flex-shrink:0}
.brand{font-weight:800;font-size:19px;letter-spacing:.3px;padding:8px 10px 30px}.brand span{color:#60a5fa}
.nav a{display:block;padding:12px 14px;border-radius:10px;color:#cbd5e1;margin:5px 0}.nav a:hover,.nav a.active{background:#263957;color:white}
.main{flex:1;min-width:0}.top{height:70px;background:white;border-bottom:1px solid var(--line);display:flex;align-items:center;justify-content:space-between;padding:0 32px}
.content{padding:30px;max-width:1250px;margin:auto}.eyebrow{color:var(--muted);font-size:13px}.heading{font-size:27px;margin:5px 0 22px}
.grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:16px}.card,.panel{background:white;border:1px solid var(--line);border-radius:15px;padding:20px;box-shadow:0 3px 12px #17255408}
.metric{font-size:27px;font-weight:750;margin-top:8px}.muted{color:var(--muted)}.panel{margin-top:20px}
.panel h3{margin:0 0 16px;font-size:17px}.actions{display:flex;gap:10px;flex-wrap:wrap;margin-bottom:18px}
.btn{display:inline-block;border:0;border-radius:9px;padding:10px 15px;background:var(--blue);color:white;font-weight:650;cursor:pointer}.btn.secondary{background:#eaf0ff;color:#1d4ed8}.btn.danger{background:#fee2e2;color:#b91c1c}
table{width:100%;border-collapse:collapse}th,td{text-align:left;padding:12px 10px;border-bottom:1px solid var(--line);font-size:14px}th{color:var(--muted);font-weight:650}
form.stack{display:grid;gap:13px;max-width:620px}label{font-size:13px;font-weight:650;color:#475569}input,select{width:100%;margin-top:6px;padding:11px 12px;border:1px solid #d8e0eb;border-radius:9px;background:white;font:inherit}
.row{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px}.notice{padding:12px 15px;background:#eff6ff;border-radius:9px;margin:0 0 16px;color:#1e40af}
.flash{padding:11px 14px;background:#ecfdf5;color:#047857;border-radius:9px;margin-bottom:12px}
.login-wrap{min-height:100vh;display:grid;place-items:center;padding:20px}.login{width:min(420px,100%);background:white;padding:34px;border:1px solid var(--line);border-radius:18px;box-shadow:0 15px 50px #0f172a12}
.total{font-size:24px;font-weight:800;text-align:right;margin:20px 0}.right{text-align:right}
@media(max-width:900px){.side{width:190px}.grid{grid-template-columns:repeat(2,1fr)}.content{padding:20px}}
@media(max-width:620px){.layout{display:block}.side{width:100%;padding:12px}.brand{padding:5px 8px 12px}.nav{display:flex;overflow:auto}.nav a{white-space:nowrap}.top{padding:0 18px}.content{padding:16px}.grid{grid-template-columns:1fr 1fr}.row{grid-template-columns:1fr}table{min-width:620px}.panel{overflow:auto}}
</style></head><body>
{% if logged_in %}<div class="layout"><aside class="side"><div class="brand">SMART <span>BILLING</span></div><nav class="nav">
<a href="{{ url_for('dashboard') }}" class="{{ 'active' if page=='dashboard' else '' }}">▦ &nbsp; Dashboard</a>
<a href="{{ url_for('products') }}" class="{{ 'active' if page=='products' else '' }}">▤ &nbsp; Products</a>
<a href="{{ url_for('new_bill') }}" class="{{ 'active' if page=='billing' else '' }}">＋ &nbsp; Create Bill</a>
<a href="{{ url_for('bills') }}" class="{{ 'active' if page=='bills' else '' }}">▧ &nbsp; Bill History</a>
<a href="{{ url_for('reports') }}" class="{{ 'active' if page=='reports' else '' }}">◷ &nbsp; Reports</a>
</nav></aside><main class="main"><header class="top"><strong>{{ title }}</strong><span class="muted">{{ session.get('username') }} &nbsp;·&nbsp; <a href="{{ url_for('logout') }}">Logout</a></span></header><section class="content">
{% for msg in get_flashed_messages() %}<div class="flash">{{ msg }}</div>{% endfor %}
{{ body|safe }}</section></main></div>
{% else %}<div class="login-wrap"><div class="login"><div class="brand" style="color:#14213d;padding:0 0 8px">SMART <span>BILLING</span></div><p class="muted">Sign in to manage products, invoices and sales.</p>{% for msg in get_flashed_messages() %}<div class="flash">{{ msg }}</div>{% endfor %}{{ body|safe }}</div></div>{% endif %}
</body></html>
"""

def db():
    if not DATABASE_URL:
        raise RuntimeError("Set DATABASE_URL to your Neon PostgreSQL connection string in Render environment variables.")
    return psycopg.connect(DATABASE_URL, row_factory=dict_row)

def init_db():
    if not ADMIN_USERNAME or not ADMIN_PASSWORD:
        raise RuntimeError("Set ADMIN_USERNAME and ADMIN_PASSWORD environment variables before starting the web app.")
    with db() as con:
        con.execute("CREATE TABLE IF NOT EXISTS users (id BIGSERIAL PRIMARY KEY, username TEXT UNIQUE NOT NULL, password TEXT NOT NULL)")
        con.execute("CREATE TABLE IF NOT EXISTS products (id BIGSERIAL PRIMARY KEY, code TEXT UNIQUE NOT NULL, name TEXT NOT NULL, category TEXT, price DOUBLE PRECISION NOT NULL, quantity INTEGER NOT NULL DEFAULT 0)")
        con.execute("CREATE TABLE IF NOT EXISTS bills (id BIGSERIAL PRIMARY KEY, bill_no TEXT UNIQUE NOT NULL, customer_name TEXT NOT NULL, mobile TEXT NOT NULL, subtotal DOUBLE PRECISION NOT NULL, gst_percent DOUBLE PRECISION NOT NULL, gst_amount DOUBLE PRECISION NOT NULL, discount DOUBLE PRECISION NOT NULL, grand_total DOUBLE PRECISION NOT NULL, bill_date TEXT NOT NULL)")
        con.execute("CREATE TABLE IF NOT EXISTS bill_items (id BIGSERIAL PRIMARY KEY, bill_id BIGINT NOT NULL REFERENCES bills(id), product_name TEXT NOT NULL, quantity INTEGER NOT NULL, price DOUBLE PRECISION NOT NULL, total DOUBLE PRECISION NOT NULL)")
        user = con.execute("SELECT id FROM users WHERE username=%s", (ADMIN_USERNAME,)).fetchone()
        if user:
            con.execute("UPDATE users SET password=%s WHERE username=%s", (generate_password_hash(ADMIN_PASSWORD), ADMIN_USERNAME))
        else:
            con.execute("INSERT INTO users(username,password) VALUES(%s,%s)", (ADMIN_USERNAME, generate_password_hash(ADMIN_PASSWORD)))
_database_initialized = False

@app.before_request
def ensure_database():
    global _database_initialized
    if not _database_initialized:
        init_db()
        _database_initialized = True

def login_required(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        if not session.get("user_id"):
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapped

def page(title, page_name, body, logged_in=True, **context):
    return render_template_string(BASE, title=title, page=page_name, body=render_template_string(body, **context), logged_in=logged_in)

@app.route("/")
def index():
    return redirect(url_for("dashboard") if session.get("user_id") else url_for("login"))

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method == "POST":
        with db() as con:
            user = con.execute("SELECT * FROM users WHERE username=%s", (request.form.get("username","").strip(),)).fetchone()
        if user and check_password_hash(user["password"], request.form.get("password","")):
            session.clear()
            session["user_id"], session["username"] = user["id"], user["username"]
            return redirect(url_for("dashboard"))
        flash("Invalid username or password.")
    body = """<form class="stack" method="post"><h2 style="margin:10px 0">Welcome back</h2><label>Username<input name="username" required autocomplete="username"></label><label>Password<input name="password" type="password" required autocomplete="current-password"></label><button class="btn">Sign in</button></form>"""
    return page("Admin Login","",body,False)

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.route("/dashboard")
@login_required
def dashboard():
    with db() as con:
        products = con.execute("SELECT COUNT(*) n FROM products").fetchone()["n"]
        bills = con.execute("SELECT COUNT(*) n FROM bills").fetchone()["n"]
        revenue = con.execute("SELECT COALESCE(SUM(grand_total),0) n FROM bills").fetchone()["n"]
        today = datetime.now().strftime("%Y-%m-%d")
        today_sales = con.execute("SELECT COALESCE(SUM(grand_total),0) n FROM bills WHERE bill_date LIKE %s",(today+"%",)).fetchone()["n"]
        recent = con.execute("SELECT bill_no,customer_name,grand_total,bill_date FROM bills ORDER BY id DESC LIMIT 6").fetchall()
    body = """<div class="eyebrow">OVERVIEW</div><h1 class="heading">Dashboard</h1><div class="grid">
    <div class="card"><div class="muted">Total products</div><div class="metric">{{ products }}</div></div><div class="card"><div class="muted">Total bills</div><div class="metric">{{ bills }}</div></div>
    <div class="card"><div class="muted">Today's sales</div><div class="metric">₹{{ '%.2f'|format(today_sales) }}</div></div><div class="card"><div class="muted">Total revenue</div><div class="metric">₹{{ '%.2f'|format(revenue) }}</div></div></div>
    <div class="actions" style="margin-top:20px"><a class="btn" href="{{ url_for('new_bill') }}">＋ Create new bill</a><a class="btn secondary" href="{{ url_for('add_product') }}">＋ Add product</a></div>
    <div class="panel"><h3>Recent bills</h3><table><tr><th>Bill No.</th><th>Customer</th><th>Date</th><th class="right">Amount</th></tr>{% for b in recent %}<tr><td><a href="{{ url_for('bill_detail',bill_id=b['bill_no']) }}">{{ b['bill_no'] }}</a></td><td>{{ b['customer_name'] }}</td><td>{{ b['bill_date'] }}</td><td class="right">₹{{ '%.2f'|format(b['grand_total']) }}</td></tr>{% else %}<tr><td colspan="4" class="muted">No bills created yet.</td></tr>{% endfor %}</table></div>"""
    return page("Dashboard","dashboard",body,products=products,bills=bills,revenue=revenue,today_sales=today_sales,recent=recent)

@app.route("/products")
@login_required
def products():
    with db() as con: rows=con.execute("SELECT * FROM products ORDER BY id DESC").fetchall()
    body="""<div class="eyebrow">INVENTORY</div><h1 class="heading">Products</h1><div class="actions"><a class="btn" href="{{ url_for('add_product') }}">＋ Add product</a></div><div class="panel"><table><tr><th>Code</th><th>Name</th><th>Category</th><th>Price</th><th>Stock</th></tr>{% for p in rows %}<tr><td>{{ p['code'] }}</td><td>{{ p['name'] }}</td><td>{{ p['category'] or '—' }}</td><td>₹{{ '%.2f'|format(p['price']) }}</td><td>{{ p['quantity'] }}</td></tr>{% else %}<tr><td colspan="5" class="muted">No products yet. Add your first product.</td></tr>{% endfor %}</table></div>"""
    return page("Products","products",body,rows=rows)

@app.route("/products/add", methods=["GET","POST"])
@login_required
def add_product():
    if request.method=="POST":
        name=request.form.get("name","").strip(); category=request.form.get("category","").strip()
        try: price=float(request.form.get("price","")); qty=int(request.form.get("quantity",""))
        except ValueError: flash("Enter a valid price and whole-number stock quantity."); return redirect(url_for("add_product"))
        if not name or price<0 or qty<0: flash("Please enter valid product details."); return redirect(url_for("add_product"))
        with db() as con:
            code=f"P{(con.execute('SELECT COALESCE(MAX(id),0)+1 n FROM products').fetchone()['n']):04d}"
            con.execute("INSERT INTO products(code,name,category,price,quantity) VALUES(%s,%s,%s,%s,%s)",(code,name,category,price,qty))
        flash(f"Product {code} added."); return redirect(url_for("products"))
    body="""<h1 class="heading">Add product</h1><form class="stack" method="post"><label>Product name<input name="name" required></label><label>Category<input name="category"></label><div class="row"><label>Price (₹)<input name="price" type="number" min="0" step="0.01" required></label><label>Opening stock<input name="quantity" type="number" min="0" step="1" required></label></div><button class="btn">Save product</button></form>"""
    return page("Add Product","products",body)

@app.route("/billing", methods=["GET","POST"])
@login_required
def new_bill():
    with db() as con: products=con.execute("SELECT * FROM products WHERE quantity>0 ORDER BY name").fetchall()
    if request.method=="POST":
        customer=request.form.get("customer","").strip(); mobile=request.form.get("mobile","").strip()
        try:
            gst=float(request.form.get("gst","0")); discount=float(request.form.get("discount","0"))
            ids=request.form.getlist("product_id[]"); quantities=request.form.getlist("quantity[]")
            if not customer or not mobile or not ids: raise ValueError()
            if gst not in (0,5,12,18) or discount<0: raise ValueError()
            items=[]; subtotal=0
            with db() as con:
                for pid,q in zip(ids,quantities):
                    qty=int(q); product=con.execute("SELECT * FROM products WHERE id=%s",(int(pid),)).fetchone()
                    if not product or qty<1 or qty>product["quantity"]: raise ValueError()
                    total=product["price"]*qty; subtotal+=total; items.append((product,qty,total))
                gst_amount=subtotal*gst/100; grand=max(0,subtotal+gst_amount-discount)
                bill_no=f"BILL{(con.execute('SELECT COALESCE(MAX(id),0)+1 n FROM bills').fetchone()['n']):04d}"
                cur=con.execute("INSERT INTO bills(bill_no,customer_name,mobile,subtotal,gst_percent,gst_amount,discount,grand_total,bill_date) VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id",(bill_no,customer,mobile,subtotal,gst,gst_amount,discount,grand,datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
                bill_id = cur.fetchone()["id"]
                for product,qty,total in items:
                    con.execute("INSERT INTO bill_items(bill_id,product_name,quantity,price,total) VALUES(%s,%s,%s,%s,%s)",(bill_id,product["name"],qty,product["price"],total))
                    con.execute("UPDATE products SET quantity=quantity-%s WHERE id=%s",(qty,product["id"]))
            return redirect(url_for("bill_detail",bill_id=bill_no))
        except (ValueError,TypeError):
            flash("Check customer details, product quantities, stock, GST and discount. No bill was created.")
            return redirect(url_for("new_bill"))
    body="""<div class="eyebrow">SALES</div><h1 class="heading">Create a bill</h1>{% if not products %}<div class="notice">Add products with available stock before creating a bill.</div>{% endif %}<form class="stack" method="post"><div class="row"><label>Customer name<input name="customer" required></label><label>Mobile number<input name="mobile" required pattern="[0-9+ -]{7,16}"></label></div><div class="panel" style="margin:0"><h3>Bill items</h3><div id="items"><div class="row item"><label>Product<select name="product_id[]" required>{% for p in products %}<option value="{{ p['id'] }}">{{ p['name'] }} · ₹{{ '%.2f'|format(p['price']) }} · stock {{ p['quantity'] }}</option>{% endfor %}</select></label><label>Quantity<input name="quantity[]" type="number" min="1" value="1" required></label></div></div><button class="btn secondary" type="button" onclick="addItem()">＋ Add another item</button></div><div class="row"><label>GST<select name="gst"><option value="0">0%</option><option value="5">5%</option><option value="12">12%</option><option value="18">18%</option></select></label><label>Discount (₹)<input name="discount" type="number" min="0" step="0.01" value="0"></label></div><button class="btn" {% if not products %}disabled{% endif %}>Generate bill</button></form><script>function addItem(){let first=document.querySelector('.item');let clone=first.cloneNode(true);clone.querySelector('input').value=1;document.getElementById('items').appendChild(clone)}</script>"""
    return page("Create Bill","billing",body,products=products)

@app.route("/bills")
@login_required
def bills():
    with db() as con: rows=con.execute("SELECT * FROM bills ORDER BY id DESC").fetchall()
    body="""<h1 class="heading">Bill history</h1><div class="panel"><table><tr><th>Bill No.</th><th>Customer</th><th>Mobile</th><th>Date</th><th class="right">Total</th></tr>{% for b in rows %}<tr><td><a href="{{ url_for('bill_detail',bill_id=b['bill_no']) }}">{{ b['bill_no'] }}</a></td><td>{{ b['customer_name'] }}</td><td>{{ b['mobile'] }}</td><td>{{ b['bill_date'] }}</td><td class="right">₹{{ '%.2f'|format(b['grand_total']) }}</td></tr>{% else %}<tr><td colspan="5" class="muted">No bills available.</td></tr>{% endfor %}</table></div>"""
    return page("Bill History","bills",body,rows=rows)

@app.route("/bills/<bill_id>")
@login_required
def bill_detail(bill_id):
    with db() as con:
        bill=con.execute("SELECT * FROM bills WHERE bill_no=%s",(bill_id,)).fetchone()
        if not bill: abort(404)
        items=con.execute("SELECT * FROM bill_items WHERE bill_id=%s",(bill["id"],)).fetchall()
    body="""<div class="actions"><a class="btn secondary" href="{{ url_for('bills') }}">← Bill history</a><button class="btn" onclick="window.print()">Print invoice</button></div><div class="panel" id="invoice"><div style="display:flex;justify-content:space-between;gap:15px"><div><h2>SMART BILLING</h2><p class="muted">Sales invoice</p></div><div class="right"><strong>{{ bill['bill_no'] }}</strong><br><span class="muted">{{ bill['bill_date'] }}</span></div></div><hr style="border:0;border-top:1px solid #e6ebf2"><p><strong>Bill to:</strong> {{ bill['customer_name'] }}<br><strong>Mobile:</strong> {{ bill['mobile'] }}</p><table><tr><th>Product</th><th>Qty</th><th>Price</th><th class="right">Total</th></tr>{% for i in items %}<tr><td>{{ i['product_name'] }}</td><td>{{ i['quantity'] }}</td><td>₹{{ '%.2f'|format(i['price']) }}</td><td class="right">₹{{ '%.2f'|format(i['total']) }}</td></tr>{% endfor %}</table><div class="total">Subtotal: ₹{{ '%.2f'|format(bill['subtotal']) }}<br>GST ({{ bill['gst_percent'] }}%): ₹{{ '%.2f'|format(bill['gst_amount']) }}<br>Discount: ₹{{ '%.2f'|format(bill['discount']) }}<br><span style="color:#2563eb">Grand total: ₹{{ '%.2f'|format(bill['grand_total']) }}</span></div></div><style>@media print{.side,.top,.actions{display:none!important}.content{padding:0}.panel{border:0;box-shadow:none}}</style>"""
    return page(bill_id,"bills",body,bill=bill,items=items)

@app.route("/reports")
@login_required
def reports():
    with db() as con:
        total=con.execute("SELECT COUNT(*) n FROM bills").fetchone()["n"]
        revenue=con.execute("SELECT COALESCE(SUM(grand_total),0) n FROM bills").fetchone()["n"]
        top=con.execute("SELECT product_name,SUM(quantity) qty,SUM(total) amount FROM bill_items GROUP BY product_name ORDER BY qty DESC LIMIT 10").fetchall()
    body="""<h1 class="heading">Reports & analytics</h1><div class="grid"><div class="card"><div class="muted">Total bills</div><div class="metric">{{ total }}</div></div><div class="card"><div class="muted">Total revenue</div><div class="metric">₹{{ '%.2f'|format(revenue) }}</div></div></div><div class="panel"><h3>Top selling products</h3><table><tr><th>Product</th><th>Quantity sold</th><th class="right">Sales value</th></tr>{% for p in top %}<tr><td>{{ p['product_name'] }}</td><td>{{ p['qty'] }}</td><td class="right">₹{{ '%.2f'|format(p['amount']) }}</td></tr>{% else %}<tr><td colspan="3" class="muted">Sales data will appear after bills are created.</td></tr>{% endfor %}</table></div>"""
    return page("Reports","reports",body,total=total,revenue=revenue,top=top)

@app.get("/health")
def health():
    return {"status":"ok"}

if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)
