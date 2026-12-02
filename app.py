"""Mahakal General Traders MIS - Flask + SQLite prototype (BNCT 1212).
Run: pip install flask && python app.py  ->  http://127.0.0.1:5000
Logins (password 1234): clerk, store, accountant, manager"""
import sqlite3, os
from functools import wraps
from flask import Flask, g, render_template, request, redirect, url_for, session, flash, abort
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = "change-me-for-real-use"
DB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "mahakal_mis.db")
HOME = {"clerk": "pos", "store": "store", "accountant": "dashboard", "manager": "dashboard"}
METHODS = ("cash", "mobile", "bank", "credit")
NAV = {"clerk": [("pos", "New sale"), ("sales", "Sales")],
       "store": [("store", "Store")],
       "accountant": [("dashboard", "Dashboard"), ("customers", "Customers"), ("sales", "Sales"), ("reports", "Reports")],
       "manager": [("dashboard", "Dashboard"), ("pos", "New sale"), ("sales", "Sales"), ("customers", "Customers"),
                   ("products", "Products"), ("store", "Store"), ("reports", "Reports"), ("users", "Users")]}
app.jinja_env.filters["ugx"] = lambda n: f"{int(n or 0):,}"

def db():
    if "db" not in g:
        g.db = sqlite3.connect(DB); g.db.row_factory = sqlite3.Row
    return g.db

@app.teardown_appcontext
def close(_):
    d = g.pop("db", None)
    if d: d.close()

ICONS = {
 "dashboard": '<rect x="3" y="3" width="7" height="7"/><rect x="14" y="3" width="7" height="7"/><rect x="14" y="14" width="7" height="7"/><rect x="3" y="14" width="7" height="7"/>',
 "pos": '<circle cx="9" cy="21" r="1"/><circle cx="20" cy="21" r="1"/><path d="M1 1h4l2.68 13.39a2 2 0 0 0 2 1.61h9.72a2 2 0 0 0 2-1.61L23 6H6"/>',
 "sales": '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/>',
 "customers": '<path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/>',
 "products": '<path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"/><polyline points="3.27 6.96 12 12.01 20.73 6.96"/><line x1="12" y1="22.08" x2="12" y2="12"/>',
 "store": '<rect x="1" y="3" width="15" height="13"/><polygon points="16 8 20 8 23 11 23 16 16 16 16 8"/><circle cx="5.5" cy="18.5" r="2.5"/><circle cx="18.5" cy="18.5" r="2.5"/>',
 "reports": '<line x1="18" y1="20" x2="18" y2="10"/><line x1="12" y1="20" x2="12" y2="4"/><line x1="6" y1="20" x2="6" y2="14"/>',
 "users": '<path d="M16 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="8.5" cy="7" r="4"/><polyline points="17 11 19 13 23 9"/>',
 "password": '<rect x="3" y="11" width="18" height="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/>',
 "logout": '<path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/><polyline points="16 17 21 12 16 7"/><line x1="21" y1="12" x2="9" y2="12"/>',
 "more": '<line x1="3" y1="12" x2="21" y2="12"/><line x1="3" y1="6" x2="21" y2="6"/><line x1="3" y1="18" x2="21" y2="18"/>'}
TITLES = {"receipt": "Receipt", "report": "Report", "password": "Change password", "login": "Log in"}

@app.context_processor
def ctx():
    items = NAV.get(session.get("role"), [])
    return {"nav": items, "icons": ICONS, "page_title": dict(items).get(request.endpoint) or TITLES.get(request.endpoint, "Mahakal MIS"),
            "role_label": {"clerk": "Counter clerk", "store": "Storekeeper", "accountant": "Accountant", "manager": "Full access"}.get(session.get("role"), "")}

SCHEMA = """
CREATE TABLE users(id INTEGER PRIMARY KEY, username TEXT UNIQUE, pw TEXT, role TEXT, name TEXT, active INTEGER DEFAULT 1);
CREATE TABLE products(id INTEGER PRIMARY KEY, sku TEXT UNIQUE, name TEXT, category TEXT, cost INT, retail INT,
  wholesale INT, wholesale_min INT, stock INT, reorder INT);
CREATE TABLE customers(id INTEGER PRIMARY KEY, name TEXT, phone TEXT, kind TEXT, credit_limit INT DEFAULT 0);
CREATE TABLE suppliers(id INTEGER PRIMARY KEY, name TEXT UNIQUE, contact TEXT, phone TEXT);
CREATE TABLE sales(id INTEGER PRIMARY KEY, customer_id INT, user_id INT, total INT, cost INT, status TEXT DEFAULT 'active',
  void_reason TEXT, created TEXT DEFAULT (datetime('now','localtime')));
CREATE TABLE sale_items(id INTEGER PRIMARY KEY, sale_id INT, product_id INT, qty INT, price INT, cost INT);
CREATE TABLE payments(id INTEGER PRIMARY KEY, sale_id INT, method TEXT, amount INT);
CREATE TABLE invoices(id INTEGER PRIMARY KEY, customer_id INT, sale_id INT, amount INT, issued TEXT, paid INT DEFAULT 0);
CREATE TABLE debt_payments(id INTEGER PRIMARY KEY, customer_id INT, amount INT, method TEXT, user_id INT,
  created TEXT DEFAULT (datetime('now','localtime')));
CREATE TABLE gate_passes(id INTEGER PRIMARY KEY, sale_id INT, status TEXT DEFAULT 'pending', by_user INT, at TEXT);
CREATE TABLE grn(id INTEGER PRIMARY KEY, supplier_id INT, user_id INT, invoice_no TEXT, total_cost INT,
  created TEXT DEFAULT (datetime('now','localtime')));
CREATE TABLE grn_items(id INTEGER PRIMARY KEY, grn_id INT, product_id INT, qty INT, unit_cost INT);
CREATE TABLE audit(id INTEGER PRIMARY KEY, user TEXT, action TEXT, detail TEXT, ts TEXT DEFAULT (datetime('now','localtime')));
"""

def init():
    if os.path.exists(DB):
        c = sqlite3.connect(DB)
        if "active" not in [r[1] for r in c.execute("PRAGMA table_info(users)")]:
            c.execute("ALTER TABLE users ADD COLUMN active INTEGER DEFAULT 1")
        c.execute("UPDATE users SET name='Admin (Managing Director)' WHERE username='manager' AND name='Managing Director'")
        c.commit(); c.close(); return
    c = sqlite3.connect(DB); c.executescript(SCHEMA)
    pw = generate_password_hash("1234")
    c.executemany("INSERT INTO users(username,pw,role,name) VALUES(?,?,?,?)", [
        ("clerk", pw, "clerk", "Counter Clerk"), ("store", pw, "store", "Storekeeper"),
        ("accountant", pw, "accountant", "Accountant"), ("manager", pw, "manager", "Admin (Managing Director)")])
    c.executemany("INSERT INTO products(sku,name,category,cost,retail,wholesale,wholesale_min,stock,reorder) VALUES(?,?,?,?,?,?,?,?,?)", [
        ("CEM-TOR50", "Tororo Cement 50kg", "Cement", 29000, 32000, 30500, 50, 320, 200),
        ("CEM-HIM50", "Hima Cement 50kg", "Cement", 30000, 33000, 31500, 50, 180, 200),
        ("IRN-G30", "Iron Sheet G30 (3m)", "Roofing", 38000, 43000, 40500, 30, 140, 60),
        ("STL-Y12", "Steel Bar Y12 (12m)", "Steel", 36000, 40000, 38000, 20, 90, 40),
        ("STL-Y16", "Steel Bar Y16 (12m)", "Steel", 62000, 68000, 65000, 20, 25, 30),
        ("PNT-PL20", "Plascon Paint 20L", "Paint", 175000, 195000, 185000, 5, 18, 10),
        ("NAI-4IN", "Nails 4in (1kg)", "Fasteners", 5500, 7000, 6000, 25, 60, 30),
        ("TIM-2X4", "Timber 2x4 (12ft)", "Timber", 14000, 16500, 15000, 40, 75, 50)])
    c.executemany("INSERT INTO customers(name,phone,kind,credit_limit) VALUES(?,?,?,?)", [
        ("Walk-in customer", "", "retail", 0), ("Kato Builders Ltd", "0772 100 200", "contractor", 5000000),
        ("Zirobwe Construction Co.", "0701 300 400", "contractor", 3000000), ("Nakato Homes", "0753 500 600", "contractor", 1500000)])
    c.executemany("INSERT INTO suppliers(name,contact,phone) VALUES(?,?,?)", [
        ("Tororo Cement Ltd", "Sales desk", "0414 000 111"), ("Hima Cement Ltd", "Sales desk", "0414 000 222"),
        ("Roofings Ltd", "Sales desk", "0414 000 333"), ("Steel & Tube Industries", "Sales desk", "0414 000 444"),
        ("Plascon Uganda", "Sales desk", "0414 000 555")])
    c.execute("INSERT INTO invoices(customer_id,amount,issued) VALUES(3,1200000,date('now','-45 days'))")
    c.execute("INSERT INTO invoices(customer_id,amount,issued) VALUES(2,800000,date('now','-12 days'))")
    c.execute("INSERT INTO audit(user,action,detail) VALUES('system','SEED','Demo data loaded')")
    c.commit(); c.close()

def login_required(*roles):
    def deco(f):
        @wraps(f)
        def w(*a, **k):
            if "uid" not in session: return redirect(url_for("login"))
            u = db().execute("SELECT active FROM users WHERE id=?", (session["uid"],)).fetchone()
            if not u or u["active"] == 0: session.clear(); flash("Your account is disabled. Ask the admin.", "err"); return redirect(url_for("login"))
            if roles and session["role"] not in roles and session["role"] != "manager": abort(403)
            return f(*a, **k)
        return w
    return deco

def log(action, detail):
    db().execute("INSERT INTO audit(user,action,detail) VALUES(?,?,?)", (session.get("username", "?"), action, detail))

def owed(cid):
    r = db().execute("SELECT COALESCE(SUM(amount-paid),0) t, MIN(CASE WHEN amount>paid THEN issued END) o FROM invoices WHERE customer_id=?", (cid,)).fetchone()
    days = db().execute("SELECT CAST(julianday(date('now','localtime'))-julianday(?) AS INT)", (r["o"],)).fetchone()[0] if r["o"] else 0
    return r["t"], days

def toint(name, minimum=0):
    v = int(request.form.get(name) or 0)
    if v < minimum: raise ValueError
    return v

@app.errorhandler(403)
def forbidden(_): return render_template("error.html", msg="Your role cannot open this page."), 403

@app.route("/", methods=["GET", "POST"])
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        u = db().execute("SELECT * FROM users WHERE username=?", (request.form.get("username", "").strip().lower(),)).fetchone()
        raw = request.form.get("password", "")
        ok = bool(u) and (check_password_hash(u["pw"], raw) or check_password_hash(u["pw"], raw.strip()))
        if ok and u["active"] == 0:
            flash("This account is disabled. Ask the admin to re-enable it.", "err"); return render_template("login.html")
        if ok:
            session.update(uid=u["id"], role=u["role"], username=u["username"], name=u["name"])
            log("LOGIN", u["username"]); db().commit()
            return redirect(url_for(HOME[u["role"]]))
        flash("Wrong username or password. Check your username and password.", "err")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear(); return redirect(url_for("login"))

@app.route("/pos", methods=["GET", "POST"])
@login_required("clerk")
def pos():
    d = db()
    products = d.execute("SELECT * FROM products ORDER BY name").fetchall()
    customers = d.execute("SELECT * FROM customers").fetchall()
    cinfo = {c["id"]: owed(c["id"]) for c in customers}
    def page(): return render_template("pos.html", products=products, customers=customers, cinfo=cinfo, form=request.form)
    if request.method == "POST":
        def bad(msg): flash(msg, "err"); return page()
        try:
            cust = d.execute("SELECT * FROM customers WHERE id=?", (int(request.form["customer"]),)).fetchone()
            lines = [(p, toint(f"q{p['id']}")) for p in products]
            pay = {m: toint("pay_" + m) for m in METHODS}
        except (ValueError, KeyError):
            return bad("Quantities and payment amounts must be whole numbers, zero or more.")
        lines = [(p, q) for p, q in lines if q > 0]
        if not cust or not lines: return bad("Enter a quantity above zero for at least one item.")
        short = [f"{p['name']} (only {p['stock']} left)" for p, q in lines if q > p["stock"]]
        if short: return bad("Not enough stock: " + "; ".join(short))
        priced = [(p, q, p["wholesale"] if q >= p["wholesale_min"] else p["retail"]) for p, q, in lines]
        total = sum(q * pr for _, q, pr in priced); cost = sum(q * p["cost"] for p, q, _ in priced)
        diff = total - sum(pay.values())
        if diff: return bad(f"Payments must add up to UGX {total:,}. " + (f"UGX {diff:,} is still unassigned." if diff > 0 else f"They are UGX {-diff:,} over."))
        if pay["credit"]:
            if cust["kind"] != "contractor": return bad("Only contractor accounts can buy on credit. Pick a contractor or pay in full.")
            bal, days = owed(cust["id"])
            if days > 30:
                log("CREDIT_BLOCKED", f"{cust['name']} overdue {days} days"); d.commit()
                return bad(f"Credit blocked: {cust['name']} has an invoice {days} days overdue (limit 30). Collect payment first.")
            if bal + pay["credit"] > cust["credit_limit"]:
                log("CREDIT_BLOCKED", f"{cust['name']} limit exceeded"); d.commit()
                return bad(f"Credit blocked: UGX {bal + pay['credit']:,} would exceed the UGX {cust['credit_limit']:,} limit.")
        sid = d.execute("INSERT INTO sales(customer_id,user_id,total,cost) VALUES(?,?,?,?)", (cust["id"], session["uid"], total, cost)).lastrowid
        for p, q, pr in priced:
            d.execute("INSERT INTO sale_items(sale_id,product_id,qty,price,cost) VALUES(?,?,?,?,?)", (sid, p["id"], q, pr, p["cost"]))
            d.execute("UPDATE products SET stock=stock-? WHERE id=?", (q, p["id"]))
        for m, a in pay.items():
            if a: d.execute("INSERT INTO payments(sale_id,method,amount) VALUES(?,?,?)", (sid, m, a))
        if pay["credit"]:
            d.execute("INSERT INTO invoices(customer_id,sale_id,amount,issued) VALUES(?,?,?,date('now','localtime'))", (cust["id"], sid, pay["credit"]))
        d.execute("INSERT INTO gate_passes(sale_id) VALUES(?)", (sid,))
        log("SALE", f"#{sid} UGX {total:,}"); d.commit()
        flash(f"Sale #{sid} saved. The gate pass is waiting in the store.", "ok")
        return redirect(url_for("receipt", sid=sid))
    return page()

@app.route("/receipt/<int:sid>")
@login_required()
def receipt(sid):
    d = db()
    s = d.execute("SELECT s.*, c.name cust, u.name clerk, 'GP-'||printf('%05d',g.id) gp, g.status gps FROM sales s JOIN customers c ON c.id=s.customer_id "
                  "JOIN users u ON u.id=s.user_id JOIN gate_passes g ON g.sale_id=s.id WHERE s.id=?", (sid,)).fetchone()
    if not s: abort(404)
    items = d.execute("SELECT i.*, p.name FROM sale_items i JOIN products p ON p.id=i.product_id WHERE sale_id=?", (sid,)).fetchall()
    pays = d.execute("SELECT * FROM payments WHERE sale_id=?", (sid,)).fetchall()
    return render_template("receipt.html", s=s, items=items, pays=pays)

@app.route("/sales")
@login_required("clerk", "accountant")
def sales():
    rows = db().execute("""SELECT s.*, c.name cust, u.name clerk,
        (SELECT group_concat(method||' '||amount, ', ') FROM payments WHERE sale_id=s.id) pays,
        (SELECT status FROM gate_passes WHERE sale_id=s.id) gps
        FROM sales s JOIN customers c ON c.id=s.customer_id JOIN users u ON u.id=s.user_id ORDER BY s.id DESC LIMIT 50""").fetchall()
    return render_template("sales.html", rows=rows)

@app.post("/void/<int:sid>")
@login_required()
def void(sid):
    if session["role"] != "manager": abort(403)
    d = db(); reason = request.form.get("reason", "").strip()
    s = d.execute("SELECT * FROM sales WHERE id=?", (sid,)).fetchone()
    gp = d.execute("SELECT * FROM gate_passes WHERE sale_id=?", (sid,)).fetchone()
    inv = d.execute("SELECT * FROM invoices WHERE sale_id=?", (sid,)).fetchone()
    def no(m): flash(m, "err"); return redirect(url_for("sales"))
    if not s or s["status"] != "active": return no("That sale is already void or does not exist.")
    if not reason: return no("Give a reason before voiding a sale.")
    if gp["status"] == "dispatched": return no("Goods already left the yard. Voiding is only possible before dispatch.")
    if inv and inv["paid"]: return no("The contractor already paid part of this credit, so the sale cannot be voided.")
    for i in d.execute("SELECT * FROM sale_items WHERE sale_id=?", (sid,)).fetchall():
        d.execute("UPDATE products SET stock=stock+? WHERE id=?", (i["qty"], i["product_id"]))
    d.execute("UPDATE sales SET status='void', void_reason=? WHERE id=?", (reason, sid))
    d.execute("UPDATE gate_passes SET status='void' WHERE sale_id=?", (sid,))
    d.execute("DELETE FROM invoices WHERE sale_id=?", (sid,))
    log("VOID", f"sale #{sid} UGX {s['total']:,}: {reason}"); d.commit()
    flash(f"Sale #{sid} voided. Stock restored.", "ok"); return redirect(url_for("sales"))

@app.route("/store")
@login_required("store")
def store():
    d = db()
    passes = d.execute("SELECT g.id, 'GP-'||printf('%05d',g.id) code, g.sale_id, g.status, s.total, c.name cust FROM gate_passes g "
                       "JOIN sales s ON s.id=g.sale_id JOIN customers c ON c.id=s.customer_id ORDER BY g.status='pending' DESC, g.id DESC LIMIT 20").fetchall()
    return render_template("store.html", passes=passes, products=d.execute("SELECT * FROM products ORDER BY name").fetchall(),
                           suppliers=d.execute("SELECT * FROM suppliers ORDER BY name").fetchall())

@app.post("/dispatch/<int:gid>")
@login_required("store")
def dispatch(gid):
    d = db()
    n = d.execute("UPDATE gate_passes SET status='dispatched', by_user=?, at=datetime('now','localtime') WHERE id=? AND status='pending'", (session["uid"], gid)).rowcount
    if n: log("DISPATCH", f"gate pass #{gid}"); d.commit(); flash(f"Gate pass GP-{gid:05d} confirmed. The truck can leave.", "ok")
    else: flash("That gate pass is not waiting for dispatch.", "err")
    return redirect(url_for("store"))

@app.post("/supplier")
@login_required("store")
def supplier_add():
    n, c, p = (request.form.get(k, "").strip() for k in ("name", "contact", "phone"))
    if not n: flash("Enter the supplier's company name.", "err")
    elif db().execute("SELECT 1 FROM suppliers WHERE name=?", (n,)).fetchone(): flash("That supplier already exists.", "err")
    else:
        db().execute("INSERT INTO suppliers(name,contact,phone) VALUES(?,?,?)", (n, c, p)); log("SUPPLIER_ADD", n); db().commit()
        flash(f"Supplier {n} added.", "ok")
    return redirect(url_for("store"))

@app.post("/grn")
@login_required("store")
def grn():
    d = db()
    try: pid, sid, qty, uc = toint("product"), toint("supplier"), toint("qty", 1), toint("unit_cost", 1)
    except ValueError: flash("Pick a supplier and product, then enter a quantity and unit cost above zero.", "err"); return redirect(url_for("store"))
    inv = request.form.get("invoice", "").strip(); p = d.execute("SELECT * FROM products WHERE id=?", (pid,)).fetchone()
    if not inv or not p or not d.execute("SELECT 1 FROM suppliers WHERE id=?", (sid,)).fetchone():
        flash("Supplier, product and invoice number are required.", "err"); return redirect(url_for("store"))
    newcost = round((p["stock"] * p["cost"] + qty * uc) / (p["stock"] + qty))
    gid = d.execute("INSERT INTO grn(supplier_id,user_id,invoice_no,total_cost) VALUES(?,?,?,?)", (sid, session["uid"], inv, qty * uc)).lastrowid
    d.execute("INSERT INTO grn_items(grn_id,product_id,qty,unit_cost) VALUES(?,?,?,?)", (gid, pid, qty, uc))
    d.execute("UPDATE products SET stock=stock+?, cost=? WHERE id=?", (qty, newcost, pid))
    log("GRN", f"#{gid} {p['name']} +{qty} @ {uc:,}; average cost {p['cost']:,} to {newcost:,}"); d.commit()
    flash(f"Received {qty} x {p['name']}. Average cost is now UGX {newcost:,}.", "ok"); return redirect(url_for("store"))

@app.post("/count")
@login_required("store")
def count():
    d = db()
    try: pid, phys = toint("product"), toint("physical")
    except ValueError: flash("Enter the counted quantity as a whole number.", "err"); return redirect(url_for("store"))
    p = d.execute("SELECT * FROM products WHERE id=?", (pid,)).fetchone(); var = phys - p["stock"]
    d.execute("UPDATE products SET stock=? WHERE id=?", (phys, pid))
    log("STOCK_VARIANCE", f"{p['name']}: system {p['stock']}, counted {phys}, variance {var:+d}"); d.commit()
    flash(f"{p['name']}: variance {var:+d}. Stock corrected and logged.", "ok" if var == 0 else "err"); return redirect(url_for("store"))

@app.route("/customers")
@login_required("accountant")
def customers():
    rows = db().execute("SELECT * FROM customers ORDER BY kind DESC, name").fetchall()
    return render_template("customers.html", rows=rows, info={c["id"]: owed(c["id"]) for c in rows})

@app.post("/customer")
@login_required()
def customer_add():
    if session["role"] != "manager": abort(403)
    try: lim = toint("limit")
    except ValueError: flash("Credit limit must be a whole number.", "err"); return redirect(url_for("customers"))
    n, k = request.form.get("name", "").strip(), request.form.get("kind")
    if not n or k not in ("retail", "contractor"): flash("Enter a name and choose retail or contractor.", "err"); return redirect(url_for("customers"))
    db().execute("INSERT INTO customers(name,phone,kind,credit_limit) VALUES(?,?,?,?)", (n, request.form.get("phone", "").strip(), k, lim if k == "contractor" else 0))
    log("CUSTOMER_ADD", n); db().commit(); flash(f"{n} added.", "ok"); return redirect(url_for("customers"))

@app.post("/customer/<int:cid>/limit")
@login_required()
def customer_limit(cid):
    if session["role"] != "manager": abort(403)
    try: lim = toint("limit")
    except ValueError: flash("Credit limit must be a whole number.", "err"); return redirect(url_for("customers"))
    c = db().execute("SELECT * FROM customers WHERE id=? AND kind='contractor'", (cid,)).fetchone()
    if not c: flash("Only contractors have credit limits.", "err"); return redirect(url_for("customers"))
    db().execute("UPDATE customers SET credit_limit=? WHERE id=?", (lim, cid))
    log("LIMIT_CHANGE", f"{c['name']}: {c['credit_limit']:,} to {lim:,}"); db().commit()
    flash(f"Credit limit for {c['name']} is now UGX {lim:,}.", "ok"); return redirect(url_for("customers"))

@app.post("/customer/<int:cid>/pay")
@login_required("accountant")
def customer_pay(cid):
    d = db(); bal, _ = owed(cid)
    try: amt = toint("amount", 1)
    except ValueError: flash("Enter a payment amount above zero.", "err"); return redirect(url_for("customers"))
    m = request.form.get("method")
    if m not in ("cash", "mobile", "bank"): flash("Choose cash, mobile money or bank.", "err"); return redirect(url_for("customers"))
    if amt > bal: flash(f"That is more than the UGX {bal:,} owed.", "err"); return redirect(url_for("customers"))
    left = amt
    for i in d.execute("SELECT * FROM invoices WHERE customer_id=? AND amount>paid ORDER BY issued, id", (cid,)).fetchall():
        take = min(left, i["amount"] - i["paid"]); d.execute("UPDATE invoices SET paid=paid+? WHERE id=?", (take, i["id"])); left -= take
        if not left: break
    d.execute("INSERT INTO debt_payments(customer_id,amount,method,user_id) VALUES(?,?,?,?)", (cid, amt, m, session["uid"]))
    name = d.execute("SELECT name FROM customers WHERE id=?", (cid,)).fetchone()[0]
    log("DEBT_PAYMENT", f"{name} paid UGX {amt:,} by {m}"); d.commit()
    flash(f"Recorded UGX {amt:,} from {name}. Oldest invoices cleared first.", "ok"); return redirect(url_for("customers"))

@app.route("/products", methods=["GET", "POST"])
@login_required()
def products():
    if session["role"] != "manager": abort(403)
    return render_template("products.html", rows=db().execute("SELECT * FROM products ORDER BY category, name").fetchall())

@app.post("/product")
@login_required()
def product_add():
    if session["role"] != "manager": abort(403)
    try: r, w, wm, ro, cost = toint("retail", 1), toint("wholesale", 1), toint("wmin", 1), toint("reorder"), toint("cost", 1)
    except ValueError: flash("Prices and quantities must be whole numbers above zero.", "err"); return redirect(url_for("products"))
    sku, n, cat = (request.form.get(k, "").strip() for k in ("sku", "name", "category"))
    if not (sku and n and cat) or w > r: flash("Fill every field. Wholesale price cannot be above retail.", "err"); return redirect(url_for("products"))
    if db().execute("SELECT 1 FROM products WHERE sku=?", (sku,)).fetchone(): flash("That SKU already exists.", "err"); return redirect(url_for("products"))
    db().execute("INSERT INTO products(sku,name,category,cost,retail,wholesale,wholesale_min,stock,reorder) VALUES(?,?,?,?,?,?,?,0,?)", (sku, n, cat, cost, r, w, wm, ro))
    log("PRODUCT_ADD", f"{sku} {n}"); db().commit(); flash(f"{n} added with zero stock. Receive stock in the store.", "ok"); return redirect(url_for("products"))

@app.post("/product/<int:pid>")
@login_required()
def product_update(pid):
    if session["role"] != "manager": abort(403)
    try: r, w, wm, ro = toint("retail", 1), toint("wholesale", 1), toint("wmin", 1), toint("reorder")
    except ValueError: flash("Prices and quantities must be whole numbers above zero.", "err"); return redirect(url_for("products"))
    p = db().execute("SELECT * FROM products WHERE id=?", (pid,)).fetchone()
    if not p or w > r: flash("Wholesale price cannot be above retail.", "err"); return redirect(url_for("products"))
    db().execute("UPDATE products SET retail=?, wholesale=?, wholesale_min=?, reorder=? WHERE id=?", (r, w, wm, ro, pid))
    log("PRICE_CHANGE", f"{p['name']}: retail {p['retail']:,} to {r:,}, wholesale {p['wholesale']:,} to {w:,}"); db().commit()
    flash(f"{p['name']} updated.", "ok"); return redirect(url_for("products"))

@app.route("/dashboard")
@login_required("accountant")
def dashboard():
    d = db(); today = "date(created)=date('now','localtime')"
    rev = d.execute(f"SELECT COALESCE(SUM(total),0) r, COALESCE(SUM(total-cost),0) g FROM sales WHERE status='active' AND {today}").fetchone()
    takings = d.execute(f"SELECT p.method, SUM(p.amount) a FROM payments p JOIN sales s ON s.id=p.sale_id WHERE s.status='active' AND date(s.created)=date('now','localtime') GROUP BY p.method").fetchall()
    collected = d.execute(f"SELECT COALESCE(SUM(amount),0) FROM debt_payments WHERE {today}").fetchone()[0]
    low = d.execute("SELECT * FROM products WHERE stock<=reorder ORDER BY stock*1.0/MAX(reorder,1)").fetchall()
    aged = d.execute("""SELECT c.name, SUM(CASE WHEN age<=30 THEN due ELSE 0 END) b1, SUM(CASE WHEN age>30 AND age<=60 THEN due ELSE 0 END) b2,
        SUM(CASE WHEN age>60 AND age<=90 THEN due ELSE 0 END) b3, SUM(CASE WHEN age>90 THEN due ELSE 0 END) b4, SUM(due) tot
        FROM (SELECT customer_id, amount-paid due, julianday('now','localtime')-julianday(issued) age FROM invoices WHERE amount>paid) x
        JOIN customers c ON c.id=x.customer_id GROUP BY c.id ORDER BY tot DESC""").fetchall()
    return render_template("dashboard.html", rev=rev, takings=takings, collected=collected, low=low, aged=aged,
        stockval=d.execute("SELECT COALESCE(SUM(stock*cost),0) FROM products").fetchone()[0],
        variances=d.execute("SELECT * FROM audit WHERE action='STOCK_VARIANCE' ORDER BY id DESC LIMIT 5").fetchall(),
        audit=d.execute("SELECT * FROM audit ORDER BY id DESC LIMIT 12").fetchall())

ROLES = ("clerk", "store", "accountant", "manager")
ROLE_LABEL = {"clerk": "Counter clerk", "store": "Storekeeper", "accountant": "Accountant", "manager": "Admin (manager)"}

def admin_only():
    if session.get("role") != "manager": abort(403)

@app.route("/users")
@login_required()
def users():
    admin_only()
    return render_template("users.html", rows=db().execute("SELECT * FROM users ORDER BY role, username").fetchall(), labels=ROLE_LABEL)

@app.post("/user")
@login_required()
def user_add():
    admin_only(); d = db()
    un, nm, role, pw = (request.form.get(k, "").strip() for k in ("username", "name", "role", "password"))
    un = un.lower()
    def no(m): flash(m, "err"); return redirect(url_for("users"))
    if not (3 <= len(un) <= 20 and un.isalnum()): return no("Username must be 3-20 letters or digits.")
    if not nm or role not in ROLES: return no("Enter the full name and choose a role.")
    if len(pw) < 6: return no("Password must be at least 6 characters.")
    if d.execute("SELECT 1 FROM users WHERE username=?", (un,)).fetchone(): return no("That username is taken.")
    d.execute("INSERT INTO users(username,pw,role,name) VALUES(?,?,?,?)", (un, generate_password_hash(pw), role, nm))
    log("USER_ADD", f"{un} as {role}"); d.commit(); flash(f"Account {un} created. Give them the password in person.", "ok"); return redirect(url_for("users"))

@app.post("/user/<int:uid>/password")
@login_required()
def user_reset(uid):
    admin_only(); pw = request.form.get("password", "").strip(); d = db()
    u = d.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
    if not u or len(pw) < 6: flash("Password must be at least 6 characters.", "err"); return redirect(url_for("users"))
    d.execute("UPDATE users SET pw=? WHERE id=?", (generate_password_hash(pw), uid))
    log("PASSWORD_RESET", u["username"]); d.commit(); flash(f"Password for {u['username']} changed.", "ok"); return redirect(url_for("users"))

@app.post("/user/<int:uid>/active")
@login_required()
def user_toggle(uid):
    admin_only(); d = db(); u = d.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
    def no(m): flash(m, "err"); return redirect(url_for("users"))
    if not u: return no("User not found.")
    if uid == session["uid"]: return no("You cannot disable your own account.")
    now = 0 if u["active"] else 1
    if not now and u["role"] == "manager" and d.execute("SELECT COUNT(*) FROM users WHERE role='manager' AND active=1").fetchone()[0] < 2:
        return no("Keep at least one active admin.")
    d.execute("UPDATE users SET active=? WHERE id=?", (now, uid)); log("USER_ENABLE" if now else "USER_DISABLE", u["username"]); d.commit()
    flash(f"{u['username']} {'enabled' if now else 'disabled'}.", "ok"); return redirect(url_for("users"))

@app.route("/password", methods=["GET", "POST"])
@login_required()
def password():
    if request.method == "POST":
        d = db(); u = d.execute("SELECT * FROM users WHERE id=?", (session["uid"],)).fetchone()
        cur, new, new2 = (request.form.get(k, "") for k in ("current", "new", "confirm")); new, new2 = new.strip(), new2.strip()
        if not (check_password_hash(u["pw"], cur) or check_password_hash(u["pw"], cur.strip())): flash("Your current password is wrong.", "err")
        elif len(new) < 6: flash("New password must be at least 6 characters.", "err")
        elif new != new2: flash("The two new passwords do not match.", "err")
        else:
            d.execute("UPDATE users SET pw=? WHERE id=?", (generate_password_hash(new), u["id"])); log("PASSWORD_CHANGE", u["username"]); d.commit()
            flash("Password changed.", "ok"); return redirect(url_for(HOME[u["role"]]))
    return render_template("password.html")

@app.route("/reports")
@login_required("accountant")
def reports():
    return render_template("reports.html", today=db().execute("SELECT date('now','localtime')").fetchone()[0])

@app.route("/report/<kind>")
@login_required("accountant")
def report(kind):
    import csv, io
    from flask import Response
    d = db(); a = request.args
    fr = a.get("from") or "2000-01-01"; to = a.get("to") or "2999-12-31"
    N = True
    if kind == "sales":
        title = "Sales report with receipt lines"; cols = [("Receipt", N), ("Date", 0), ("Customer", 0), ("Item", 0), ("Qty", N), ("Price", N), ("Amount", N), ("Status", 0)]
        rows = [list(r) for r in d.execute("""SELECT s.id, date(s.created), c.name, p.name, i.qty, i.price, i.qty*i.price, s.status FROM sale_items i
            JOIN sales s ON s.id=i.sale_id JOIN customers c ON c.id=s.customer_id JOIN products p ON p.id=i.product_id
            WHERE date(s.created) BETWEEN ? AND ? ORDER BY s.id""", (fr, to))]
        foot = ["", "", "", "Total of active sales", "", "", sum(r[6] for r in rows if r[7] == "active"), ""]
    elif kind == "debtors":
        title = "Aged debtors"; cols = [("Contractor", 0), ("0-30 days", N), ("31-60", N), ("61-90", N), ("90+", N), ("Total", N)]
        rows = [list(r) for r in d.execute("""SELECT c.name, SUM(CASE WHEN age<=30 THEN due ELSE 0 END), SUM(CASE WHEN age>30 AND age<=60 THEN due ELSE 0 END),
            SUM(CASE WHEN age>60 AND age<=90 THEN due ELSE 0 END), SUM(CASE WHEN age>90 THEN due ELSE 0 END), SUM(due)
            FROM (SELECT customer_id, amount-paid due, julianday('now','localtime')-julianday(issued) age FROM invoices WHERE amount>paid) x
            JOIN customers c ON c.id=x.customer_id GROUP BY c.id ORDER BY 6 DESC""")]
        foot = ["Total"] + [sum(r[i] for r in rows) for i in range(1, 6)]
    elif kind == "stock":
        title = "Stock valuation"; cols = [("SKU", 0), ("Item", 0), ("Category", 0), ("Stock", N), ("Avg cost", N), ("Value", N)]
        rows = [list(r) for r in d.execute("SELECT sku, name, category, stock, cost, stock*cost FROM products ORDER BY category, name")]
        foot = ["", "", "Total", "", "", sum(r[5] for r in rows)]
    elif kind == "variance":
        title = "Stock variance"; cols = [("Time", 0), ("By", 0), ("Detail", 0)]
        rows = [list(r) for r in d.execute("SELECT ts, user, detail FROM audit WHERE action='STOCK_VARIANCE' AND date(ts) BETWEEN ? AND ? ORDER BY id DESC", (fr, to))]
        foot = None
    else: abort(404)
    if a.get("csv"):
        out = io.StringIO(); w = csv.writer(out); w.writerow([c[0] for c in cols]); w.writerows(rows)
        if foot: w.writerow(foot)
        return Response(out.getvalue(), mimetype="text/csv", headers={"Content-Disposition": f"attachment; filename={kind}_report.csv"})
    log("REPORT", kind); d.commit()
    return render_template("report.html", title=title, cols=cols, rows=rows, foot=foot, fr=a.get("from"), to=a.get("to"), kind=kind,
        now=d.execute("SELECT datetime('now','localtime')").fetchone()[0])

if __name__ == "__main__":
    init(); app.run(debug=True)
