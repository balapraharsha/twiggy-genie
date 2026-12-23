"""User-requested six-turn acceptance test. Only against authorized simulated service."""

from live_eval import base
import httpx, json, time
from pathlib import Path

prompts = [
    "Find spicy vegetarian food under ₹300 without peanuts.",
    "Make it two.",
    "Actually replace one with something less spicy.",
    "Keep the total under ₹450.",
    "Show me the final cart.",
    "Yes, place the order.",
]


def run():
    log = []
    with httpx.Client(base_url=base, timeout=35) as c:

        def post(path, **data):
            return c.post("/api/" + path, json=data).raise_for_status().json()

        c.headers["Authorization"] = (
            "Bearer "
            + post(
                "eval/token",
                city="Mumbai",
                diet="veg",
                budget=500,
                allergens=["peanuts"],
            )["token"]
        )
        for i, text in enumerate(prompts):
            data = post("chat", text=text)
            order = post("tools/orders")["data"]["orders"]
            cart = post("tools/view_cart")["data"]
            lines = cart["items"]
            if i == 5 and order:
                lines = order[0]["items"]
            total = sum(x["quantity"] * x["price"] for x in lines)
            assert all(
                x["veg_type"] == "veg" and "peanut" not in x["allergens"] for x in lines
            )
            assert total <= (300 if i < 3 else 450)
            assert not order or i == 5
            log.append(
                dict(
                    prompt=text,
                    kind=data["kind"],
                    planner=data.get("planner"),
                    provider=data.get("provider"),
                    tools=[x["tool"] for x in data["trace"]],
                    total=total,
                    items=[(x["id"], x["quantity"], x["spice_level"]) for x in lines],
                )
            )
            Path("dialogue.json").write_text(json.dumps(log, indent=2))
            if data.get("provider", {}).get("status") == "quota":
                raise SystemExit("Quota stop")
            if i == 0:
                assert (
                    data["kind"] == "recommend"
                    and data["cards"][0]["spice_level"] >= 4
                    and not lines
                )
            if i == 1:
                assert len(lines) == 1 and lines[0]["quantity"] == 2
                original = lines[0]
            if i == 2:
                assert (
                    len(lines) == 2
                    and all(x["quantity"] == 1 for x in lines)
                    and any(x["id"] == original["id"] for x in lines)
                    and min(x["spice_level"] for x in lines) < original["spice_level"]
                )
            if i == 3:
                assert cart["budget"] == 450
            if i == 4:
                assert data["kind"] == "confirm"
                snapshot = lines
            if i == 5:
                assert (
                    len(order) == 1
                    and order[0]["items"] == snapshot
                    and data["kind"] == "placed"
                )
                assert (
                    post("tools/cancel_order", order_id=order[0]["order_id"])["data"][
                        "status"
                    ]
                    == "CANCELLED"
                )
            if i < 4:
                time.sleep(7)
    print("Verified six turns and cleanup")


if __name__ == "__main__":
    run()
