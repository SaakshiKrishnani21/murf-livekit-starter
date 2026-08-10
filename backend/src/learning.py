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

    # Exact supported-topic check
    if requested_topic not in supported_topics:
        return []

    quizzes = library.get("quizzes", [])

    # If the requested topic is "computer science",
    # include all CS subtopics from the local library.
    if requested_topic == "computer science":
        return quizzes

    # Otherwise return only questions for the exact topic.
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
    """
    Start a quiz using ONLY the local learning library.

    Use this tool whenever the learner asks to:
    - practice a quiz
    - start a quiz
    - test their knowledge
    - answer questions
    - practice questions

    IMPORTANT:
    Never generate a quiz question yourself.

    The question MUST come from learning_data.json.

    If the requested topic is not supported by the local library,
    return the fallback message.

    If the requested topic is "computer science", questions from
    its available computer-science subtopics may be used.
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
    """
    Return the next question ONLY from the local quiz library.

    Never invent or generate a question.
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

        # First try to find a question different from
        # the currently active question.
        for quiz in questions:
            if quiz.get("question") != current_question:
                logger.info(
                    "Next quiz question: topic=%s, question_topic=%s",
                    requested_topic,
                    quiz.get("topic"),
                )

                return (
                    f"Next question: {quiz['question']}"
                )

        # If there is only one question, reuse it.
        return (
            f"Next question: {questions[0]['question']}"
        )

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
    """
    Check the learner's answer against the answer stored
    in the local learning library.

    Never invent the official answer.
    """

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

        # Give the stored answer back to the model.
        # The model can naturally explain it to the learner.
        return (
            f"Stored answer: {correct_answer}"
        )

    except Exception:
        logger.exception(
            "Quiz answer checking failed"
        )
        return FALLBACK