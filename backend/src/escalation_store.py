"""
Storage layer for Day 7 escalations.

Deliberately has NO dependency on livekit.agents — it is imported
both by escalation.py (the agent-facing tool, which does need
livekit) and by escalation_dashboard.py (a standalone viewer that
should start instantly and never need the voice SDK at all).
"""

import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "escalations.db"


def init_db():
    """Create the escalations database and table if missing."""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS escalations (
                reference_id TEXT PRIMARY KEY,
                created_at TEXT,
                status TEXT,
                caller_name TEXT,
                reason_category TEXT,
                urgency TEXT,
                what_happened TEXT,
                what_agent_checked TEXT,
                caller_language TEXT,
                preferred_contact TEXT,
                room_name TEXT
            )
            """
        )
        conn.commit()


def save_record(record: dict) -> None:
    init_db()

    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            INSERT INTO escalations (
                reference_id, created_at, status, caller_name,
                reason_category, urgency, what_happened,
                what_agent_checked, caller_language,
                preferred_contact, room_name
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                record["reference_id"],
                record["created_at"],
                record["status"],
                record["caller_name"],
                record["reason_category"],
                record["urgency"],
                record["what_happened"],
                record["what_agent_checked"],
                record["caller_language"],
                record["preferred_contact"],
                record["room_name"],
            ),
        )
        conn.commit()


def list_escalations() -> list[dict]:
    init_db()

    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            "SELECT * FROM escalations ORDER BY created_at DESC"
        ).fetchall()

    return [dict(row) for row in rows]


def set_status(reference_id: str, status: str) -> None:
    init_db()

    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            "UPDATE escalations SET status = ? WHERE reference_id = ?",
            (status, reference_id),
        )
        conn.commit()