import csv
import hashlib
import hmac
import io
import json
import secrets
from datetime import datetime, timedelta, timezone

from werkzeug.exceptions import HTTPException

from flask import (Blueprint, Response, abort, current_app, flash, g,
                   redirect, render_template, request, session, url_for)
from db import DbError, execute, get_conn, query, query_one

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")
AUTH_SESSION_KEY = "_auth_token"
AUTH_LIFETIME = timedelta(hours=8)
PROTECTED_ENDPOINTS = frozenset({"dashboard", "report", "messages", "settings",
                                 "submit_claim", "report_concern"})


def utc_now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def token_hash(token):
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def csrf_token():
    if "_admin_csrf" not in session:
        session["_admin_csrf"] = secrets.token_urlsafe(32)
    return session["_admin_csrf"]


def check_csrf():
    expected = session.get("_admin_csrf")
    supplied = request.form.get("csrf_token") or request.headers.get("X-CSRF-Token")
    if not isinstance(expected, str) or not isinstance(supplied, str):
        abort(400, description="Missing CSRF token. Reload the page and try again.")
    if not hmac.compare_digest(expected, supplied):
        abort(400, description="Invalid CSRF token. Reload the page and try again.")


def clear_authentication():
    session.pop(AUTH_SESSION_KEY, None)
    session.pop("user", None)
    session.pop("_admin_csrf", None)


def revoke_current_session():
    token = session.get(AUTH_SESSION_KEY)
    if isinstance(token, str) and token:
        execute("DELETE FROM auth_sessions WHERE token_hash = %s", (token_hash(token),))
    clear_authentication()


def set_session_user(account):
    name = account["full_name"] or account["email"].split("@")[0]
    session["user"] = {
        "id": account["id"], "email": account["email"], "name": name,
        "role": "Administrator" if account["is_admin"] == 1 else "Community Member",
        "initials": "".join(part[0].upper() for part in name.split()[:2]),
    }


def create_authenticated_session(user_id):
    account = query_one("""
        SELECT u.id, u.email, u.full_name, u.is_admin,
               COALESCE(a.is_active, 1) AS is_active
        FROM users u LEFT JOIN admin_account_state a ON a.user_id = u.id
        WHERE u.id = %s LIMIT 1
    """, (user_id,))
    if account is None or account["is_active"] != 1:
        clear_authentication()
        return False
    token = secrets.token_urlsafe(32)
    now = utc_now()
    execute("""INSERT INTO auth_sessions
        (token_hash, user_id, created_at, expires_at) VALUES (%s, %s, %s, %s)""",
        (token_hash(token), account["id"], now, now + AUTH_LIFETIME))
    session[AUTH_SESSION_KEY] = token
    session.pop("_admin_csrf", None)
    set_session_user(account)
    return True


def load_authenticated_account():
    token = session.get(AUTH_SESSION_KEY)
    if not isinstance(token, str) or not token:
        clear_authentication()
        return None
    account = query_one("""
        SELECT u.id, u.email, u.full_name, u.is_admin, s.expires_at,
               COALESCE(a.is_active, 1) AS is_active
        FROM auth_sessions s JOIN users u ON u.id = s.user_id
        LEFT JOIN admin_account_state a ON a.user_id = u.id
        WHERE s.token_hash = %s LIMIT 1
    """, (token_hash(token),))
    if account is None:
        clear_authentication()
        return None
    if account["is_active"] != 1 or account["expires_at"] <= utc_now():
        revoke_current_session()
        return None
    set_session_user(account)
    return account


def is_admin_request():
    return (request.blueprint == "admin" or request.path == "/admin"
            or request.path.startswith("/admin/"))


def authentication_before_request():
    g.authenticated_account = None
    g.auth_login_attempt = False
    if request.endpoint == "static":
        return None
    try:
        if request.endpoint == "login" and request.method == "POST":
            revoke_current_session()
            g.auth_login_attempt = True
            return None
        if request.endpoint == "logout":
            revoke_current_session()
            return None
        g.authenticated_account = load_authenticated_account()
        # Preserve the previously installed security block: never expose reset tokens.
        if request.endpoint == "forgot_password" and request.method == "POST":
            flash("Password recovery requires a configured secure delivery channel. "
                  "Please contact the administrator.", "error")
            return render_template("forgot-password.html", reset_sent=True)
        if request.endpoint == "reset_password":
            flash("Password recovery is temporarily unavailable.", "error")
            return redirect(url_for("login"))
        protected = is_admin_request() or request.endpoint in PROTECTED_ENDPOINTS
        if protected and g.authenticated_account is None:
            return redirect(url_for("login"))
        if is_admin_request():
            if g.authenticated_account["is_admin"] != 1:
                abort(403)
            g.admin_user = g.authenticated_account
            if request.method not in {"GET", "HEAD", "OPTIONS"}:
                check_csrf()
    except DbError:
        current_app.logger.exception("Authentication database failure")
        abort(503, description="Authentication service unavailable; access denied.")
    return None


def authentication_after_request(response):
    if getattr(g, "auth_login_attempt", False):
        user = session.get("user")
        if response.status_code in (302, 303) and isinstance(user, dict) and user.get("id"):
            try:
                if not create_authenticated_session(user["id"]):
                    flash("This account cannot sign in. Contact the administrator.", "error")
                    response = redirect(url_for("login"))
            except DbError:
                clear_authentication()
                current_app.logger.exception("Session creation failed")
                response = current_app.make_response(("Authentication unavailable.", 503))
        else:
            clear_authentication()
    if is_admin_request() or request.endpoint in PROTECTED_ENDPOINTS or request.endpoint in {
        "login", "logout", "forgot_password", "reset_password"
    }:
        response.headers["Cache-Control"] = "no-store, private, max-age=0"
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"
    return response


@admin_bp.record_once
def install_authentication(state):
    app = state.app
    if app.extensions.get("admin_authentication_installed"):
        return
    app.extensions["admin_authentication_installed"] = True
    app.before_request(authentication_before_request)
    app.after_request(authentication_after_request)
    app.jinja_env.globals["admin_csrf_token"] = csrf_token
    app.jinja_env.globals["admin_page_url"] = admin_page_url


@admin_bp.errorhandler(DbError)
def admin_database_error(error):
    current_app.logger.exception("Admin database operation failed")
    return "Administrative database operation unavailable. Check server logs.", 503


def page_arguments():
    page = request.args.get("page", 1, type=int)
    return max(1, min(page or 1, 100000)), 20


def date_range():
    values = []
    for key in ("date_from", "date_to"):
        text = request.args.get(key, "")
        try:
            values.append(datetime.strptime(text, "%Y-%m-%d") if text else None)
        except ValueError:
            abort(400, description="Dates must use YYYY-MM-DD.")
    start, end = values
    if start and end and start > end:
        abort(400, description="Start date must not follow end date.")
    clauses, args = [], []
    if start:
        clauses.append("created_at >= %s")
        args.append(start)
    if end:
        clauses.append("created_at < %s")
        args.append(end + timedelta(days=1))
    return (" WHERE " + " AND ".join(clauses) if clauses else ""), args


@admin_bp.route("")
@admin_bp.route("/")
def dashboard():
    stats = query_one("""SELECT
        (SELECT COUNT(*) FROM users) AS total_users,
        (SELECT COUNT(*) FROM reports WHERE status='lost') AS total_lost,
        (SELECT COUNT(*) FROM reports WHERE status='found') AS total_found,
        (SELECT COUNT(*) FROM reports WHERE status='matched') AS total_matched,
        (SELECT COUNT(*) FROM claims) AS total_claims""")
    activity = query("""SELECT full_name AS title, 'Registration' AS kind, created_at
        FROM users UNION ALL
        SELECT name, CONCAT('Report: ', status), created_at FROM reports
        ORDER BY created_at DESC LIMIT 12""")
    return render_template("admin/console.html", section="overview", stats=stats,
                           rows=activity, columns=["title", "kind", "created_at"])


@admin_bp.route("/users")
def users():
    page, size = page_arguments()
    clauses, args = [], []
    term = request.args.get("q", "").strip()[:255]
    if term:
        clauses.append("(u.full_name LIKE %s OR u.email LIKE %s)")
        args.extend([f"%{term}%", f"%{term}%"])
    role = request.args.get("role", "")
    state = request.args.get("state", "")
    if role in {"admin", "user"}:
        clauses.append("u.is_admin = %s")
        args.append(1 if role == "admin" else 0)
    if state in {"active", "inactive"}:
        clauses.append("COALESCE(a.is_active, 1) = %s")
        args.append(1 if state == "active" else 0)
    where = " WHERE " + " AND ".join(clauses) if clauses else ""
    base = " FROM users u LEFT JOIN admin_account_state a ON a.user_id=u.id"
    total = query_one("SELECT COUNT(*) AS n" + base + where, tuple(args))["n"]
    rows = query("""SELECT u.id, u.full_name, u.email, u.is_admin,
        COALESCE(a.is_active,1) AS is_active, u.created_at""" + base + where +
        " ORDER BY u.created_at DESC, u.id LIMIT %s OFFSET %s",
        tuple(args + [size, (page-1)*size]))
    return render_template("admin/console.html", section="users", rows=rows,
                           page=page, total=total, size=size)


@admin_bp.route("/users/<user_id>/update", methods=["POST"])
def update_user(user_id):
    actor = g.admin_user["id"]
    if user_id == actor:
        abort(403, description="You cannot change your own role or activation status.")
    role = request.form.get("role")
    state = request.form.get("state")
    if role not in {"admin", "user"} or state not in {"active", "inactive"}:
        abort(400, description="Choose a valid role and account status.")
    # Serialize role changes and recheck the actor within the transaction.
    conn = get_conn()
    cursor = None
    try:
        conn.start_transaction()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT id, is_admin FROM users ORDER BY id FOR UPDATE")
        accounts = {row["id"]: row for row in cursor.fetchall()}
        cursor.execute("SELECT user_id, is_active FROM admin_account_state FOR UPDATE")
        states = {row["user_id"]: row["is_active"] for row in cursor.fetchall()}
        if actor not in accounts or accounts[actor]["is_admin"] != 1 or states.get(actor, 1) != 1:
            abort(403)
        if user_id not in accounts:
            abort(404)
        previous = {"is_admin": accounts[user_id]["is_admin"],
                    "is_active": states.get(user_id, 1)}
        updated = {"is_admin": int(role == "admin"), "is_active": int(state == "active")}
        cursor.execute("UPDATE users SET is_admin=%s WHERE id=%s",
                       (updated["is_admin"], user_id))
        cursor.execute("""INSERT INTO admin_account_state (user_id,is_active)
            VALUES (%s,%s) ON DUPLICATE KEY UPDATE is_active=VALUES(is_active)""",
            (user_id, updated["is_active"]))
        if updated != previous:
            cursor.execute("DELETE FROM auth_sessions WHERE user_id=%s", (user_id,))
            cursor.execute("""INSERT INTO admin_audit_log
                (actor_id, action, record_type, record_id, previous_values, updated_values)
                VALUES (%s,%s,%s,%s,%s,%s)""",
                (actor, "account.update", "users", user_id,
                 json.dumps(previous), json.dumps(updated)))
        conn.commit()
    except HTTPException:
        conn.rollback()
        raise
    except Exception as error:
        conn.rollback()
        current_app.logger.exception("Account update transaction failed")
        raise DbError("Account update failed.") from error
    finally:
        if cursor is not None:
            cursor.close()
        conn.close()
    flash("Account updated. Changed accounts must sign in again.", "success")
    return redirect(url_for("admin.users"))


@admin_bp.route("/reports/<kind>")
def reports(kind):
    if kind not in {"lost", "found", "matched"}:
        abort(404)
    page, size = page_arguments()
    term = request.args.get("q", "").strip()[:255]
    where = " WHERE status=%s"
    args = [kind]
    if term:
        where += " AND (name LIKE %s OR category LIKE %s OR location LIKE %s)"
        args += [f"%{term}%"] * 3
    total = query_one("SELECT COUNT(*) AS n FROM reports"+where, tuple(args))["n"]
    rows = query("""SELECT id,name,category,description,location,item_date,
        reporter,photo_paths,created_at FROM reports"""+where+
        " ORDER BY created_at DESC,id DESC LIMIT %s OFFSET %s",
        tuple(args+[size,(page-1)*size]))
    for row in rows:
        try:
            paths = json.loads(row["photo_paths"]) if isinstance(row["photo_paths"], str) else row["photo_paths"]
            row["photos"] = [url_for("static", filename="uploads/"+p) for p in (paths or [])
                             if isinstance(p,str) and ".." not in p and not p.startswith(("/", "\\"))]
        except (ValueError, TypeError):
            row["photos"] = []
    return render_template("admin/console.html", section="reports", kind=kind,
                           rows=rows,page=page,total=total,size=size)


@admin_bp.route("/claims")
def claims():
    page,size = page_arguments()
    total = query_one("SELECT COUNT(*) AS n FROM claims")["n"]
    rows = query("""SELECT id,item_id,item_name,delivery_method,payment_method,created_at
        FROM claims ORDER BY created_at DESC,id DESC LIMIT %s OFFSET %s""",
        (size,(page-1)*size))
    return render_template("admin/console.html", section="claims",rows=rows,
        columns=["id","item_id","item_name","delivery_method","payment_method","created_at"],
        page=page,total=total,size=size)


def monthly_data():
    where,args = date_range()
    return query("""SELECT DATE_FORMAT(created_at, '%Y-%m') AS month,
        SUM(status='lost') AS lost, SUM(status='found') AS found,
        SUM(status='matched') AS matched
        FROM reports"""+where+" GROUP BY month ORDER BY month", tuple(args))


@admin_bp.route("/analytics")
def analytics():
    rows = monthly_data()
    categories = query("""SELECT category,COUNT(*) AS count FROM reports""" +
                       date_range()[0]+" GROUP BY category ORDER BY count DESC,category LIMIT 10",
                       tuple(date_range()[1]))
    return render_template("admin/console.html",section="analytics",rows=rows,
        columns=["month","lost","found","matched"],categories=categories,
        chart_data=[{k:int(v) if k!='month' else v for k,v in row.items()} for row in rows])


def safe_csv_cell(value):
    text = "" if value is None else str(value)
    return "'"+text if text.lstrip().startswith(("=","+","-","@")) or text.startswith(("\t","\r","\n")) else text


@admin_bp.route("/analytics/export.csv")
def export_csv():
    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(["Month","Current lost reports","Current found reports","Current matched reports"])
    for row in monthly_data():
        writer.writerow([safe_csv_cell(row[k]) for k in ("month","lost","found","matched")])
    return Response(output.getvalue(),mimetype="text/csv",
                    headers={"Content-Disposition":"attachment; filename=hanapmo-monthly-reports.csv"})


@admin_bp.route("/audit")
def audit():
    page,size = page_arguments()
    total = query_one("SELECT COUNT(*) AS n FROM admin_audit_log")["n"]
    rows = query("""SELECT actor_id,action,record_type,record_id,previous_values,
        updated_values,created_at FROM admin_audit_log
        ORDER BY id DESC LIMIT %s OFFSET %s""", (size,(page-1)*size))
    return render_template("admin/console.html",section="audit",rows=rows,
        columns=["actor_id","action","record_type","record_id","previous_values","updated_values","created_at"],
        page=page,total=total,size=size)


@admin_bp.route("/sign-out", methods=["POST"])
def sign_out():
    revoke_current_session()
    session.clear()
    return redirect(url_for("login"))


@admin_bp.route("/analytics/export.pdf")
def export_pdf():
    from xml.sax.saxutils import escape
    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib.pagesizes import A4
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle

    rows = monthly_data()
    output = io.BytesIO()
    styles = getSampleStyleSheet()
    content = [Paragraph("HanapMo, BalikKo: Monthly Reports", styles["Title"]),
               Spacer(1, 12),
               Paragraph("Counts grouped by report creation month and CURRENT status. "
                         "Matched does not prove recovery or a match event date.", styles["BodyText"]),
               Spacer(1, 12)]
    bounds = "From: " + request.args.get("date_from", "All") + " | To: " + request.args.get("date_to", "All")
    content += [Paragraph(escape(bounds), styles["BodyText"]), Spacer(1, 12)]
    data = [["Month", "Lost", "Found", "Matched"]]
    data += [[row["month"], str(row["lost"]), str(row["found"]), str(row["matched"])] for row in rows]
    if not rows:
        data.append(["No records", "", "", ""])
    table = Table(data, repeatRows=1, colWidths=[150,100,100,100])
    table.setStyle(TableStyle([
        ("BACKGROUND",(0,0),(-1,0),colors.HexColor("#eef3ff")),
        ("GRID",(0,0),(-1,-1),0.5,colors.HexColor("#cdd4e2")),
        ("TOPPADDING",(0,0),(-1,-1),8),
        ("BOTTOMPADDING",(0,0),(-1,-1),8),
    ]))
    content.append(table)
    SimpleDocTemplate(output, pagesize=A4).build(content)
    return Response(output.getvalue(), mimetype="application/pdf", headers={
        "Content-Disposition":"attachment; filename=hanapmo-monthly-reports.pdf"})


def admin_page_url(page):
    args = request.args.to_dict()
    args.update(request.view_args or {})
    args["page"] = page
    return url_for(request.endpoint, **args)
