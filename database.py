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
            details TEXT
        )
    """)
    return connection


def save_analysis(text, sender, result):
    final = result["final"]
    connection = connect()
    connection.execute(
        "INSERT INTO analyses (created_at, text, sender, score, level, details) VALUES (?, ?, ?, ?, ?, ?)",
        (
            datetime.now().strftime("%Y-%m-%d %H:%M"),
            mask_sensitive(text),
            mask_sensitive(sender),
            final["score"],
            final["level"],
            json.dumps(final, ensure_ascii=False),
        ),
    )
    connection.commit()
    connection.close()


def load_history(limit=10):
    connection = connect()
    rows = connection.execute(
        "SELECT created_at, text, sender, score, level FROM analyses ORDER BY id DESC LIMIT ?", (limit,)
    ).fetchall()
    connection.close()

    history = []
    for row in rows:
        history.append({"created_at": row[0], "text": row[1], "sender": row[2], "score": row[3], "level": row[4]})
    return history


def clear_history():
    connection = connect()
    connection.execute("DELETE FROM analyses")
    connection.commit()
    connection.close()
