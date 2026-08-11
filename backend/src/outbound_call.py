import asyncio
import os
import uuid

from dotenv import load_dotenv
from livekit import api
from livekit.protocol import sip

load_dotenv(".env.local", override=True)


TRUNK_ID = os.getenv("LIVEKIT_SIP_OUTBOUND_TRUNK_ID")

CALL_TO = os.getenv(
    "OUTBOUND_SIP_URI",
    "saakshi_k@sip.linphone.org",
)

AGENT_NAME = "my-agent"


async def make_outbound_call():

    if not TRUNK_ID:
        raise RuntimeError(
            "LIVEKIT_SIP_OUTBOUND_TRUNK_ID is missing from .env.local"
        )

    if not CALL_TO:
        raise RuntimeError(
            "OUTBOUND_SIP_URI is missing from .env.local"
        )

    room_name = f"saathi-practice-{uuid.uuid4().hex[:8]}"

    print()
    print("======================================")
    print("SAATHI OUTBOUND LINPHONE CALL")
    print("======================================")
    print(f"Trunk : {TRUNK_ID}")
    print(f"To    : {CALL_TO}")
    print(f"Room  : {room_name}")
    print(f"Agent : {AGENT_NAME}")
    print()
    print("Media encryption: ALLOW")
    print()

    lk = api.LiveKitAPI()

    try:

        # ==========================================================
        # 1. CREATE LIVEKIT ROOM
        # ==========================================================

        print("Creating LiveKit room...")

        await lk.room.create_room(
            api.CreateRoomRequest(
                name=room_name
            )
        )

        print("Room created.")
        print()

        # ==========================================================
        # 2. DISPATCH SAATHI AGENT INTO THE ROOM
        # ==========================================================

        print("Dispatching Saathi agent...")

        dispatch = await lk.agent_dispatch.create_dispatch(
            api.CreateAgentDispatchRequest(
                agent_name=AGENT_NAME,
                room=room_name,
                metadata="outbound-practice",
            )
        )

        print("Agent dispatched.")
        print(f"Dispatch: {dispatch}")
        print()

        # ==========================================================
        # 3. CREATE SIP PARTICIPANT
        # ==========================================================

        print("Sending SIP INVITE...")
        print()

        request = api.CreateSIPParticipantRequest(
            sip_trunk_id=TRUNK_ID,

            sip_call_to=CALL_TO,

            room_name=room_name,

            participant_identity="linphone-user",
            participant_name="Learner",

            wait_until_answered=True,

            play_ringtone=False,
            play_dialtone=False,

            # Your Linphone trunk is configured with
            # Media encryption = Enabled.
            #
            # ALLOW means LiveKit can negotiate SRTP
            # when supported by the SIP endpoint.
            media_encryption=(
                sip.SIPMediaEncryption.SIP_MEDIA_ENCRYPT_ALLOW
            ),
        )

        participant = await lk.sip.create_sip_participant(
            request
        )

        print()
        print("======================================")
        print("CALL CONNECTED")
        print("======================================")
        print()

        print("SIP Participant:")
        print(participant)

        print()
        print("Saathi should now be in the room.")
        print("Speak normally into Linphone.")

    except api.TwirpError as e:

        print()
        print("======================================")
        print("SIP CALL FAILED")
        print("======================================")

        print("Code:", e.code)
        print("Message:", e.message)

        if e.metadata:
            print("Metadata:", e.metadata)

    except Exception as e:

        print()
        print("======================================")
        print("CALL FAILED")
        print("======================================")

        print(type(e).__name__)
        print(e)

    finally:

        await lk.aclose()


if __name__ == "__main__":
    asyncio.run(make_outbound_call())