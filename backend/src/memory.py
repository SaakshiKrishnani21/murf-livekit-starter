"""
Persistent caller memory for Saathi — Day 4.

Storage: local SQLite (data/memory.db).

Identity note: browser sessions from this starter's frontend get a
random LiveKit participant identity on every connect (see
frontend/app/api/token/route.ts), so that identity is NOT a stable
key across calls. Telephony (SIP) sessions, by contrast, have a
real, stable phone number as their identity. So:

- SIP/telephony sessions: agent.py passes the caller's phone number
  in as the user_id hint — stable across calls, no need to ask.
- Browser sessions: there is no stable ID to start from, so the
  agent asks the caller's name and uses a normalized version of it
  as the user_id. This is a reasonable stand-in for a demo without
  login, but two callers with the same name will collide — that's
  a known limitation, not a bug.
"""

import json
import logging
import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from livekit.agents import RunContext, function_tool

logger = logging.getLogger("memory")

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "memory.db"


# ================================================================
# DATABASE
# ================================================================

def init_db():
    """Create the memory database and users table."""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                user_id TEXT PRIMARY KEY,
                name TEXT,
                language_preference TEXT,
                facts TEXT,
                last_interaction TEXT
            )
            """
        )
        conn.commit()


def normalize_user_id(raw: str) -> str:
    """Turn a spoken name (or phone number) into a stable DB key."""
    raw = (raw or "").strip().lower()
    raw = re.sub(r"[^a-z0-9+]+", "_", raw)
    return raw.strip("_") or "unknown_caller"


def lookup_user(user_id: str):
    """Look up a caller's saved memory. Returns None if not found."""
    init_db()

    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row

        row = conn.execute(
            """
            SELECT user_id, name, language_preference, facts, last_interaction
            FROM users
            WHERE user_id = ?
            """,
            (user_id,),
        ).fetchone()

    if row is None:
        return None

    return {
        "user_id": row["user_id"],
        "name": row["name"],
        "language_preference": row["language_preference"],
        "facts": json.loads(row["facts"] or "{}"),
        "last_interaction": row["last_interaction"],
    }


def save_user_memory(
    user_id: str,
    name: str,
    language_preference: str,
    facts: dict,
):
    """Save or update a caller's memory."""
    init_db()

    now = datetime.now(timezone.utc).isoformat()

    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            INSERT INTO users (
                user_id, name, language_preference, facts, last_interaction
            )
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET
                name = excluded.name,
                language_preference = excluded.language_preference,
                facts = excluded.facts,
                last_interaction = excluded.last_interaction
            """,
            (
                user_id,
                name,
                language_preference,
                json.dumps(facts, ensure_ascii=False),
                now,
            ),
        )
        conn.commit()

    return {
        "success": True,
        "message": "Caller memory saved successfully.",
        "last_interaction": now,
    }


# ================================================================
# TOOLS
# ================================================================

@function_tool()
async def lookup_caller(
    context: RunContext,
    user_id: str,
) -> str:
    """
    Look up whether this caller has spoken with Saathi before.

    Call this once, early in the conversation, as soon as you have
    a user_id to check (either the phone-number hint given to you
    at the start of the session, or a name the caller just told
    you).

    Args:
        user_id: The caller's phone number (for phone sessions) or
            their spoken name (for browser sessions), exactly as
            given to you.
    """
    try:
        key = normalize_user_id(user_id)
        user = lookup_user(key)

        if user is None:
            logger.info("No saved memory for caller_key=%s", key)
            return (
                "No saved memory found. This is a new caller — "
                "introduce yourself normally and, if useful, ask "
                "their name."
            )

        facts_str = ", ".join(
            f"{k}: {v}" for k, v in user["facts"].items() if v
        )

        logger.info("Found saved memory for caller_key=%s", key)

        return (
            f"Returning caller found. Name: {user['name']}. "
            f"Language preference: {user['language_preference']}. "
            f"Saved facts: {facts_str or 'none yet'}. "
            f"Last interaction: {user['last_interaction']}. "
            "Greet them by name and continue naturally from this "
            "context — do not invent details beyond what is listed "
            "here."
        )

    except Exception:
        logger.exception("Memory lookup failed for user_id=%s", user_id)
        return (
            "Memory lookup is temporarily unavailable. Treat this "
            "as a new caller for now."
        )


@function_tool()
async def save_caller_memory(
    context: RunContext,
    user_id: str,
    name: str,
    language_preference: str,
    current_level: str = "",
    topics_covered: str = "",
    mistakes_they_keep_making: str = "",
) -> str:
    """
    Save useful learning information about the caller.

    ONLY call this AFTER the caller has clearly agreed to let you
    remember this information. If they have not agreed, or said
    no, do not call this tool.

    Args:
        user_id: The same phone number or normalized name used
            with lookup_caller for this caller.
        name: The caller's name.
        language_preference: The language they prefer to speak.
        current_level: Their current learning level, if known.
        topics_covered: Topics they've practiced, comma-separated.
        mistakes_they_keep_making: Recurring mistakes worth
            remembering, if any.
    """
    try:
        key = normalize_user_id(user_id)

        facts = {
            "current_level": current_level,
            "topics_covered": topics_covered,
            "mistakes_they_keep_making": mistakes_they_keep_making,
        }

        save_user_memory(
            user_id=key,
            name=name,
            language_preference=language_preference,
            facts=facts,
        )

        logger.info("Saved memory for caller_key=%s", key)

        return (
            "Saved. You can tell the caller you'll remember this "
            "for next time."
        )

    except Exception:
        logger.exception("Memory save failed for user_id=%s", user_id)
        return (
            "Saving failed due to a technical issue. Tell the "
            "caller you weren't able to save that this time, "
            "without making up a reason."
        )