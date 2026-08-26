"""
Authentication & User Data module
-----------------------------------
Handles:
  - User signup/login (SQLite + PBKDF2-SHA256 salted password hashing)
  - Roles: normal users vs admin
  - Per-user search history tracking (for the agent's price comparisons)
  - Admin analytics queries (total users, total searches, top products, etc.)

The very first account ever created automatically becomes an ADMIN.
A seeded admin account is also created on first run (see SEED_ADMIN below)
so there's always a guaranteed way in.
"""

import sqlite3
import hashlib
import os
import secrets
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(__file__), "data", "users.db")

SEED_ADMIN = {
    "name": "Administrator",
    "email": "admin@agent.com",
    "password": "Admin@123"
}


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = get_connection()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            salt TEXT NOT NULL,
            is_admin INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS search_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            query TEXT NOT NULL,
            result_count INTEGER NOT NULL DEFAULT 0,
            best_site TEXT,
            best_price REAL,
            searched_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    """)
    conn.commit()

    # Seed a guaranteed admin account if no users exist yet
    count = conn.execute("SELECT COUNT(*) as c FROM users").fetchone()["c"]
    if count == 0:
        pwd_hash, salt = hash_password(SEED_ADMIN["password"])
        conn.execute(
            "INSERT INTO users (name, email, password_hash, salt, is_admin, created_at) VALUES (?, ?, ?, ?, 1, ?)",
            (SEED_ADMIN["name"], SEED_ADMIN["email"], pwd_hash, salt, datetime.utcnow().isoformat())
        )
        conn.commit()

    conn.close()


def hash_password(password: str, salt: str = None):
    if salt is None:
        salt = secrets.token_hex(16)
    pwd_hash = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt.encode("utf-8"), 100_000
    ).hex()
    return pwd_hash, salt


def create_user(name: str, email: str, password: str):
    """Returns (success: bool, message: str)"""
    email = email.strip().lower()

    if not name.strip():
        return False, "Name is required."
    if "@" not in email or "." not in email:
        return False, "Enter a valid email address."
    if len(password) < 6:
        return False, "Password must be at least 6 characters."

    conn = get_connection()
    existing = conn.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
    if existing:
        conn.close()
        return False, "An account with this email already exists."

    # First ever user becomes admin automatically
    is_first_user = conn.execute("SELECT COUNT(*) as c FROM users").fetchone()["c"] == 0

    pwd_hash, salt = hash_password(password)
    conn.execute(
        "INSERT INTO users (name, email, password_hash, salt, is_admin, created_at) VALUES (?, ?, ?, ?, ?, ?)",
        (name.strip(), email, pwd_hash, salt, 1 if is_first_user else 0, datetime.utcnow().isoformat())
    )
    conn.commit()
    conn.close()
    return True, "Account created successfully."


def verify_user(email: str, password: str):
    """Returns (success: bool, user_dict_or_message)"""
    email = email.strip().lower()
    conn = get_connection()
    user = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
    conn.close()

    if not user:
        return False, "No account found with this email."

    pwd_hash, _ = hash_password(password, user["salt"])
    if pwd_hash != user["password_hash"]:
        return False, "Incorrect password."

    return True, {
        "id": user["id"], "name": user["name"], "email": user["email"],
        "is_admin": bool(user["is_admin"])
    }


def get_user_by_id(user_id: int):
    conn = get_connection()
    user = conn.execute("SELECT id, name, email, is_admin, created_at FROM users WHERE id = ?", (user_id,)).fetchone()
    conn.close()
    return dict(user) if user else None


def log_search(user_id: int, query: str, result_count: int, best_site: str = None, best_price: float = None):
    conn = get_connection()
    conn.execute(
        "INSERT INTO search_history (user_id, query, result_count, best_site, best_price, searched_at) VALUES (?, ?, ?, ?, ?, ?)",
        (user_id, query, result_count, best_site, best_price, datetime.utcnow().isoformat())
    )
    conn.commit()
    conn.close()


def get_user_history(user_id: int, limit: int = 20):
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM search_history WHERE user_id = ? ORDER BY searched_at DESC LIMIT ?",
        (user_id, limit)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


# ---------------- Admin analytics ----------------

def admin_get_all_users():
    conn = get_connection()
    rows = conn.execute("""
        SELECT u.id, u.name, u.email, u.is_admin, u.created_at,
               COUNT(s.id) as search_count
        FROM users u
        LEFT JOIN search_history s ON s.user_id = u.id
        GROUP BY u.id
        ORDER BY u.created_at DESC
    """).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def admin_get_stats():
    conn = get_connection()
    total_users = conn.execute("SELECT COUNT(*) as c FROM users").fetchone()["c"]
    total_searches = conn.execute("SELECT COUNT(*) as c FROM search_history").fetchone()["c"]
    top_queries = conn.execute("""
        SELECT query, COUNT(*) as cnt FROM search_history
        GROUP BY LOWER(query) ORDER BY cnt DESC LIMIT 5
    """).fetchall()
    recent_activity = conn.execute("""
        SELECT s.query, s.best_site, s.best_price, s.searched_at, u.name as user_name
        FROM search_history s JOIN users u ON u.id = s.user_id
        ORDER BY s.searched_at DESC LIMIT 10
    """).fetchall()
    conn.close()
    return {
        "total_users": total_users,
        "total_searches": total_searches,
        "top_queries": [dict(r) for r in top_queries],
        "recent_activity": [dict(r) for r in recent_activity]
    }


def admin_delete_user(user_id: int):
    conn = get_connection()
    conn.execute("DELETE FROM search_history WHERE user_id = ?", (user_id,))
    conn.execute("DELETE FROM users WHERE id = ?", (user_id,))
    conn.commit()
    conn.close()
