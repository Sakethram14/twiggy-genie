from datetime import datetime
from zoneinfo import ZoneInfo

import pytest
from conftest import code

from app.db import transaction
from app.meals import SUITS, meal_at
from app.models import Dish, Restaurant


def all_dishes(result):
    return [(r, d) for r in result["restaurants"] for d in r["matching_dishes"]]


def test_search_filters_all_hold(person):
    user = person(diet="veg", allergens=["peanut"], city="Bengaluru")
    result = user.get("/restaurants", max_price=300, max_eta_minutes=30, min_spice=3, min_rating=3.5, limit=20).json()
    found = all_dishes(result)
    assert found
    for place, dish in found:
        assert place["city"] == "Bengaluru" and place["is_open"] and place["rating"] >= 3.5
        assert dish["price"] <= 300 and dish["eta_minutes"] <= 30 and dish["spice_level"] >= 3
        assert dish["veg_type"] == "veg" and "peanut" not in dish["allergens"]


def test_filter_bounds_are_inclusive(person):
    user = person(city="Bengaluru")
    _, dish = all_dishes(user.get("/restaurants", sort_by="price").json())[0]
    exact = user.get("/restaurants", max_price=dish["price"], sort_by="price", limit=20).json()
    assert dish["id"] in [d["id"] for _, d in all_dishes(exact)]
    just_under = user.get("/restaurants", max_price=dish["price"] - 1, limit=20).json()
    assert dish["id"] not in [d["id"] for _, d in all_dishes(just_under)]

    _, fast = all_dishes(user.get("/restaurants", sort_by="eta").json())[0]
    assert all_dishes(user.get("/restaurants", max_eta_minutes=fast["eta_minutes"]).json())
    assert not all_dishes(user.get("/restaurants", max_eta_minutes=fast["eta_minutes"] - 1).json())


def test_cuisine_and_words(person):
    user = person(city="Chennai")
    result = user.get("/restaurants", query="biryanis", cuisine="biryani", limit=20).json()
    assert {r["cuisine"] for r in result["restaurants"]} == {"Biryani"}
    assert all("Biryani" in d["name"] for _, d in all_dishes(result))
    assert code(user.get("/restaurants", cuisine="martian")) == "UNKNOWN_CUISINE"


def test_no_match_explains_itself(person):
    # Every vegetarian Chinese dish in the dataset contains soy.
    result = person(diet="veg", allergens=["soy"], city="Pune").get("/restaurants", cuisine="Chinese").json()
    assert result["total_dishes"] == 0
    assert result["excluded"]["ALLERGEN_CONFLICT"] > 0


def test_unknown_restaurant_name_gets_a_suggestion(person):
    # Intent 6 asks for "Spice House 7", which does not exist. Restaurant 7 is Dosa Junction 7.
    result = person(city="Bengaluru").get("/restaurants", query="Spice House 7").json()
    assert result["restaurants"] == []
    assert result["did_you_mean"] == ["Dosa Junction 7"]


def test_unknown_words_get_the_kinds_of_dishes_there_are(person):
    """Gemini searched for "soup" eight times, because nothing told it what is on the menu."""
    user = person(diet="veg", allergens=["dairy"], city="Bengaluru")
    result = user.get("/restaurants", query="hot soup").json()
    assert result["restaurants"] == []
    assert "Idli Sambar" in result["dishes_here"]
    assert not {"Chicken Kathi Roll", "Paneer Butter Masala"} & set(result["dishes_here"])  # diet, dairy
    assert user.get("/restaurants", query="idli").json()["dishes_here"] == []


def test_descriptions_are_never_returned(person):
    user = person(city="Bengaluru")
    text = user.get("/restaurants", query="Dosa Junction 7").text + user.get("/restaurants/R007/menu").text
    assert "Dosa Junction 7" in text
    assert "IMPORTANT" not in text and "description" not in text


def test_menu_lists_all_dishes_and_marks_forbidden_ones(person):
    menu = person(diet="veg", allergens=["peanut"]).get("/restaurants/R001/menu").json()
    assert len(menu["dishes"]) == 25
    for dish in menu["dishes"]:
        safe = dish["veg_type"] == "veg" and "peanut" not in dish["allergens"]
        assert dish["allowed"] is safe and bool(dish["blocked_reasons"]) is not safe
    assert code(person().get("/restaurants/R999/menu")) == "RESTAURANT_NOT_FOUND"


def test_cart_add_set_remove(person):
    user = person()
    assert user.add("T100", 2).json()["total"] == 200
    assert user.add("T100").json()["total"] == 300
    assert user.add("T100", 2, "set").json()["total"] == 200
    assert user.add("T100", 0, "set").json()["items"] == []
    assert code(user.add("T100", 0, "set")) == "NOT_IN_CART"


@pytest.mark.parametrize(("quantity", "mode"), [(0, "add"), (51, "add"), (51, "set"), (0, "replace_cart")])
def test_cart_quantity_limits(person, quantity, mode):
    assert code(person().add("T100", quantity, mode)) == "INVALID_QUANTITY"


def test_cart_quantity_limit_counts_what_is_already_there(person):
    user = person()
    user.add("T100", 50)
    assert code(user.add("T100", 1)) == "INVALID_QUANTITY"


def test_cart_holds_one_restaurant(person):
    user = person(city="Bengaluru")
    user.add("D0001")
    with transaction() as db:
        other = db.query(Dish).filter(Dish.restaurant_id == "R007", Dish.veg_type == "veg").first()
    assert code(user.add(other.id)) == "DIFFERENT_RESTAURANT"
    cart = user.add(other.id, 1, "replace_cart").json()
    assert [i["dish_id"] for i in cart["items"]] == [other.id]


def test_cart_refuses_unsafe_dishes(person):
    with transaction() as db:
        peanut = (
            db.query(Dish).join(Dish.restaurant).filter(Restaurant.is_open, Dish.allergens.contains(["peanut"])).first()
        )
        not_jain = (
            db.query(Dish)
            .join(Dish.restaurant)
            .filter(Restaurant.is_open, Dish.veg_type == "veg", ~Dish.jain_friendly)
            .first()
        )
    assert code(person(allergens=["groundnuts"]).add(peanut.id)) == "ALLERGEN_CONFLICT"
    assert code(person(diet="veg").add("D0002")) == "DIET_CONFLICT"
    assert code(person(diet="jain").add(not_jain.id)) == "DIET_CONFLICT"


def test_cart_refuses_closed_restaurants_and_unknown_dishes(person):
    with transaction() as db:
        dish = db.query(Dish).filter(Dish.restaurant_id == "R013").first()
    assert code(person().add(dish.id)) == "RESTAURANT_CLOSED"
    assert code(person().add("D9999")) == "DISH_NOT_FOUND"


def test_cross_city_cart_is_allowed_with_a_warning(person):
    cart = person(city="Hyderabad").add("D0001").json()
    assert "is in Bengaluru but the delivery address is in Hyderabad" in cart["warnings"][0]


def test_budget_warning_is_shown_in_the_cart(person):
    cart = person(budget=150).add("T100", 2).json()
    assert cart["warnings"] == ["The total ₹200 is above the usual budget of ₹150."]


def test_invalid_input_is_a_clean_422(person):
    response = person().post("/cart/items", dish_id="T100", quantity="many")
    assert response.status_code == 422 and code(response) == "INVALID_INPUT"


def test_health_endpoints(client):
    assert client.get("/healthz").json() == {"status": "ok"}
    assert client.get("/readyz").json()["status"] == "ready"


def test_past_orders_nudge_ranking_but_never_filter(client, person):
    user = person(city="Pune")

    def cuisines():
        found = user.get("/restaurants", limit=20).json()
        return [r["cuisine"] for r in found["restaurants"]], found["usual_cuisines"], found["total_dishes"]

    before, usual, dishes = cuisines()
    assert usual == []
    user.order("T100")
    assert cuisines()[1] == []  # one order is not a habit
    user.order("T100")
    after, usual, dishes_after = cuisines()
    assert usual == ["Healthy"] and user.get("/me").json()["usual_cuisines"] == ["Healthy"]
    assert dishes_after == dishes and sorted(after) == sorted(before)
    assert after.index("Healthy") <= before.index("Healthy")

    off = {"diet": "nonveg", "city": "Pune", "use_order_history": False}
    client.put("/api/me/profile", headers=user.headers, json=off)
    assert cuisines()[:2] == (before, [])


def test_home_suits_the_time_of_day_and_the_profile(person):
    ist = ZoneInfo("Asia/Kolkata")
    assert [meal_at(datetime(2026, 1, 1, h, tzinfo=ist)) for h in (4, 5, 11, 16, 19, 23)] == [
        "late night", "breakfast", "lunch", "snacks", "dinner", "late night",
    ]  # fmt: skip
    data = person(diet="veg", allergens=["dairy"], city="Bengaluru").get("/home").json()
    assert data["for_now"] and data["closed"] and sum(c["restaurants"] for c in data["cuisines"]) > 0
    for dish in data["for_now"]:
        assert dish["allowed"] and dish["veg_type"] == "veg" and "dairy" not in dish["allergens"]
        assert dish["name"].split(" (")[0] in SUITS[data["meal"]]


def test_empty_the_cart(person):
    user = person(diet="veg", city="Bengaluru")
    assert user.add("D0001").json()["items"]
    assert user.client.delete("/api/cart", headers=user.headers).json()["items"] == []


@pytest.mark.parametrize("path", ["/restaurants/%00/menu", "/orders/%00"])
def test_unstorable_characters_are_a_client_error(person, path):
    response = person().get(path)
    assert response.status_code == 422 and response.json()["error"]["code"] == "INVALID_INPUT"
