# HanapMo, BalikKo

A community-driven lost & found platform built with **Flask** and **XAMPP MySQL**.

Users can report lost or found items with photos, browse and search reports, claim found items, message about an item, flag concerns, and manage a profile.

## Tech Stack

| Layer | Technology |
|-------|------------|
| Web framework | Flask 3 + Jinja2 templates |
| Database / Auth | XAMPP MySQL (MariaDB) + hashed passwords in the `users` table |
| File storage | Local `static/uploads/` folder |
| Config | python-dotenv |
| Packaging | uv (`pyproject.toml`, `uv.lock`) |
| Front end | HTML, CSS design system, vanilla JS |

## Requirements

- Python **3.14+** (see `requires-python` in `pyproject.toml`)
- [uv](https://docs.astral.sh/uv/) (recommended) or pip
- [XAMPP](https://www.apachefriends.org/) with **MySQL** running

## Quick Start

### 1. Start XAMPP

Open the XAMPP Control Panel and start **MySQL**. Apache is optional because Flask serves the app on port 5000.

### 2. Install dependencies

```
uv sync
```

### 3. Configure environment variables

Create a `.env` file in the project folder:

```
DB_HOST=127.0.0.1
DB_PORT=3306
DB_USER=root
DB_PASSWORD=
DB_NAME=hanapmo
FLASK_SECRET_KEY=<long random string>
FLASK_DEBUG=1
```

XAMPP's default MySQL user is `root` with an empty password. Never commit `.env` (it is already in `.gitignore`).

If `FLASK_SECRET_KEY` is missing, a random key is generated on each start and all sessions are invalidated on restart.

### 4. Set up the database

The app creates the `hanapmo` database and tables on first request. You can also import `schema/hanapmo.sql` once in phpMyAdmin (`http://localhost/phpmyadmin`).

### 5. Run the app

```
uv run python app.py
```

Open **http://localhost:5000**.

Password reset cannot send email on local XAMPP. After using **Forgot password**, the reset link is printed in the Flask terminal and shown on the success page.

## Pages

| URL | Methods | Description |
|-----|---------|-------------|
| `/` | GET | Landing page (latest found items) |
| `/register`, `/login`, `/logout` | GET/POST | Account creation and sign-in |
| `/forgot-password`, `/reset-password` | GET/POST | Password reset (local token link) |
| `/dashboard` | GET | Your reports and lost / found / matched stats |
| `/report` | GET/POST | Report a lost or found item (up to 5 photos) |
| `/search` | GET | Search with filters: `q`, `status`, `category`, `location`, `days`, `date_from`, `date_to` |
| `/lost`, `/found` | GET | Listings filtered by status |
| `/item/<id>` | GET | Item details |
| `/item/<id>/claim` | POST | Submit a claim for a found item |
| `/item/<id>/concern` | POST | Report a concern about a listing |
| `/messages` | GET/POST | Conversations per item (POST returns JSON) |
| `/settings` | GET/POST | Edit profile and profile photo |

## Project Structure

```
baliko/
├── app.py                  # Flask routes and helpers
├── db.py                   # XAMPP MySQL connection helpers
├── schema/
│   └── hanapmo.sql         # phpMyAdmin import (optional; also auto-created)
├── templates/              # Jinja2 templates (all extend base.html)
├── static/
│   ├── css/styles.css
│   ├── js/app.js
│   └── uploads/            # Local item and profile photos
├── pyproject.toml
└── uv.lock
```

## Notes and Known Limitations

- Reports, claims, messages and profiles are keyed by a `client_id` stored in the browser session, not by the MySQL user id, so data is tied to the browser.
- Messaging is one-sided: each user only sees messages they sent.
- Claim payment methods (GCash, PayMaya, Cash) are recorded only; no payment is processed.
- `app.run(debug=True)` is for development only. Turn debug off and add CSRF protection before deploying.
