import os, secrets, string, json, urllib.request, urllib.error, uuid
from datetime import datetime, timezone
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import inspect, text

app = Flask(__name__, template_folder='.')
app.secret_key = os.environ.get("SECRET_KEY", "dev-only-change-this")
db_url = os.environ.get("DATABASE_URL", "sqlite:///orders.db")
if db_url.startswith("postgres://"):
    db_url = db_url.replace("postgres://", "postgresql://", 1)
app.config["SQLALCHEMY_DATABASE_URI"] = db_url
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
db = SQLAlchemy(app)
G2BULK_BASE = os.environ.get('G2BULK_API_BASE', 'https://api.g2bulk.com').rstrip('/')
GAME_CODE = 'mlbb'

class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(20), unique=True, nullable=False)
    player_id = db.Column(db.String(40), nullable=False)
    server_id = db.Column(db.String(30), nullable=False)
    package = db.Column(db.String(80), nullable=False)
    amount = db.Column(db.String(30), nullable=False)
    payment_ref = db.Column(db.String(100), default="")
    status = db.Column(db.String(30), default="Pending", nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    g2bulk_order_id = db.Column(db.String(40))
    g2bulk_status = db.Column(db.String(30), default="Not sent")
    g2bulk_price_usd = db.Column(db.String(30))
    g2bulk_idempotency_key = db.Column(db.String(36))
    g2bulk_error = db.Column(db.String(300))


def migrate_order_columns():
    table = Order.__tablename__
    existing = {col["name"] for col in inspect(db.engine).get_columns(table)}
    quote = db.engine.dialect.identifier_preparer.quote
    additions = {"g2bulk_order_id":"VARCHAR(40)", "g2bulk_status":"VARCHAR(30) DEFAULT 'Not sent'", "g2bulk_price_usd":"VARCHAR(30)", "g2bulk_idempotency_key":"VARCHAR(36)", "g2bulk_error":"VARCHAR(300)"}
    with db.engine.begin() as conn:
        for name, sql_type in additions.items():
            if name not in existing:
                conn.execute(text("ALTER TABLE " + quote(table) + " ADD COLUMN " + quote(name) + " " + sql_type))

def supplier_request(path, method="GET", payload=None, idem=None):
    key = os.environ.get("G2BULK_API_KEY", "").strip()
    if not key:
        raise RuntimeError("Missing G2BULK_API_KEY Railway variable.")
    body = None if payload is None else json.dumps(payload).encode("utf-8")
    headers = {"X-API-Key":key, "Accept":"application/json"}
    if body is not None: headers["Content-Type"] = "application/json"
    if idem: headers["X-Idempotency-Key"] = idem
    req = urllib.request.Request(G2BULK_BASE + path, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=20) as res:
            return json.loads(res.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:220]
        raise RuntimeError("G2Bulk HTTP " + str(exc.code) + ": " + detail) from exc
    except urllib.error.URLError as exc:
        raise RuntimeError("Supplier connection uncertain; check G2Bulk dashboard before retrying.") from exc

def live_catalogue():
    req = urllib.request.Request(G2BULK_BASE + "/v1/games/mlbb/catalogue")
    try:
        with urllib.request.urlopen(req, timeout=12) as res:
            data = json.loads(res.read().decode("utf-8"))
        if data.get("success"): return data.get("catalogues", []), None
    except Exception:
        pass
    return [], "Hindi makuha ang live package list. Subukan muli mamaya."

def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("admin"):
            return redirect(url_for("admin_login"))
        return fn(*args, **kwargs)
    return wrapper

@app.route("/", methods=["GET", "POST"])
def home():
    if request.method == "POST":
        player = request.form.get("player_id", "").strip()
        server = request.form.get("server_id", "").strip()
        package = request.form.get("package", "").strip()
        amount = request.form.get("amount", "").strip()
        payment_ref = request.form.get("payment_ref", "").strip()
        catalogue, _catalogue_error = live_catalogue()
        valid_packages = {str(item.get("name", "")) for item in catalogue}
        if not all([player, server, package, amount, payment_ref]):
            flash("Punan ang lahat ng kailangang field.")
            return redirect(url_for("home"))
        if package not in valid_packages:
            flash("Invalid or outdated package. Please choose a current package.")
            return redirect(url_for("home"))
        code = "ML" + ''.join(secrets.choice(string.ascii_uppercase + string.digits) for _ in range(8))
        order = Order(code=code, player_id=player, server_id=server, package=package,
                      amount=amount, payment_ref=payment_ref)
        db.session.add(order)
        db.session.commit()
        return render_template("created.html", order=order)
    catalogue, catalogue_error = live_catalogue()
    return render_template("home.html", dito=os.environ.get("SELLER_DITO", ""), catalogues=catalogue, catalogue_error=catalogue_error)

@app.route("/check", methods=["GET", "POST"])
def check_order():
    order = None
    if request.method == "POST":
        code = request.form.get("code", "").strip().upper()
        order = Order.query.filter_by(code=code).first()
    return render_template("check.html", order=order)

@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        if request.form.get("password", "") == os.environ.get("ADMIN_PASSWORD", "") and os.environ.get("ADMIN_PASSWORD"):
            session["admin"] = True
            return redirect(url_for("admin"))
        flash("Mali ang password.")
    return render_template("login.html")

@app.route("/admin/logout")
def admin_logout():
    session.clear()
    return redirect(url_for("admin_login"))

@app.route("/admin")
@admin_required
def admin():
    orders = Order.query.order_by(Order.created_at.desc()).all()
    return render_template("admin.html", orders=orders)

@app.route("/admin/status/<int:order_id>", methods=["POST"])
@admin_required
def update_status(order_id):
    order = Order.query.get_or_404(order_id)
    status = request.form.get("status")
    if status in ["Pending", "Processing", "Completed", "Rejected"]:
        order.status = status
        db.session.commit()
    return redirect(url_for("admin"))


@app.route("/admin/test-connections", methods=["POST"])
@admin_required
def test_connections():
    """Read-only checks for the app database and G2Bulk account authentication."""
    db_ok = False
    g2bulk_ok = False
    try:
        db.session.execute(text("SELECT 1")).scalar()
        db_ok = True
    except Exception:
        db.session.rollback()
    try:
        result = supplier_request("/v1/getMe")
        g2bulk_ok = bool(result.get("success"))
    except Exception:
        g2bulk_ok = False
    flash("Database connection: " + ("PASS" if db_ok else "FAILED") +
          " · G2Bulk API authentication: " + ("PASS" if g2bulk_ok else "FAILED") +
          ". Read-only test only; no purchase or wallet deduction.")
    return redirect(url_for("admin"))

@app.route("/admin/dry-run-g2bulk/<int:order_id>", methods=["POST"])
@admin_required
def dry_run_g2bulk(order_id):
    """Validate the supplier payload locally. This route NEVER calls G2Bulk."""
    order = Order.query.get_or_404(order_id)
    errors = []
    if not order.code or len(order.code) > 20:
        errors.append("invalid order code")
    if not order.player_id or not order.player_id.strip():
        errors.append("missing player ID")
    if not order.server_id or not order.server_id.strip():
        errors.append("missing server ID")
    if not order.package or len(order.package) > 80:
        errors.append("invalid catalogue name")
    if errors:
        flash("DRY RUN FAILED: " + ", ".join(errors) + ". No supplier request was sent.")
    else:
        payload = {"catalogue_name": order.package, "player_id": order.player_id, "server_id": order.server_id, "remark": "CODASHOP-" + order.code}
        # Only report safe metadata; do not persist or transmit the payload.
        flash("DRY RUN PASSED for " + order.code + ": payload fields validated (" + ", ".join(payload.keys()) + "). No G2Bulk API call, no wallet deduction, and no order status change.")
    return redirect(url_for("admin"))

@app.route("/admin/send-g2bulk/<int:order_id>", methods=["POST"])
@admin_required
def send_g2bulk(order_id):
    order = Order.query.get_or_404(order_id)
    if order.status != "Processing" or not order.payment_ref:
        flash("Verify DITO payment and set Processing before sending to supplier.")
        return redirect(url_for("admin"))
    if order.g2bulk_order_id or order.g2bulk_status == "Submission unknown":
        flash("This order may already have been submitted. Check the supplier dashboard; do not send again.")
        return redirect(url_for("admin"))
    if not order.g2bulk_idempotency_key:
        order.g2bulk_idempotency_key = str(uuid.uuid4())
    order.g2bulk_status = "Submitting"
    order.g2bulk_error = None
    db.session.commit()
    payload = {"catalogue_name":order.package, "player_id":order.player_id, "server_id":order.server_id, "remark":"CODASHOP-" + order.code}
    try:
        result = supplier_request("/v1/games/mlbb/order", "POST", payload, order.g2bulk_idempotency_key)
        supplier_order = result.get("order") or {}
        if not result.get("success") or not supplier_order.get("order_id"):
            order.g2bulk_status = "Rejected"
            order.g2bulk_error = str(result.get("message", "Supplier did not confirm order"))[:300]
        else:
            order.g2bulk_order_id = str(supplier_order["order_id"])
            order.g2bulk_status = str(supplier_order.get("status", "PENDING")).upper()
            order.g2bulk_price_usd = str(supplier_order.get("price", ""))
            if order.g2bulk_status == "COMPLETED": order.status = "Completed"
        db.session.commit()
    except Exception as exc:
        order.g2bulk_status = "Submission unknown"
        order.g2bulk_error = str(exc)[:300]
        db.session.commit()
    return redirect(url_for("admin"))

@app.route("/admin/sync-g2bulk/<int:order_id>", methods=["POST"])
@admin_required
def sync_g2bulk(order_id):
    order = Order.query.get_or_404(order_id)
    if not order.g2bulk_order_id:
        flash("No supplier order ID to check.")
        return redirect(url_for("admin"))
    try:
        result = supplier_request("/v1/games/orders/" + str(order.g2bulk_order_id))
        supplier_order = result.get("order") or {}
        if not result.get("success"): raise RuntimeError(result.get("message", "Status lookup failed"))
        state = str(supplier_order.get("status", order.g2bulk_status)).upper()
        order.g2bulk_status = state
        order.g2bulk_price_usd = str(supplier_order.get("price", order.g2bulk_price_usd or ""))
        order.g2bulk_error = str(supplier_order.get("message", ""))[:300] or None
        if state == "COMPLETED": order.status = "Completed"
        elif state == "FAILED": order.status = "Rejected"
        db.session.commit()
    except Exception as exc:
        flash("G2Bulk status check failed: " + str(exc)[:180])
    return redirect(url_for("admin"))

with app.app_context():
    db.create_all()
    migrate_order_columns()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
