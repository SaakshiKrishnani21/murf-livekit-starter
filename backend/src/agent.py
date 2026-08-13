import logging
import uuid

from dotenv import load_dotenv
from livekit import rtc

from livekit.agents import (
    Agent,
    AgentServer,
    AgentSession,
    CloseEvent,
    CloseReason,
    JobContext,
    JobProcess,
    cli,
    room_io,
    tokenize,
)

from livekit.plugins import (
    deepgram,
    google,
    murf,
    noise_cancellation,
    silero,
)

from prompt import SYSTEM_PROMPT

from learning import (
    start_quiz,
    next_quiz_question,
    check_quiz_answer,
)

from escalation import create_escalation

from memory import lookup_caller, save_caller_memory

from calls_store import start_call, end_call


logger = logging.getLogger("agent")

load_dotenv(".env.local")


# ================================================================
# OUTBOUND PHONE INSTRUCTIONS
# ================================================================

OUTBOUND_INSTRUCTIONS = """
THIS IS AN OUTBOUND PHONE PRACTICE SESSION.

You are Saathi, a learning companion.

You are calling the learner for a scheduled
Computer Science learning practice session.

The learner did not initiate this call.

Your FIRST spoken response must clearly communicate:

1. Who you are.
2. Why you are calling.
3. How the learner can stop future calls.

Start naturally with:

"Hi, this is Saathi, your learning companion.
I'm calling for your scheduled computer science
practice session. If you'd rather not receive
these practice calls, just say stop and I won't
call again. Would you like to continue?"

Do not immediately ask a quiz question.

If the learner says they do not want the call,
says "stop", "don't call", "remove me", or
otherwise declines:

- Apologize briefly.
- Confirm that you will stop.
- Do not start a quiz.
- End the conversation politely.

If the learner agrees to continue:

- Ask which Computer Science topic they want to practice.
- Use start_quiz for the requested topic.
- Never invent a quiz question.
- Ask one question at a time.
- Use check_quiz_answer after the learner answers.
- Use next_quiz_question for another question.

Keep this phone session short, natural,
and educational.

Do not pressure the learner to continue.
"""


# ================================================================
# ASSISTANT
# ================================================================

class Assistant(Agent):

    def __init__(self, outbound: bool = False) -> None:

        instructions = SYSTEM_PROMPT

        if outbound:
            instructions += "\n\n" + OUTBOUND_INSTRUCTIONS

        super().__init__(
            instructions=instructions,
            tools=[
                start_quiz,
                next_quiz_question,
                check_quiz_answer,
                create_escalation,
                lookup_caller,
                save_caller_memory,
            ],
        )


# ================================================================
# SERVER
# ================================================================

server = AgentServer()


# ================================================================
# PREWARM
# ================================================================

def prewarm(proc: JobProcess):
    """
    Load Silero VAD once when the worker starts instead of loading
    it every time a new session is created.
    """
    proc.userdata["vad"] = silero.VAD.load()


server.setup_fnc = prewarm


# ================================================================
# AGENT SESSION
# ================================================================

@server.rtc_session(
    agent_name="my-agent"
)
async def my_agent(
    ctx: JobContext,
):

    ctx.log_context_fields = {
        "room": ctx.room.name,
    }

    # ------------------------------------------------------------
    # Detect outbound practice room
    # ------------------------------------------------------------

    is_outbound = ctx.room.name.startswith(
        "saathi-practice-"
    )

    logger.info(
        "Starting Saathi | room=%s | outbound=%s",
        ctx.room.name,
        is_outbound,
    )

    # ------------------------------------------------------------
    # DAY 8: CALL ANALYTICS — record that a call has started
    #
    # This row is what makes "Total calls" on the dashboard real.
    # It's written the moment the agent picks up the room, before
    # we know how the call will end. end_call() below fills in the
    # outcome once the call is over.
    # ------------------------------------------------------------

    call_id = uuid.uuid4().hex[:12]
    call_type = "sip" if is_outbound else "browser"

    try:
        start_call(
            call_id=call_id,
            room_name=ctx.room.name,
            call_type=call_type,
        )
    except Exception:
        logger.exception(
            "Failed to record call start for call_id=%s",
            call_id,
        )

    # ------------------------------------------------------------
    # CONNECT TO ROOM
    # ------------------------------------------------------------

    await ctx.connect()

    logger.info(
        "Saathi connected to room: %s",
        ctx.room.name,
    )

    # ------------------------------------------------------------
    # OUTBOUND CALL
    #
    # Wait for Linphone/SIP participant.
    # ------------------------------------------------------------

    if is_outbound:

        logger.info(
            "Waiting for SIP participant: linphone-user"
        )

        try:

            participant = await ctx.wait_for_participant(
                identity="linphone-user"
            )

            logger.info(
                "SIP participant joined: %s",
                participant.identity,
            )

        except Exception:

            logger.exception(
                "Failed while waiting for SIP participant"
            )

            try:
                end_call(
                    call_id=call_id,
                    status="failed",
                    outcome_reason="sip_connection_failed",
                )
            except Exception:
                logger.exception(
                    "Failed to record call outcome for call_id=%s",
                    call_id,
                )

            await ctx.shutdown()
            return

    # ============================================================
    # CREATE AGENT SESSION
    # ============================================================

    session = AgentSession(

        # --------------------------------------------------------
        # DAY 8: per-call state used to decide success/failure.
        # "exercise_completed" is flipped to True inside
        # learning.check_quiz_answer() once the learner finishes a
        # quiz question — that is this project's definition of a
        # successful call.
        # --------------------------------------------------------

        userdata={
            "exercise_completed": False,
            "topic": None,
        },

        # --------------------------------------------------------
        # STT
        # --------------------------------------------------------

        stt=deepgram.STT(
            model="nova-3",
            language="multi",
        ),

        # --------------------------------------------------------
        # LLM
        # --------------------------------------------------------

        llm=google.LLM(
            model="gemini-3.5-flash-lite",
        ),

        # --------------------------------------------------------
        # MURF TTS
        # --------------------------------------------------------

        tts=murf.TTS(
            voice="Anusha",
            locale="en-IN",
            style="Conversation",
            tokenizer=tokenize.basic.SentenceTokenizer(
                min_sentence_len=2,
            ),
            text_pacing=True,
        ),

        # --------------------------------------------------------
        # TURN DETECTION
        #
        # TEMPORARY DEBUGGING CHANGE:
        # Use Silero VAD only instead of MultilingualModel.
        #
        # The previous MultilingualModel was producing:
        # "Error predicting end of turn"
        # and TimeoutError in your logs.
        # --------------------------------------------------------

        turn_detection="vad",

        # --------------------------------------------------------
        # VAD
        # --------------------------------------------------------

        vad=ctx.proc.userdata["vad"],

        # --------------------------------------------------------
        # PREEMPTIVE GENERATION
        #
        # TEMPORARILY DISABLED while debugging the echo and
        # overlapping/early responses.
        # --------------------------------------------------------

        preemptive_generation=False,
    )

    # ============================================================
    # DAY 8: RECORD CALL OUTCOME ON CLOSE
    #
    # AgentSession emits "close" exactly once a call is genuinely
    # over (participant left, caller ended it, the job shut down,
    # or an error occurred) — the right moment to write the final
    # outcome.
    # ============================================================

    def _on_session_close(ev: CloseEvent) -> None:

        userdata = session.userdata or {}

        if userdata.get("exercise_completed"):
            status = "success"
            outcome_reason = "exercise_completed"

        elif ev.reason == CloseReason.ERROR:
            status = "failed"
            outcome_reason = "error"

        else:
            status = "failed"
            outcome_reason = "no_exercise_completed"

        try:
            end_call(
                call_id=call_id,
                status=status,
                outcome_reason=outcome_reason,
                topic=userdata.get("topic"),
            )
        except Exception:
            logger.exception(
                "Failed to record call outcome for call_id=%s",
                call_id,
            )

        logger.info(
            "Call ended | call_id=%s status=%s reason=%s close_reason=%s",
            call_id,
            status,
            outcome_reason,
            ev.reason,
        )

    session.on("close", _on_session_close)

    # ============================================================
    # START SESSION
    # ============================================================

    await session.start(
        agent=Assistant(
            outbound=is_outbound
        ),
        room=ctx.room,
        room_options=room_io.RoomOptions(

            audio_input=room_io.AudioInputOptions(

                noise_cancellation=lambda params: (

                    noise_cancellation.BVCTelephony()

                    if params.participant.kind
                    == rtc.ParticipantKind.PARTICIPANT_KIND_SIP

                    else noise_cancellation.BVC()
                ),
            ),
        ),
    )

    # ============================================================
    # OUTBOUND GREETING
    # ============================================================

    if is_outbound:

        logger.info(
            "SIP participant connected. Saathi is speaking."
        )

        await session.generate_reply(
            instructions="""
Begin the outbound call now.

Speak naturally and clearly.

Use the required outbound phone opening:

"Hi, this is Saathi, your learning companion.
I'm calling for your scheduled computer science
practice session. If you'd rather not receive
these practice calls, just say stop and I won't
call again. Would you like to continue?"

Do not ask a quiz question yet.
Wait for the learner's response.
"""
        )

    else:

        logger.info(
            "Browser session started."
        )


# ================================================================
# MAIN
# ================================================================

if __name__ == "__main__":
    cli.run_app(server)