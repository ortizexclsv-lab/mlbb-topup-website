import os, secrets, string
from datetime import datetime, timezone
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-only-change-this")
db_url = os.environ.get("DATABASE_URL", "sqlite:///orders.db")
if db_url.startswith("postgres://"):
    db_url = db_url.replace("postgres://", "postgresql://", 1)
app.config["SQLALCHEMY_DATABASE_URI"] = db_url
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
db = SQLAlchemy(app)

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
        if not all([player, server, package, amount]):
            flash("Punan ang lahat ng kailangang field.")
            return redirect(url_for("home"))
        code = "ML" + ''.join(secrets.choice(string.ascii_uppercase + string.digits) for _ in range(8))
        order = Order(code=code, player_id=player, server_id=server, package=package,
                      amount=amount, payment_ref=payment_ref)
        db.session.add(order)
        db.session.commit()
        return render_template("created.html", order=order)
    return render_template(
        "home.html",
        dito=os.environ.get("SELLER_DITO", ""),
        gcash_name=os.environ.get("GCASH_NAME", ""),
        gcash_number=os.environ.get("GCASH_NUMBER", "")
    )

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

with app.app_context():
    db.create_all()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
