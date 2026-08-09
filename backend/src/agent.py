
import logging

from dotenv import load_dotenv
from livekit import rtc
from livekit.agents import (
    Agent,
    AgentServer,
    AgentSession,
    JobContext,
    JobProcess,
    RunContext,
    cli,
    function_tool,
    tokenize,
    room_io,
)
from livekit.plugins import murf, silero, google, deepgram, noise_cancellation
from livekit.plugins.turn_detector.multilingual import MultilingualModel

from prompt import SYSTEM_PROMPT
from memory import lookup_user, save_user_memory


logger = logging.getLogger("agent")

load_dotenv(".env.local")


class Assistant(Agent):
    def __init__(self, user_id: str) -> None:
        self.user_id = user_id

        super().__init__(
            instructions=SYSTEM_PROMPT
            + f"""

MEMORY RULES

The current caller ID is:
{user_id}

You have two memory tools:

1. lookup_caller
2. save_caller_memory


RETURNING CALLERS

At the beginning of every conversation, use lookup_caller
to check whether this caller has spoken with Saathi before.

If the caller is found:

- Use their saved name naturally.
- Greet them warmly by name.
- Continue from their previous learning progress.
- Refer naturally to their saved learning information.
- Never invent information that is not returned by the memory tool.

For example:

"Welcome back, Sakshi! Last time we were working on Python loops.
How has your practice been going?"


NEW CALLERS

If lookup_caller says that no memory exists:

- Treat the caller as a new learner.
- Ask their name naturally during the conversation.
- Learn useful educational information when appropriate.

Useful information includes:

- Current learning level
- Topics being studied
- Common mistakes
- Language preference


CONSENT BEFORE SAVING

You MUST ask the caller for explicit permission before saving
their information.

For example:

"Would you like me to remember these learning details for
our next conversation?"

Only call save_caller_memory AFTER the caller clearly agrees.

If the caller says:

- "Yes"
- "Sure"
- "Okay"
- "You can remember that"
- or another clear affirmative response

then call save_caller_memory.

If the caller says NO:

- Do NOT call save_caller_memory.
- Do not save their information.
- Continue the conversation normally.

If the caller's answer is unclear:

- Ask for clarification.

NEVER save caller information without explicit consent.

NEVER claim that information was saved unless the
save_caller_memory tool actually succeeds.


LANGUAGE

Always respond in the language used by the caller.

For Hindi:

- Use Devanagari script.
- Never write Hindi using Roman letters.

Example:

"नमस्ते, आपका स्वागत है।"

For other non-English languages, use their native script
whenever possible.


MEMORY PRIVACY

Only save information that is useful for the Learning &
Literacy track.

Do not save unnecessary personal information.

Do not save passwords, account numbers, identity numbers,
financial information, or other sensitive information.
"""
        )

    @function_tool
    async def lookup_caller(
        self,
        context: RunContext,
    ):
        """Look up the current caller's saved memory.

        Use this at the beginning of a conversation to determine
        whether the caller has spoken with Saathi before.
        """

        logger.info(
            f"Looking up memory for caller: {self.user_id}"
        )

        user = lookup_user(self.user_id)

        if user is None:
            logger.info(
                f"No saved memory found for caller: {self.user_id}"
            )

            return {
                "found": False,
                "message": (
                    "This is a new caller. "
                    "No saved memory exists."
                ),
            }

        logger.info(
            f"Saved memory found for caller: {self.user_id}"
        )

        return {
            "found": True,
            "user": user,
        }

    @function_tool
    async def save_caller_memory(
        self,
        context: RunContext,
        name: str,
        language_preference: str,
        current_level: str,
        topics_covered: str,
        mistakes_they_keep_making: str,
    ):
        """Save useful learning information about the caller.

        IMPORTANT:
        This function must only be called after the caller has
        explicitly given permission to remember their information.
        """

        logger.info(
            f"Saving memory for caller: {self.user_id}"
        )

        facts = {
            "current_level": current_level,
            "topics_covered": topics_covered,
            "mistakes_they_keep_making": mistakes_they_keep_making,
        }

        result = save_user_memory(
            user_id=self.user_id,
            name=name,
            language_preference=language_preference,
            facts=facts,
        )

        logger.info(
            f"Memory saved successfully for caller: {self.user_id}"
        )

        return result


server = AgentServer()


def prewarm(proc: JobProcess):
    proc.userdata["vad"] = silero.VAD.load()


server.setup_fnc = prewarm


@server.rtc_session(agent_name="my-agent")
async def my_agent(ctx: JobContext):

    ctx.log_context_fields = {
        "room": ctx.room.name,
    }

    # Connect to the LiveKit room.
    await ctx.connect()

    # Get the identity of the LiveKit participant.
    participants = list(ctx.room.remote_participants.values())

    if participants:
        livekit_identity = participants[0].identity

        # ---------------------------------------------------------
        # TEMPORARY DAY-4 MEMORY TESTING ID
        # ---------------------------------------------------------
        # Your existing database contains memory under:
        #
        # voice_assistant_user_512
        #
        # LiveKit currently generates a different identity on
        # every session, such as:
        #
        # voice_assistant_user_512
        # voice_assistant_user_1677
        #
        # Therefore, we use a stable ID for this Day-4 test.
        #
        # IMPORTANT:
        # This should NOT be used in production because every
        # caller would share the same memory.
        # ---------------------------------------------------------

        user_id = "voice_assistant_user_512"

        logger.info(
            f"LiveKit identity={livekit_identity} "
            f"-> memory user_id={user_id}"
        )

    else:
        user_id = "voice_assistant_user_512"

        logger.info(
            "No remote participant identity found. "
            f"Using memory user_id={user_id}"
        )

    # Check whether this caller already has saved memory.
    existing_user = lookup_user(user_id)

    if existing_user:
        logger.info(
            f"Returning caller detected: {user_id}"
        )
    else:
        logger.info(
            f"New caller detected: {user_id}"
        )

    session = AgentSession(

        # Speech-to-text
        stt=deepgram.STT(
            model="nova-3",
            language="multi",
        ),

        # Large language model
        llm=google.LLM(
            model="gemini-3.5-flash-lite",
        ),

        # Text-to-speech
        tts=murf.TTS(
            voice="Anusha",
            locale="en-IN",
            style="Conversation",
            tokenizer=tokenize.basic.SentenceTokenizer(
                min_sentence_len=2
            ),
            text_pacing=True,
        ),

        # Multilingual turn detection
        turn_detection=MultilingualModel(),

        # Voice activity detection
        vad=ctx.proc.userdata["vad"],

        # Generate responses before the end of the turn
        preemptive_generation=True,
    )

    # Create the assistant with the stable memory ID.
    assistant = Assistant(
        user_id=user_id
    )

    # Start the voice session.
    await session.start(
        agent=assistant,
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

    logger.info(
        f"Voice session started for caller: {user_id}"
    )


if __name__ == "__main__":
    cli.run_app(server)
