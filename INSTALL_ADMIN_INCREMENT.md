# HanapMo, BalikKo — Admin increment 1

This is a PARTIAL IMPLEMENTATION, not the complete dashboard specification.
It replaces admin.py and pyproject.toml, adds its own template/assets/migration/tests,
and preserves app.py, db.py, existing shared assets and user-facing templates.
The full source code of every changed/new source file is included in this archive.

## Before installing

1. Stop Flask. Back up the project and export the existing MariaDB database.
2. Confirm users.is_admin exists, as in the SHOW COLUMNS output supplied.
3. In phpMyAdmin select hanapmo_balikko, choose SQL, and execute the supplied
   schema/admin_increment_01.sql. It deliberately has no CREATE DATABASE or USE.
   Do not import schema/hanapmo.sql: that old file selects a different database.
4. Copy the supplied files to matching locations in the existing project.
   app.py stays unchanged. It already imports and registers admin_bp.
   Keep existing templates/admin/dashboard.html; this increment uses console.html.
5. The supplied app.py uses Flask(__name__) with default template/static folders.
   Therefore templates/admin/console.html must be in the templates folder beside
   app.py, not src/templates, unless your actual Flask app is configured differently.
   Use the existing effective template/static roots if they differ on disk.
6. Run uv sync. This regenerates uv.lock locally after adding ReportLab for PDF
   exports. No fabricated lockfile is supplied. Keep uv's copy link mode.
7. Run uv run python app.py. Log in again, then open /admin/.

## Implemented

- Existing sign_in password validation is reused; no parallel password store.
- Database-backed, 8-hour fixed-expiry sessions; token hashes stored server-side.
- Current account activation and admin permission checked per request.
- Login rejects inactive accounts; role/status changes revoke target sessions.
- Both /admin and /admin/; all /admin paths require authentication and admin.
- Admin POST requests use server-validated CSRF tokens.
- Admin sign-out is a CSRF-protected POST. Old GET /logout is retained for
  compatibility with unchanged public templates and is NOT CSRF-protected.
- No-store responses for protected routes.
- Five accurate available overview metrics plus recent registrations/reports.
- Users: name/email search, role/status filters, server pagination, account ID,
  dates, role/activation updates, self-change prevention. Activation state is
  stored in an additive sidecar table to avoid altering the existing users table.
- Account changes and audit entries use one database transaction; role updates
  are serialized and the actor's role/status is checked again under transaction.
- Existing reports: separate lost/found/matched read-only lists, text search,
  pagination, descriptions, photos, dates and locations.
- Existing claims: paginated read-only list. No guessed account linkage.
- Analytics: inclusive creation-date filters, monthly CURRENT-status counts,
  category frequencies, canvas bar chart with matched-series toggle, CSV and PDF.
- Audit-log viewer for account changes made through this increment.
- New UI uses existing styles.css design tokens plus scoped additions.
- Existing disabled recovery behavior in the supplied admin.py is retained;
  no reset tokens are displayed, printed or newly created by those routes.

## NOT implemented / not a complete security audit

- Report approval/rejection/edit/delete and moderation visibility integration.
- Claim evidence upload, verified claimant identity, approval/rejection, recovery
  transactions and concurrent claim approval protection.
- Pending-claim/rejected-report/recovery metrics, recovery rate and historical
  matching analytics: the old schema cannot support truthful values.
- Username lookup: profiles.client_id has no reliable registered-account mapping.
- Notification center and read/unread tracking.
- Administrative settings, permissions editor and category CRUD.
- Private evidence/download authorization; static/uploads remains public.
- Login rate limits, login CSRF, global CSRF and conversion of old GET logout.
- Fixing legacy browser-based ownership or implementing two-way messaging.
- Completed MySQL integration, browser or user-facing regression verification.

All administrator accounts can manage OTHER accounts in this increment.
The administrator cannot change their own status/role, even by direct POST.
There is no separate super-admin permission model yet.
Never deploy this increment as a finished production security implementation.

## Local tests

Run:

    uv run python -m unittest discover -s tests -p test_admin_access.py -v

The 13 supplied tests exercise the actual admin module hooks inside an isolated
Flask harness, with an in-memory fake database adapter and a small representative
login view. They do NOT import your actual app.py or test MariaDB transactions.
They must not be described as end-to-end tests of the full application.

Executed checks in the generation environment are listed in VERIFICATION.json.
Flask is not installed in that environment, so request tests were NOT run there.

## Required real-database/browser acceptance tests

Use a backup/test copy of the database and your own test accounts:

- Anonymous direct GET /admin, /admin/, /admin/users, and exports => login redirect.
- Normal account direct GET/POST admin routes => 403.
- Admin direct GET /admin => 200 and counts agree with SQL.
- POST update without/wrong CSRF => 400 with no database mutation.
- Change a different user's role/status => correct DB change plus audit row.
- Attempt to change own role/status => 403, no change.
- Log in as user, deactivate from second admin browser => next protected request
  rejected and new sign-in refused; reactivation permits a new login.
- Logout then restore old cookie => old authentication rejected.
- Filter/paginate users and reports; verify rows against real SQL results.
- Export CSV/PDF with valid, empty and reversed date ranges.
- Cause an audit INSERT failure in a test database => account change rolls back.
- Run all original registration/report/upload/search/profile/message workflows.
- Check mobile widths and keyboard navigation. Browser UI is not verified here.

## Database changes

CREATE TABLE IF NOT EXISTS auth_sessions (may already exist),
admin_account_state, admin_audit_log. Existing rows are not backfilled or deleted.
Absent account-state rows mean active. Existing users.is_admin is reused.
Existing CREATE TABLE IF NOT EXISTS tables are not validated or silently repaired;
inspect any pre-existing tables with these names before installation.

## Operational notes

Maintain a stable FLASK_SECRET_KEY in .env, never commit it; use HTTPS in production.
The original db.py autocommit helpers are reused for individual queries. Only the
new account-update transaction uses get_conn/start_transaction/commit/rollback.
Your current admin.py already protected dashboard/report/messages/settings and
claim/concern endpoints. This increment preserves that behavior.
Requests already authorized before logout/role changes may finish; subsequent
requests revalidate permission. Public browsing and static uploads stay public.
Expired auth_sessions rows may be periodically cleaned up by a maintenance task.
