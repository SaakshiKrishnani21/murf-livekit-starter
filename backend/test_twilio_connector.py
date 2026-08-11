import asyncio
import os

from dotenv import load_dotenv
from livekit import api

load_dotenv(".env.local")


async def main():
    lkapi = api.LiveKitAPI(
        url=os.getenv("LIVEKIT_URL"),
        api_key=os.getenv("LIVEKIT_API_KEY"),
        api_secret=os.getenv("LIVEKIT_API_SECRET"),
    )

    request = api.ConnectTwilioCallRequest(
        twilio_call_direction=api.SIPCallDirection.SCD_OUTBOUND,
        room_name="saathi-phone-test",
        participant_identity="phone-test-user",
        participant_name="Phone Test",
        destination_country="IN",
    )

    print("Calling LiveKit Twilio Connector...")

    try:
        response = await lkapi.connector.connect_twilio_call(request)

        print("SUCCESS")
        print("Connect URL:", response.connect_url)

    except Exception as e:
        print("FAILED")
        print(type(e).__name__)
        print(e)

    finally:
        await lkapi.aclose()


asyncio.run(main())