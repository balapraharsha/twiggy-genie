import asyncio, json
from fastapi.responses import StreamingResponse
from agent import converse


def stream(app, u, auth, text, review=None):
    async def events():
        q = asyncio.Queue()

        async def produce():
            result = await converse(app, u, auth, text, q, review)
            await q.put(dict(final=result))

        task = asyncio.create_task(produce())
        try:
            while True:
                value = await asyncio.wait_for(q.get(), 31)
                yield "data: " + json.dumps(value) + "\n\n"
                if "final" in value:
                    break
        finally:
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)

    return StreamingResponse(events(), media_type="text/event-stream")
