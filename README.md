# Expense Tracker

A full-stack expense tracking web app built with Flask, SQLAlchemy, and Flask-Login.

## Features
- User registration & login (passwords hashed with Werkzeug, sessions via Flask-Login)
- Add, edit, delete expenses (CRUD)
- Filter expenses by category
- Spending breakdown chart (Chart.js doughnut chart)
- Per-user data isolation (you only ever see your own expenses)

## Local setup

```bash
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Visit `http://127.0.0.1:5000`, register an account, and start adding expenses.

## Deploying to Render (free tier)

1. Push this project to a new GitHub repo.
2. Go to [render.com](https://render.com) → New → Web Service → connect your repo.
3. Set:
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `gunicorn app:app`
4. Add an environment variable `SECRET_KEY` set to a random string (don't reuse the placeholder in `app.py` in production).
5. Deploy. Render gives you a live `.onrender.com` URL — that's your demo link.

Note: Render's free tier filesystem is ephemeral, so the SQLite file resets on redeploy/restart.
That's fine for a demo project, but worth knowing — if asked in an interview, this is a good
real-world tradeoff to mention (and a natural segue to "in production I'd use Postgres instead").

## Tech stack
Flask · SQLAlchemy (ORM) · Flask-Login (auth) · SQLite (dev DB) · Bootstrap 5 · Chart.js · Gunicorn (prod server)
