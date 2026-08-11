import asyncio
import os

from dotenv import load_dotenv
from livekit import api


async def main():
    load_dotenv(".env.local")

    lkapi = api.LiveKitAPI(
        url=os.getenv("LIVEKIT_URL"),
        api_key=os.getenv("LIVEKIT_API_KEY"),
        api_secret=os.getenv("LIVEKIT_API_SECRET"),
    )

    print("LiveKit API: OK")
    print("Connector:", hasattr(lkapi, "connector"))

    await lkapi.aclose()


asyncio.run(main())