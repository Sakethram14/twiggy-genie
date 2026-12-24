"""A small client for any OpenAI-compatible chat endpoint with tool calling (Gemini, Groq, OpenRouter...)."""

import asyncio
import json
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from typing import Any

import httpx2

from app.config import get_settings


class ProviderError(Exception):
    """The provider failed or answered with something unusable. Genie then falls back to the rules engine."""


@dataclass
class ToolCall:
    id: str
    name: str
    arguments: str = ""
    # Provider extras that must be sent back unchanged. Gemini 3 puts its thought signature here and
    # rejects the next request with a 400 if it is missing.
    extra_content: dict[str, Any] | None = None

    def as_message(self) -> dict[str, Any]:
        """This call as it must appear in the history of the next request."""
        call = {"id": self.id, "type": "function", "function": {"name": self.name, "arguments": self.arguments or "{}"}}
        return {**call, "extra_content": self.extra_content} if self.extra_content else call

    def parsed(self) -> dict[str, Any]:
        try:
            value = json.loads(self.arguments or "{}")
        except json.JSONDecodeError as exc:
            raise ProviderError("The model wrote invalid tool arguments") from exc
        if not isinstance(value, dict):
            raise ProviderError("Tool arguments must be an object")
        return value


@dataclass
class Completion:
    text: str = ""
    tool_calls: list[ToolCall] = field(default_factory=list)
    input_tokens: int | None = None
    output_tokens: int | None = None


def simple_schema(schema: dict[str, Any]) -> dict[str, Any]:
    """Pydantic writes optional fields as anyOf[type, null]; some providers reject that. Flatten it."""
    if options := [o for o in schema.get("anyOf", []) if o.get("type") != "null"]:
        # int | float becomes just "number", which covers both
        schema = {**{k: v for k, v in schema.items() if k != "anyOf"}, **options[-1]}
    flat = {k: v for k, v in schema.items() if k in {"type", "description", "enum", "required", "minimum", "maximum"}}
    if "properties" in schema:
        flat["properties"] = {name: simple_schema(prop) for name, prop in schema["properties"].items()}
    if "items" in schema:
        flat["items"] = simple_schema(schema["items"])
    return flat


def as_function(name: str, description: str, input_schema: dict[str, Any]) -> dict[str, Any]:
    """An MCP tool in the function-calling format."""
    function = {"name": name, "description": description, "parameters": simple_schema(input_schema)}
    return {"type": "function", "function": function}


async def complete(
    messages: list[dict[str, Any]], tools: list[dict[str, Any]], on_text: Callable[[str], Awaitable[None]]
) -> Completion:
    """One streamed model call. Text reaches `on_text` as it arrives. Retries once if nothing was sent yet."""
    for attempt in (1, 2):
        try:
            return await _stream(messages, tools, on_text)
        except _Retryable as exc:
            if attempt == 2:
                raise ProviderError(str(exc)) from exc
            await asyncio.sleep(1)
        except (httpx2.HTTPError, json.JSONDecodeError, KeyError, IndexError, TypeError) as exc:
            raise ProviderError(type(exc).__name__) from exc
    raise AssertionError("unreachable")


class _Retryable(Exception):
    pass


async def _stream(
    messages: list[dict[str, Any]], tools: list[dict[str, Any]], on_text: Callable[[str], Awaitable[None]]
) -> Completion:
    settings = get_settings()
    body = {
        "model": settings.llm_model,
        "messages": messages,
        "tools": tools,
        "temperature": 0.2,
        "stream": True,
        "stream_options": {"include_usage": True},
    }
    headers = {"Authorization": f"Bearer {settings.llm_api_key}"}
    url = settings.llm_base_url.rstrip("/") + "/chat/completions"
    result = Completion()
    calls: dict[int, ToolCall] = {}
    async with (
        httpx2.AsyncClient(timeout=settings.llm_timeout_s) as http,
        http.stream("POST", url, json=body, headers=headers) as response,
    ):
        if response.status_code != 200:
            detail = (await response.aread()).decode(errors="replace")[:600]  # says which limit was hit, for example
            retryable = response.status_code == 429 or response.status_code >= 500
            raise (_Retryable if retryable else ProviderError)(f"provider answered {response.status_code}: {detail}")
        async for line in response.aiter_lines():
            if not line.startswith("data:") or line.strip() == "data: [DONE]":
                continue
            chunk = json.loads(line[5:])
            if usage := chunk.get("usage"):
                result.input_tokens = usage["prompt_tokens"]
                # Thinking tokens are billed as output. Gemini counts them only in the total.
                all_but_input = (usage.get("total_tokens") or 0) - usage["prompt_tokens"]
                result.output_tokens = max(usage.get("completion_tokens") or 0, all_but_input)
            if not chunk.get("choices"):
                continue
            delta = chunk["choices"][0].get("delta") or {}
            if text := delta.get("content"):
                result.text += text
                await on_text(text)
            for part in delta.get("tool_calls") or []:
                # Pieces of one call share an index. Gemini leaves it out and sends each call whole.
                index = part.get("index")
                call = calls.setdefault(len(calls) if index is None else index, ToolCall(id="", name=""))
                call.id = part.get("id") or call.id
                call.extra_content = part.get("extra_content") or call.extra_content
                function = part.get("function") or {}
                call.name = function.get("name") or call.name
                call.arguments += function.get("arguments") or ""
    result.tool_calls = [c for c in calls.values() if c.name]
    for number, call in enumerate(result.tool_calls):
        call.id = call.id or f"call_{number}"
    if not result.text and not result.tool_calls:
        raise _Retryable("empty answer")
    return result


def cost_usd(input_tokens: int, output_tokens: int) -> float | None:
    """None means unknown, which is not the same as free."""
    settings = get_settings()
    if settings.llm_input_usd_per_mtok is None or settings.llm_output_usd_per_mtok is None:
        return None
    return (
        input_tokens * settings.llm_input_usd_per_mtok + output_tokens * settings.llm_output_usd_per_mtok
    ) / 1_000_000
