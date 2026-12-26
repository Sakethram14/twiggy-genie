"""Genie's hands: every action goes through the public MCP server, like any other assistant.

The Toolbox stands between whoever decides (a language model or the rules engine) and the MCP
tools. It tightens arguments to the user's stated limits, refuses actions the user did not ask
for, keeps the conversation state in step, and reports each call to the UI.
"""

import re
import time
import uuid
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from typing import Any

import httpx2
from mcp.client.client import Client
from mcp.client.streamable_http import streamable_http_client

from app.agent.state import AgentState, Option, PendingOrder
from app.agent.understand import Understanding
from app.config import get_settings
from app.guardrails import ALLOWED_VEG_TYPES
from app.mcp_server import mcp_app

Emit = Callable[[str, dict[str, Any]], Awaitable[None]]
MUTATING = {"add_to_cart", "place_order", "cancel_order"}


@asynccontextmanager
async def mcp_session(token: str) -> AsyncIterator[Client]:
    """Connect to the MCP server with the user's own bearer token.

    The official client speaks the full protocol to the same `/mcp` application, authentication
    included. When that application is in this process, requests are handed to it directly instead of
    leaving through the network and coming back, which serverless hosts handle badly.
    """
    remote = get_settings().mcp_url
    transport = None if remote else httpx2.ASGITransport(app=mcp_app)
    headers = {"Authorization": f"Bearer {token}"}
    async with (
        httpx2.AsyncClient(headers=headers, timeout=20, transport=transport) as http,
        Client(streamable_http_client(remote or "http://twiggy.internal/mcp", http_client=http)) as client,
    ):
        yield client


class ToolResult:
    def __init__(self, ok: bool, data: dict[str, Any]):
        self.ok, self.data = ok, data

    @property
    def code(self) -> str | None:
        return None if self.ok else self.data["error"]["code"]

    @property
    def message(self) -> str:
        return "" if self.ok else self.data["error"]["message"]


def refused(code: str, message: str) -> ToolResult:
    return ToolResult(False, {"error": {"code": code, "message": message, "details": {}}})


def tightest(ours: float | None, theirs: float | None) -> float | None:
    given = [v for v in (ours, theirs) if v is not None]
    return min(given) if given else None


def stricter_diet(ours: str | None, theirs: str | None) -> str | None:
    if ours is None or theirs is None or theirs not in ALLOWED_VEG_TYPES:
        return ours or theirs
    # Jain allows the fewest dishes, then veg, eggetarian, nonveg.
    return min((ours, theirs), key=lambda d: (len(ALLOWED_VEG_TYPES[d]), d != "jain"))


class Toolbox:
    def __init__(self, client: Client, state: AgentState, said: Understanding, emit: Emit):
        self.client, self.state, self.said, self.emit = client, state, said, emit
        self.calls = 0
        self.changed_something = False
        self.found: list[Option] = []  # dishes from the latest search, best first
        self.seen: list[Option] = []  # dishes from every search this turn
        self.searched: dict[str, bool] = {}  # the words searched for, and whether any dish came back
        self.prices: dict[str, set[float]] = {}  # dish name without the size -> prices the tools gave for it
        self.totals: set[float] = set()

    async def call(self, tool: str, **args: Any) -> ToolResult:
        """Run one MCP tool, or refuse it. The UI sees both."""
        args = self._apply_limits(tool, {k: v for k, v in args.items() if v is not None})
        call_id, started = uuid.uuid4().hex[:8], time.perf_counter()
        await self.emit("tool_start", {"id": call_id, "tool": tool, "args": self._without_ids(args)})
        blocked = self._refusal(tool, args)
        if blocked:
            result = blocked
        else:
            self.calls += 1
            answer = await self.client.call_tool(tool, args)
            if answer.structured_content is not None:
                result = ToolResult(not answer.is_error, dict(answer.structured_content))
            else:  # arguments the schema rejects come back as plain text
                result = refused("INVALID_ARGUMENTS", str(getattr(answer.content[0], "text", ""))[:300])
            if result.ok:
                self.changed_something |= tool in MUTATING
                if tool == "search_restaurants" and args.get("query"):
                    self.searched[args["query"].lower()] = bool(result.data["restaurants"])
                self._note_prices(result.data)
                await self._after(tool, result.data)
        ms = round((time.perf_counter() - started) * 1000)
        await self.emit(
            "tool_end",
            {"id": call_id, "tool": tool, "ok": result.ok, "ms": ms, "result": self._without_ids(result.data)},
        )
        return result

    # --- policy -----------------------------------------------------------------------------

    def _refusal(self, tool: str, args: dict[str, Any]) -> ToolResult | None:
        """Actions that need the user's own words in this very message."""
        if tool == "place_order" and not (self.said.intent == "confirm" and self.state.pending):
            return refused("NEEDS_USER_YES", "Only an explicit yes to a preview can place an order.")
        if tool == "cancel_order" and self.said.intent != "cancel":
            return refused("NOT_ASKED", "The user did not ask to cancel an order.")
        if tool == "add_to_cart" and self._replaces_what_they_named(args):
            message = (
                f"Nothing matches “{self.said.query}”. Say so and offer something else, but let the user choose it."
            )
            return refused("NOT_WHAT_THEY_NAMED", message)
        return None

    def _replaces_what_they_named(self, args: dict[str, Any]) -> bool:
        """They named a dish or restaurant, every search for it came back empty, and this is something else."""
        wanted = self.said.query.split()
        if self.said.intent != "search" or not wanted or args.get("quantity") == 0:
            return False
        tries = [found for query, found in self.searched.items() if all(word in query for word in wanted)]
        name = next((o.name.lower() for o in self.seen if o.dish_id == args.get("dish_id")), "")
        return bool(tries) and not any(tries) and not all(word in name for word in wanted)

    def invented_price(self, reply: str, also_fine: set[float]) -> str | None:
        """A dish and the price next to it in a reply, when no tool gave that price. "Two for ₹544" is fine at ₹272."""
        if not self.prices:
            return None
        dish = "|".join(re.escape(name) for name in sorted(self.prices, key=len, reverse=True))
        for match in re.finditer(rf"({dish})((?:(?!{dish})[^.!?\n₹]){{0,80}})₹\s?(\d[\d,]*(?:\.\d+)?)", reply.lower()):
            price = float(match[3].replace(",", ""))
            real = self.prices[match[1]]
            if price not in self.totals | also_fine and not any(price % p == 0 and price / p <= 50 for p in real):
                return f"{match[1]} for ₹{price:g}"
        return None

    def _apply_limits(self, tool: str, args: dict[str, Any]) -> dict[str, Any]:
        """Stated limits always win over what a model passes. A model may only be stricter."""
        if tool not in {"search_restaurants", "preview_order"}:
            return args
        state = self.state
        price_key = "max_price" if tool == "search_restaurants" else "max_total"
        merged = {
            **args,
            price_key: tightest(state.max_total, args.get(price_key)),
            "max_eta_minutes": tightest(state.max_eta_minutes, args.get("max_eta_minutes")),
            "diet": stricter_diet(state.diet, args.get("diet")),
            "avoid_allergens": sorted({*state.avoid_allergens, *(args.get("avoid_allergens") or [])}),
        }
        return {k: v for k, v in merged.items() if v not in (None, [])}

    # --- bookkeeping ------------------------------------------------------------------------

    def _note_prices(self, data: Any) -> None:
        """Walk through any tool result and remember what each dish costs. `dishes_here` has names only."""
        if isinstance(data, list):
            for part in data:
                self._note_prices(part)
        elif isinstance(data, dict):
            price = data.get("price") or data.get("unit_price")
            if price and "name" in data:
                self.prices.setdefault(data["name"].split(" (")[0].lower(), set()).add(price)
            if "total" in data:
                self.totals.add(data["total"])
            for name in data.get("dishes_here", []):
                self.prices.setdefault(name.lower(), set())
            for part in data.values():
                self._note_prices(part)

    async def _after(self, tool: str, data: dict[str, Any]) -> None:
        state = self.state
        if tool == "search_restaurants":
            self.found = [option for hit in data["restaurants"] for option in options_from(hit, hit["matching_dishes"])]
            self.seen += [option for option in self.found if option not in self.seen]
        elif tool == "add_to_cart":
            state.pending = None  # any change makes the earlier preview worthless
            await self.emit("cart", data)
        elif tool == "view_cart":
            await self.emit("cart", data)
        elif tool == "preview_order":
            state.pending = PendingOrder(confirmation_id=data["confirmation_id"], step=1, total=data["total"])
            await self.emit("preview", self._without_ids(data))
        elif tool == "place_order":
            if data["result"] == "PLACED":
                state.finish_order(data["order"]["order_id"])
                await self.emit("limits", {})  # they were for the order that is now placed
                await self.emit("order", data["order"])
                await self.emit("cart", (await self.client.call_tool("view_cart", {})).structured_content or {})
            else:
                assert state.pending is not None
                state.pending = PendingOrder(confirmation_id=data["confirmation_id"], step=2, total=state.pending.total)
        elif tool in {"track_order", "cancel_order"}:
            state.last_order_id = data["order_id"]
            await self.emit("order", data)

    @staticmethod
    def _without_ids(data: dict[str, Any]) -> dict[str, Any]:
        """The confirmation id is a one-time permission, so it stays out of the UI trace and the model."""
        return {k: ("(kept on the server)" if v else v) if k == "confirmation_id" else v for k, v in data.items()}


def option_from_usual(dish: dict[str, Any]) -> Option:
    return Option(dish_id=dish["id"], **{k: dish[k] for k in Option.model_fields if k != "dish_id"})


def options_from(restaurant: dict[str, Any], dishes: list[dict[str, Any]]) -> list[Option]:
    return [
        Option(
            dish_id=d["id"],
            restaurant_id=restaurant["id"],
            restaurant=restaurant["name"],
            **{k: d[k] for k in ("name", "price", "rating", "spice_level", "eta_minutes", "veg_type", "allergens")},
        )
        for d in dishes
        if d["allowed"]
    ]
