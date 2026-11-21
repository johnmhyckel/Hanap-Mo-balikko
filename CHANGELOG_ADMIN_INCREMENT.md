# File inventory

## Modified existing files (complete replacements supplied)
- admin.py
- pyproject.toml (adds reportlab; retains existing metadata and copy mode)

## New files
- templates/admin/console.html
- static/css/admin-console.css
- static/js/admin-console.js
- schema/admin_increment_01.sql
- tests/test_admin_access.py
- INSTALL_ADMIN_INCREMENT.md
- CHANGELOG_ADMIN_INCREMENT.md
- VERIFICATION.json

## Unchanged
app.py, db.py, all original user templates, styles.css, app.js,
schema/hanapmo.sql and existing README.md.

uv.lock must be regenerated locally by uv sync; not fabricated or edited here.
