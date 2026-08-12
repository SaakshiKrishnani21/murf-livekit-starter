"""
Human escalation for Saathi — Day 7.

When the agent hits a situation it should not try to solve alone,
it collects a short, privacy-safe summary, asks the caller for
permission, and — if the caller agrees — creates an escalation
record that a human can act on.

Storage: local SQLite (data/escalations.db) so there is always a
durable, queryable record — this is also what the dashboard reads.

Notification: an optional webhook (Slack or Discord "Incoming
Webhook" URL) set via ESCALATION_WEBHOOK_URL. If it is not set, or
the request fails, the escalation is still saved locally and the
caller still gets a reference ID — we never lose the request just
because the notification failed to send.
"""

import logging
import os
import uuid
from datetime import datetime, timezone
from typing import Literal

import httpx

from livekit.agents import RunContext, function_tool

from escalation_store import save_record

logger = logging.getLogger("escalation")

WEBHOOK_URL = os.environ.get("ESCALATION_WEBHOOK_URL", "").strip()

# ================================================================
# The two situations Saathi is allowed to escalate for.
# Keep this list short and explicit — the agent should not invent
# new reasons to hand a caller off to a human.
# ================================================================

ReasonCategory = Literal[
    "learner_distress",
    "needs_human_teacher",
]

Urgency = Literal["low", "medium", "high"]

REASON_LABELS = {
    "learner_distress": (
        "Learner appears upset, overwhelmed, or mentioned a "
        "safety/wellbeing concern"
    ),
    "needs_human_teacher": (
        "Learner explicitly asked for a real teacher, or has a "
        "need Saathi cannot responsibly handle itself"
    ),
}


# ================================================================
# NOTIFICATION (Slack or Discord incoming webhook)
# ================================================================

async def _notify_webhook(record: dict) -> bool:
    """Best-effort push to Slack/Discord. Never raises."""

    if not WEBHOOK_URL:
        logger.info(
            "No ESCALATION_WEBHOOK_URL configured — "
            "escalation saved locally only."
        )
        return False

    message_lines = [
        f"🚩 New escalation — {record['reference_id']}",
        f"Reason: {REASON_LABELS.get(record['reason_category'], record['reason_category'])}",
        f"Urgency: {record['urgency']}",
        f"Caller: {record['caller_name']}",
        f"Language: {record['caller_language']}",
        f"Preferred follow-up: {record['preferred_contact']}",
        f"What happened: {record['what_happened']}",
        f"What Saathi already checked: {record['what_agent_checked']}",
    ]
    text = "\n".join(message_lines)

    if "discord.com" in WEBHOOK_URL:
        payload = {"content": text}
    else:
        # Slack-compatible incoming webhook format.
        payload = {"text": text}

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.post(WEBHOOK_URL, json=payload)
            response.raise_for_status()
        return True
    except Exception:
        logger.exception(
            "Failed to deliver escalation webhook for %s",
            record["reference_id"],
        )
        return False


# ================================================================
# TOOL
# ================================================================

@function_tool()
async def create_escalation(
    context: RunContext,
    consent_given: bool,
    reason_category: ReasonCategory,
    urgency: Urgency,
    what_happened: str,
    what_agent_checked: str,
    caller_name: str = "Not provided",
    caller_language: str = "English",
    preferred_contact: str = "Call back on this number",
) -> str:
    """
    Create a human escalation request.

    ONLY call this after you have:
    1. Told the caller in plain language what you want to send to a
       human (who needs help, what happened, what you already
       checked, urgency, their language, and how they want to be
       followed up with).
    2. Received clear verbal permission.

    If the caller has not yet agreed, do NOT call this tool. Ask
    first, then call it only once they say yes, passing
    consent_given=True.

    Args:
        consent_given: True only if the caller clearly agreed to
            send this summary to a human. If False, the tool will
            refuse and no record is created.
        reason_category: Either "learner_distress" (the learner
            seems upset, overwhelmed, or mentioned a safety or
            wellbeing concern) or "needs_human_teacher" (the
            learner explicitly wants a real teacher, or has a need
            Saathi should not try to handle itself).
        urgency: "low", "medium", or "high" based on how quickly a
            human should look at this.
        what_happened: 1-3 short, factual sentences describing the
            situation. Do not include passwords, OTPs, PINs,
            account numbers, or other private information. Do not
            paste the full transcript.
        what_agent_checked: What Saathi already tried or considered
            before deciding to escalate (e.g. "offered to slow
            down and simplify, learner still upset").
        caller_name: The learner's name if known, else leave the
            default.
        caller_language: The language the conversation has been
            happening in.
        preferred_contact: How the learner wants to be followed up
            with (e.g. "call back", "message the parent", "next
            scheduled session").
    """

    if not consent_given:
        logger.info("Escalation blocked — caller did not consent.")
        return (
            "Escalation not created because the caller has not "
            "given permission yet. Ask for clear permission before "
            "calling this tool again."
        )

    reference_id = "HLP-" + uuid.uuid4().hex[:8].upper()

    room_name = ""
    try:
        room_name = context.session.room.name  # type: ignore[attr-defined]
    except Exception:
        room_name = ""

    record = {
        "reference_id": reference_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "status": "open",
        "caller_name": caller_name,
        "reason_category": reason_category,
        "urgency": urgency,
        "what_happened": what_happened,
        "what_agent_checked": what_agent_checked,
        "caller_language": caller_language,
        "preferred_contact": preferred_contact,
        "room_name": room_name,
    }

    save_record(record)
    delivered = await _notify_webhook(record)

    logger.info(
        "Escalation created: id=%s reason=%s urgency=%s webhook_delivered=%s",
        reference_id,
        reason_category,
        urgency,
        delivered,
    )

    return (
        f"Escalation created. Reference ID: {reference_id}. "
        "Tell the caller this reference ID, that a human has been "
        "notified, and that you cannot promise an immediate reply "
        "unless you know that to be true."
    )