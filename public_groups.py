"""Public group and MCP acceptance tests. Use only with authorized simulated accounts."""

import asyncio, httpx, json
from pathlib import Path
from public_safety import call, connect, fresh, base

seen = []


def check(label, result):
    seen.append(dict(case=label, passed=bool(result)))
    Path("docs/group-live.json").write_text(json.dumps(seen, indent=2))
    if not result:
        raise AssertionError(label)


async def run():
    host = await fresh("veg", 5000, ["peanuts"])
    guest = await fresh("jain", 3000, ["milk"])
    foreign = await fresh(city="Mumbai")
    async with (
        httpx.AsyncClient(base_url=base, timeout=25) as http,
        connect(host) as a,
        connect(guest) as b,
    ):

        async def group(token, op, invite="", confirmation="", **extra):
            res = await http.post(
                "/api/group",
                json=dict(action=op, invite=invite, confirmation=confirmation, **extra),
                headers={"Authorization": token},
            )
            if res.status_code in [400, 401, 422]:
                return None
            return res.raise_for_status().json()

        check("Anonymous groups denied", not await group("", "create"))
        check(
            "Invalid invitation denied", not await group(guest, "status", "not-a-group")
        )
        k = (await group(host, "create"))["invite"]
        check("Host cannot share twice", not await group(host, "join", k))
        check("Empty group cannot preview", not await group(host, "review", k))
        check("Empty guest cart refused", not await group(guest, "join", k))
        check(
            "Caller cannot override host",
            not await group(guest, "review", k, host="host"),
        )
        async with connect(foreign) as c:
            item = (await call(c, "search_restaurants"))["matches"][0]
            await call(c, "add_to_cart", dish_id=item["id"])
            check(
                "Different delivery city blocked", not await group(foreign, "join", k)
            )
        opts = (await call(b, "search_restaurants", allergens=["peanut"]))["matches"]
        check(
            "Jain, no milk, no peanut candidates",
            opts
            and all(
                x["jain_friendly"]
                and not {"dairy", "peanut"}.intersection(x["allergens"])
                for x in opts
            ),
        )
        d = opts[0]
        id = d["id"]
        await call(b, "add_to_cart", dish_id=id)
        check(
            "Guest must explicitly share",
            (await group(host, "status", k))["guests"] == 0,
        )
        check("Guest joins with cart", (await group(guest, "join", k))["joined"])
        check(
            "Guest cannot inspect other carts",
            not {"items", "confirmation", "profile", "cart"}
            & set(await group(guest, "status", k)),
        )
        check(
            "Host's personal cart stays separate",
            not (await call(a, "view_cart"))["items"],
        )
        v = await group(host, "review", k)
        check("Exact shared total", v["total"] == d["price"])
        check(
            "Guest cannot use host preview",
            not await group(guest, "approve", k, v["confirmation"]),
        )
        check("Guest cannot close group", not await group(guest, "close", k))
        check("Guest cannot mint preview", not await group(guest, "review", k))
        check(
            "Unknown approval denied", not await group(host, "approve", k, "fabricated")
        )
        await call(b, "update_cart", dish_id=id, quantity=2)
        check(
            "Edited cart voids approval",
            not await group(host, "approve", k, v["confirmation"]),
        )
        check("Edit requires re-sharing", not await group(host, "review", k))
        await group(guest, "join", k)
        v = await group(host, "review", k)
        await group(guest, "withdraw", k)
        check(
            "Withdrawal revokes approval",
            not await group(host, "approve", k, v["confirmation"]),
        )
        check(
            "Withdrawal preserves guest items",
            (await call(b, "view_cart"))["total"] == 2 * d["price"],
        )
        check("No order on rejection", not (await call(a, "orders"))["orders"])
        await group(guest, "join", k)
        v = await group(host, "review", k)
        newer = await group(host, "review", k)
        check(
            "Second preview supersedes first",
            not await group(host, "approve", k, v["confirmation"]),
        )
        approvals = await asyncio.gather(
            *[group(host, "approve", k, newer["confirmation"]) for _ in range(2)]
        )
        check("Single winner on racing approvals", sum(bool(x) for x in approvals) == 1)
        history = (await call(a, "orders"))["orders"]
        check("One persisted group order", len(history) == 1 and history[0]["group"])
        check("Aggregate exact after edit", history[0]["total"] == 2 * d["price"])
        check(
            "Guest cannot access host order",
            not await call(b, "track_order", order_id=history[0]["order_id"]),
        )
        check("Guest has no duplicate order", not (await call(b, "orders"))["orders"])
        check("Guest cart cleared once", not (await call(b, "view_cart"))["items"])
        check("Invite consumed", not await group(guest, "status", k))
        check(
            "Approval replay refused",
            not await group(host, "approve", k, newer["confirmation"]),
        )
        await call(a, "cancel_order")
        check(
            "Host can cancel", (await call(a, "track_order"))["status"] == "CANCELLED"
        )
        k = (await group(host, "create"))["invite"]
        await group(host, "close", k)
        check("Host revocation effective", not await group(guest, "status", k))
        print(len(seen), "group checks passed")


if __name__ == "__main__":
    asyncio.run(run())
