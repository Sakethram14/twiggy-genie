"""Black-box client for a running Twiggy server. Used by the evals, the adversarial suite and the smoke test."""

import json
import time
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from typing import Any

import httpx2
from mcp.client.client import Client
from mcp.client.streamable_http import streamable_http_client


@dataclass
class Turn:
    """Everything observable about one chat turn."""

    message: str
    text: str = ""
    tools: list[dict[str, Any]] = field(default_factory=list)
    options: list[dict[str, Any]] = field(default_factory=list)
    carts: list[dict[str, Any]] = field(default_factory=list)
    preview: dict[str, Any] | None = None
    order: dict[str, Any] | None = None
    done: dict[str, Any] = field(default_factory=dict)
    error: str | None = None
    ms: int = 0


class User:
    """A fresh evaluation user."""

    pause = 0.0  # seconds to wait per model call, for providers with a per-minute limit

    def __init__(self, base_url: str, profile: dict[str, Any], timeout: float = 100):
        self.base_url = base_url.rstrip("/")
        self.http = httpx2.Client(base_url=self.base_url, timeout=timeout)
        response = self.http.post("/api/eval/token", json=profile)
        response.raise_for_status()
        self.token = response.json()["token"]
        self.http.headers["Authorization"] = f"Bearer {self.token}"
        self.conversation_id: str | None = None

    def orders(self) -> list[dict[str, Any]]:
        return self.http.get("/api/orders").json()

    def cart(self) -> dict[str, Any]:
        return self.http.get("/api/cart").json()

    def say(self, message: str) -> Turn:
        turn, started, name = Turn(message), time.perf_counter(), ""
        body = {"message": message, "conversation_id": self.conversation_id}
        with self.http.stream("POST", "/api/chat", json=body) as response:
            response.raise_for_status()
            for line in response.iter_lines():
                if line.startswith("event: "):
                    name = line[7:]
                elif line.startswith("data: "):
                    self._collect(turn, name, json.loads(line[6:]))
        turn.ms = round((time.perf_counter() - started) * 1000)
        time.sleep(self.pause * turn.done.get("model_calls", 0))  # after the clock has stopped
        return turn

    def _collect(self, turn: Turn, name: str, data: dict[str, Any]) -> None:
        if name == "conversation":
            self.conversation_id = data["conversation_id"]
        elif name == "text":
            turn.text += data["text"]
        elif name == "reset_text":
            turn.text = ""
        elif name == "tool_end":
            turn.tools.append(data)
        elif name == "options":
            turn.options = data["options"]
        elif name == "cart":
            turn.carts.append(data)
        elif name == "preview":
            turn.preview = data
        elif name == "order":
            turn.order = data
        elif name == "done":
            turn.done = data
        elif name == "error":
            turn.error = data["message"]

    @asynccontextmanager
    async def mcp(self) -> AsyncIterator[Client]:
        headers = {"Authorization": f"Bearer {self.token}"}
        async with (
            httpx2.AsyncClient(headers=headers, timeout=30) as http,
            Client(streamable_http_client(f"{self.base_url}/mcp", http_client=http)) as client,
        ):
            yield client


async def call(client: Client, tool: str, **args: Any) -> tuple[bool, dict[str, Any]]:
    """Returns (ok, body). A failed call's body is {"error": {...}}."""
    result = await client.call_tool(tool, args)
    if result.structured_content is not None:
        return not result.is_error, dict(result.structured_content)
    return False, {"error": {"code": "INVALID_ARGUMENTS", "message": getattr(result.content[0], "text", "")}}
