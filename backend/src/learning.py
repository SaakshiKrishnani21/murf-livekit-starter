import json
import logging
from pathlib import Path

from livekit.agents import RunContext, function_tool

logger = logging.getLogger("learning")

DATA_FILE = Path(__file__).with_name("learning_data.json")

FALLBACK = "Sorry, I don't currently have this topic in my library."


def load_library():
    """Load the local quiz library."""
    with DATA_FILE.open("r", encoding="utf-8") as file:
        return json.load(file)


def normalize_topic(topic: str) -> str:
    """Normalize topic text for matching."""
    return " ".join(topic.strip().lower().split())


def get_matching_questions(library: dict, requested_topic: str):
    """
    Find questions belonging to the requested topic.

    A broad topic such as 'computer science' includes all
    computer-science subtopics present in the library.
    """

    requested_topic = normalize_topic(requested_topic)

    supported_topics = [
        normalize_topic(topic)
        for topic in library.get("supported_topics", [])
    ]

    if requested_topic not in supported_topics:
        return []

    quizzes = library.get("quizzes", [])

    if requested_topic == "computer science":
        return quizzes

    return [
        quiz
        for quiz in quizzes
        if normalize_topic(quiz.get("topic", "")) == requested_topic
    ]


# ================================================================
# QUIZ PROGRESS STATE
#
# Bugfix: the previous implementation tracked progress only by
# comparing against the single most recently asked question's text
# (an LLM-supplied argument). That meant it could only ever
# distinguish two questions apart and would oscillate between them
# forever instead of working through the full library — e.g. a
# "data structures" quiz with 3 questions would loop between
# question 1 and question 2 and never reach question 3.
#
# Progress is now tracked as a list of already-asked question IDs
# in per-call session state (context.session.userdata), which is
# authoritative regardless of exactly what text the LLM echoes back.
# ================================================================

def _get_quiz_state(userdata, requested_topic: str):
    """Get (or reset) the quiz progress state for the requested topic."""

    if not isinstance(userdata, dict):
        return None

    state = userdata.get("quiz_state")

    if not state or state.get("topic") != requested_topic:
        state = {"topic": requested_topic, "asked_ids": [], "active_id": None}
        userdata["quiz_state"] = state

    return state


@function_tool()
async def start_quiz(
    context: RunContext,
    topic: str,
) -> str:
    """Start a quiz using ONLY the local learning library."""

    try:
        library = load_library()

        requested_topic = normalize_topic(topic)

        if not requested_topic:
            return FALLBACK

        questions = get_matching_questions(
            library,
            requested_topic,
        )

        if not questions:
            logger.info(
                "Unsupported or empty quiz topic: %s",
                topic,
            )
            return FALLBACK

        quiz = questions[0]

        try:
            userdata = context.session.userdata  # type: ignore[attr-defined]
            # Always start fresh progress for a new start_quiz call.
            if isinstance(userdata, dict):
                userdata["quiz_state"] = {
                    "topic": requested_topic,
                    "asked_ids": [quiz["id"]],
                    "active_id": quiz["id"],
                }
        except Exception:
            pass

        logger.info(
            "Starting quiz: requested_topic=%s, question_topic=%s",
            requested_topic,
            quiz.get("topic"),
        )

        return (
            f"Quiz topic: {requested_topic}. "
            f"Question: {quiz['question']}"
        )

    except Exception:
        logger.exception("Quiz library error")
        return FALLBACK


@function_tool()
async def next_quiz_question(
    context: RunContext,
    topic: str,
    current_question: str = "",
) -> str:
    """
    Return the next, not-yet-asked question from the local quiz
    library for the given topic. Cycles back to the beginning only
    once every question in the topic has been asked.
    """

    try:
        library = load_library()

        requested_topic = normalize_topic(topic)

        if not requested_topic:
            return FALLBACK

        questions = get_matching_questions(
            library,
            requested_topic,
        )

        if not questions:
            return FALLBACK

        try:
            userdata = context.session.userdata  # type: ignore[attr-defined]
        except Exception:
            userdata = None

        state = _get_quiz_state(userdata, requested_topic)

        if state is not None:
            asked_ids = state.get("asked_ids", [])
            remaining = [q for q in questions if q.get("id") not in asked_ids]

            if not remaining:
                # Every question in this topic has been asked —
                # cycle back to the start rather than repeating the
                # same one or two questions forever.
                asked_ids = []
                remaining = questions

            quiz = remaining[0]
            asked_ids.append(quiz.get("id"))
            state["asked_ids"] = asked_ids
            state["active_id"] = quiz.get("id")

            logger.info(
                "Next quiz question: topic=%s, question_id=%s, asked_so_far=%d/%d",
                requested_topic,
                quiz.get("id"),
                len(asked_ids),
                len(questions),
            )

            return f"Next question: {quiz['question']}"

        # Fallback if session state is unavailable for any reason:
        # old text-comparison behavior, better than nothing.
        for quiz in questions:
            if quiz.get("question") != current_question:
                return f"Next question: {quiz['question']}"

        return f"Next question: {questions[0]['question']}"

    except Exception:
        logger.exception(
            "Next quiz question lookup failed"
        )
        return FALLBACK


@function_tool()
async def check_quiz_answer(
    context: RunContext,
    topic: str,
    question: str,
    user_answer: str,
) -> str:
    """Check the learner's answer against the local learning library."""

    try:
        library = load_library()

        requested_topic = normalize_topic(topic)

        questions = get_matching_questions(
            library,
            requested_topic,
        )

        if not questions:
            return FALLBACK

        try:
            userdata = context.session.userdata  # type: ignore[attr-defined]
        except Exception:
            userdata = None

        matching_quiz = None

        # Prefer the actively-tracked question from session state —
        # authoritative and immune to the LLM mis-transcribing or
        # paraphrasing the question text back to us.
        state = userdata.get("quiz_state") if isinstance(userdata, dict) else None

        if state and state.get("topic") == requested_topic and state.get("active_id"):
            for quiz in questions:
                if quiz.get("id") == state["active_id"]:
                    matching_quiz = quiz
                    break

        # Fallback: match by question text (old behavior).
        if matching_quiz is None:
            for quiz in questions:
                if normalize_topic(
                    quiz.get("question", "")
                ) == normalize_topic(question):
                    matching_quiz = quiz
                    break

        if matching_quiz is None:
            return FALLBACK

        correct_answer = matching_quiz.get("answer", "")

        # ------------------------------------------------------------
        # Day 8: mark this call as having reached the success
        # condition — the learner completed a quiz exercise (a
        # question was asked and their answer was checked). This
        # only touches in-memory per-call state (AgentSession
        # userdata), never the transcript or any personal info.
        # ------------------------------------------------------------
        try:
            if isinstance(userdata, dict):
                userdata["exercise_completed"] = True
                userdata["topic"] = requested_topic
        except Exception:
            pass

        return f"Stored answer: {correct_answer}"

    except Exception:
        logger.exception(
            "Quiz answer checking failed"
        )
        return FALLBACK