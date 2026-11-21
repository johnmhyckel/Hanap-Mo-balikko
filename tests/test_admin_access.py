"""Isolated Flask hook tests. Uses fake database functions, not XAMPP.
Run: uv run python -m unittest discover -s tests -v
"""
import importlib.util
from pathlib import Path
import sys
import types
import unittest
from datetime import timedelta
from unittest.mock import patch

from flask import Flask, redirect, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash


class AccessControlTests(unittest.TestCase):
    def setUp(self):
        fake_db = types.ModuleType("db")
        fake_db.DbError = type("DbError", (Exception,), {})
        for key in ("execute", "get_conn", "query", "query_one"):
            setattr(fake_db, key, lambda *args, **kwargs: None)
        path = Path(__file__).resolve().parents[1] / "admin.py"
        spec = importlib.util.spec_from_file_location("admin_under_test", path)
        self.module = importlib.util.module_from_spec(spec)
        with patch.dict(sys.modules, {"db": fake_db}):
            spec.loader.exec_module(self.module)
        self.accounts = {
            "admin": {"id":"admin", "email":"admin@example.test", "full_name":"Admin",
                      "is_admin":1,"is_active":1},
            "user": {"id":"user", "email":"user@example.test", "full_name":"User",
                     "is_admin":0,"is_active":1},
        }
        self.tokens = {}
        self.module.query_one = self.query_one
        self.module.execute = self.execute
        self.module.query = lambda *args: []
        self.module.render_template = lambda *args, **kwargs: "Admin content"
        self.app = Flask(__name__)
        self.app.config.update(TESTING=True, SECRET_KEY="isolated-test-secret")
        self.app.register_blueprint(self.module.admin_bp)
        self.password_hash = generate_password_hash("TestPassword123")

        @self.app.route("/login", methods=["GET","POST"])
        def login():
            from flask import request
            if request.method == "POST":
                account = self.accounts.get(request.form.get("account"))
                if account and check_password_hash(self.password_hash, request.form.get("password", "")):
                    session["user"] = {"id":account["id"]}
                    return redirect(url_for("dashboard"))
                return redirect(url_for("login"))
            return "Login"

        @self.app.route("/dashboard")
        def dashboard():
            return "User dashboard"

        @self.app.route("/logout")
        def logout():
            session.clear()
            return redirect(url_for("login"))

        self.client = self.app.test_client()

    def query_one(self, sql, args=()):
        if "FROM auth_sessions s" in sql:
            entry = self.tokens.get(args[0])
            if not entry:
                return None
            account = self.accounts.get(entry["user_id"])
            return dict(account, expires_at=entry["expires_at"]) if account else None
        if "WHERE u.id = %s" in sql:
            row = self.accounts.get(args[0])
            return dict(row) if row else None
        if "AS total_users" in sql:
            return dict(total_users=2,total_lost=0,total_found=0,total_matched=0,total_claims=0)
        return {"n":0}

    def execute(self, sql, args=()):
        if "INSERT INTO auth_sessions" in sql:
            self.tokens[args[0]]={"user_id":args[1],"expires_at":args[3]}
        elif "DELETE FROM auth_sessions WHERE token_hash" in sql:
            self.tokens.pop(args[0],None)
        return 1

    def login_as(self, account="admin"):
        return self.client.post("/login",data={"account":account,"password":"TestPassword123"})

    def test_anonymous_both_admin_urls(self):
        for path in ("/admin","/admin/","/admin/users","/admin/analytics/export.csv"):
            response=self.client.get(path)
            self.assertEqual(response.status_code,302)
            self.assertTrue(response.location.endswith("/login"))

    def test_regular_user_forbidden(self):
        self.login_as("user")
        for path in ("/admin","/admin/","/admin/users"):
            self.assertEqual(self.client.get(path).status_code,403)

    def test_admin_allowed(self):
        self.login_as()
        self.assertEqual(self.client.get("/admin").status_code,200)
        self.assertEqual(self.client.get("/admin/").status_code,200)

    def test_logout_and_cookie_replay(self):
        self.login_as()
        cookie=self.client.get_cookie("session").value
        self.client.get("/logout")
        self.assertEqual(self.client.get("/admin").status_code,302)
        self.client.set_cookie("session",cookie)
        self.assertEqual(self.client.get("/admin").status_code,302)

    def test_role_revocation_immediate(self):
        self.login_as()
        self.accounts["admin"]["is_admin"]=0
        self.assertEqual(self.client.get("/admin").status_code,403)

    def test_account_deactivation_immediate(self):
        self.login_as()
        self.accounts["admin"]["is_active"]=0
        self.assertEqual(self.client.get("/admin").status_code,302)

    def test_expired_session_rejected(self):
        self.login_as()
        for entry in self.tokens.values():
            entry["expires_at"]=self.module.utc_now()-timedelta(seconds=1)
        self.assertEqual(self.client.get("/admin").status_code,302)

    def test_missing_csrf_rejected(self):
        self.login_as()
        self.assertEqual(self.client.post("/admin/users/user/update",data={"role":"admin","state":"active"}).status_code,400)

    def test_regular_user_cannot_mutate(self):
        self.login_as("user")
        self.assertEqual(self.client.post("/admin/users/admin/update").status_code,403)

    def test_self_update_rejected_even_with_csrf(self):
        self.login_as()
        with self.client.session_transaction() as state:
            state["_admin_csrf"]="test-token"
        response=self.client.post("/admin/users/admin/update",data={
            "csrf_token":"test-token","role":"user","state":"inactive"})
        self.assertEqual(response.status_code,403)

    def test_post_logout_with_csrf(self):
        self.login_as()
        with self.client.session_transaction() as state:
            state["_admin_csrf"]="test-token"
        self.assertEqual(self.client.post("/admin/sign-out",data={"csrf_token":"test-token"}).status_code,302)
        self.assertFalse(self.tokens)
        self.assertEqual(self.client.get("/admin").status_code,302)

    def test_failed_login_does_not_create_session(self):
        self.client.post("/login",data={"account":"admin","password":"wrong"})
        self.assertFalse(self.tokens)
        self.assertEqual(self.client.get("/admin").status_code,302)

    def test_no_store_header(self):
        self.login_as()
        self.assertIn("no-store",self.client.get("/admin").headers["Cache-Control"])


if __name__ == "__main__":
    unittest.main()
