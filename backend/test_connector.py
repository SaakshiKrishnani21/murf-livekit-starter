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

    request = api.ConnectTwilioCallRequest()

    print("LiveKit API: OK")
    print("Connector:", hasattr(lkapi, "connector"))

    print("\nConnectTwilioCallRequest fields:")

    for field in request.DESCRIPTOR.fields:
        print(
            f"- {field.name} | "
            f"type={field.type} | "
            f"message={field.message_type.full_name if field.message_type else None}"
        )

    print("\nAll available request attributes:")
    print([x for x in dir(request) if not x.startswith("_")])

    await lkapi.aclose()


asyncio.run(main())