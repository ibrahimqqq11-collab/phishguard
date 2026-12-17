import json
import sqlite3
from datetime import datetime

from tools import mask_sensitive

DB_FILE = "phishguard.db"


def connect():
    connection = sqlite3.connect(DB_FILE)
    connection.execute("""
        CREATE TABLE IF NOT EXISTS analyses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT,
            text TEXT,
            sender TEXT,
            score INTEGER,
            level TEXT,
            details TEXT,
            session_id TEXT
        )
    """)
    columns = []
    for row in connection.execute("PRAGMA table_info(analyses)"):
        columns.append(row[1])
    if "session_id" not in columns:
        connection.execute("ALTER TABLE analyses ADD COLUMN session_id TEXT")
    return connection


def save_analysis(text, sender, result, session_id=""):
    final = result["final"]
    connection = connect()
    connection.execute(
        "INSERT INTO analyses (created_at, text, sender, score, level, details, session_id) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        (
            datetime.now().strftime("%Y-%m-%d %H:%M"),
            mask_sensitive(text),
            mask_sensitive(sender),
            final["score"],
            final["level"],
            json.dumps(final, ensure_ascii=False),
            session_id,
        ),
    )
    connection.commit()
    connection.close()


def load_history(limit=10, session_id=None):
    connection = connect()
    if session_id is None:
        rows = connection.execute(
            "SELECT created_at, text, sender, score, level FROM analyses ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
    else:
        rows = connection.execute(
            "SELECT created_at, text, sender, score, level FROM analyses WHERE session_id = ? "
            "ORDER BY id DESC LIMIT ?", (session_id, limit)
        ).fetchall()
    connection.close()

    history = []
    for row in rows:
        history.append({"created_at": row[0], "text": row[1], "sender": row[2], "score": row[3], "level": row[4]})
    return history


def count_by_level():
    connection = connect()
    rows = connection.execute("SELECT level, COUNT(*) FROM analyses GROUP BY level").fetchall()
    connection.close()

    counts = {"Safe": 0, "Suspicious": 0, "High Risk": 0}
    for row in rows:
        counts[row[0]] = row[1]
    return counts


def clear_history(session_id=None):
    connection = connect()
    if session_id is None:
        connection.execute("DELETE FROM analyses")
    else:
        connection.execute("DELETE FROM analyses WHERE session_id = ?", (session_id,))
    connection.commit()
    connection.close()
