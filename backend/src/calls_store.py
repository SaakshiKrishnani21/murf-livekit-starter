"""
Storage layer for Day 8 call analytics.

Deliberately has NO dependency on livekit.agents — it is imported
both by agent.py (which records the outcome of every call as it
happens) and by calls_dashboard.py (a standalone viewer that should
start instantly and never need the voice SDK at all).

Privacy note (Step 6): this table intentionally stores almost
nothing about the caller. No name, no phone number, no transcript.
Just enough to answer "how many calls happened, how many reached
the success condition, and roughly why" — a topic name and a short
outcome_reason code, both non-identifying.
"""

import sqlite3
from datetime import datetime, timezone
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "calls.db"


def init_db():
    """Create the calls database and table if missing."""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS calls (
                call_id TEXT PRIMARY KEY,
                room_name TEXT,
                call_type TEXT,
                started_at TEXT,
                ended_at TEXT,
                status TEXT,
                outcome_reason TEXT,
                topic TEXT
            )
            """
        )
        conn.commit()


def start_call(call_id: str, room_name: str, call_type: str) -> None:
    """Record that a call has started. status starts as 'in_progress'."""
    init_db()

    now = datetime.now(timezone.utc).isoformat()

    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            INSERT INTO calls (
                call_id, room_name, call_type,
                started_at, ended_at, status, outcome_reason, topic
            )
            VALUES (?, ?, ?, ?, NULL, 'in_progress', NULL, NULL)
            """,
            (call_id, room_name, call_type, now),
        )
        conn.commit()


def end_call(
    call_id: str,
    status: str,
    outcome_reason: str,
    topic: str | None = None,
) -> None:
    """Record the outcome of a call. status must be 'success' or 'failed'."""
    init_db()

    now = datetime.now(timezone.utc).isoformat()

    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            UPDATE calls
            SET ended_at = ?, status = ?, outcome_reason = ?, topic = ?
            WHERE call_id = ?
            """,
            (now, status, outcome_reason, topic, call_id),
        )
        conn.commit()


def list_calls(limit: int = 200) -> list[dict]:
    """Most recent calls first. Used by the dashboard's recent-calls table."""
    init_db()

    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            "SELECT * FROM calls ORDER BY started_at DESC LIMIT ?",
            (limit,),
        ).fetchall()

    return [dict(row) for row in rows]


def summary() -> dict:
    """The three headline numbers for the dashboard.

    Only calls that have actually ended count toward Total /
    Successful / Failed — a call still in progress hasn't reached an
    outcome yet, so it isn't counted as either a success or a
    failure until it does.
    """
    init_db()

    with sqlite3.connect(DB_PATH) as conn:
        succeeded = conn.execute(
            "SELECT COUNT(*) FROM calls WHERE status = 'success'"
        ).fetchone()[0]

        failed = conn.execute(
            "SELECT COUNT(*) FROM calls WHERE status = 'failed'"
        ).fetchone()[0]

        in_progress = conn.execute(
            "SELECT COUNT(*) FROM calls WHERE status = 'in_progress'"
        ).fetchone()[0]

    return {
        "total_calls": succeeded + failed,
        "successful_calls": succeeded,
        "failed_calls": failed,
        "in_progress_calls": in_progress,
    }