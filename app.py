import os
import uuid
from datetime import datetime, timedelta
from flask import Flask, jsonify, render_template, request, abort, redirect, url_for, flash, session
from supabase_client import supabase, supabase_data, AuthError, SupabaseError

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY") or os.urandom(32)
app.config["MAX_CONTENT_LENGTH"] = 55 * 1024 * 1024
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.getenv("FLASK_ENV") == "production",
)
REPORT_ITEM_ID_OFFSET = 1_000_000


def password_problem(password):
    """Return a message if the password is too weak, otherwise None.

    Passwords are NEVER stored, logged, or flashed by this app. They are sent
    over HTTPS straight to Supabase Auth, which hashes them with bcrypt.
    """
    if len(password) < 8:
        return "Password must be at least 8 characters."
    if len(password) > 72:
        return "Password must be 72 characters or fewer."
    if not any(c.isalpha() for c in password) or not any(c.isdigit() for c in password):
        return "Password must include at least one letter and one number."
    return None


def get_client_id():
    client_id = session.get("client_id")
    if not client_id:
        client_id = uuid.uuid4().hex
        session["client_id"] = client_id
    for legacy_key in ("profile", "reports", "claims", "concerns", "chat_messages"):
        session.pop(legacy_key, None)
    return client_id


def get_client_profile(client_id=None):
    try:
        rows = supabase_data.select("profiles", {
            "select": "name,email,username,phone,bio,photo_path",
            "client_id": f"eq.{client_id or get_client_id()}",
            "limit": "1",
        })
    except SupabaseError:
        return {}
    if not rows:
        return {}
    profile = rows[0]
    profile["photo_url"] = ""
    if profile.get("photo_path"):
        try:
            profile["photo_url"] = supabase_data.create_signed_url("item-photos", profile["photo_path"])
        except SupabaseError:
            pass
    return profile


def report_for_template(row):
    photo_paths = row.get("photo_paths") or []
    photo_url = ""
    if photo_paths:
        try:
            photo_url = supabase_data.create_signed_url("item-photos", photo_paths[0])
        except SupabaseError:
            pass
    return {
        "id": REPORT_ITEM_ID_OFFSET + int(row["id"]),
        "name": row["name"],
        "category": row["category"],
        "date": row["item_date"],
        "location": row["location"],
        "status": row["status"],
        "reporter": row["reporter"],
        "ago": "Recently",
        "img": photo_url,
        "photo_paths": photo_paths,
        "match": False,
        "description": row.get("description", ""),
    }


def get_client_reports(client_id=None):
    try:
        rows = supabase_data.select("reports", {
            "select": "id,name,category,item_date,location,status,reporter,description,photo_paths",
            "client_id": f"eq.{client_id or get_client_id()}",
            "order": "id.desc",
            "limit": "20",
        })
    except SupabaseError:
        return []
    return [report_for_template(row) for row in rows]


def get_public_reports():
    try:
        rows = supabase_data.select("reports", {
            "select": "id,name,category,item_date,location,status,reporter,description,photo_paths",
            "order": "created_at.desc",
            "limit": "100",
        })
    except SupabaseError:
        return []
    return [report_for_template(row) for row in rows]


# ── Context processor — injects current_user into every template ─────────────
@app.context_processor
def inject_user():
    user = session.get("user")
    profile = get_client_profile()
    if user:
        user = {**user, **profile}
    elif profile:
        name = profile.get("name", "Guest")
        user = {**profile, "role": "Community Member", "initials": "".join(part[0].upper() for part in name.split()[:2])}
    return {"current_user": user}


# ── Helper ────────────────────────────────────────────────────────────────────
def get_item_by_id(item_id):
    if item_id < REPORT_ITEM_ID_OFFSET:
        return None
    report_id = item_id - REPORT_ITEM_ID_OFFSET
    try:
        rows = supabase_data.select("reports", {
            "select": "id,name,category,item_date,location,status,reporter,description,photo_paths,reward",
            "id": f"eq.{report_id}",
            "limit": "1",
        })
    except SupabaseError:
        return None
    if not rows:
        return None
    item = report_for_template(rows[0])
    item["reward"] = rows[0].get("reward", "")
    return item


def parse_item_date(value):
    for date_format in ("%B %d, %Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(value, date_format).date()
        except ValueError:
            continue
    return None


# ── Auth routes ───────────────────────────────────────────────────────────────

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        full_name        = request.form.get("full_name", "").strip()
        email            = request.form.get("email", "").strip().lower()
        password         = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        if not full_name or not email or not password:
            flash("All fields are required.", "error")
            return redirect(url_for("register"))
        if password != confirm_password:
            flash("Passwords do not match.", "error")
            return redirect(url_for("register"))
        problem = password_problem(password)
        if problem:
            flash(problem, "error")
            return redirect(url_for("register"))

        try:
            supabase.sign_up(email=email, password=password, full_name=full_name)
            flash("Account created successfully! Please sign in.", "success")
            return redirect(url_for("login"))
        except AuthError as e:
            flash(e.message, "error")
            return redirect(url_for("register"))
        except Exception as e:
            print(f"[REGISTER ERROR] {type(e).__name__}")
            flash("Could not create your account. Please try again.", "error")
            return redirect(url_for("register"))

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email    = request.form.get("email", "").strip().lower()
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
            }
            return redirect(url_for("dashboard"))
        except AuthError as e:
            flash(e.message, "error")
            return redirect(url_for("login"))
        except Exception as e:
            print(f"[LOGIN ERROR] {type(e).__name__}")
            flash("Could not sign in. Please try again.", "error")
            return redirect(url_for("login"))

    return render_template("login-page.html")


@app.route("/logout")
def logout():
    client_id = session.get("client_id")
    session.clear()
    if client_id:
        session["client_id"] = client_id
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
            print(f"[FORGOT-PW ERROR] {type(e).__name__}")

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

        problem = password_problem(password)
        if problem:
            flash(problem, "error")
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
            print(f"[RESET-PW ERROR] {type(e).__name__}")
            flash("Could not reset password. The link may have expired.", "error")
            return render_template("reset-password.html", token=access_token, token_valid=True)

    return render_template("reset-password.html", token=access_token, token_valid=token_valid)


# ── App routes ────────────────────────────────────────────────────────────────

@app.route("/")
def landing():
    items = [item for item in get_public_reports() if item["status"] == "found"]
    return render_template("landing.html", items=items)


@app.route("/dashboard")
def dashboard():
    reports = get_client_reports()
    public_reports = get_public_reports()
    lost_count = sum(item["status"] == "lost" for item in public_reports)
    found_count = sum(item["status"] == "found" for item in public_reports)
    matched_count = sum(item["status"] == "matched" for item in public_reports)
    total_count = lost_count + found_count + matched_count
    activities = [{
        "icon": "description",
        "text": f"You reported {item['name']}",
        "time": item["ago"],
    } for item in reports[:3]]
    return render_template(
        "dashboard.html",
        reports=reports,
        activities=activities,
        stats={
            "lost": lost_count,
            "found": found_count,
            "matched": matched_count,
            "recovery_rate": round(matched_count * 100 / total_count) if total_count else 0,
        },
    )


@app.route("/report", methods=["GET", "POST"])
def report():
    report_type = request.values.get("report_type") or request.values.get("type", "lost")
    if request.method == "POST":
        item_name = request.form.get("item_name", "").strip()
        category = request.form.get("category", "").strip()
        location = request.form.get("location", "").strip()
        date = request.form.get("date_lost", "").strip()
        if report_type not in ("lost", "found"):
            report_type = "lost"

        if not all((item_name, category, location, date)):
            flash("Item name, category, date, and location are required.", "error")
            return redirect(url_for("report", type=report_type))

        client_id = get_client_id()
        profile = get_client_profile(client_id)
        reporter = (session.get("user") or {}).get("name") or profile.get("name") or "Guest"
        photos = [photo for photo in request.files.getlist("photos") if photo and photo.filename]
        if len(photos) > 5:
            flash("Upload no more than five photos per report.", "error")
            return redirect(url_for("report", type=report_type))

        uploaded_paths = []
        try:
            datetime.strptime(date, "%Y-%m-%d")
            for photo in photos:
                if photo.mimetype not in ("image/jpeg", "image/png"):
                    raise SupabaseError("Only JPEG and PNG photos are allowed.")
                content = photo.read()
                if len(content) > 10 * 1024 * 1024:
                    raise SupabaseError("Each photo must be no larger than 10 MB.")
                extension = "jpg" if photo.mimetype == "image/jpeg" else "png"
                object_path = f"{client_id}/{uuid.uuid4().hex}.{extension}"
                supabase_data.upload("item-photos", object_path, content, photo.mimetype)
                uploaded_paths.append(object_path)

            supabase_data.insert("reports", {
                "client_id": client_id,
                "name": item_name,
                "category": category,
                "item_date": date,
                "lost_time": request.form.get("time_lost", "").strip() or None,
                "location": location,
                "status": report_type,
                "reporter": reporter,
                "description": request.form.get("description", "").strip(),
                "contact_method": request.form.get("contact_method", "in_app"),
                "reward": request.form.get("reward", "").strip(),
                "photo_paths": uploaded_paths,
            })
        except ValueError:
            supabase_data.remove("item-photos", uploaded_paths)
            flash("Enter a valid report date.", "error")
            return redirect(url_for("report", type=report_type))
        except SupabaseError as error:
            supabase_data.remove("item-photos", uploaded_paths)
            flash(error.message, "error")
            return redirect(url_for("report", type=report_type))

        flash("Report and photos saved to Supabase." if uploaded_paths else "Report saved to Supabase.", "success")
        return redirect(url_for("dashboard"))

    return render_template("report.html", report_type=report_type)


@app.route("/search")
def search():
    query         = request.args.get("q", "")
    status_filter = request.args.get("status", "")
    category_aliases = {"wallets": "wallet"}
    categories    = [category_aliases.get(value.strip().lower(), value.strip().lower()) for value in request.args.get("category", "").split(",") if value.strip()]
    location      = request.args.get("location", "").strip().lower()
    days          = request.args.get("days", type=int)
    date_from     = request.args.get("date_from", "")
    date_to       = request.args.get("date_to", "")
    items         = get_public_reports()
    if query:
        q     = query.lower()
        items = [i for i in items if q in i["name"].lower() or q in i["category"].lower() or q in i["location"].lower()]
    if status_filter:
        items = [i for i in items if i["status"] == status_filter.lower()]
    if categories:
        items = [i for i in items if i["category"].lower() in categories]
    if location:
        items = [i for i in items if location in i["location"].lower()]
    if days and days > 0:
        cutoff = datetime.now().date() - timedelta(days=days)
        recent_items = []
        for item in items:
            item_date = parse_item_date(item["date"])
            if item_date and item_date >= cutoff:
                recent_items.append(item)
        items = recent_items
    if date_from or date_to:
        try:
            start_date = datetime.strptime(date_from, "%Y-%m-%d").date() if date_from else None
            end_date = datetime.strptime(date_to, "%Y-%m-%d").date() if date_to else None
        except ValueError:
            abort(400)
        filtered_items = []
        for item in items:
            item_date = parse_item_date(item["date"])
            if item_date and (start_date is None or item_date >= start_date) and (end_date is None or item_date <= end_date):
                filtered_items.append(item)
        items = filtered_items
    return render_template(
        "search.html",
        items=items,
        query=query,
        active_page="found",
        filters={"status": status_filter, "category": request.args.get("category", ""), "location": request.args.get("location", ""), "date_from": date_from, "date_to": date_to, "days": days or ""},
    )


@app.route("/lost")
def lost_items():
    items = [i for i in get_public_reports() if i["status"] == "lost"]
    query = request.args.get("q", "")
    if query:
        items = [i for i in items if query.lower() in i["name"].lower()]
    return render_template("search.html", items=items, query=query, active_page="lost")


@app.route("/found")
def found_items():
    items = [i for i in get_public_reports() if i["status"] == "found"]
    query = request.args.get("q", "")
    if query:
        items = [i for i in items if query.lower() in i["name"].lower()]
    return render_template("search.html", items=items, query=query, active_page="found")


@app.route("/messages", methods=["GET", "POST"])
def messages():
    client_id = get_client_id()
    if request.method == "POST":
        item_id = request.form.get("item_id", type=int)
        if not item_id:
            return jsonify({"error": "Choose a report before sending a message."}), 400
        selected_item = get_item_by_id(item_id)
        if selected_item is None:
            abort(404)
        text = request.form.get("message", "").strip()
        attachment_file = request.files.get("attachment")
        attachment_name = ""
        attachment_path = ""
        if attachment_file and attachment_file.filename:
            if attachment_file.mimetype not in ("image/jpeg", "image/png"):
                return jsonify({"error": "Only JPEG and PNG attachments are allowed."}), 400
            content = attachment_file.read()
            if len(content) > 10 * 1024 * 1024:
                return jsonify({"error": "Attachments must be no larger than 10 MB."}), 400
            attachment_name = attachment_file.filename[:255]
            extension = "jpg" if attachment_file.mimetype == "image/jpeg" else "png"
            attachment_path = f"{client_id}/messages/{uuid.uuid4().hex}.{extension}"
            try:
                supabase_data.upload("item-photos", attachment_path, content, attachment_file.mimetype)
            except SupabaseError as error:
                return jsonify({"error": error.message}), 503
        if not text and not attachment_name:
            return jsonify({"error": "Enter a message or attach a file first."}), 400
        try:
            saved_message = supabase_data.insert("chat_messages", {
                "client_id": client_id,
                "item_id": item_id,
                "message": text,
                "attachment_name": attachment_name,
                "attachment_path": attachment_path,
            }) or {}
        except SupabaseError as error:
            if attachment_path:
                supabase_data.remove("item-photos", [attachment_path])
            return jsonify({"error": error.message}), 503
        attachment_url = ""
        if attachment_path:
            try:
                attachment_url = supabase_data.create_signed_url("item-photos", attachment_path)
            except SupabaseError:
                pass
        return jsonify({
            "ok": True,
            "message": {
                "conversation": str(item_id),
                "text": text,
                "attachment": attachment_name,
                "attachment_url": attachment_url,
                "id": saved_message.get("id"),
            },
        })
    try:
        message_rows = supabase_data.select("chat_messages", {
            "select": "item_id,message,attachment_name,created_at",
            "client_id": f"eq.{client_id}",
            "order": "id.desc",
            "limit": "100",
        })
        claim_rows = supabase_data.select("claims", {
            "select": "item_id,created_at",
            "client_id": f"eq.{client_id}",
            "order": "id.desc",
            "limit": "100",
        })
    except SupabaseError:
        message_rows = []
        claim_rows = []

    items_by_id = {item["id"]: item for item in get_public_reports()}
    thread_rows = {}
    for row in message_rows:
        thread_rows.setdefault(int(row["item_id"]), row)
    for row in claim_rows:
        thread_rows.setdefault(int(row["item_id"]), row)

    conversations = []
    for thread_item_id, latest in thread_rows.items():
        item = items_by_id.get(thread_item_id)
        if item:
            conversations.append({
                "item": item,
                "preview": latest.get("message") or latest.get("attachment_name") or "Claim submitted",
                "time": latest.get("created_at", ""),
            })

    selected_id = request.args.get("item_id", type=int)
    if selected_id is None and conversations:
        selected_id = conversations[0]["item"]["id"]
    selected_item = items_by_id.get(selected_id) if selected_id else None
    if selected_id and selected_item is None:
        selected_item = get_item_by_id(selected_id)
    if selected_id and selected_item is None:
        abort(404)
    if selected_item and not any(thread["item"]["id"] == selected_item["id"] for thread in conversations):
        conversations.insert(0, {"item": selected_item, "preview": "No messages yet", "time": ""})

    chat_messages = []
    if selected_item:
        try:
            rows = supabase_data.select("chat_messages", {
                "select": "id,item_id,message,attachment_name,attachment_path,created_at",
                "client_id": f"eq.{client_id}",
                "item_id": f"eq.{selected_item['id']}",
                "order": "id.asc",
                "limit": "100",
            })
        except SupabaseError:
            rows = []
        for row in rows:
            attachment_url = ""
            if row.get("attachment_path"):
                try:
                    attachment_url = supabase_data.create_signed_url("item-photos", row["attachment_path"])
                except SupabaseError:
                    pass
            chat_messages.append({
                "text": row.get("message", ""),
                "attachment": row.get("attachment_name", ""),
                "attachment_url": attachment_url,
                "time": row.get("created_at", ""),
            })
    return render_template(
        "messages.html",
        conversations=conversations,
        chat_messages=chat_messages,
        selected_item=selected_item,
    )


@app.route("/settings", methods=["GET", "POST"])
def settings():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        if not name or not email:
            flash("Name and email are required.", "error")
            return redirect(url_for("settings", _anchor="profile"))
        client_id = get_client_id()
        old_profile = get_client_profile(client_id)
        photo = request.files.get("profile_photo")
        remove_photo = request.form.get("remove_profile_photo") == "true"
        new_photo_path = "" if remove_photo else old_profile.get("photo_path", "")
        uploaded_photo_path = ""

        if photo and photo.filename:
            if photo.mimetype not in ("image/jpeg", "image/png"):
                flash("Choose a JPEG or PNG profile photo.", "error")
                return redirect(url_for("settings", _anchor="profile"))
            content = photo.read()
            if len(content) > 10 * 1024 * 1024:
                flash("Profile photos must be no larger than 10 MB.", "error")
                return redirect(url_for("settings", _anchor="profile"))
            extension = "jpg" if photo.mimetype == "image/jpeg" else "png"
            uploaded_photo_path = f"{client_id}/profile/{uuid.uuid4().hex}.{extension}"
            try:
                supabase_data.upload("item-photos", uploaded_photo_path, content, photo.mimetype)
            except SupabaseError as error:
                flash(error.message, "error")
                return redirect(url_for("settings", _anchor="profile"))
            new_photo_path = uploaded_photo_path

        try:
            supabase_data.upsert("profiles", {
                "client_id": client_id,
                "name": name,
                "email": email,
                "username": request.form.get("username", "").strip(),
                "phone": request.form.get("phone", "").strip(),
                "bio": request.form.get("bio", "").strip(),
                "photo_path": new_photo_path,
                "updated_at": datetime.now().isoformat(timespec="seconds"),
            }, "client_id")
        except SupabaseError as error:
            if uploaded_photo_path:
                supabase_data.remove("item-photos", [uploaded_photo_path])
            flash(error.message, "error")
            return redirect(url_for("settings", _anchor="profile"))
        if old_profile.get("photo_path") and old_profile["photo_path"] != new_photo_path:
            supabase_data.remove("item-photos", [old_profile["photo_path"]])
        flash("Profile saved to Supabase.", "success")
        return redirect(url_for("settings", _anchor="profile"))
    return render_template("settings.html")


@app.route("/item/<int:item_id>")
def item_detail(item_id):
    item = get_item_by_id(item_id)
    if item is None:
        abort(404)
    return render_template("item.html", item=item)


@app.route("/item/<int:item_id>/claim", methods=["POST"])
def submit_claim(item_id):
    item = get_item_by_id(item_id)
    if item is None:
        abort(404)
    if item["status"] not in ("found", "matched"):
        abort(400)

    try:
        supabase_data.insert("claims", {
            "client_id": get_client_id(),
            "item_id": item_id,
            "item_name": item["name"],
            "delivery_method": request.form.get("delivery_method", "pickup"),
            "payment_method": request.form.get("payment_method", "GCash"),
        })
    except SupabaseError as error:
        flash(error.message, "error")
        return redirect(url_for("item_detail", item_id=item_id))
    flash("Claim request saved to Supabase.", "success")
    return redirect(url_for("messages", item_id=item_id))


@app.route("/item/<int:item_id>/concern", methods=["POST"])
def report_concern(item_id):
    item = get_item_by_id(item_id)
    if item is None:
        abort(404)

    try:
        supabase_data.insert("concerns", {
            "client_id": get_client_id(),
            "item_id": item_id,
            "item_name": item["name"],
            "reason": request.form.get("reason", "Other").strip(),
        })
    except SupabaseError as error:
        flash(error.message, "error")
        return redirect(url_for("item_detail", item_id=item_id))
    flash("Concern saved to Supabase.", "success")
    return redirect(url_for("item_detail", item_id=item_id))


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
    app.run(debug=os.getenv("FLASK_DEBUG") == "1", port=5000)