import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).with_name("spendwise_pro.sqlite3")

def _connect():
    con = sqlite3.connect(DB_PATH, timeout=30)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys=ON")
    con.execute("PRAGMA journal_mode=WAL")
    return con

def init_db():
    with _connect() as con:
        con.executescript("""
        CREATE TABLE IF NOT EXISTS expenses(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            amount REAL NOT NULL CHECK(amount > 0),
            category TEXT NOT NULL,
            description TEXT NOT NULL DEFAULT '',
            expense_date TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS income(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            amount REAL NOT NULL CHECK(amount > 0),
            source TEXT NOT NULL DEFAULT '',
            income_date TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS budgets(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT NOT NULL,
            month TEXT NOT NULL,
            amount REAL NOT NULL CHECK(amount > 0),
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(category, month)
        );
        """)

def add_expense(amount, category, description, expense_date):
    with _connect() as con:
        con.execute("INSERT INTO expenses(amount,category,description,expense_date) VALUES(?,?,?,?)",
                    (float(amount), category, description, expense_date))

def update_expense(expense_id, amount, category, description, expense_date):
    with _connect() as con:
        con.execute("UPDATE expenses SET amount=?,category=?,description=?,expense_date=? WHERE id=?",
                    (float(amount), category, description, expense_date, int(expense_id)))

def delete_expense(expense_id):
    with _connect() as con:
        con.execute("DELETE FROM expenses WHERE id=?", (int(expense_id),))

def get_expenses():
    with _connect() as con:
        return [dict(row) for row in con.execute(
            "SELECT * FROM expenses ORDER BY expense_date DESC, id DESC"
        ).fetchall()]

def add_income(amount, source, income_date):
    with _connect() as con:
        con.execute("INSERT INTO income(amount,source,income_date) VALUES(?,?,?)",
                    (float(amount), source, income_date))

def get_income():
    with _connect() as con:
        return [dict(row) for row in con.execute(
            "SELECT * FROM income ORDER BY income_date DESC, id DESC"
        ).fetchall()]

def save_budget(category, month, amount):
    with _connect() as con:
        con.execute("""
            INSERT INTO budgets(category,month,amount) VALUES(?,?,?)
            ON CONFLICT(category,month) DO UPDATE SET amount=excluded.amount
        """, (category, month, float(amount)))

def get_budgets():
    with _connect() as con:
        return [dict(row) for row in con.execute(
            "SELECT * FROM budgets ORDER BY month DESC, category"
        ).fetchall()]

def delete_budget(budget_id):
    with _connect() as con:
        con.execute("DELETE FROM budgets WHERE id=?", (int(budget_id),))
