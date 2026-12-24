"""Combine the saved profile with limits stated for one request.

Limits only ever tighten: diets are all enforced together, allergens are added together.
"""

from dataclasses import dataclass
from datetime import datetime
from zoneinfo import ZoneInfo

from app.config import get_settings
from app.geo import Point
from app.guardrails import Violation, check_dish, normalize_allergens, normalize_diet
from app.models import Dish, Profile, Restaurant
from app.money import to_paise
from app.schemas import Limits

INDIA = ZoneInfo("Asia/Kolkata")


@dataclass(frozen=True)
class Rules:
    diets: tuple[str, ...]
    avoid: frozenset[str]
    delivery_point: Point
    max_total_paise: int | None = None
    max_eta_minutes: int | None = None

    @classmethod
    def build(cls, profile: Profile, limits: Limits | None = None) -> "Rules":
        limits = limits or Limits()
        extra_diet = (normalize_diet(limits.diet),) if limits.diet else ()
        return cls(
            diets=(profile.diet, *extra_diet),
            avoid=frozenset(profile.allergens) | frozenset(normalize_allergens(limits.avoid_allergens)),
            delivery_point=Point(profile.lat, profile.lng),
            max_total_paise=to_paise(limits.max_total) if limits.max_total is not None else None,
            max_eta_minutes=limits.max_eta_minutes,
        )

    def violations(self, dish: Dish) -> list[Violation]:
        return check_dish(dish, self.diets, self.avoid)


def within_open_hours(open_hours: str, now: datetime) -> bool:
    """'18:00-02:00' runs past midnight, so closing before opening means the range wraps."""
    opens, closes = open_hours.split("-")
    clock = now.astimezone(INDIA).strftime("%H:%M")
    if opens <= closes:
        return opens <= clock < closes
    return clock >= opens or clock < closes


def accepting_orders(restaurant: Restaurant, now: datetime) -> bool:
    if not restaurant.is_open:
        return False
    return not get_settings().enforce_open_hours or within_open_hours(restaurant.open_hours, now)
