"""Short-lived shared checkout. Only explicit opt-in exposes a guest's lines to the host."""

import time
from typing import Literal
from pydantic import BaseModel, Field, ConfigDict
from core import db, s, G, U, O, uid, cart, changed, policy, reason, dishes


class GroupAction(BaseModel):
    model_config = ConfigDict(extra="forbid")
    action: Literal[
        "create", "status", "join", "withdraw", "review", "approve", "close"
    ]
    invite: str = Field(default="", max_length=64)
    confirmation: str = Field(default="", max_length=64)


def group(user, data):
    op = data.action
    with db.begin() as c:
        if db.dialect.name == "sqlite":
            c.exec_driver_sql("BEGIN IMMEDIATE")
        if op == "create":
            key = uid()
            c.execute(
                G.insert().values(
                    invite=key,
                    host=user,
                    expires=time.time() + 1800,
                    state={"guests": {}},
                )
            )
            return {
                "invite": key,
                "host": True,
                "guests": 0,
                "expires": c.scalar(s.select(G.c.expires).where(G.c.invite == key)),
            }
        where = G.c.invite == data.invite
        row = c.execute(s.select(G).where(where).with_for_update()).first()
        if not row or row.expires <= time.time():
            raise ValueError("Invite expired or invalid")
        host = row.host
        is_host = user == host
        state = row.state
        guests = state["guests"]
        if op == "status":
            return dict(
                host=is_host,
                joined=user in guests,
                guests=len(guests),
                expires=row.expires,
            )
        if op in ("review", "approve", "close") and not is_host:
            raise ValueError("Only the host can check out")
        if op == "close":
            c.execute(G.delete().where(where))
            return dict(closed=True)
        if op in ("join", "withdraw") and is_host:
            raise ValueError("Host cart is included automatically")
        # Lock all affected users in a stable order, including overlapping groups.
        members = set(guests) | {host, user}
        states = dict(
            c.execute(
                s.select(U.c.id, U.c.state)
                .where(U.c.id.in_(members))
                .order_by(U.c.id)
                .with_for_update()
            ).all()
        )
        if row.expires <= time.time():
            raise ValueError("Invite expired")
        if op in ("join", "withdraw"):
            if op == "withdraw":
                guests.pop(user, None)
            else:
                if len(guests) >= 8 and user not in guests:
                    raise ValueError("Group is full")
                own = states[user]
                if not cart(own)["items"]:
                    raise ValueError("Add items before sharing")
                if own["profile"]["city"] != states[host]["profile"]["city"]:
                    raise ValueError("Delivery cities must match")
                guests[user] = own["version"]
            state.pop("preview", None)
            c.execute(G.update().where(where).values(state=state))
            return dict(joined=user in guests, guests=len(guests))
        if not guests:
            raise ValueError("Invite another diner first")
        lines = []
        total = 0
        payer = policy(states[host])
        versions = {k: v["version"] for k, v in states.items()}
        for k, st in states.items():
            if k != host and versions[k] != guests[k]:
                raise ValueError("A guest changed their cart. Ask them to share again.")
            snap = cart(st)
            if st["profile"]["city"] != payer["city"]:
                raise ValueError("Delivery cities must match")
            # Also apply the host's restrictions to all shared dishes.
            if any(reason(dishes[d["id"]], payer) for d in snap["items"]):
                raise ValueError("Group contains a dish outside host restrictions")
            label = "Host" if k == host else "Guest " + str(list(guests).index(k) + 1)
            lines.extend(dict(d, diner=label) for d in snap["items"])
            total += snap["total"]
        if total > payer["budget"]:
            raise ValueError("Combined total exceeds host budget")
        if not lines:
            raise ValueError("No dishes shared")
        snapshot = dict(items=lines, total=total, budget=payer["budget"], group=True)
        v = state.get("preview")
        if op == "review":
            v = dict(
                key=uid(),
                versions=versions,
                cart=snapshot,
                expires=min(row.expires, time.time() + 300),
                level=2 if total > 2000 else 1,
            )
        else:
            if (
                not v
                or data.confirmation != v["key"]
                or versions != v["versions"]
                or v["cart"] != snapshot
                or time.time() >= v["expires"]
            ):
                raise ValueError("Review the current group again")
            if v["level"] == 1:
                oid = uid()
                c.execute(
                    O.insert().values(
                        id=oid,
                        uid=host,
                        created=time.time(),
                        cart=snapshot,
                        cancelled=False,
                    )
                )
                for k, st in states.items():
                    changed(st)
                    st.update(items={}, rules={}, suggestions=[])
                    c.execute(U.update().where(U.c.id == k).values(state=st))
                c.execute(G.delete().where(where))
                return dict(order_id=oid, status="PLACED", **snapshot)
            v.update(key=uid(), level=1)
        state["preview"] = v
        c.execute(G.update().where(where).values(state=state))
        return dict(confirmation=v["key"], level=v["level"], **snapshot)
