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
    """Return the next question ONLY from the local quiz library."""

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

        for quiz in questions:
            if quiz.get("question") != current_question:
                logger.info(
                    "Next quiz question: topic=%s, question_topic=%s",
                    requested_topic,
                    quiz.get("topic"),
                )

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

        matching_quiz = None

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
            userdata = context.session.userdata  # type: ignore[attr-defined]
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