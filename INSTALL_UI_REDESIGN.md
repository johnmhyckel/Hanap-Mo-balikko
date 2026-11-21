# HanapMo, BalikKo — Emerald admin UI redesign

UI-only replacement for the admin increment supplied earlier in this conversation.
This archive is NOT a backend installer or a completed version of unimplemented workflows.

## Install

1. Stop Flask and back up the current THREE files listed below.
2. Extract the ZIP and copy its three source files to the same paths in your project:

   templates/admin/console.html
   static/css/admin-console.css
   static/js/admin-console.js

3. Use the actual templates/static roots loaded by your existing app.py. With the
   supplied Flask(__name__), these folders sit beside app.py. Do not put a second
   copy under src/templates unless your actual app configuration uses that root.
4. DO NOT replace admin.py, app.py, db.py, pyproject.toml, uv.lock, styles.css,
   app.js, .env, or the old admin/dashboard.html. This uses console.html.
5. Do not run any SQL, migrations or dependency installs for this UI update.
6. Start: uv run python app.py
7. Sign in as an administrator and open /admin/. Hard-refresh (Ctrl+F5) if old
   CSS/JS remains cached. If your old plain dashboard still appears, confirm the
   active admin.py renders admin/console.html, as the earlier increment does.

## Included design

- Dark emerald sidebar, white cards, neutral background, emerald/mint highlights.
- Inter font through the same Google Fonts service used by existing pages, with
  Segoe UI/system fallback if unavailable. No new Python or JavaScript packages.
- Dependency-free inline outline SVG icons, visually consistent with the requested
  Lucide direction; this does not load or bundle the Lucide package.
- Persistent desktop sidebar collapse; Android/mobile drawer with Escape support,
  focus cycling and inert main workspace while open.
- Welcome message, viewer-local date (not a server accounting date), five real
  existing metrics, report-distribution doughnut and recent community activity.
- User avatars, state/role badges, search/filter controls, existing pagination,
  expandable account editor and modal confirmation on existing update forms.
- Lost/found/matched report cards with photos, descriptions and expandable details.
- Existing claims/audit tables, horizontal overflow regions and readable empty states.
- Analytics bar/line toggle, matched-series toggle, pointer tooltips, table equivalents,
  existing CSV/PDF links and category-frequency bars.
- Server-rendered success/error notices and real account-submit loading feedback.
  No fake loading delays or invented percentage trends.
- Native labeled dialog, cancel button, reduced-motion CSS, keyboard focus outlines,
  skip link and large mobile menu controls.

## Preserved backend contracts

Existing URLs/endpoints, POST method, form names, CSRF hidden fields, server-side
permissions and response processing are not changed. Form actions still use:

- admin.update_user: role, state, csrf_token
- admin.sign_out: csrf_token
- GET filters: q, role, state, date_from, date_to
- admin_page_url(page) for existing record pagination
- admin.export_csv / admin.export_pdf for existing exports

Existing template context keys are reused, not renamed:
section, kind, stats, rows, columns, page, size, total, categories, chart_data,
g.admin_user, admin_csrf_token, admin_page_url.

## Intentional boundaries

- Notifications and system settings appear as disabled labeled entries because
  their backend routes were not implemented in the supplied increment.
- No pending/recovery/rejected counts or trend percentages are invented.
- Matched is not labeled recovered. Claims are not labeled pending.
- No approval/rejection/delete buttons were added without backend handlers.
- No new permissions, account models, database columns or auth behavior.
- Exact recovery charts require actual recorded recoveries: not provided here.
- The UI date is the viewer's current date; it does not change report date filters.
- Account self-protection remains server enforced; own-account UI is informational.

## Quality checks run

See UI_VERIFICATION.json. Twelve strict Jinja rendering fixtures passed, covering
all six sections, all three report kinds, populated and empty overview/users/
reports/analytics states. All rendered POST forms retained CSRF fields; fixture
HTML had no duplicate IDs; text autoescaping was checked. JavaScript syntax passed
node --check. These were isolated rendering/static checks, NOT live application tests.

## Live checks still required on your computer

- Load /admin, /admin/users, /admin/reports/lost, /admin/reports/found,
  /admin/reports/matched, /admin/claims, /admin/analytics and /admin/audit.
- Confirm collapse persists on reload and drawer works at 360/390/768px widths.
- At 800px breakpoint, verify focus, Escape, backdrop and navigation behavior.
- Open account editor; cancel confirmation (no change), then confirm a test account
  change (backend update + audit); verify self-edit remains unavailable.
- Search/filter and paginate records with a multi-page test database.
- Change analytics period, switch bar/line and matched toggle; compare table values.
- Test CSV and PDF links; verify original date filters are retained.
- Test sign-out and direct admin URL restrictions remain unchanged.
- Check failed image placeholders and all empty-state variants.
- Test keyboard-only navigation, mobile scrolling and reduced-motion preferences.

No browser engine or local XAMPP database was available to verify those interactions
here. Do not describe these static checks as complete end-to-end verification.
