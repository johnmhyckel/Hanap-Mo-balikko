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
