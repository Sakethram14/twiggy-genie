"""What the app suggests before the user asks: food for this time of day, and their usual."""

from collections import Counter

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.meals import SUITS, meal_at
from app.models import Dish, Profile, Restaurant, utcnow
from app.schemas import CuisineOut, HomeOut, RestaurantOut
from app.services import catalog
from app.services.rules import Rules, accepting_orders

HOW_MANY = 6


def home(db: Session, profile: Profile) -> HomeOut:
    now, rules = utcnow(), Rules.build(profile)
    meal = meal_at(now)
    places = db.scalars(select(Restaurant).where(Restaurant.city == profile.city).order_by(Restaurant.rating.desc()))
    open_now: list[Restaurant] = []
    closed: list[Restaurant] = []
    for place in places:
        (open_now if accepting_orders(place, now) else closed).append(place)

    dishes = db.scalars(
        select(Dish)
        .options(joinedload(Dish.restaurant))
        .where(Dish.restaurant_id.in_([p.id for p in open_now]))
        .order_by(Dish.rating.desc(), Dish.price_paise, Dish.id)
    )
    picked: dict[str, Dish] = {}  # one of each kind, so the row is not six dosas
    restaurants: Counter[str] = Counter()
    for dish in dishes:
        kind = dish.name.split(" (")[0]
        if (
            kind in SUITS[meal]
            and kind not in picked
            and restaurants[dish.restaurant_id] < 2
            and not rules.violations(dish)
        ):
            picked[kind] = dish
            restaurants[dish.restaurant_id] += 1
    return HomeOut(
        city=profile.city,
        meal=meal,
        for_now=[catalog.dish_at(d, rules) for d in list(picked.values())[:HOW_MANY]],
        usual_dishes=catalog.usual_dishes(db, profile, rules),
        cuisines=[CuisineOut(name=n, restaurants=c) for n, c in sorted(Counter(p.cuisine for p in open_now).items())],
        closed=[RestaurantOut(**catalog.restaurant_fields(p, catalog.distance_to(rules, p))) for p in closed],
    )
