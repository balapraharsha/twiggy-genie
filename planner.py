"""A provider may propose a bounded action. It cannot supply commerce facts or approval."""

import os, asyncio, httpx, random, json, time
from pydantic import BaseModel, Field, ConfigDict, ValidationError
from typing import Literal


class Arguments(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    query: str = Field(default="", max_length=65)
    preference: Literal["rating", "cheaper", "faster", "milder"] = "rating"
    diet: Literal["veg", "jain", "eggetarian", "nonveg"] | None = None
    allergens: list[str] = Field(default_factory=list, max_length=12)
    budget: int | None = Field(default=None, ge=1, le=1000000)
    max_eta: int | None = Field(default=None, ge=1, le=300)
    quantity: int | None = Field(default=None, ge=1, le=100)
    ordinal: int | None = Field(default=None, ge=1, le=3)
    spice: Literal["any", "mild", "spicy"] = "any"


class Decision(Arguments):
    tool: str
    tokens: int | None = None
    model: str = ""


TOOLS = {
    "search_restaurants": "Find eligible dishes. Use a short dish or cuisine as query, empty for general search.",
    "view_cart": "Inspect cart contents",
    "track_order": "Read latest status",
    "clarify": "Ask about missing preferences or references",
    "add_to_cart": "Prepare an explicit order request using a ranked result or ordinal. Never place it.",
    "update_cart": "Change a referenced quantity. No deletion or cancellation.",
    "preview_order": "Review cart for approval only.",
}


def schema(name):
    if name in {"view_cart", "track_order", "preview_order", "clarify"}:
        return {"type": "object", "properties": {}, "additionalProperties": False}
    fields = Arguments.model_json_schema()["properties"]
    return {
        "type": "object",
        "properties": {
            k: {x: y for x, y in v.items() if x not in ("title", "default")}
            for k, v in fields.items()
        },
        "additionalProperties": False,
    }


_cooldown_until = 0.0


async def hint(text, context=None, telemetry=None):
    global _cooldown_until
    if telemetry is None:
        telemetry = {}
    telemetry["status"] = "disabled"
    key = os.getenv("LLM_KEY")
    model = os.getenv("LLM_MODEL")
    if not key or not model:
        return None
    if time.monotonic() < _cooldown_until and os.getenv("VERCEL_ENV") == "production":
        telemetry.update(
            status="quota", retry_seconds=int(_cooldown_until - time.monotonic()) + 1
        )
        return None
    body = {
        "model": model,
        "temperature": 0,
        "tool_choice": "required",
        "messages": [
            {
                "role": "system",
                "content": "Select exactly one function. Map English, Hindi or Hinglish to typed fields. Never invent constraints or facts. Use clarify for ambiguous messages. Query contains only the dish name, no quantities or restrictions. Never approve checkout.",
            },
            {
                "role": "user",
                "content": json.dumps({"request": text, "state": context or {}}),
            },
        ],
        "tools": [
            {
                "type": "function",
                "function": {
                    "name": name,
                    "description": desc,
                    "parameters": schema(name),
                },
            }
            for name, desc in TOOLS.items()
        ],
    }
    async with httpx.AsyncClient(timeout=4, trust_env=False) as h:
        for attempt in range(2):
            telemetry.update(status="provider_unavailable", attempts=attempt + 1)
            try:
                response = await h.post(
                    os.getenv(
                        "LLM_URL", "https://api.groq.com/openai/v1/chat/completions"
                    ),
                    headers={"Authorization": "Bearer " + key},
                    json=body,
                )
                if response.status_code in (402, 429):
                    telemetry.update(
                        status="quota",
                        retry_seconds=int(response.headers.get("retry-after", "60"))
                        if response.headers.get("retry-after", "").isdigit()
                        else 60,
                    )
                    _cooldown_until = time.monotonic() + max(
                        1, telemetry["retry_seconds"]
                    )
                    return None
                telemetry["status"] = "http_" + str(response.status_code)
                response.raise_for_status()
                telemetry["status"] = "invalid_tool_output"
                payload = response.json()
                telemetry["tokens"] = payload.get("usage", {}).get("total_tokens")
                usage = payload.get("usage") or {}
                telemetry.update(
                    input_tokens=usage.get("prompt_tokens"),
                    output_tokens=usage.get("completion_tokens"),
                )
                calls = payload["choices"][0]["message"]["tool_calls"]
                if len(calls) != 1:
                    return None
                fn = calls[0]["function"]
                if fn["name"] not in TOOLS:
                    return None
                args = Arguments.model_validate_json(fn["arguments"])
                telemetry.update(status="ok", tool=fn["name"])
                return Decision(
                    **args.model_dump(),
                    tool=fn["name"],
                    model=model,
                    tokens=payload.get("usage", {}).get("total_tokens"),
                )
            except (ValueError, TypeError, KeyError, IndexError, AttributeError):
                return None
            except httpx.HTTPError as exc:
                if (
                    isinstance(exc, httpx.HTTPStatusError)
                    and exc.response.status_code < 500
                ):
                    return None
                if not attempt:
                    await asyncio.sleep(0.2 * 2**attempt + random.random() * 0.2)
    return None
