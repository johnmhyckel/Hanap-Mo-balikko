from flask import Flask, render_template, request, abort

app = Flask(__name__)

# ── Sample data ──────────────────────────────────────────────────────────────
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

# ── Helper ───────────────────────────────────────────────────────────────────
def get_item_by_id(item_id):
    return next((i for i in SAMPLE_ITEMS if i["id"] == item_id), None)

# ── Routes ───────────────────────────────────────────────────────────────────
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
    query = request.args.get("q", "")
    status_filter = request.args.get("status", "")
    items = SAMPLE_ITEMS
    if query:
        q = query.lower()
        items = [i for i in items if q in i["name"].lower() or q in i["category"].lower() or q in i["location"].lower()]
    if status_filter:
        items = [i for i in items if i["status"] == status_filter.lower()]
    return render_template("search.html", items=items, query=query, active_page="found")


@app.route("/lost")
def lost_items():
    items = [i for i in SAMPLE_ITEMS if i["status"] == "lost"]
    query = request.args.get("q", "")
    if query:
        q = query.lower()
        items = [i for i in items if q in i["name"].lower()]
    return render_template("search.html", items=items, query=query, active_page="lost")


@app.route("/found")
def found_items():
    items = [i for i in SAMPLE_ITEMS if i["status"] == "found"]
    query = request.args.get("q", "")
    if query:
        q = query.lower()
        items = [i for i in items if q in i["name"].lower()]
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


# ── 404 handler ──────────────────────────────────────────────────────────────
@app.errorhandler(404)
def not_found(e):
    return render_template("404.html"), 404


if __name__ == "__main__":
    app.run(debug=True, port=5000)
