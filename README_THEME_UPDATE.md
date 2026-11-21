# HanapMo, BalikKo — Three-mode admin theme update

This is a non-destructive SOURCE UPDATER for the emerald admin design supplied
previously. It is not another redesigned dashboard and does not include guessed
copies of your current files. It reads the installed three files, preserves their
existing contents, and writes complete updated versions plus original backups.
Full source for every added theme component is in theme_payload/.

## What it changes

ONLY these runtime files:
- templates/admin/console.html
- static/css/admin-console.css
- static/js/admin-console.js

It never opens or modifies app.py, admin.py, db.py, authentication, routes,
pyproject.toml, uv.lock, .env or database structures.

console.html gains:
- Blocking head initialization before stylesheets: applies the resolved theme before
  normal CSS painting. No extra fetch is needed for theme initialization.
- A sun/moon/system selector in the existing topbar, with labeled native radios.

admin-console.css gains:
- Scoped light/dark tokens and component coverage using your requested palette.
- Complete dark treatment of existing sidebar/topbar/cards/forms/tables/pagination/
  dialogs/status badges/charts/empty states/notices/loading indicators/scrollbars.
- Reduced-motion-aware transitions; original sidebar transform/width behavior kept.
- Slightly stronger small-text and chart-color contrast in light mode, same layout.

admin-console.js gains:
- Theme selector behavior and synchronization with the head bootstrap API.
- Existing canvas color literals become CSS-token lookups.
- Existing doughnut/monthly draws subscribe to theme-change events.
- No changes to chart data, filters, tooltips' data, chart type toggles, form actions,
  role/status names, CSRF fields, confirmations or submission handlers.

## Three theme modes

- Light: existing emerald and white design.
- Dark: #111827 main, #0F172A secondary, #0B1F17 sidebar, #1F2937 cards,
  #263548 secondary surfaces, #F9FAFB text, #9CA3AF muted, #374151 borders,
  #22C55E emerald, #166534 soft emerald, #4ADE80 success, #FBBF24 warning,
  #F87171 danger family (lighter matching text on tinted error surfaces).
- System (first-visit default): follows prefers-color-scheme and OS change events.

Storage key: hanapmo.admin.theme.v1. A selected mode survives refresh/navigation
on the same browser origin. localhost and 127.0.0.1 are different origins: use the
same address consistently. System changes do not overwrite explicit light/dark.
Other open admin tabs synchronize through the browser storage event.

If storage is blocked/unavailable, the theme still switches for the current page
and displays a clear persistence warning. With no stored value a later navigation
falls back to System. The update does not promise persistence when the browser
refuses storage. With scripts disabled, the existing light layout remains usable.

## Install — no SQL or new dependencies

1. Stop Flask with Ctrl+C. Back up your project.
2. Put this whole folder in your baliko project, named admin-theme-update:

   baliko/
     app.py
     admin.py
     templates/admin/console.html
     static/css/admin-console.css
     static/js/admin-console.js
     admin-theme-update/
       apply_admin_theme.py
       theme_payload/
       tests/

3. Open PowerShell in baliko and CHECK compatibility without editing anything:

   uv run python .\admin-theme-update\apply_admin_theme.py --project-root . --check

4. If and only if it says CHECK PASSED, apply:

   uv run python .\admin-theme-update\apply_admin_theme.py --project-root .

5. The command prints the backup directory. That directory contains:
   original/ : your entire original three files
   updated/  : COMPLETE UPDATED SOURCE CODE for all three runtime files
   manifest.json : before/after SHA-256 hashes

   It also installs those complete updated files in their existing runtime locations.

6. Start Flask normally:

   uv run python app.py

7. Open /admin/, hard-refresh (Ctrl+F5), then select the new theme control in the topbar.

Do NOT paste payload snippets manually or replace your dashboard files with snippets.
Run the updater instead. It validates exact chart anchors and refuses incompatible
versions, partial updates and accidental duplicate application. All transformations
are built before any runtime file is written. Existing files are restored on a caught
write error. Keep Flask stopped during patching. All writes use UTF-8.

If your project uses different template/static folders, --project-root must identify
the folder that contains the target templates/ and static/ directories. If checks
fail, stop and share the error; do not force replacements or edit the guard checks.

To undo, stop Flask and copy the three files from the printed original/ backup back
to the same project locations. Restart and hard-refresh. Do not restore other files.

## Tests supplied

No new testing dependency for Python:

   uv run python -m unittest discover -s admin-theme-update/tests -p test_theme_update.py -v

Optional Node.js checks (Node is NOT needed to run the website):

   node admin-theme-update/tests/test_theme_bootstrap.cjs
   node admin-theme-update/tests/test_chart_redraw.cjs

The Python tests use a minimal compatible source fixture. The Node tests use mocked
browser/storage/canvas APIs. They prove isolated theme and patch logic, not complete
real-browser appearance or application integration. The fixture used by chart tests
is embedded in that test; it does not inspect your private application data.

## What was verified in generation

- 6 updater tests: compatibility, early head placement, unchanged original form,
  idempotence, partial/incompatible patch rejection, full original/updated backups,
  actual CLI dry-run/apply and backend sentinel untouched.
- 32 mocked bootstrap assertions: saved modes, System OS events, explicit overrides,
  invalid preference, storage read/write failures, storage events and mode metadata.
- 9 mocked chart assertions: both charts redraw and get dark palettes/grid/labels.
- JavaScript syntax checks for bootstrap, controller and patched chart fixture.
- Selector markup checks and stylesheet token parsing.
- Eight representative text contrast pairs >=4.5:1; light chart series >=3:1 on white.

See VERIFICATION.json. No browser rendering, XAMPP integration or full-page
accessibility audit was possible here. Sample contrast checks are not a claim that
every element/state in the existing app has been WCAG audited.

## Required local browser verification

- On /admin/ choose Light, Dark, System. Refresh in each mode.
- In System, change OS light/dark preference while the page is open.
- In explicit Light/Dark, OS changes must NOT override your choice.
- Navigate users, lost/found/matched items, claims, analytics, activity logs: check
  cards/tables/forms/badges/photos/empty states and sign-out stay functional.
- Test line/bar, matched series, chart hover, date filters and CSV/PDF exports.
- Open a test account editor and confirmation dialog in each theme; cancel first.
- Test mobile drawer/collapse, keyboard radio arrows, Tab, Escape, outside click.
- Test at 360/390/768/1440px and with reduced motion enabled.
- Simulate blocked storage in a test browser: page changes theme and shows warning.
- Check inactive/empty states and server-returned success/error notices.

## Honest scope

All existing admin sections use the shared console template and inherit this theme.
Notifications and System Settings remain disabled navigation placeholders because
their backend pages do not exist in the supplied implementation. This update themes
those entries; it does not add those features. Public pages/login are not themed.
Existing server-generated default error pages outside console.html are not replaced.
