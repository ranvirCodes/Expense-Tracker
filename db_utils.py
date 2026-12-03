import logging
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

import streamlit as st

from utils import hash_password

logger = logging.getLogger(__name__)

# Resolved next to this file so the database is found no matter where Streamlit is launched from.
DB_PATH = Path(__file__).with_name("app_data.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username VARCHAR(50) UNIQUE NOT NULL,
    password VARCHAR(255) NOT NULL,
    email VARCHAR(64) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS categories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    name VARCHAR(50) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS expenses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    category_id INTEGER NOT NULL,
    date DATE NOT NULL,
    amount REAL NOT NULL,
    description VARCHAR(50),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS budgets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    category_id INTEGER NOT NULL,
    monthly_limit REAL NOT NULL CHECK (monthly_limit > 0),
    UNIQUE (user_id, category_id),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_expenses_user_date ON expenses(user_id, date);
CREATE INDEX IF NOT EXISTS idx_expenses_category ON expenses(category_id);
"""

# Kept apart from SCHEMA because they fail on databases that already hold duplicate rows.
UNIQUE_INDEXES = (
    "CREATE UNIQUE INDEX IF NOT EXISTS idx_users_email ON users(email COLLATE NOCASE)",
    "CREATE UNIQUE INDEX IF NOT EXISTS idx_categories_user_name "
    "ON categories(user_id, name COLLATE NOCASE)",
)

# Column filter used by _get_user. Only these fixed strings are ever put into the SQL text.
USER_LOOKUPS = {
    "id": "id = ?",
    "username": "username = ?",
    "email": "email = ? COLLATE NOCASE",
}


@contextmanager
def get_connection():
    """Open a connection, commit on success, roll back on error, always close.

    SQLite only enforces foreign keys (and so ON DELETE CASCADE) per connection,
    which is why the pragma is set here and not just once at startup.
    """
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def _report(action, error):
    logger.error("Could not %s", action, exc_info=error)
    st.error(f"Could not {action}. Please try again.")


def _iso(value):
    if value is None or isinstance(value, str):
        return value
    return value.strftime("%Y-%m-%d")


def init_database():
    try:
        with get_connection() as conn:
            conn.executescript(SCHEMA)
            for statement in UNIQUE_INDEXES:
                try:
                    conn.execute(statement)
                except sqlite3.IntegrityError:
                    logger.warning("Skipped unique index, existing rows contain duplicates: %s", statement)
    except sqlite3.Error as error:
        logger.error("Database initialisation failed", exc_info=error)
        st.error(f"Database initialisation error: {error}")
        raise


# Users

def _get_user(by, value, include_password=False):
    fields = "id, username, email" + (", password" if include_password else "")
    try:
        with get_connection() as conn:
            row = conn.execute(
                f"SELECT {fields} FROM users WHERE {USER_LOOKUPS[by]}", (value,)
            ).fetchone()
    except sqlite3.Error as error:
        _report("load the account", error)
        return None
    return dict(row) if row else None


def get_user_by_username(username):
    """Includes the stored password hash so the login form can verify it."""
    return _get_user("username", username, include_password=True)


def get_user_by_id(user_id):
    return _get_user("id", user_id)


def get_user_by_email(email):
    return _get_user("email", email)


def check_username_exists(username):
    try:
        with get_connection() as conn:
            return conn.execute(
                "SELECT 1 FROM users WHERE username = ?", (username,)
            ).fetchone() is not None
    except sqlite3.Error as error:
        _report("check the username", error)
        return True  # treat as taken so signup cannot continue on a failed check


def check_email_exists(email):
    try:
        with get_connection() as conn:
            return conn.execute(
                "SELECT 1 FROM users WHERE email = ? COLLATE NOCASE", (email,)
            ).fetchone() is not None
    except sqlite3.Error as error:
        _report("check the email", error)
        return True


def save_user_to_database(username, email, password, categories):
    """Create the user and their starting categories in a single transaction."""
    try:
        with get_connection() as conn:
            cursor = conn.execute(
                "INSERT INTO users (username, password, email) VALUES (?, ?, ?)",
                (username, hash_password(password), email),
            )
            conn.executemany(
                "INSERT INTO categories (user_id, name) VALUES (?, ?)",
                [(cursor.lastrowid, name) for name in categories],
            )
    except sqlite3.IntegrityError:
        return False
    except sqlite3.Error as error:
        _report("create the account", error)
        return False
    return True


def update_username(user_id, new_username):
    try:
        with get_connection() as conn:
            conn.execute("UPDATE users SET username = ? WHERE id = ?", (new_username, user_id))
        return True
    except sqlite3.IntegrityError:
        st.error("Username already exists.")
        return False
    except sqlite3.Error as error:
        _report("update the username", error)
        return False


def update_email(user_id, new_email):
    try:
        with get_connection() as conn:
            conn.execute("UPDATE users SET email = ? WHERE id = ?", (new_email, user_id))
        return True
    except sqlite3.IntegrityError:
        st.error("Email already exists.")
        return False
    except sqlite3.Error as error:
        _report("update the email", error)
        return False


def update_password(user_id, new_password):
    try:
        with get_connection() as conn:
            conn.execute(
                "UPDATE users SET password = ? WHERE id = ?",
                (hash_password(new_password), user_id),
            )
        return True
    except sqlite3.Error as error:
        _report("update the password", error)
        return False


def get_user_account_stats(user_id):
    """Counts shown before an account is deleted."""
    try:
        with get_connection() as conn:
            row = conn.execute(
                """
                SELECT
                    (SELECT COUNT(*) FROM expenses WHERE user_id = ?),
                    (SELECT COUNT(*) FROM categories WHERE user_id = ?)
                """,
                (user_id, user_id),
            ).fetchone()
    except sqlite3.Error as error:
        _report("load account details", error)
        return {"expenses": 0, "categories": 0}
    return {"expenses": row[0], "categories": row[1]}


def delete_user_account(user_id):
    """Categories, expenses and budgets go with the user through ON DELETE CASCADE."""
    try:
        with get_connection() as conn:
            conn.execute("DELETE FROM users WHERE id = ?", (user_id,))
        return True
    except sqlite3.Error as error:
        _report("delete the account", error)
        return False


# Categories

def get_user_categories(user_id):
    try:
        with get_connection() as conn:
            rows = conn.execute(
                "SELECT id, name FROM categories WHERE user_id = ? ORDER BY name COLLATE NOCASE",
                (user_id,),
            ).fetchall()
    except sqlite3.Error as error:
        _report("load categories", error)
        return []
    return [tuple(row) for row in rows]


def _category_name_taken(conn, user_id, name, exclude_id=None):
    query = "SELECT 1 FROM categories WHERE user_id = ? AND LOWER(name) = LOWER(?)"
    params = [user_id, name]
    if exclude_id is not None:
        query += " AND id != ?"
        params.append(exclude_id)
    return conn.execute(query, params).fetchone() is not None


def add_category(user_id, category_name):
    """Returns False if the name is empty or the user already has a category with it."""
    name = category_name.strip()
    if not name:
        return False
    try:
        with get_connection() as conn:
            if _category_name_taken(conn, user_id, name):
                return False
            conn.execute("INSERT INTO categories (user_id, name) VALUES (?, ?)", (user_id, name))
        return True
    except sqlite3.IntegrityError:
        return False
    except sqlite3.Error as error:
        _report("add the category", error)
        return False


def rename_category(user_id, category_id, new_name):
    name = new_name.strip()
    if not name:
        return False
    try:
        with get_connection() as conn:
            if _category_name_taken(conn, user_id, name, exclude_id=category_id):
                return False
            cursor = conn.execute(
                "UPDATE categories SET name = ? WHERE id = ? AND user_id = ?",
                (name, category_id, user_id),
            )
            return cursor.rowcount > 0
    except sqlite3.IntegrityError:
        return False
    except sqlite3.Error as error:
        _report("rename the category", error)
        return False


def get_category_expense_count(user_id, category_id):
    try:
        with get_connection() as conn:
            return conn.execute(
                "SELECT COUNT(*) FROM expenses WHERE category_id = ? AND user_id = ?",
                (category_id, user_id),
            ).fetchone()[0]
    except sqlite3.Error as error:
        _report("count the expenses", error)
        return 0


def delete_category(user_id, category_id, reassign_to=None):
    """Delete a category. If it still has expenses they must be moved to reassign_to first."""
    try:
        with get_connection() as conn:
            count = conn.execute(
                "SELECT COUNT(*) FROM expenses WHERE category_id = ? AND user_id = ?",
                (category_id, user_id),
            ).fetchone()[0]

            if count:
                if reassign_to is None:
                    st.error(f"This category has {count} expense(s). Move or delete them first.")
                    return False
                target_exists = conn.execute(
                    "SELECT 1 FROM categories WHERE id = ? AND user_id = ?",
                    (reassign_to, user_id),
                ).fetchone()
                if reassign_to == category_id or not target_exists:
                    st.error("Choose a different category to move the expenses to.")
                    return False
                conn.execute(
                    "UPDATE expenses SET category_id = ? WHERE category_id = ? AND user_id = ?",
                    (reassign_to, category_id, user_id),
                )

            cursor = conn.execute(
                "DELETE FROM categories WHERE id = ? AND user_id = ?", (category_id, user_id)
            )
            return cursor.rowcount > 0
    except sqlite3.Error as error:
        _report("delete the category", error)
        return False


# Budgets

def set_budget(user_id, category_id, monthly_limit):
    """Create or update the monthly limit for one of the user's categories."""
    if monthly_limit <= 0:
        return False
    try:
        with get_connection() as conn:
            cursor = conn.execute(
                """
                INSERT INTO budgets (user_id, category_id, monthly_limit)
                SELECT ?, id, ? FROM categories WHERE id = ? AND user_id = ?
                ON CONFLICT(user_id, category_id)
                DO UPDATE SET monthly_limit = excluded.monthly_limit
                """,
                (user_id, monthly_limit, category_id, user_id),
            )
            return cursor.rowcount > 0
    except sqlite3.Error as error:
        _report("save the budget", error)
        return False


def remove_budget(user_id, category_id):
    try:
        with get_connection() as conn:
            conn.execute(
                "DELETE FROM budgets WHERE user_id = ? AND category_id = ?",
                (user_id, category_id),
            )
        return True
    except sqlite3.Error as error:
        _report("remove the budget", error)
        return False


def get_budget_status(user_id, month=None):
    """Budget vs. spending for one month ('YYYY-MM', defaults to the current month).

    Returns a list of dicts with category_id, category, limit and spent.
    """
    month = month or datetime.now().strftime("%Y-%m")
    try:
        with get_connection() as conn:
            rows = conn.execute(
                """
                SELECT c.id, c.name, b.monthly_limit, COALESCE(SUM(e.amount), 0)
                FROM budgets b
                JOIN categories c ON c.id = b.category_id
                LEFT JOIN expenses e
                       ON e.category_id = c.id
                      AND e.user_id = b.user_id
                      AND strftime('%Y-%m', e.date) = ?
                WHERE b.user_id = ?
                GROUP BY c.id, c.name, b.monthly_limit
                ORDER BY c.name COLLATE NOCASE
                """,
                (month, user_id),
            ).fetchall()
    except sqlite3.Error as error:
        _report("load budgets", error)
        return []
    return [
        {"category_id": r[0], "category": r[1], "limit": r[2], "spent": r[3]} for r in rows
    ]


# Expenses

def _expense_filters(user_id, start_date, end_date, category_id, search):
    clauses, params = ["e.user_id = ?"], [user_id]

    if start_date:
        clauses.append("e.date >= ?")
        params.append(_iso(start_date))
    if end_date:
        clauses.append("e.date <= ?")
        params.append(_iso(end_date))
    if category_id is not None:
        clauses.append("e.category_id = ?")
        params.append(category_id)
    if search and search.strip():
        escaped = search.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        clauses.append("e.description LIKE ? ESCAPE '\\'")
        params.append(f"%{escaped}%")

    return " AND ".join(clauses), params


def add_expense(user_id, category_id, date, amount, description):
    """Returns False if the category does not belong to this user."""
    try:
        with get_connection() as conn:
            cursor = conn.execute(
                """
                INSERT INTO expenses (user_id, category_id, date, amount, description)
                SELECT ?, id, ?, ?, ? FROM categories WHERE id = ? AND user_id = ?
                """,
                (user_id, _iso(date), amount, description, category_id, user_id),
            )
            return cursor.rowcount > 0
    except sqlite3.Error as error:
        _report("add the expense", error)
        return False


def get_expenses_by_date_range(user_id, start_date=None, end_date=None, category_id=None,
                               search=None, limit=None, offset=0):
    """Rows of (id, date, amount, description, category name), newest first.

    Every filter is optional. Pass limit and offset to page through the results.
    """
    where, params = _expense_filters(user_id, start_date, end_date, category_id, search)
    query = f"""
        SELECT e.id, e.date, e.amount, e.description, c.name
        FROM expenses e
        JOIN categories c ON c.id = e.category_id
        WHERE {where}
        ORDER BY e.date DESC, e.id DESC
    """
    if limit is not None:
        query += " LIMIT ? OFFSET ?"
        params += [int(limit), int(offset)]

    try:
        with get_connection() as conn:
            rows = conn.execute(query, params).fetchall()
    except sqlite3.Error as error:
        _report("load expenses", error)
        return []
    return [tuple(row) for row in rows]


def get_user_expenses(user_id, limit=None):
    return get_expenses_by_date_range(user_id, limit=limit)


def get_expense_totals(user_id, start_date=None, end_date=None, category_id=None, search=None):
    """(number of expenses, total amount) over everything the filters match, not just one page."""
    where, params = _expense_filters(user_id, start_date, end_date, category_id, search)
    try:
        with get_connection() as conn:
            row = conn.execute(
                f"""
                SELECT COUNT(*), COALESCE(SUM(e.amount), 0)
                FROM expenses e
                JOIN categories c ON c.id = e.category_id
                WHERE {where}
                """,
                params,
            ).fetchone()
    except sqlite3.Error as error:
        _report("load expense totals", error)
        return 0, 0.0
    return row[0], row[1]


def get_expense_by_id(expense_id, user_id):
    """(id, date, amount, description, category_id, category name) or None."""
    try:
        with get_connection() as conn:
            row = conn.execute(
                """
                SELECT e.id, e.date, e.amount, e.description, e.category_id, c.name
                FROM expenses e
                JOIN categories c ON c.id = e.category_id
                WHERE e.id = ? AND e.user_id = ?
                """,
                (expense_id, user_id),
            ).fetchone()
    except sqlite3.Error as error:
        _report("load the expense", error)
        return None
    return tuple(row) if row else None


def update_expense(expense_id, user_id, category_id, date, amount, description):
    try:
        with get_connection() as conn:
            cursor = conn.execute(
                """
                UPDATE expenses
                SET category_id = ?, date = ?, amount = ?, description = ?
                WHERE id = ? AND user_id = ?
                  AND EXISTS (SELECT 1 FROM categories WHERE id = ? AND user_id = ?)
                """,
                (category_id, _iso(date), amount, description,
                 expense_id, user_id, category_id, user_id),
            )
            return cursor.rowcount > 0
    except sqlite3.Error as error:
        _report("update the expense", error)
        return False


def delete_expense(expense_id, user_id):
    """Returns (deleted, message)."""
    try:
        with get_connection() as conn:
            cursor = conn.execute(
                "DELETE FROM expenses WHERE id = ? AND user_id = ?", (expense_id, user_id)
            )
    except sqlite3.Error as error:
        logger.error("Could not delete expense", exc_info=error)
        return False, "Could not delete the expense. Please try again."

    if cursor.rowcount == 0:
        return False, "Expense not found."
    return True, "Expense deleted."


# Summaries

def get_category_expense_summary(user_id, start_date=None, end_date=None):
    """[(category, total)] for categories with spending, largest first."""
    where, params = _expense_filters(user_id, start_date, end_date, None, None)
    try:
        with get_connection() as conn:
            rows = conn.execute(
                f"""
                SELECT c.name, SUM(e.amount) AS total
                FROM expenses e
                JOIN categories c ON c.id = e.category_id
                WHERE {where}
                GROUP BY c.id, c.name
                HAVING total > 0
                ORDER BY total DESC
                """,
                params,
            ).fetchall()
    except sqlite3.Error as error:
        _report("load the category summary", error)
        return []
    return [tuple(row) for row in rows]


def get_monthly_summary(user_id, months=12):
    """[('YYYY-MM', total)] for the latest months, oldest first so charts plot left to right."""
    try:
        with get_connection() as conn:
            rows = conn.execute(
                """
                SELECT strftime('%Y-%m', date) AS month, SUM(amount)
                FROM expenses
                WHERE user_id = ?
                GROUP BY month
                ORDER BY month DESC
                LIMIT ?
                """,
                (user_id, months),
            ).fetchall()
    except sqlite3.Error as error:
        _report("load the monthly summary", error)
        return []
    return [tuple(row) for row in reversed(rows)]   