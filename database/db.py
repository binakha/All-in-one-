import sqlite3
import json
from config import DATABASE_PATH


def get_conn():
    conn = sqlite3.connect(DATABASE_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Create all tables on first run."""
    conn = get_conn()
    cur = conn.cursor()

    # Users
    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id     INTEGER PRIMARY KEY,
            username    TEXT,
            first_name  TEXT,
            coins       INTEGER DEFAULT 0,
            referrer_id INTEGER DEFAULT NULL,
            joined_at   TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # File cloud
    cur.execute("""
        CREATE TABLE IF NOT EXISTS files (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id     INTEGER,
            file_id     TEXT,
            file_name   TEXT,
            file_type   TEXT,
            message_id  INTEGER,
            uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Notes (study tools)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS notes (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id     INTEGER,
            title       TEXT,
            content     TEXT,
            created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Reminders
    cur.execute("""
        CREATE TABLE IF NOT EXISTS reminders (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id     INTEGER,
            message     TEXT,
            remind_at   TEXT,
            sent        INTEGER DEFAULT 0
        )
    """)

    # Earn tasks
    cur.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id     INTEGER,
            task_type   TEXT,
            completed   INTEGER DEFAULT 0,
            completed_at TIMESTAMP
        )
    """)

    # Withdraw requests
    cur.execute("""
        CREATE TABLE IF NOT EXISTS withdrawals (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id     INTEGER,
            amount      INTEGER,
            method      TEXT,
            address     TEXT,
            status      TEXT DEFAULT 'pending',
            requested_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Scheduled posts
    cur.execute("""
        CREATE TABLE IF NOT EXISTS scheduled_posts (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id     INTEGER,
            channel     TEXT,
            content     TEXT,
            media_id    TEXT,
            post_at     TEXT,
            posted      INTEGER DEFAULT 0
        )
    """)

    # Quiz scores
    cur.execute("""
        CREATE TABLE IF NOT EXISTS quiz_scores (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id     INTEGER,
            score       INTEGER,
            total       INTEGER,
            played_at   TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    conn.commit()
    conn.close()


# ─── User helpers ─────────────────────────────────────────────────────────────

def upsert_user(user_id: int, username: str, first_name: str, referrer_id: int = None):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT user_id FROM users WHERE user_id=?", (user_id,))
    row = cur.fetchone()
    if not row:
        cur.execute(
            "INSERT INTO users (user_id, username, first_name, referrer_id) VALUES (?,?,?,?)",
            (user_id, username, first_name, referrer_id)
        )
        # Award referral bonus
        if referrer_id:
            cur.execute(
                "UPDATE users SET coins = coins + ? WHERE user_id = ?",
                (10, referrer_id)
            )
    else:
        cur.execute(
            "UPDATE users SET username=?, first_name=? WHERE user_id=?",
            (username, first_name, user_id)
        )
    conn.commit()
    conn.close()


def get_user(user_id: int):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM users WHERE user_id=?", (user_id,))
    row = cur.fetchone()
    conn.close()
    return dict(row) if row else None


def add_coins(user_id: int, amount: int):
    conn = get_conn()
    conn.execute(
        "UPDATE users SET coins = coins + ? WHERE user_id = ?", (amount, user_id)
    )
    conn.commit()
    conn.close()


def deduct_coins(user_id: int, amount: int) -> bool:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT coins FROM users WHERE user_id=?", (user_id,))
    row = cur.fetchone()
    if not row or row["coins"] < amount:
        conn.close()
        return False
    conn.execute(
        "UPDATE users SET coins = coins - ? WHERE user_id = ?", (amount, user_id)
    )
    conn.commit()
    conn.close()
    return True


def get_total_users() -> int:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) as cnt FROM users")
    cnt = cur.fetchone()["cnt"]
    conn.close()
    return cnt


# ─── File cloud helpers ───────────────────────────────────────────────────────

def save_file(user_id, file_id, file_name, file_type, message_id):
    conn = get_conn()
    conn.execute(
        "INSERT INTO files (user_id, file_id, file_name, file_type, message_id) VALUES (?,?,?,?,?)",
        (user_id, file_id, file_name, file_type, message_id)
    )
    conn.commit()
    conn.close()


def get_user_files(user_id):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        "SELECT * FROM files WHERE user_id=? ORDER BY uploaded_at DESC LIMIT 20",
        (user_id,)
    )
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows


# ─── Notes helpers ────────────────────────────────────────────────────────────

def save_note(user_id, title, content):
    conn = get_conn()
    conn.execute(
        "INSERT INTO notes (user_id, title, content) VALUES (?,?,?)",
        (user_id, title, content)
    )
    conn.commit()
    conn.close()


def get_notes(user_id):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        "SELECT * FROM notes WHERE user_id=? ORDER BY created_at DESC LIMIT 20",
        (user_id,)
    )
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows


def delete_note(note_id, user_id):
    conn = get_conn()
    conn.execute(
        "DELETE FROM notes WHERE id=? AND user_id=?", (note_id, user_id)
    )
    conn.commit()
    conn.close()


# ─── Task helpers ─────────────────────────────────────────────────────────────

def has_completed_task(user_id, task_type):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        "SELECT id FROM tasks WHERE user_id=? AND task_type=? AND completed=1",
        (user_id, task_type)
    )
    row = cur.fetchone()
    conn.close()
    return row is not None


def complete_task(user_id, task_type):
    conn = get_conn()
    conn.execute(
        "INSERT INTO tasks (user_id, task_type, completed, completed_at) VALUES (?,?,1,CURRENT_TIMESTAMP)",
        (user_id, task_type)
    )
    conn.commit()
    conn.close()


# ─── Withdrawal helpers ───────────────────────────────────────────────────────

def create_withdrawal(user_id, amount, method, address):
    conn = get_conn()
    conn.execute(
        "INSERT INTO withdrawals (user_id, amount, method, address) VALUES (?,?,?,?)",
        (user_id, amount, method, address)
    )
    conn.commit()
    conn.close()


def get_withdrawals(user_id):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        "SELECT * FROM withdrawals WHERE user_id=? ORDER BY requested_at DESC LIMIT 10",
        (user_id,)
    )
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows


# ─── Quiz helpers ─────────────────────────────────────────────────────────────

def save_quiz_score(user_id, score, total):
    conn = get_conn()
    conn.execute(
        "INSERT INTO quiz_scores (user_id, score, total) VALUES (?,?,?)",
        (user_id, score, total)
    )
    conn.commit()
    conn.close()


def get_quiz_history(user_id):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        "SELECT * FROM quiz_scores WHERE user_id=? ORDER BY played_at DESC LIMIT 5",
        (user_id,)
    )
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows


# ─── Scheduled posts ─────────────────────────────────────────────────────────

def save_scheduled_post(user_id, channel, content, post_at, media_id=None):
    conn = get_conn()
    conn.execute(
        "INSERT INTO scheduled_posts (user_id, channel, content, post_at, media_id) VALUES (?,?,?,?,?)",
        (user_id, channel, content, post_at, media_id)
    )
    conn.commit()
    conn.close()


def get_pending_posts():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        "SELECT * FROM scheduled_posts WHERE posted=0 AND post_at <= datetime('now')"
    )
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows


def mark_post_sent(post_id):
    conn = get_conn()
    conn.execute("UPDATE scheduled_posts SET posted=1 WHERE id=?", (post_id,))
    conn.commit()
    conn.close()
