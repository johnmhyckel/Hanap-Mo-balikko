import os
from flask import Flask, render_template, request, abort, redirect, url_for, flash, session
from supabase_client import supabase, AuthError
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "dev-secret-change-in-production")


# ── Context processor — injects current_user into every template ─────────────
@app.context_processor
def inject_user():
    user = session.get("user")
    return {"current_user": user}


# ── Sample data ───────────────────────────────────────────────────────────────
SAMPLE_ITEMS = [
    {
        "id": 1,
        "name": "iPhone 13 Pro Max",
        "category": "Electronics",
        "status": "found",
        "location": "SM City CDO",
        "date": "May 28, 2026",
        "reporter": "Elena G.",
        "ago": "2h ago",
        "img": "https://images.unsplash.com/photo-1632661674596-df8be070a5c5?w=400&q=80",
        "match": True,
        "description": (
            "Space gray iPhone 13 Pro Max with a cracked tempered glass protector. "
            "Has a dark blue MagSafe case with a small white star sticker on the back. "
            "Found near the food court entrance."
        ),
    },
    {
        "id": 2,
        "name": "Brown Wallet",
        "category": "Wallet",
        "status": "lost",
        "location": "Robinsons Cagayan de Oro",
        "date": "May 27, 2026",
        "reporter": "Mark D.",
        "ago": "5h ago",
        "img": "https://images.unsplash.com/photo-1627123424574-724758594e93?w=400&q=80",
        "match": False,
        "description": (
            "Slim brown leather bifold wallet. Contains two ATM cards, a driver's license, "
            "and approximately ₱800 in cash. Has a small 'MD' monogram embossed on the front."
        ),
    },
    {
        "id": 3,
        "name": "Black Backpack",
        "category": "Bags",
        "status": "found",
        "location": "Xavier University",
        "date": "May 26, 2026",
        "reporter": "Angelica S.",
        "ago": "1d ago",
        "img": "https://images.unsplash.com/photo-1553062407-98eeb64c6a62?w=400&q=80",
        "match": False,
        "description": (
            "Black school backpack with multiple compartments. Contains notebooks, a pencil case, "
            "and a water bottle. Found near the main gate of Xavier University."
        ),
    },
    {
        "id": 4,
        "name": "Keyring",
        "category": "Keys",
        "status": "lost",
        "location": "Ayala Centrio",
        "date": "May 25, 2026",
        "reporter": "James T.",
        "ago": "1d ago",
        "img": "https://images.unsplash.com/photo-1621351183012-e2f9972dd9bf?w=400&q=80",
        "match": False,
        "description": (
            "Set of house and car keys on a metal ring. Has a small black leather fob "
            "and a miniature flashlight attached. Lost near the cinema area."
        ),
    },
    {
        "id": 5,
        "name": "AirPods (2nd Gen)",
        "category": "Electronics",
        "status": "found",
        "location": "Limketkai Center",
        "date": "May 24, 2026",
        "reporter": "Rhea M.",
        "ago": "2d ago",
        "img": "https://images.unsplash.com/photo-1600294037681-c80b4cb5b434?w=400&q=80",
        "match": False,
        "description": (
            "White Apple AirPods 2nd generation in a white charging case. "
            "Found on a table at the food court. Case has no visible damage."
        ),
    },
    {
        "id": 6,
        "name": "Hoodie (Black)",
        "category": "Clothing",
        "status": "lost",
        "location": "Gaisano Mall",
        "date": "May 23, 2026",
        "reporter": "Daniel P.",
        "ago": "2d ago",
        "img": "https://images.unsplash.com/photo-1620799140408-edc6dcb6d633?w=400&q=80",
        "match": False,
        "description": (
            "Plain black pullover hoodie, size Large. Lost in the fitting room area "
            "of the clothing section. Has a small embroidered logo on the chest."
        ),
    },
]

DASHBOARD_REPORTS = [
    {"name": "iPhone 13 Pro Max",     "category": "Phone",       "date": "May 28, 2026", "location": "SM City CDO",   "status": "searching"},
    {"name": "Leather Tote Bag",      "category": "Bag",         "date": "May 27, 2026", "location": "Bus Terminal",  "status": "found"},
    {"name": "Student ID Card",       "category": "ID / Card",   "date": "May 26, 2026", "location": "MSU Campus",    "status": "matched"},
    {"name": "AirPods Pro Case",      "category": "Electronics", "date": "May 25, 2026", "location": "Coffee Shop",   "status": "searching"},
    {"name": "Gold Pendant Necklace", "category": "Jewelry",     "date": "May 24, 2026", "location": "Beach Resort",  "status": "found"},
]


# ── Helper ────────────────────────────────────────────────────────────────────
def get_item_by_id(item_id):
    return next((i for i in SAMPLE_ITEMS if i["id"] == item_id), None)


# ── Auth routes ───────────────────────────────────────────────────────────────

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        full_name        = request.form.get("full_name", "").strip()
        email            = request.form.get("email", "").strip()
        password         = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        if not full_name or not email or not password:
            flash("All fields are required.", "error")
            return redirect(url_for("register"))
        if password != confirm_password:
            flash("Passwords do not match.", "error")
            return redirect(url_for("register"))
        if len(password) < 8:
            flash("Password must be at least 8 characters.", "error")
            return redirect(url_for("register"))

        try:
            supabase.sign_up(email=email, password=password, full_name=full_name)
            flash("Account created successfully! Please sign in.", "success")
            return redirect(url_for("login"))
        except AuthError as e:
            flash(e.message, "error")
            return redirect(url_for("register"))
        except Exception as e:
            print(f"[REGISTER ERROR] {type(e).__name__}: {e}")
            flash(f"Debug — {type(e).__name__}: {str(e)[:300]}", "error")
            return redirect(url_for("register"))

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email    = request.form.get("email", "").strip()
        password = request.form.get("password", "")

        try:
            data     = supabase.sign_in(email=email, password=password)
            name     = (data.get("user", {}).get("user_metadata") or {}).get("full_name") or email.split("@")[0]
            initials = "".join(p[0].upper() for p in name.split()[:2])

            session["user"] = {
                "id":           data["user"]["id"],
                "email":        data["user"]["email"],
                "name":         name,
                "role":         "Community Member",
                "initials":     initials,
                "access_token": data["access_token"],
            }
            return redirect(url_for("dashboard"))
        except AuthError as e:
            flash(e.message, "error")
            return redirect(url_for("login"))
        except Exception as e:
            print(f"[LOGIN ERROR] {type(e).__name__}: {e}")
            flash(f"Debug — {type(e).__name__}: {str(e)[:300]}", "error")
            return redirect(url_for("login"))

    return render_template("login-page.html")


@app.route("/logout")
def logout():
    token = (session.get("user") or {}).get("access_token")
    if token:
        try:
            supabase.sign_out(access_token=token)
        except Exception:
            pass
    session.clear()
    return redirect(url_for("login"))


@app.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    reset_sent = False

    if request.method == "POST":
        email        = request.form.get("email", "").strip().lower()
        redirect_url = url_for("reset_password", _external=True)

        try:
            supabase.reset_password_for_email(email=email, redirect_to=redirect_url)
        except Exception as e:
            print(f"[FORGOT-PW ERROR] {type(e).__name__}: {e}")

        # Always show success — never reveal whether an email exists
        flash("If an account exists with this email, a password reset link has been sent.", "success")
        reset_sent = True

    return render_template("forgot-password.html", reset_sent=reset_sent)


@app.route("/reset-password", methods=["GET", "POST"])
def reset_password():
    access_token = request.args.get("access_token") or request.form.get("access_token", "")
    token_valid  = bool(access_token)

    if request.method == "POST":
        if not token_valid:
            flash("This reset link has expired. Please request a new one.", "error")
            return redirect(url_for("forgot_password"))

        password         = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        if len(password) < 8:
            flash("Password must be at least 8 characters.", "error")
            return render_template("reset-password.html", token=access_token, token_valid=True)

        if password != confirm_password:
            flash("Passwords do not match.", "error")
            return render_template("reset-password.html", token=access_token, token_valid=True)

        try:
            supabase.update_user(access_token=access_token, password=password)
            flash("Password reset successfully. Please sign in.", "success")
            return redirect(url_for("login"))

        except AuthError as e:
            flash(e.message, "error")
            return render_template("reset-password.html", token=access_token, token_valid=True)

        except Exception as e:
            print(f"[RESET-PW ERROR] {type(e).__name__}: {e}")
            flash("Could not reset password. The link may have expired.", "error")
            return render_template("reset-password.html", token=access_token, token_valid=True)

    return render_template("reset-password.html", token=access_token, token_valid=token_valid)


# ── App routes ────────────────────────────────────────────────────────────────

@app.route("/")
def landing():
    return render_template("landing.html", items=SAMPLE_ITEMS)


@app.route("/dashboard")
def dashboard():
    return render_template("dashboard.html", reports=DASHBOARD_REPORTS)


@app.route("/report")
def report():
    report_type = request.args.get("type", "lost")
    return render_template("report.html", report_type=report_type)


@app.route("/search")
def search():
    query         = request.args.get("q", "")
    status_filter = request.args.get("status", "")
    items         = SAMPLE_ITEMS
    if query:
        q     = query.lower()
        items = [i for i in items if q in i["name"].lower() or q in i["category"].lower() or q in i["location"].lower()]
    if status_filter:
        items = [i for i in items if i["status"] == status_filter.lower()]
    return render_template("search.html", items=items, query=query, active_page="found")


@app.route("/lost")
def lost_items():
    items = [i for i in SAMPLE_ITEMS if i["status"] == "lost"]
    query = request.args.get("q", "")
    if query:
        items = [i for i in items if query.lower() in i["name"].lower()]
    return render_template("search.html", items=items, query=query, active_page="lost")


@app.route("/found")
def found_items():
    items = [i for i in SAMPLE_ITEMS if i["status"] == "found"]
    query = request.args.get("q", "")
    if query:
        items = [i for i in items if query.lower() in i["name"].lower()]
    return render_template("search.html", items=items, query=query, active_page="found")


@app.route("/messages")
def messages():
    return render_template("messages.html")


@app.route("/settings")
def settings():
    return render_template("settings.html")


@app.route("/item/<int:item_id>")
def item_detail(item_id):
    item = get_item_by_id(item_id)
    if item is None:
        abort(404)
    return render_template("item.html", item=item)


# ── Error handlers ────────────────────────────────────────────────────────────

@app.errorhandler(404)
def not_found(e):
    return render_template("404.html"), 404


# ── Entry point ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    url = os.getenv("SUPABASE_URL", "NOT SET")
    print(f"\n{'='*55}")
    print(f"  Supabase URL : {url}")
    if "your-project-id" in url or url == "NOT SET":
        print("  ⚠  WARNING: .env has placeholder values — auth will not work.")
        print("  → Paste your real SUPABASE_URL and SUPABASE_PUBLISHABLE_KEY in .env")
    else:
        print("  ✓  Supabase URL loaded — good to go.")
    print(f"{'='*55}\n")
    app.run(debug=True, port=5000)
