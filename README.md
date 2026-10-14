# HanapMo, BalikKo

A community-driven lost & found platform built with **Flask** and **Supabase** (Auth, Postgres, Storage).

Users can report lost or found items with photos, browse and search reports, claim found items, message about an item, flag concerns, and manage a profile.

## Tech Stack

| Layer | Technology |
|-------|------------|
| Web framework | Flask 3 + Jinja2 templates |
| Database / Auth / Storage | Supabase (Postgres, GoTrue Auth, private Storage bucket) |
| HTTP client | httpx (calls the Supabase REST APIs directly) |
| Config | python-dotenv |
| Packaging | uv (`pyproject.toml`, `uv.lock`) |
| Front end | HTML, CSS design system, vanilla JS |

## Requirements

- Python **3.14+** (see `requires-python` in `pyproject.toml`)
- [uv](https://docs.astral.sh/uv/) (recommended) or pip
- A Supabase project

## Quick Start

### 1. Install dependencies

```
uv sync
uv add flask
```

> `flask` is imported by `app.py` but is not yet listed in `pyproject.toml`, so add it once with `uv add flask`.

There is no `requirements.txt`; dependencies live in `pyproject.toml`.

### 2. Configure environment variables

Create a `.env` file in the project folder (or its parent workspace):

```
SUPABASE_URL=https://<your-project-id>.supabase.co
SUPABASE_PUBLISHABLE_KEY=<publishable key>
SUPABASE_SECRET_KEY=<secret / service role key>
FLASK_SECRET_KEY=<long random string>
```

- The **publishable key** is used only for Supabase Auth calls.
- The **secret key** is used by the Flask server for database and Storage operations. Never put it in templates or browser JavaScript, and never commit `.env` (it is already in `.gitignore`).
- If `FLASK_SECRET_KEY` is missing, a random key is generated on each start and all sessions are invalidated on restart.

### 3. Set up the database

Run `supabase/migrations/20261012_hanapmo_schema.sql` once in the Supabase Dashboard **SQL Editor** (or via the Supabase CLI). It:

- creates the tables `profiles`, `reports`, `claims`, `concerns`, `chat_messages`
- adds indexes and `CHECK` constraints
- enables row-level security and revokes table access from `anon` / `authenticated` (only the server's service role can access the data)
- creates the private `item-photos` bucket (10 MB limit, JPEG/PNG only)

The script is safe to re-run.

### 4. Run the app

```
uv run python app.py
```

Open **http://localhost:5000**.

## Pages

| URL | Methods | Description |
|-----|---------|-------------|
| `/` | GET | Landing page (latest found items) |
| `/register`, `/login`, `/logout` | GET/POST | Account creation and sign-in |
| `/forgot-password`, `/reset-password` | GET/POST | Password reset by email |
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
├── supabase_client.py      # Supabase Auth + Data/Storage wrappers (httpx)
├── supabase/
│   └── migrations/
│       └── 20261012_hanapmo_schema.sql
├── templates/              # Jinja2 templates (all extend base.html)
│   ├── base.html           # Shared sidebar + topbar layout
│   ├── landing.html
│   ├── login-page.html, register.html
│   ├── forgot-password.html, reset-password.html
│   ├── dashboard.html, report.html, search.html
│   ├── item.html, messages.html, settings.html
│   └── 404.html
├── static/
│   ├── css/styles.css      # Design system
│   └── js/app.js           # Skeleton loader, toasts, sidebar, helpers
├── pyproject.toml
└── uv.lock
```

## Notes and Known Limitations

- Reports, claims, messages and profiles are keyed by a `client_id` stored in the browser session, not by the Supabase user id, so data is tied to the browser.
- Messaging is one-sided: each user only sees messages they sent.
- Claim payment methods (GCash, PayMaya, Cash) are recorded only; no payment is processed.
- `app.run(debug=True)` is for development only. Turn debug off and add CSRF protection before deploying.
