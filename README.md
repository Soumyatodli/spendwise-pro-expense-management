# SpendWise Pro — AI-Based Expense Management

A Python + Streamlit + SQLite expense and budget management application.

## Setup (Windows PowerShell)

```powershell
cd path\to\SpendWise_Pro
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python -m streamlit run app.py
```

Open the URL Streamlit prints, normally `http://localhost:8501`.

## Features
- Modern responsive Streamlit interface and sidebar navigation
- Add, edit, delete and filter expenses
- Record income
- Monthly Overall and category budgets
- Correct remaining budget calculation
- Category donut chart and month-labelled spending trend
- Reports, rule-based insights and CSV downloads

## Budget behaviour
1. Open **Budget planner**.
2. Select **Overall** for one total monthly budget, or select individual categories.
3. Choose a date in the month, enter the amount and save.
4. Return to **Dashboard**.

The Dashboard calculates remaining budget for the current month:
- Overall budget exists: Overall budget minus all expenses in that month.
- No Overall budget: sum of category budgets minus expenses in those budgeted categories only.
- No budget for the current month: shows `Not set` and explains how to set one.

Saving a budget for a different month will not change the current month's Dashboard figure.

## SQL database
SQLite creates `spendwise_pro.sqlite3` automatically in this folder. It contains `expenses`, `income`, and `budgets` tables. Budget records use a unique category/month key, so saving the same budget again updates it rather than creating duplicates.

## About AI
This build provides rule-based spending insights. It does not claim to use a trained AI model or external AI API.
