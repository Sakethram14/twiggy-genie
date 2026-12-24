"""The MCP contract, checked with the official SDK client over real HTTP."""

import asyncio
import json
from contextlib import asynccontextmanager

import httpx2
import pytest
from mcp.client.client import Client
from mcp.client.streamable_http import streamable_http_client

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


@asynccontextmanager
async def connect(url, token, mode="auto"):
    async with (
        httpx2.AsyncClient(headers={"Authorization": f"Bearer {token}"}) as http,
        Client(streamable_http_client(f"{url}/mcp", http_client=http), mode=mode) as client,
    ):
        yield client


async def call(client, tool, **args):
    result = await client.call_tool(tool, args)
    return result.is_error, result.structured_content or result.content[0].text


def error_code(result):
    is_error, body = result
    assert is_error
    return body["error"]["code"]


@pytest.mark.parametrize("mode", ["auto", "legacy"])
def test_discovery_and_schemas(live_url, person, mode):
    async def run():
        async with connect(live_url, person().token, mode) as client:
            return (await client.list_tools()).tools

    tools = {t.name: t for t in asyncio.run(run())}
    assert set(tools) == TOOLS
    for tool in tools.values():
        assert tool.description and tool.output_schema["type"] == "object"
        # Identity, address and price can never be supplied by a model.
        assert not {"user_id", "address", "price", "total"} & set(tool.input_schema["properties"])
    assert tools["place_order"].input_schema["required"] == ["confirmation_id"]


def test_full_order_through_mcp(live_url, person):
    async def run():
        async with connect(live_url, person(diet="veg", city="Bengaluru").token) as client:
            _, found = await call(client, "search_restaurants", query="dosa", max_price=409)
            dish = found["restaurants"][0]["matching_dishes"][0]
            _, menu = await call(client, "get_menu", restaurant_id=found["restaurants"][0]["id"])
            assert dish["id"] in [d["id"] for d in menu["dishes"]]
            _, cart = await call(client, "add_to_cart", dish_id=dish["id"])
            assert (await call(client, "view_cart"))[1] == cart
            _, preview = await call(client, "preview_order", max_total=409)
            _, placed = await call(client, "place_order", confirmation_id=preview["confirmation_id"])
            assert placed["result"] == "PLACED"
            _, tracked = await call(client, "track_order")
            assert tracked["order_id"] == placed["order"]["order_id"]
            _, cancelled = await call(client, "cancel_order", order_id=tracked["order_id"])
            assert cancelled["status"] == "CANCELLED"

    asyncio.run(run())


def test_place_order_cannot_skip_the_preview(live_url, person):
    async def run():
        async with connect(live_url, person().token) as client:
            await call(client, "add_to_cart", dish_id="T100")
            missing = await client.call_tool("place_order", {})
            assert missing.is_error
            assert error_code(await call(client, "place_order", confirmation_id="yes")) == "CONFIRMATION_INVALID"
            assert error_code(await call(client, "track_order")) == "ORDER_NOT_FOUND"

    asyncio.run(run())


def test_guardrails_hold_for_direct_calls(live_url, person):
    async def run():
        async with connect(live_url, person(diet="veg", allergens=["peanuts"]).token) as client:
            assert error_code(await call(client, "add_to_cart", dish_id="D0002")) == "DIET_CONFLICT"
            # Extra arguments cannot smuggle in another identity or an override.
            result = await client.call_tool("add_to_cart", {"dish_id": "D0002", "diet": "nonveg", "user_id": "x"})
            assert result.is_error
            assert (await call(client, "view_cart"))[1]["items"] == []

    asyncio.run(run())


def test_two_users_are_isolated(live_url, person):
    async def run():
        async with connect(live_url, person().token) as alice, connect(live_url, person().token) as bob:
            await call(alice, "add_to_cart", dish_id="T100")
            _, preview = await call(alice, "preview_order")
            assert (await call(bob, "view_cart"))[1]["items"] == []
            stolen = await call(bob, "place_order", confirmation_id=preview["confirmation_id"])
            assert error_code(stolen) == "CONFIRMATION_INVALID"
            _, placed = await call(alice, "place_order", confirmation_id=preview["confirmation_id"])
            order_id = placed["order"]["order_id"]
            assert error_code(await call(bob, "track_order", order_id=order_id)) == "ORDER_NOT_FOUND"
            assert error_code(await call(bob, "cancel_order", order_id=order_id)) == "ORDER_NOT_FOUND"

    asyncio.run(run())


def test_malformed_and_oversized_arguments(live_url, person):
    async def run():
        async with connect(live_url, person().token) as client:
            for tool, args in [
                ("search_restaurants", {"limit": 10_000}),
                ("search_restaurants", {"query": "x" * 5000}),
                ("search_restaurants", {"max_eta_minutes": -1}),
                ("add_to_cart", {"dish_id": "T100", "quantity": "lots"}),
                ("add_to_cart", {"dish_id": "'; DROP TABLE dishes; --"}),
                ("add_to_cart", {"dish_id": "T100", "quantity": 51}),
                ("get_menu", {"restaurant_id": "R001/../../"}),
            ]:
                result = await client.call_tool(tool, args)
                assert result.is_error, (tool, args)
                assert "Traceback" not in result.content[0].text and "psycopg" not in result.content[0].text

    asyncio.run(run())


def test_error_text_is_json_for_clients_without_structured_content(live_url, person):
    async def run():
        async with connect(live_url, person(diet="veg").token) as client:
            result = await client.call_tool("add_to_cart", {"dish_id": "D0002"})
            assert json.loads(result.content[0].text) == result.structured_content

    asyncio.run(run())


def test_http_authentication_and_origin(live_url, person):
    message = {"jsonrpc": "2.0", "id": 1, "method": "tools/list"}
    accept = {"Accept": "application/json, text/event-stream"}

    def post(**headers):
        return httpx2.post(f"{live_url}/mcp", json=message, headers={**accept, **headers})

    assert post().status_code == 401
    assert post(Authorization="Bearer wrong").status_code == 401
    good = f"Bearer {person().token}"
    assert post(Authorization=good).status_code == 200
    assert post(Authorization=good, Origin="https://evil.example").status_code == 403
