import asyncio
import app.main

async def main() -> None:
    await app.main.startup_event()
    print('startup-ok')

asyncio.run(main())
