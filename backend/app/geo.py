"""Cities and the delivery-time estimate.

ETA = kitchen preparation time + travel time. Travel time is an estimate: straight-line distance
times a detour factor, at a fixed average rider speed. It is not road routing.
"""

import math
from dataclasses import dataclass

from app.config import get_settings
from app.errors import DomainError

EARTH_RADIUS_KM = 6371.0
# A saved map pin further than this from the city centre is a mistake, not an address.
MAX_KM_FROM_CENTRE = 60.0


@dataclass(frozen=True)
class Point:
    lat: float
    lng: float


# Public city-centre coordinates. Used when a profile has a city but no map pin.
CITY_CENTRES = {
    "Bengaluru": Point(12.9716, 77.5946),
    "Mumbai": Point(19.0760, 72.8777),
    "Delhi": Point(28.6139, 77.2090),
    "Hyderabad": Point(17.3850, 78.4867),
    "Chennai": Point(13.0827, 80.2707),
    "Pune": Point(18.5204, 73.8567),
}

CITY_ALIASES = {"bangalore": "Bengaluru", "bombay": "Mumbai", "new delhi": "Delhi", "madras": "Chennai"}


def normalize_city(raw: str) -> str:
    key = " ".join(raw.lower().split())
    by_lower = {name.lower(): name for name in CITY_CENTRES}
    city = by_lower.get(key) or CITY_ALIASES.get(key)
    if city is None:
        raise DomainError(
            "UNSUPPORTED_CITY",
            f"Twiggy delivers in {', '.join(CITY_CENTRES)}.",
            422,
            supported=list(CITY_CENTRES),
        )
    return city


def distance_km(a: Point, b: Point) -> float:
    """Great-circle distance (haversine formula)."""
    lat1, lat2 = math.radians(a.lat), math.radians(b.lat)
    half_dlat = (lat2 - lat1) / 2
    half_dlng = math.radians(b.lng - a.lng) / 2
    h = math.sin(half_dlat) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(half_dlng) ** 2
    return 2 * EARTH_RADIUS_KM * math.asin(math.sqrt(h))


def travel_minutes(km: float) -> int:
    """Rounded up, so we never promise a faster delivery than the model gives."""
    settings = get_settings()
    return math.ceil(km * settings.road_detour_factor / settings.rider_speed_kmph * 60)


def eta_minutes(prep_minutes: int, km: float) -> int:
    return prep_minutes + travel_minutes(km)


def check_pin(city: str, lat: float | None, lng: float | None) -> Point:
    """Validate an optional map pin and return the delivery point to use."""
    centre = CITY_CENTRES[city]
    if lat is None or lng is None:
        return centre
    pin = Point(lat, lng)
    if distance_km(pin, centre) > MAX_KM_FROM_CENTRE:
        raise DomainError("ADDRESS_OUTSIDE_CITY", f"That location is not in {city}.", 422)
    return pin
