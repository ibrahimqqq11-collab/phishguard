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


def connect_extra():
    connection = sqlite3.connect(DB_FILE)
    connection.execute("""
        CREATE TABLE IF NOT EXISTS feedback (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT,
            text TEXT,
            score INTEGER,
            level TEXT,
            user_says TEXT
        )
    """)
    connection.execute("""
        CREATE TABLE IF NOT EXISTS evaluations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT,
            test_file TEXT,
            total INTEGER,
            correct INTEGER,
            caught INTEGER,
            scams INTEGER,
            false_alarms INTEGER,
            method TEXT
        )
    """)
    return connection


def save_feedback(text, result, user_says):
    final = result["final"]
    connection = connect_extra()
    connection.execute(
        "INSERT INTO feedback (created_at, text, score, level, user_says) VALUES (?, ?, ?, ?, ?)",
        (datetime.now().strftime("%Y-%m-%d %H:%M"), mask_sensitive(text), final["score"], final["level"], user_says),
    )
    connection.commit()
    connection.close()


def count_feedback():
    connection = connect_extra()
    row = connection.execute("SELECT COUNT(*) FROM feedback").fetchone()
    connection.close()
    return row[0]


def count_wrong():
    connection = connect_extra()
    row = connection.execute(
        "SELECT COUNT(*) FROM feedback WHERE (user_says = 'scam' AND level = 'Safe') "
        "OR (user_says = 'safe' AND level != 'Safe')").fetchone()
    connection.close()
    return row[0]


def save_evaluation(test_file, total, correct, caught, scams, false_alarms, method):
    connection = connect_extra()
    connection.execute(
        "INSERT INTO evaluations (created_at, test_file, total, correct, caught, scams, false_alarms, method) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (datetime.now().strftime("%Y-%m-%d %H:%M"), test_file, total, correct, caught, scams, false_alarms, method),
    )
    connection.commit()
    connection.close()


def load_evaluations():
    connection = connect_extra()
    rows = connection.execute(
        "SELECT created_at, test_file, total, correct, caught, scams, false_alarms, method "
        "FROM evaluations ORDER BY id DESC LIMIT 10"
    ).fetchall()
    connection.close()

    evaluations = []
    for row in rows:
        evaluations.append({"created_at": row[0], "test_file": row[1], "total": row[2], "correct": row[3],
                            "caught": row[4], "scams": row[5], "false_alarms": row[6], "method": row[7]})
    return evaluations
