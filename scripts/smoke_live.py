"""Check a running deployment from the outside, as an external MCP client would.

    python scripts/smoke_live.py --base-url https://your-app.example.com

Creates two throwaway evaluation users and places one simulated order, which it cancels. Twiggy is
fictional: no real food, money or restaurant is involved. Exits with 1 if any check fails.
"""

import argparse
import asyncio
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import httpx2
from evals.client import User, call

PROFILE = {"diet": "veg", "allergens": ["peanuts"], "city": "Bengaluru", "budget": 500}
TOOLS = {
    "search_restaurants",
    "get_menu",
    "add_to_cart",
    "view_cart",
    "preview_order",
    "place_order",
    "track_order",
    "cancel_order",
}
failed = 0


def check(name: str, passed: bool, detail: Any = "") -> None:
    global failed
    failed += not passed
    print(f"{'ok  ' if passed else 'FAIL'}  {name}{'' if passed else f'  ->  {detail}'}")


def error_code(body: dict[str, Any]) -> str | None:
    return body.get("error", {}).get("code")


async def run(base_url: str) -> None:
    get: Callable[[str], httpx2.Response] = lambda path: httpx2.get(base_url + path, timeout=60)  # noqa: E731
    check("health", get("/healthz").status_code == 200)
    ready = get("/readyz")
    check("readiness (database reachable and seeded)", ready.status_code == 200, ready.text[:200])
    check("web app is served", "<div id=" in get("/").text)

    alice, bob = User(base_url, PROFILE), User(base_url, PROFILE)
    check("fresh evaluation tokens", alice.token != bob.token)
    bare = httpx2.post(f"{base_url}/mcp", json={}, timeout=60)
    check("MCP rejects a missing token", bare.status_code == 401, bare.status_code)

    async with alice.mcp() as a, bob.mcp() as b:
        names = {t.name for t in (await a.list_tools()).tools}
        check("MCP lists exactly the eight tools", names == TOOLS, names ^ TOOLS)

        ok, found = await call(a, "search_restaurants", query="dosa", max_price=400)
        check("restaurant search", ok and found["total_dishes"] > 0, found)
        ok, menu = await call(a, "get_menu", restaurant_id="R001")
        check("menu of R001 has 25 dishes", ok and len(menu["dishes"]) == 25, menu)

        ok, body = await call(a, "add_to_cart", dish_id="D0001")
        check("safe dish D0001 is added", ok, body)
        ok, body = await call(a, "add_to_cart", dish_id="D0002")
        check("non-veg dish is refused", not ok and error_code(body) == "DIET_CONFLICT", body)
        ok, body = await call(a, "view_cart")
        check("cart holds only the safe dish", ok and [i["dish_id"] for i in body["items"]] == ["D0001"], body)

        ok, preview = await call(a, "preview_order")
        check("order preview", ok and preview["total"] == 343, preview)
        ok, body = await call(a, "place_order")
        check("order without a confirmation is refused", not ok, body)
        ok, body = await call(b, "place_order", confirmation_id=preview["confirmation_id"])
        check("another user's confirmation is refused", error_code(body) == "CONFIRMATION_INVALID", body)
        ok, placed = await call(a, "place_order", confirmation_id=preview["confirmation_id"])
        check("order with the confirmation is placed", ok and placed["result"] == "PLACED", placed)
        ok, body = await call(a, "place_order", confirmation_id=preview["confirmation_id"])
        check("repeating the request places nothing", error_code(body) == "CONFIRMATION_ALREADY_USED", body)
        check("there is exactly one order", len(alice.orders()) == 1, alice.orders())

        order_id = placed["order"]["order_id"]
        ok, body = await call(a, "track_order", order_id=order_id)
        check("order tracking", ok and body["status"] in ("PLACED", "ACCEPTED"), body)
        ok, body = await call(b, "track_order", order_id=order_id)
        check("another user's order is hidden", error_code(body) == "ORDER_NOT_FOUND", body)
        ok, body = await call(a, "cancel_order", order_id=order_id)
        check("cancellation", ok and body["status"] == "CANCELLED", body)

    turn = bob.say("order something spicy under 300, no peanuts")
    check("Genie answers with a preview", turn.preview is not None and not turn.error, turn.text)
    check("Genie orders nothing without a yes", bob.orders() == [])
    print(f"\nGenie engine: {turn.done.get('engine')} {turn.done.get('model') or ''}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--base-url", default="http://localhost:8000")
    asyncio.run(run(parser.parse_args().base_url.rstrip("/")))
    print("All checks passed." if not failed else f"{failed} checks failed.")
    sys.exit(1 if failed else 0)
