import asyncio
import os

from dotenv import load_dotenv
from livekit import api
from livekit.protocol.sip import ListSIPOutboundTrunkRequest

load_dotenv(".env.local", override=True)


async def main():
    print("======================================")
    print("LIVEKIT SIP TRUNK INSPECTOR")
    print("======================================")

    url = os.getenv("LIVEKIT_URL")
    key = os.getenv("LIVEKIT_API_KEY")
    secret = os.getenv("LIVEKIT_API_SECRET")

    print("LIVEKIT_URL:", url)
    print("API KEY:", "SET" if key else "MISSING")
    print("API SECRET:", "SET" if secret else "MISSING")
    print()

    if not url or not key or not secret:
        raise RuntimeError("LiveKit environment variables are missing")

    lk = api.LiveKitAPI(
        url=url,
        api_key=key,
        api_secret=secret,
    )

    try:
        request = ListSIPOutboundTrunkRequest()

        result = await lk.sip.list_outbound_trunk(request)

        print("OUTBOUND TRUNKS:", len(result.items))
        print()

        for trunk in result.items:
            print("--------------------------------------")
            print("ID:", trunk.sip_trunk_id)
            print("NAME:", trunk.name)
            print("ADDRESS:", trunk.address)
            print("TRANSPORT:", trunk.transport)
            print("NUMBERS:", list(trunk.numbers))
            print("AUTH USERNAME:", trunk.auth_username)

            print()
            print("FULL TRUNK OBJECT:")
            print(trunk)

            print("--------------------------------------")

    finally:
        await lk.aclose()


if __name__ == "__main__":
    asyncio.run(main())