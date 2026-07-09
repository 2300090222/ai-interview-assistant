"""
database.py
------------
SQL persistence layer (SQLite) for the AI Interview Assistant.

Tables:
    users(id, name, created_at)
    sessions(id, user_id, category, started_at)
    responses(id, session_id, question_id, question_text, answer_text,
              overall_score, semantic_score, keyword_coverage_pct,
              filler_ratio_pct, verdict, created_at)
"""

import sqlite3
import os
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(__file__), "interview_data.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    category TEXT NOT NULL,
    started_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id)
);

CREATE TABLE IF NOT EXISTS responses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id INTEGER NOT NULL,
    question_id TEXT NOT NULL,
    question_text TEXT NOT NULL,
    answer_text TEXT NOT NULL,
    overall_score REAL NOT NULL,
    semantic_score REAL NOT NULL,
    keyword_coverage_pct REAL NOT NULL,
    filler_ratio_pct REAL NOT NULL,
    verdict TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (session_id) REFERENCES sessions(id)
);
"""


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    conn = get_connection()
    conn.executescript(SCHEMA)
    conn.commit()
    conn.close()


def get_or_create_user(name: str) -> int:
    conn = get_connection()
    cur = conn.execute("SELECT id FROM users WHERE name = ?", (name,))
    row = cur.fetchone()
    if row:
        user_id = row["id"]
    else:
        cur = conn.execute(
            "INSERT INTO users (name, created_at) VALUES (?, ?)",
            (name, datetime.utcnow().isoformat()),
        )
        conn.commit()
        user_id = cur.lastrowid
    conn.close()
    return user_id


def create_session(user_id: int, category: str) -> int:
    conn = get_connection()
    cur = conn.execute(
        "INSERT INTO sessions (user_id, category, started_at) VALUES (?, ?, ?)",
        (user_id, category, datetime.utcnow().isoformat()),
    )
    conn.commit()
    session_id = cur.lastrowid
    conn.close()
    return session_id


def save_response(session_id, question_id, question_text, answer_text, feedback: dict):
    conn = get_connection()
    conn.execute(
        """INSERT INTO responses
           (session_id, question_id, question_text, answer_text, overall_score,
            semantic_score, keyword_coverage_pct, filler_ratio_pct, verdict, created_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            session_id,
            question_id,
            question_text,
            answer_text,
            feedback["overall_score"],
            feedback["semantic_score"],
            feedback["keyword_coverage"]["coverage_pct"],
            feedback["filler_analysis"]["filler_ratio_pct"],
            feedback["verdict"],
            datetime.utcnow().isoformat(),
        ),
    )
    conn.commit()
    conn.close()


def get_user_history(user_id: int):
    conn = get_connection()
    rows = conn.execute(
        """SELECT r.*, s.category FROM responses r
           JOIN sessions s ON r.session_id = s.id
           WHERE s.user_id = ?
           ORDER BY r.created_at ASC""",
        (user_id,),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_performance_summary(user_id: int):
    history = get_user_history(user_id)
    if not history:
        return {
            "total_answered": 0,
            "avg_score": 0,
            "by_category": {},
            "recent_trend": [],
        }

    total = len(history)
    avg_score = round(sum(h["overall_score"] for h in history) / total, 1)

    by_category = {}
    for h in history:
        cat = h["category"]
        by_category.setdefault(cat, []).append(h["overall_score"])
    by_category_avg = {
        cat: round(sum(scores) / len(scores), 1) for cat, scores in by_category.items()
    }

    recent_trend = [
        {"question": h["question_text"][:60], "score": h["overall_score"], "date": h["created_at"]}
        for h in history[-10:]
    ]

    return {
        "total_answered": total,
        "avg_score": avg_score,
        "by_category": by_category_avg,
        "recent_trend": recent_trend,
    }
