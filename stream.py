import asyncio, json, time
import core
from fastapi.responses import StreamingResponse
from agent import converse


def stream(app, u, auth, text, review=None):
    async def events():
        q = asyncio.Queue()

        async def produce():
            result = await converse(app, u, auth, text, q, review)
            # The provider returns a plan. Only render validated controller text.
            for start in range(0, len(result["message"]), 32):
                part = result["message"][start : start + 32]
                await q.put(dict(delta=part, source="controller"))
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


def read_statuses(user):
    # Never retain a connection or a user lock across a yield.
    orders = core.O
    query = (
        core.s.select(orders.c.id, orders.c.created, orders.c.cancelled)
        .where(orders.c.uid == user)
        .order_by(orders.c.created.desc())
        .limit(50)
    )
    with core.db.connect() as conn:
        return {row.id: core.status(row) for row in conn.execute(query)}


def order_events(user, expires):
    async def events():
        previous = None
        deadline = time.monotonic() + 48
        while time.time() < expires and time.monotonic() < deadline:
            states = await asyncio.to_thread(read_statuses, user)
            if time.time() >= expires:
                return
            terminal = all(v in ("CANCELLED", "DELIVERED") for v in states.values())
            if states != previous or terminal:
                yield (
                    "data: "
                    + json.dumps(dict(states=states, terminal=terminal))
                    + "\n\n"
                )
                previous = states
            else:
                yield ": heartbeat\n\n"
            if terminal:
                return
            await asyncio.sleep(4)

    return StreamingResponse(
        events(),
        media_type="text/event-stream",
        headers={"X-Accel-Buffering": "no", "Cache-Control": "no-store"},
    )
