"""Restaurant search and menus."""

import difflib
import re
from collections import Counter, defaultdict
from typing import Literal

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app import geo
from app.errors import DomainError
from app.models import Dish, Profile, Restaurant, utcnow
from app.money import to_paise, to_rupees
from app.schemas import DishAt, DishOut, Limits, MenuOut, RestaurantHit, RestaurantOut, SearchOut
from app.services.rules import Rules, accepting_orders
from app.services.taste import RATING_BOOST, usual_cuisines, usual_dish_ids

SortBy = Literal["best_match", "price", "eta", "rating"]
DISHES_PER_RESTAURANT = 3
STOPWORDS = {"a", "an", "the", "some", "any", "and", "with", "from", "for", "of", "in", "food", "dish", "restaurant"}


def words(text: str) -> set[str]:
    """Lower-case words without plural 's', so 'biryanis' matches 'Biryani'."""
    found = re.findall(r"[a-z0-9]+", text.lower())
    return {w.removesuffix("s") if len(w) > 3 else w for w in found} - STOPWORDS


def distance_to(rules: Rules, restaurant: Restaurant) -> float:
    return geo.distance_km(rules.delivery_point, geo.Point(restaurant.lat, restaurant.lng))


def dish_out(dish: Dish, rules: Rules, km: float) -> DishOut:
    problems = rules.violations(dish)
    return DishOut(
        id=dish.id,
        name=dish.name,
        veg_type=dish.veg_type,
        jain_friendly=dish.jain_friendly,
        spice_level=dish.spice_level,
        allergens=dish.allergens,
        price=to_rupees(dish.price_paise),
        rating=dish.rating,
        eta_minutes=geo.eta_minutes(dish.prep_minutes, km),
        allowed=not problems,
        blocked_reasons=[p.message for p in problems],
    )


def dish_at(dish: Dish, rules: Rules) -> DishAt:
    place = dish.restaurant
    fields = dish_out(dish, rules, distance_to(rules, place)).model_dump()
    return DishAt(**fields, restaurant_id=place.id, restaurant=place.name)


def usual_dishes(db: Session, profile: Profile, rules: Rules) -> list[DishAt]:
    """The dishes this user keeps ordering that they can still have now, here, under today's rules."""
    found = (db.get_one(Dish, dish_id) for dish_id in usual_dish_ids(db, profile))
    now = utcnow()
    return [
        dish_at(d, rules)
        for d in found
        if not rules.violations(d) and accepting_orders(d.restaurant, now) and d.restaurant.city == profile.city
    ]


def restaurant_fields(restaurant: Restaurant, km: float) -> dict[str, object]:
    # `description` is left out on purpose: it is untrusted text and adds nothing to cuisine + city.
    return {
        "id": restaurant.id,
        "name": restaurant.name,
        "city": restaurant.city,
        "cuisine": restaurant.cuisine,
        "rating": restaurant.rating,
        "price_band": restaurant.price_band,
        "is_open": restaurant.is_open,
        "open_hours": restaurant.open_hours,
        "distance_km": round(km, 1),
    }


def _find_cuisine(db: Session, cuisine: str) -> str:
    known = db.scalars(select(Restaurant.cuisine).distinct().order_by(Restaurant.cuisine)).all()
    for name in known:
        if words(name) == words(cuisine):
            return name
    raise DomainError("UNKNOWN_CUISINE", f"Cuisines are: {', '.join(known)}.", 422, supported=list(known))


def _matches(wanted: set[str], dish: Dish, place: Restaurant) -> bool:
    """All words must fit one name. Mixing names would let "chicken biryani" find a chicken roll at
    Biryani Express, and a single word is never enough to mean a restaurant ("dosa" is not Dosa Cafe).
    """
    if wanted <= words(dish.name) or wanted <= words(place.cuisine):
        return True
    return len(wanted) >= 2 and wanted <= words(place.name)


def _similar_names(query: str, names: list[str]) -> list[str]:
    """Restaurant names end in a unique number, so a matching number is the strongest hint."""
    numbers = set(re.findall(r"\d+", query))
    same_number = [n for n in names if n.split()[-1] in numbers]
    return same_number or difflib.get_close_matches(query, names, n=3, cutoff=0.6)


def search(
    db: Session,
    profile: Profile,
    *,
    query: str | None = None,
    cuisine: str | None = None,
    max_price: float | None = None,
    min_rating: float | None = None,
    max_eta_minutes: int | None = None,
    min_spice: int | None = None,
    max_spice: int | None = None,
    diet: str | None = None,
    avoid_allergens: list[str] | None = None,
    sort_by: SortBy = "best_match",
    limit: int = 5,
) -> SearchOut:
    """Find open restaurants in the user's city that have allowed dishes matching every filter.

    A city holds at most 500 dishes, so rows are filtered in Python. That lets search use the very
    same `check_dish` as the cart instead of a second copy of the safety rules written in SQL.
    """
    rules = Rules.build(profile, Limits(diet=diet, avoid_allergens=avoid_allergens or []))
    wanted = words(query or "")
    price_cap = to_paise(max_price) if max_price is not None else None
    cuisine_name = _find_cuisine(db, cuisine) if cuisine else None

    rows = db.scalars(
        select(Dish)
        .join(Dish.restaurant)
        .options(joinedload(Dish.restaurant))
        .where(Restaurant.city == profile.city)
        .order_by(Dish.id)
    ).all()

    now = utcnow()
    kept: dict[str, list[DishOut]] = defaultdict(list)
    places: dict[str, tuple[Restaurant, float]] = {}
    excluded: Counter[str] = Counter()
    for dish in rows:
        place = dish.restaurant
        if cuisine_name and place.cuisine != cuisine_name:
            continue
        if not _matches(wanted, dish, place):
            continue
        if place.id not in places:
            places[place.id] = (place, distance_to(rules, place))
        option = dish_out(dish, rules, places[place.id][1])
        reasons = {v.code for v in rules.violations(dish)}
        if not accepting_orders(place, now):
            reasons.add("RESTAURANT_CLOSED")
        if price_cap is not None and dish.price_paise > price_cap:
            reasons.add("OVER_PRICE")
        if min_rating is not None and place.rating < min_rating:
            reasons.add("LOW_RATING")
        if max_eta_minutes is not None and option.eta_minutes > max_eta_minutes:
            reasons.add("TOO_SLOW")
        if min_spice is not None and dish.spice_level < min_spice:
            reasons.add("NOT_SPICY_ENOUGH")
        if max_spice is not None and dish.spice_level > max_spice:
            reasons.add("TOO_SPICY")
        if reasons:
            excluded.update(reasons)
        else:
            kept[place.id].append(option)

    usual = usual_cuisines(db, profile)

    def dish_key(d: DishOut, boost: float = 0) -> tuple[float, ...]:
        if sort_by == "price":
            return (d.price, -d.rating)
        if sort_by == "eta":
            return (d.eta_minutes, -d.rating)
        if sort_by == "rating":
            return (-d.rating, d.eta_minutes)
        # best_match: rating first, minus one tenth of a star for every 10 minutes of waiting
        return (-(d.rating + boost - d.eta_minutes / 100), d.price)

    hits = []
    for place_id, dishes in kept.items():
        place, km = places[place_id]
        best = sorted(dishes, key=dish_key)[:DISHES_PER_RESTAURANT]
        hits.append(RestaurantHit(**restaurant_fields(place, km), matching_dishes=best))
    hits.sort(key=lambda h: (*dish_key(h.matching_dishes[0], RATING_BOOST * (h.cuisine in usual)), h.id))

    names = {r.name for r in (d.restaurant for d in rows)}
    allowed_here = {
        d.name.split(" (")[0] for d in rows if not rules.violations(d) and accepting_orders(d.restaurant, now)
    }
    no_name_fits = bool(wanted) and not places
    return SearchOut(
        city=profile.city,
        total_restaurants=len(hits),
        total_dishes=sum(len(d) for d in kept.values()),
        restaurants=hits[:limit],
        excluded=dict(excluded),
        usual_cuisines=usual,
        usual_dishes=usual_dishes(db, profile, rules),
        did_you_mean=_similar_names(query, sorted(names)) if query and no_name_fits else [],
        dishes_here=sorted(allowed_here) if no_name_fits else [],
    )


def menu(db: Session, profile: Profile, restaurant_id: str) -> MenuOut:
    restaurant = db.get(Restaurant, restaurant_id.strip().upper())
    if restaurant is None:
        raise DomainError("RESTAURANT_NOT_FOUND", "There is no restaurant with that id.", 404)
    rules = Rules.build(profile)
    km = distance_to(rules, restaurant)
    dishes = db.scalars(select(Dish).where(Dish.restaurant_id == restaurant.id).order_by(Dish.id))
    options = sorted((dish_out(d, rules, km) for d in dishes), key=lambda d: not d.allowed)
    return MenuOut(restaurant=RestaurantOut(**restaurant_fields(restaurant, km)), dishes=options)
