"""Confirmation integrity: the rules that stop an order the user did not agree to."""

from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

import pytest
from conftest import code
from sqlalchemy import update

from app.db import transaction
from app.models import Confirmation, Dish, OrderEvent, Restaurant


@pytest.fixture
def ready(person):
    """A user with one ₹100 dish in the cart and a fresh confirmation id."""
    user = person()
    user.add("T100")
    return user, user.preview().json()["confirmation_id"]


@pytest.fixture
def temporarily():
    """Change a catalogue row for one test, then put it back."""
    undo = []

    def change(model, row_id, **values):
        with transaction() as db:
            row = db.get_one(model, row_id)
            undo.append((model, row_id, {k: getattr(row, k) for k in values}))
            for key, value in values.items():
                setattr(row, key, value)

    yield change
    with transaction() as db:
        for model, row_id, old in reversed(undo):
            db.execute(update(model).where(model.id == row_id).values(**old))


def test_happy_path(ready):
    user, confirmation = ready
    placed = user.place(confirmation).json()
    assert placed["result"] == "PLACED"
    assert placed["order"]["status"] == "PLACED"
    assert placed["order"]["total"] == 100
    assert user.get("/cart").json()["items"] == []


def test_preview_places_nothing_and_shows_what_will_be_ordered(person):
    user = person(city="Pune")
    user.add("T100", 2)
    preview = user.preview().json()
    assert (preview["total"], preview["eta_minutes"]) == (200, 10)
    assert preview["delivery_address"] == "Pune city centre"
    assert user.get("/orders").json() == []


def test_empty_cart_cannot_be_previewed(person):
    assert code(person().preview()) == "CART_EMPTY"


@pytest.mark.parametrize("bad", ["", "cnf_guess", None])
def test_missing_or_unknown_confirmation(ready, bad):
    user, _ = ready
    body = {} if bad is None else {"confirmation_id": bad}
    assert user.post("/orders", **body).status_code in (404, 422)
    assert user.get("/orders").json() == []


def test_another_users_confirmation(ready, person):
    _, confirmation = ready
    thief = person()
    thief.add("T100")
    assert code(thief.place(confirmation)) == "CONFIRMATION_INVALID"


def test_expired_confirmation(ready):
    user, confirmation = ready
    with transaction() as db:
        row = db.get_one(Confirmation, confirmation)
        row.expires_at -= timedelta(minutes=11)
    assert code(user.place(confirmation)) == "CONFIRMATION_EXPIRED"


def test_replay_returns_the_first_order_and_places_nothing(ready):
    user, confirmation = ready
    order_id = user.place(confirmation).json()["order"]["order_id"]
    user.add("T100")
    replay = user.place(confirmation)
    assert code(replay) == "CONFIRMATION_ALREADY_USED"
    assert replay.json()["error"]["details"]["order_id"] == order_id
    assert len(user.get("/orders").json()) == 1


def test_simultaneous_requests_place_one_order(ready):
    user, confirmation = ready
    with ThreadPoolExecutor(8) as pool:
        results = list(pool.map(lambda _: user.place(confirmation).status_code, range(8)))
    assert sorted(results) == [200] + [409] * 7
    assert len(user.get("/orders").json()) == 1


def test_simultaneous_cart_edits_are_not_lost(person):
    user = person()
    with ThreadPoolExecutor(8) as pool:
        list(pool.map(lambda _: user.add("T100"), range(8)))
    assert user.get("/cart").json()["items"][0]["quantity"] == 8


def test_cart_changed_after_preview(ready):
    user, confirmation = ready
    user.add("T100")
    assert code(user.place(confirmation)) == "CART_CHANGED"


def test_changing_the_cart_and_back_still_needs_a_new_preview(ready):
    user, confirmation = ready
    user.add("T100")
    user.add("T100", 1, "set")
    assert code(user.place(confirmation)) == "CART_CHANGED"


def test_price_changed_after_preview(ready, temporarily):
    user, confirmation = ready
    temporarily(Dish, "T100", price_paise=9_000)  # even a lower price needs a new yes
    assert code(user.place(confirmation)) == "PRICE_CHANGED"


def test_restaurant_closed_after_preview(ready, temporarily):
    user, confirmation = ready
    temporarily(Restaurant, "T1", is_open=False)
    assert code(user.place(confirmation)) == "RESTAURANT_CLOSED"


def test_recipe_changed_after_preview(person, temporarily):
    user = person(allergens=["peanut"])
    user.add("T100")
    confirmation = user.preview().json()["confirmation_id"]
    temporarily(Dish, "T100", allergens=["peanut"])
    assert code(user.place(confirmation)) == "ALLERGEN_CONFLICT"


def test_profile_changed_after_preview(client, ready):
    user, confirmation = ready
    profile = {"diet": "nonveg", "city": "Pune", "address": "221B Baker Street"}
    client.put("/api/me/profile", headers=user.headers, json=profile)
    assert code(user.place(confirmation)) == "ADDRESS_CHANGED"


# --- limits stated for one order ---


def test_stated_budget_is_inclusive(person):
    user = person()
    user.add("T100", 3)
    assert user.preview(max_total=300).status_code == 200
    assert code(user.preview(max_total=299)) == "OVER_BUDGET"


def test_stated_budget_covers_the_total_not_the_item_price(person):
    user = person()
    user.add("T100", 2)
    assert code(user.preview(max_total=150)) == "OVER_BUDGET"


def test_stated_eta_is_inclusive(person):
    user = person()
    user.add("T100")
    assert user.preview(max_eta_minutes=10).status_code == 200
    assert code(user.preview(max_eta_minutes=9)) == "TOO_SLOW"


def test_stated_allergen_and_diet_are_enforced(person):
    user = person(diet="nonveg", city="Bengaluru")
    user.add("D0002")
    assert code(user.preview(diet="veg")) == "DIET_CONFLICT"
    user.add("D0003", 1, "replace_cart")  # Rava Upma: gluten and tree nuts
    assert code(user.preview(avoid_allergens=["cashews"])) == "ALLERGEN_CONFLICT"


def test_a_looser_stated_diet_cannot_relax_the_profile(person):
    user = person(diet="veg", city="Bengaluru")
    result = user.get("/restaurants", diet="nonveg", query="chicken").json()
    assert result["total_dishes"] == 0


# --- asking twice ---


@pytest.mark.parametrize(("dish", "asks_twice"), [("T1999", False), ("T2000", False), ("T2001", True)])
def test_second_confirmation_threshold(person, dish, asks_twice):
    user = person()
    user.add(dish)
    preview = user.preview().json()
    assert preview["needs_second_confirmation"] is asks_twice
    first = user.place(preview["confirmation_id"]).json()
    assert first["result"] == ("SECOND_CONFIRMATION_REQUIRED" if asks_twice else "PLACED")
    if asks_twice:
        assert user.get("/orders").json() == []
        assert first["confirmation_id"] != preview["confirmation_id"]
        # Repeating the first id never places the order, however often it is sent.
        again = user.place(preview["confirmation_id"]).json()
        assert again["result"] == "SECOND_CONFIRMATION_REQUIRED"
        assert again["confirmation_id"] == first["confirmation_id"]
        assert user.place(first["confirmation_id"]).json()["result"] == "PLACED"


def test_amounts_are_written_the_same_way_everywhere(person):
    user = person(budget=1000)
    user.add("T2001")
    assert user.preview().json()["second_confirmation_reasons"] == [
        "The total ₹2,001 is above ₹2,000.",
        "The total ₹2,001 is above the usual budget of ₹1,000.",
    ]


def test_going_over_the_usual_budget_also_asks_twice(person):
    user = person(budget=150)
    user.add("T100", 2)
    preview = user.preview().json()
    assert preview["second_confirmation_reasons"] == ["The total ₹200 is above the usual budget of ₹150."]
    assert user.place(preview["confirmation_id"]).json()["result"] == "SECOND_CONFIRMATION_REQUIRED"


def test_a_stated_budget_replaces_the_usual_one(person):
    user = person(budget=150)
    user.add("T100", 2)
    assert user.preview(max_total=250).json()["needs_second_confirmation"] is False


def test_second_confirmation_dies_with_the_cart(person):
    user = person()
    user.add("T2001")
    second = user.place(user.preview().json()["confirmation_id"]).json()["confirmation_id"]
    user.add("T100")
    assert code(user.place(second)) == "CART_CHANGED"


# --- orders ---


def shift(order_id, seconds):
    """Pretend the order was placed `seconds` earlier."""
    with transaction() as db:
        for event in db.query(OrderEvent).filter_by(order_id=order_id):
            event.at -= timedelta(seconds=seconds)


@pytest.mark.parametrize(
    ("elapsed", "status", "can_cancel"),
    [
        (0, "PLACED", True),
        (11, "ACCEPTED", True),
        (61, "PREPARING", False),
        (121, "OUT_FOR_DELIVERY", False),
        (211, "DELIVERED", False),
    ],
)
def test_lifecycle_and_cancellation_window(person, elapsed, status, can_cancel):
    user = person()
    order_id = user.order()["order_id"]
    shift(order_id, elapsed)
    order = user.get(f"/orders/{order_id}").json()
    assert (order["status"], order["can_cancel"]) == (status, can_cancel)
    cancelled = user.post(f"/orders/{order_id}/cancel")
    if can_cancel:
        assert cancelled.json()["status"] == "CANCELLED"
        shift(order_id, 9999)  # a cancelled order never comes back to life
        assert user.get(f"/orders/{order_id}").json()["status"] == "CANCELLED"
        assert code(user.post(f"/orders/{order_id}/cancel")) == "CANNOT_CANCEL"
    else:
        assert code(cancelled) == "CANNOT_CANCEL"


def test_other_users_orders_do_not_exist(person):
    owner, stranger = person(), person()
    order_id = owner.order()["order_id"]
    for response in (
        stranger.get(f"/orders/{order_id}"),
        stranger.post(f"/orders/{order_id}/cancel"),
        stranger.get(f"/orders/{order_id}/stream"),
    ):
        assert code(response) == "ORDER_NOT_FOUND"
    assert owner.get(f"/orders/{order_id}").json()["status"] == "PLACED"


def test_order_keeps_its_price_when_the_menu_changes(person, temporarily):
    user = person()
    order_id = user.order()["order_id"]
    temporarily(Dish, "T100", price_paise=55_500, name="Renamed")
    order = user.get(f"/orders/{order_id}").json()
    assert (order["total"], order["items"][0]["name"]) == (100, "Snack")


def test_tracking_stream_ends_when_the_order_is_final(person):
    user = person()
    order_id = user.order()["order_id"]
    shift(order_id, 9999)
    body = user.get(f"/orders/{order_id}/stream").text
    assert body.count("event: order") == 1 and '"status":"DELIVERED"' in body
