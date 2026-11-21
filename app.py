import json
import os
import secrets
import uuid
from datetime import datetime, timedelta
from pathlib import Path

from flask import Flask, jsonify, render_template, request, abort, redirect, url_for, flash, session
from werkzeug.security import check_password_hash, generate_password_hash

from db import AuthError, DbError, execute, init_schema, query, query_one
from admin import admin_bp

app = Flask(__name__)
app.register_blueprint(admin_bp)
app.secret_key = os.getenv("FLASK_SECRET_KEY") or os.urandom(32)
app.config["MAX_CONTENT_LENGTH"] = 55 * 1024 * 1024
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.getenv("FLASK_ENV") == "production",
)
REPORT_ITEM_ID_OFFSET = 1_000_000
UPLOAD_ROOT = Path(app.static_folder) / "uploads"
_schema_ready = False


@app.before_request
def ensure_schema():
    global _schema_ready
    if _schema_ready or request.endpoint == "static":
        return
    init_schema()
    _schema_ready = True


def password_problem(password):
    """Return a message if the password is too weak, otherwise None.

    Passwords are hashed with Werkzeug (pbkdf2:sha256) before they are stored
    in the local MySQL users table. They are never logged or flashed.
    """
    if len(password) < 8:
        return "Password must be at least 8 characters."
    if len(password) > 72:
        return "Password must be 72 characters or fewer."
    if not any(c.isalpha() for c in password) or not any(c.isdigit() for c in password):
        return "Password must include at least one letter and one number."
    return None


def as_text(value):
    if value is None:
        return ""
    if hasattr(value, "isoformat"):
        return value.isoformat(sep=" ", timespec="seconds") if hasattr(value, "hour") else value.isoformat()
    return str(value)


def parse_photo_paths(value):
    if not value:
        return []
    if isinstance(value, list):
        return value
    if isinstance(value, bytes):
        value = value.decode("utf-8")
    if isinstance(value, str):
        try:
            parsed = json.loads(value)
        except json.JSONDecodeError:
            return []
        return parsed if isinstance(parsed, list) else []
    return []


def photo_url(object_path):
    if not object_path:
        return ""
    return url_for("static", filename=f"uploads/{object_path}")


def save_upload(object_path, content):
    destination = UPLOAD_ROOT / object_path
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(content)


def remove_uploads(paths):
    for object_path in paths:
        if not object_path:
            continue
        destination = (UPLOAD_ROOT / object_path).resolve()
        try:
            destination.relative_to(UPLOAD_ROOT.resolve())
        except ValueError:
            continue
        destination.unlink(missing_ok=True)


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
        row = query_one(
            "SELECT name, email, username, phone, bio, photo_path FROM profiles WHERE client_id = %s LIMIT 1",
            (client_id or get_client_id(),),
        )
    except DbError:
        return {}
    if not row:
        return {}
    profile = dict(row)
    profile["photo_url"] = photo_url(profile.get("photo_path"))
    return profile


def report_for_template(row):
    photo_paths = parse_photo_paths(row.get("photo_paths"))
    return {
        "id": REPORT_ITEM_ID_OFFSET + int(row["id"]),
        "name": row["name"],
        "category": row["category"],
        "date": as_text(row["item_date"]),
        "location": row["location"],
        "status": row["status"],
        "reporter": row["reporter"],
        "ago": "Recently",
        "img": photo_url(photo_paths[0]) if photo_paths else "",
        "photo_paths": photo_paths,
        "match": False,
        "description": row.get("description") or "",
    }


def get_client_reports(client_id=None):
    try:
        rows = query(
            """
            SELECT id, name, category, item_date, location, status, reporter, description, photo_paths
            FROM reports
            WHERE client_id = %s
            ORDER BY id DESC
            LIMIT 20
            """,
            (client_id or get_client_id(),),
        )
    except DbError:
        return []
    return [report_for_template(row) for row in rows]


def get_public_reports():
    try:
        rows = query(
            """
            SELECT id, name, category, item_date, location, status, reporter, description, photo_paths
            FROM reports
            ORDER BY created_at DESC
            LIMIT 100
            """
        )
    except DbError:
        return []
    return [report_for_template(row) for row in rows]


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


def get_item_by_id(item_id):
    if item_id < REPORT_ITEM_ID_OFFSET:
        return None
    report_id = item_id - REPORT_ITEM_ID_OFFSET
    try:
        row = query_one(
            """
            SELECT id, name, category, item_date, location, status, reporter, description, photo_paths, reward
            FROM reports
            WHERE id = %s
            LIMIT 1
            """,
            (report_id,),
        )
    except DbError:
        return None
    if not row:
        return None
    item = report_for_template(row)
    item["reward"] = row.get("reward") or ""
    return item


def parse_item_date(value):
    if hasattr(value, "year") and not hasattr(value, "hour"):
        return value
    text = as_text(value)
    for date_format in ("%B %d, %Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(text, date_format).date()
        except ValueError:
            continue
    return None


def sign_up(email, password, full_name):
    user_id = str(uuid.uuid4())
    execute(
        "INSERT INTO users (id, email, password_hash, full_name) VALUES (%s, %s, %s, %s)",
        (user_id, email, generate_password_hash(password), full_name),
    )


def sign_in(email, password):
    user = query_one("SELECT id, email, password_hash, full_name FROM users WHERE email = %s LIMIT 1", (email,))
    if not user or not check_password_hash(user["password_hash"], password):
        raise AuthError("Invalid email or password.")
    return user


def create_reset_token(email):
    user = query_one("SELECT id FROM users WHERE email = %s LIMIT 1", (email,))
    if not user:
        return None
    token = secrets.token_hex(32)
    execute("DELETE FROM password_resets WHERE user_id = %s", (user["id"],))
    execute(
        "INSERT INTO password_resets (token, user_id, expires_at) VALUES (%s, %s, %s)",
        (token, user["id"], datetime.now() + timedelta(hours=1)),
    )
    return token


def update_password(token, password):
    row = query_one(
        "SELECT user_id, expires_at FROM password_resets WHERE token = %s LIMIT 1",
        (token,),
    )
    if not row:
        raise AuthError("This reset link has expired. Please request a new one.")
    expires_at = row["expires_at"]
    if hasattr(expires_at, "tzinfo"):
        expires_at = expires_at.replace(tzinfo=None)
    if expires_at < datetime.now():
        execute("DELETE FROM password_resets WHERE token = %s", (token,))
        raise AuthError("This reset link has expired. Please request a new one.")
    execute(
        "UPDATE users SET password_hash = %s WHERE id = %s",
        (generate_password_hash(password), row["user_id"]),
    )
    execute("DELETE FROM password_resets WHERE token = %s", (token,))


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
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
            sign_up(email=email, password=password, full_name=full_name)
            flash("Account created successfully! Please sign in.", "success")
            return redirect(url_for("login"))
        except AuthError as error:
            flash(error.message, "error")
            return redirect(url_for("register"))
        except Exception as error:
            print(f"[REGISTER ERROR] {type(error).__name__}")
            flash("Could not create your account. Please try again.", "error")
            return redirect(url_for("register"))

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        try:
            user = sign_in(email=email, password=password)
            name = user["full_name"] or email.split("@")[0]
            initials = "".join(part[0].upper() for part in name.split()[:2])
            session["user"] = {
                "id": user["id"],
                "email": user["email"],
                "name": name,
                "role": "Community Member",
                "initials": initials,
            }
            return redirect(url_for("dashboard"))
        except AuthError as error:
            flash(error.message, "error")
            return redirect(url_for("login"))
        except Exception as error:
            print(f"[LOGIN ERROR] {type(error).__name__}")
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
    reset_link = ""

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        try:
            token = create_reset_token(email)
            if token:
                reset_link = url_for("reset_password", token=token, _external=True)
                print(f"[PASSWORD RESET] {reset_link}")
        except Exception as error:
            print(f"[FORGOT-PW ERROR] {type(error).__name__}")

        flash("If an account exists with this email, a password reset link has been created.", "success")
        if reset_link:
            flash(f"Local reset link (XAMPP has no email server): {reset_link}", "success")
        reset_sent = True

    return render_template("forgot-password.html", reset_sent=reset_sent)


@app.route("/reset-password", methods=["GET", "POST"])
def reset_password():
    access_token = request.args.get("token") or request.args.get("access_token") or request.form.get("access_token", "")
    token_valid = bool(access_token)

    if request.method == "POST":
        if not token_valid:
            flash("This reset link has expired. Please request a new one.", "error")
            return redirect(url_for("forgot_password"))

        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        problem = password_problem(password)
        if problem:
            flash(problem, "error")
            return render_template("reset-password.html", token=access_token, token_valid=True)

        if password != confirm_password:
            flash("Passwords do not match.", "error")
            return render_template("reset-password.html", token=access_token, token_valid=True)

        try:
            update_password(access_token, password)
            flash("Password reset successfully. Please sign in.", "success")
            return redirect(url_for("login"))
        except AuthError as error:
            flash(error.message, "error")
            return render_template("reset-password.html", token=access_token, token_valid=True)
        except Exception as error:
            print(f"[RESET-PW ERROR] {type(error).__name__}")
            flash("Could not reset password. The link may have expired.", "error")
            return render_template("reset-password.html", token=access_token, token_valid=True)

    return render_template("reset-password.html", token=access_token, token_valid=token_valid)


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
                    raise DbError("Only JPEG and PNG photos are allowed.")
                content = photo.read()
                if len(content) > 10 * 1024 * 1024:
                    raise DbError("Each photo must be no larger than 10 MB.")
                extension = "jpg" if photo.mimetype == "image/jpeg" else "png"
                object_path = f"{client_id}/{uuid.uuid4().hex}.{extension}"
                save_upload(object_path, content)
                uploaded_paths.append(object_path)

            lost_time = request.form.get("time_lost", "").strip() or None
            execute(
                """
                INSERT INTO reports (
                    client_id, name, category, item_date, lost_time, location, status,
                    reporter, description, contact_method, reward, photo_paths
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    client_id,
                    item_name,
                    category,
                    date,
                    lost_time,
                    location,
                    report_type,
                    reporter,
                    request.form.get("description", "").strip(),
                    request.form.get("contact_method", "in_app"),
                    request.form.get("reward", "").strip(),
                    json.dumps(uploaded_paths),
                ),
            )
        except ValueError:
            remove_uploads(uploaded_paths)
            flash("Enter a valid report date.", "error")
            return redirect(url_for("report", type=report_type))
        except DbError as error:
            remove_uploads(uploaded_paths)
            flash(error.message, "error")
            return redirect(url_for("report", type=report_type))

        flash("Report and photos saved." if uploaded_paths else "Report saved.", "success")
        return redirect(url_for("dashboard"))

    return render_template("report.html", report_type=report_type)


@app.route("/search")
def search():
    query_text = request.args.get("q", "")
    status_filter = request.args.get("status", "")
    category_aliases = {"wallets": "wallet"}
    categories = [category_aliases.get(value.strip().lower(), value.strip().lower()) for value in request.args.get("category", "").split(",") if value.strip()]
    location = request.args.get("location", "").strip().lower()
    days = request.args.get("days", type=int)
    date_from = request.args.get("date_from", "")
    date_to = request.args.get("date_to", "")
    items = get_public_reports()
    if query_text:
        needle = query_text.lower()
        items = [item for item in items if needle in item["name"].lower() or needle in item["category"].lower() or needle in item["location"].lower()]
    if status_filter:
        items = [item for item in items if item["status"] == status_filter.lower()]
    if categories:
        items = [item for item in items if item["category"].lower() in categories]
    if location:
        items = [item for item in items if location in item["location"].lower()]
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
        query=query_text,
        active_page="found",
        filters={"status": status_filter, "category": request.args.get("category", ""), "location": request.args.get("location", ""), "date_from": date_from, "date_to": date_to, "days": days or ""},
    )


@app.route("/lost")
def lost_items():
    items = [item for item in get_public_reports() if item["status"] == "lost"]
    query_text = request.args.get("q", "")
    if query_text:
        items = [item for item in items if query_text.lower() in item["name"].lower()]
    return render_template("search.html", items=items, query=query_text, active_page="lost")


@app.route("/found")
def found_items():
    items = [item for item in get_public_reports() if item["status"] == "found"]
    query_text = request.args.get("q", "")
    if query_text:
        items = [item for item in items if query_text.lower() in item["name"].lower()]
    return render_template("search.html", items=items, query=query_text, active_page="found")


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
                save_upload(attachment_path, content)
            except OSError:
                return jsonify({"error": "Could not save the attachment."}), 503
        if not text and not attachment_name:
            return jsonify({"error": "Enter a message or attach a file first."}), 400
        try:
            message_id = execute(
                """
                INSERT INTO chat_messages (client_id, item_id, message, attachment_name, attachment_path)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (client_id, item_id, text, attachment_name, attachment_path),
            )
        except DbError as error:
            if attachment_path:
                remove_uploads([attachment_path])
            return jsonify({"error": error.message}), 503
        return jsonify({
            "ok": True,
            "message": {
                "conversation": str(item_id),
                "text": text,
                "attachment": attachment_name,
                "attachment_url": photo_url(attachment_path),
                "id": message_id,
            },
        })
    try:
        message_rows = query(
            """
            SELECT item_id, message, attachment_name, created_at
            FROM chat_messages
            WHERE client_id = %s
            ORDER BY id DESC
            LIMIT 100
            """,
            (client_id,),
        )
        claim_rows = query(
            """
            SELECT item_id, created_at
            FROM claims
            WHERE client_id = %s
            ORDER BY id DESC
            LIMIT 100
            """,
            (client_id,),
        )
    except DbError:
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
                "time": as_text(latest.get("created_at", "")),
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
            rows = query(
                """
                SELECT id, item_id, message, attachment_name, attachment_path, created_at
                FROM chat_messages
                WHERE client_id = %s AND item_id = %s
                ORDER BY id ASC
                LIMIT 100
                """,
                (client_id, selected_item["id"]),
            )
        except DbError:
            rows = []
        for row in rows:
            chat_messages.append({
                "text": row.get("message") or "",
                "attachment": row.get("attachment_name") or "",
                "attachment_url": photo_url(row.get("attachment_path")),
                "time": as_text(row.get("created_at", "")),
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
                save_upload(uploaded_photo_path, content)
            except OSError:
                flash("Could not save the profile photo.", "error")
                return redirect(url_for("settings", _anchor="profile"))
            new_photo_path = uploaded_photo_path

        try:
            execute(
                """
                INSERT INTO profiles (client_id, name, email, username, phone, bio, photo_path, updated_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE
                    name = VALUES(name),
                    email = VALUES(email),
                    username = VALUES(username),
                    phone = VALUES(phone),
                    bio = VALUES(bio),
                    photo_path = VALUES(photo_path),
                    updated_at = VALUES(updated_at)
                """,
                (
                    client_id,
                    name,
                    email,
                    request.form.get("username", "").strip(),
                    request.form.get("phone", "").strip(),
                    request.form.get("bio", "").strip(),
                    new_photo_path,
                    datetime.now().isoformat(timespec="seconds"),
                ),
            )
        except DbError as error:
            if uploaded_photo_path:
                remove_uploads([uploaded_photo_path])
            flash(error.message, "error")
            return redirect(url_for("settings", _anchor="profile"))
        if old_profile.get("photo_path") and old_profile["photo_path"] != new_photo_path:
            remove_uploads([old_profile["photo_path"]])
        flash("Profile saved.", "success")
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
        execute(
            """
            INSERT INTO claims (client_id, item_id, item_name, delivery_method, payment_method)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (
                get_client_id(),
                item_id,
                item["name"],
                request.form.get("delivery_method", "pickup"),
                request.form.get("payment_method", "GCash"),
            ),
        )
    except DbError as error:
        flash(error.message, "error")
        return redirect(url_for("item_detail", item_id=item_id))
    flash("Claim request saved.", "success")
    return redirect(url_for("messages", item_id=item_id))


@app.route("/item/<int:item_id>/concern", methods=["POST"])
def report_concern(item_id):
    item = get_item_by_id(item_id)
    if item is None:
        abort(404)

    try:
        execute(
            """
            INSERT INTO concerns (client_id, item_id, item_name, reason)
            VALUES (%s, %s, %s, %s)
            """,
            (
                get_client_id(),
                item_id,
                item["name"],
                request.form.get("reason", "Other").strip(),
            ),
        )
    except DbError as error:
        flash(error.message, "error")
        return redirect(url_for("item_detail", item_id=item_id))
    flash("Concern saved.", "success")
    return redirect(url_for("item_detail", item_id=item_id))


@app.errorhandler(404)
def not_found(e):
    return render_template("404.html"), 404


if __name__ == "__main__":
    host = os.getenv("DB_HOST", "127.0.0.1")
    database = os.getenv("DB_NAME", "hanapmo_balikko")
    print(f"\n{'='*55}")
    print(f"  MySQL (XAMPP) : {host}/{database}")
    try:
        init_schema()
        print("  Database tables are ready.")
    except DbError as error:
        print(f"  Could not reach MySQL: {error.message}")
        print("  Start MySQL in the XAMPP Control Panel, then restart this app.")
    print(f"{'='*55}\n")
    app.run(debug=os.getenv("FLASK_DEBUG") == "1", port=5000)
