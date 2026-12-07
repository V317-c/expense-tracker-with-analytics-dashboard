# Expense Tracker with Analytics Dashboard

A full-stack expense management web app built with **Django**, **JavaScript/jQuery (AJAX)**, **Bootstrap** and **Chart.js**.
Users register, log expenses, filter them live, track budgets and view spending analytics.

## Features
- **Authentication**: register, login, logout (Django built-in auth); every user sees only their own data
- **Expense CRUD**: add, edit and delete expenses (amount, category, date, note)
- **jQuery AJAX**: add and delete expenses and set budgets with no page reload
- **Live filtering**: by category, date range and search text (debounced keyup)
- **Analytics dashboard**: monthly total, category-wise pie chart, monthly trend line (Chart.js fed by a JSON endpoint built with Django ORM aggregations)
- **Budget alerts**: set a monthly budget per category; warning shows when exceeded
- **CSV export**: respects the active filters
- **Tests**: 9 unit tests covering auth, validation, data isolation, filtering, summary and CSV

## Tech stack
Django 6, SQLite, jQuery 3, Bootstrap 5, Chart.js 4

## Run locally
```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```
Open http://127.0.0.1:8000, register an account (default categories are created automatically).


## Project structure
```
config/                  project settings and root URLs
expenses/
  models.py              Category, Expense
  views.py               auth, AJAX endpoints, JSON summary, CSV export
  forms.py               ExpenseForm (validation), RegisterForm
  templates/             base, dashboard, edit, auth pages
  static/expenses/app.js jQuery: AJAX, live filters, charts, budget alerts
  tests.py               unit tests
```

## Key endpoints
| URL | Purpose |
|---|---|
| `/expenses/add/` | AJAX add expense (POST) |
| `/expenses/<id>/delete/` | AJAX delete (POST) |
| `/expenses/list/?category=&from=&to=&q=` | filtered rows (JSON + HTML) |
| `/api/summary/` | chart data and budget alerts (JSON) |
| `/export/csv/` | CSV download |

## Screenshots
<img width="1112" height="912" alt="image" src="https://github.com/user-attachments/assets/e891fa4c-99d1-4fed-b58a-7a6c16a7cb63" />

