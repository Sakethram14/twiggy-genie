import asyncio
from collections.abc import AsyncIterator
from typing import Annotated, Literal

from fastapi import APIRouter, Query
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool

from app.api.deps import UserId
from app.db import transaction
from app.schemas import Budget, CartOut, HomeOut, Limits, MenuOut, OrderOut, PlaceOut, PreviewOut, SearchOut
from app.services import accounts, cart, catalog, checkout, home, orders

router = APIRouter(prefix="/api", tags=["commerce"])


class SearchParams(BaseModel):
    query: str | None = Field(None, max_length=120)
    cuisine: str | None = Field(None, max_length=40)
    max_price: Budget | None = None
    min_rating: float | None = Field(None, ge=0, le=5)
    max_eta_minutes: int | None = Field(None, ge=1, le=600)
    min_spice: int | None = Field(None, ge=0, le=5)
    max_spice: int | None = Field(None, ge=0, le=5)
    diet: str | None = Field(None, max_length=20)
    avoid_allergens: list[str] = Field(default_factory=list, max_length=20)
    sort_by: catalog.SortBy = "best_match"
    limit: int = Field(10, ge=1, le=20)


class CartChange(BaseModel):
    dish_id: str = Field(max_length=20)
    quantity: int = Field(1, ge=0, le=1000)
    mode: Literal["add", "set", "replace_cart"] = "add"


class PlaceIn(BaseModel):
    confirmation_id: str = Field(min_length=1, max_length=100)


@router.get("/home")
def get_home(user_id: UserId) -> HomeOut:
    with transaction() as db:
        return home.home(db, accounts.get_profile(db, user_id))


@router.get("/restaurants")
def search_restaurants(user_id: UserId, params: Annotated[SearchParams, Query()]) -> SearchOut:
    with transaction() as db:
        return catalog.search(db, accounts.get_profile(db, user_id), **params.model_dump())


@router.get("/restaurants/{restaurant_id}/menu")
def get_menu(user_id: UserId, restaurant_id: str) -> MenuOut:
    with transaction() as db:
        return catalog.menu(db, accounts.get_profile(db, user_id), restaurant_id)


@router.get("/cart")
def view_cart(user_id: UserId) -> CartOut:
    with transaction() as db:
        return cart.view(db, accounts.get_profile(db, user_id))


@router.post("/cart/items")
def change_cart(user_id: UserId, body: CartChange) -> CartOut:
    with transaction() as db:
        return cart.change(db, accounts.get_profile(db, user_id), body.dish_id, body.quantity, body.mode)


@router.delete("/cart")
def empty_cart(user_id: UserId) -> CartOut:
    with transaction() as db:
        return cart.empty(db, accounts.get_profile(db, user_id))


@router.post("/orders/preview")
def preview_order(user_id: UserId, body: Limits | None = None) -> PreviewOut:
    with transaction() as db:
        return checkout.preview(db, accounts.get_profile(db, user_id), body or Limits())


@router.post("/orders")
def place_order(user_id: UserId, body: PlaceIn) -> PlaceOut:
    with transaction() as db:
        return checkout.place(db, accounts.get_profile(db, user_id), body.confirmation_id)


@router.get("/orders")
def list_orders(user_id: UserId) -> list[OrderOut]:
    with transaction() as db:
        return orders.history(db, user_id)


@router.get("/orders/{order_id}")
def track_order(user_id: UserId, order_id: str) -> OrderOut:
    with transaction() as db:
        return orders.track(db, user_id, order_id)


@router.post("/orders/{order_id}/cancel")
def cancel_order(user_id: UserId, order_id: str) -> OrderOut:
    with transaction() as db:
        return orders.cancel(db, user_id, order_id)


@router.get("/orders/{order_id}/stream")
async def stream_order(user_id: UserId, order_id: str) -> StreamingResponse:
    """Server-sent events: one message each time the order reaches a new stage, then the stream ends."""

    def load() -> OrderOut:
        with transaction() as db:
            return orders.track(db, user_id, order_id)

    first = await run_in_threadpool(load)  # raises 404 before the stream starts

    async def updates() -> AsyncIterator[str]:
        order, sent = first, None
        while True:
            if order.status != sent:
                sent = order.status
                yield f"event: order\ndata: {order.model_dump_json()}\n\n"
            else:
                yield ": keep-alive\n\n"
            if order.status in orders.FINAL:
                return
            await asyncio.sleep(2)
            order = await run_in_threadpool(load)

    return StreamingResponse(updates(), media_type="text/event-stream", headers={"Cache-Control": "no-cache"})
