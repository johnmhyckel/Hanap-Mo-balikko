# HanapMo, BalikKo — Flask Web App

A community-driven lost & found platform built with Flask.

## Quick Start

### 1. Install Python
Download and install Python 3.11+ from https://www.python.org/downloads/
(Check "Add Python to PATH" during installation.)

### 2. Install dependencies
Open a terminal in this folder and run:
```
pip install -r requirements.txt
```

### 3. Run the app
```
python app.py
```

Then open your browser at: **http://localhost:5000**

## Supabase Setup

The Flask server loads `.env` from this project or its parent workspace. Set `SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY`, `SUPABASE_SECRET_KEY`, and `FLASK_SECRET_KEY` there. The secret key is used only by the Flask server and must never be added to templates or browser JavaScript.

Before submitting reports or changing profiles, apply [`supabase/migrations/20261012_hanapmo_schema.sql`](supabase/migrations/20261012_hanapmo_schema.sql) in the Supabase Dashboard SQL Editor. It creates the tables, enables row-level security, removes public table grants, and configures the private `item-photos` bucket. The server uses the secret key for its scoped database and Storage operations.

## Pages

| URL              | Description              |
|------------------|--------------------------|
| `/`              | Landing page             |
| `/dashboard`     | User dashboard           |
| `/report`        | Report lost/found item   |
| `/search?q=bag`  | Search results           |

## Project Structure

```
baliko/
├── app.py                  # Flask routes + sample data
├── requirements.txt
├── templates/
│   ├── base.html           # Shared sidebar + topbar layout
│   ├── landing.html        # Landing / home page
│   ├── dashboard.html      # Dashboard
│   ├── report.html         # Report an item form
│   └── search.html         # Search results
└── static/
    ├── css/
    │   └── styles.css      # Full design system
    └── js/
        └── app.js          # Skeleton loader, toasts, helpers
```
