import os, secrets, string
from datetime import datetime, timezone
from functools import wraps

from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.exc import IntegrityError

app = Flask(__name__, template_folder='.')
app.secret_key = os.environ.get("SECRET_KEY")
if not app.secret_key:
    raise RuntimeError("SECRET_KEY must be configured; refusing to start with an insecure default.")
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax", SESSION_COOKIE_SECURE=os.environ.get("SESSION_COOKIE_SECURE", "true").lower() == "true")
db_url = os.environ.get("DATABASE_URL", "sqlite:///orders.db")
if db_url.startswith("postgres://"):
    db_url = db_url.replace("postgres://", "postgresql://", 1)
app.config["SQLALCHEMY_DATABASE_URI"] = db_url
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
db = SQLAlchemy(app)

# Only list products whose current selling price has been explicitly configured.
# Add more products only after the seller confirms supplier cost and selling price.
PRODUCTS = {
    "Weekly Diamond Pass": 200,
}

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
    __table_args__ = (
        db.Index(
            "uq_orders_payment_ref_nonempty",
            "payment_ref",
            unique=True,
            sqlite_where=db.text("payment_ref <> ''"),
            postgresql_where=db.text("payment_ref <> ''"),
        ),
    )

def csrf_token():
    token = session.get("_csrf_token")
    if not token:
        token = secrets.token_urlsafe(32)
        session["_csrf_token"] = token
    return token

@app.context_processor
def inject_csrf_token():
    return {"csrf_token": csrf_token}

def valid_csrf():
    supplied = request.form.get("_csrf_token", "")
    expected = session.get("_csrf_token", "")
    return bool(supplied and expected and secrets.compare_digest(supplied, expected))

def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("admin"):
            return redirect(url_for("admin_login"))
        return fn(*args, **kwargs)
    return wrapper

@app.route("/", methods=["GET", "POST"])
def home():
    dito = os.environ.get("SELLER_DITO", "").strip()
    if request.method == "POST":
        if not valid_csrf():
            flash("Nag-expire ang form. I-refresh ang page at subukan ulit.")
            return redirect(url_for("home"))

        player = request.form.get("player_id", "").strip()
        server = request.form.get("server_id", "").strip()
        package = request.form.get("package", "").strip()
        payment_ref = request.form.get("payment_ref", "").strip()

        if not player.isdigit() or not (5 <= len(player) <= 20):
            flash("Pakisuri ang Player ID.")
            return redirect(url_for("home"))
        if not server.isdigit() or not (1 <= len(server) <= 10):
            flash("Pakisuri ang Server ID.")
            return redirect(url_for("home"))
        if package not in PRODUCTS:
            flash("Hindi available ang napiling package.")
            return redirect(url_for("home"))
        if not dito:
            flash("Hindi pa naka-configure ang DITO payment number. Hindi makakagawa ng paid order.")
            return redirect(url_for("home"))
        if not payment_ref or len(payment_ref) > 100:
            flash("Ilagay ang DITO Share Load transaction/reference number pagkatapos magbayad.")
            return redirect(url_for("home"))
        if Order.query.filter_by(payment_ref=payment_ref).first():
            flash("Nagamit na ang transaction/reference number na ito. Kontakin ang seller kung may problema.")
            return redirect(url_for("home"))

        code = "ML" + ''.join(secrets.choice(string.ascii_uppercase + string.digits) for _ in range(8))
        order = Order(
            code=code,
            player_id=player,
            server_id=server,
            package=package,
            amount=str(PRODUCTS[package]),
            payment_ref=payment_ref,
            status="Pending",
        )
        db.session.add(order)
        try:
            db.session.commit()
        except IntegrityError:
            # The database-level unique index also blocks simultaneous duplicate submissions.
            db.session.rollback()
            flash("Nagamit na ang transaction/reference number na ito. Kontakin ang seller kung may problema.")
            return redirect(url_for("home"))
        return render_template("created.html", order=order)
    return render_template("home.html", dito=dito, products=PRODUCTS)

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
        if not valid_csrf():
            flash("Nag-expire ang form. I-refresh ang page at subukan ulit.")
            return redirect(url_for("admin_login"))
        configured_password = os.environ.get("ADMIN_PASSWORD", "")
        if configured_password and secrets.compare_digest(request.form.get("password", ""), configured_password):
            session.clear()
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
    if not valid_csrf():
        flash("Nag-expire ang form. I-refresh ang dashboard.")
        return redirect(url_for("admin"))

    order = Order.query.get_or_404(order_id)
    new_status = request.form.get("status", "")
    allowed = {
        "Pending": {"Processing", "Rejected"},
        "Processing": {"Completed", "Rejected"},
        "Completed": set(),
        "Rejected": set(),
    }
    if new_status not in allowed.get(order.status, set()):
        flash("Hindi pinapayagan ang status change na ito.")
        return redirect(url_for("admin"))

    # Admin must manually confirm the real DITO load before moving to Processing.
    # Completed is only allowed after supplier delivery has actually been confirmed.
    order.status = new_status
    db.session.commit()
    flash("Na-update ang order status.")
    return redirect(url_for("admin"))

with app.app_context():
    db.create_all()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
