"""Typed inputs and outputs, shared by the REST API and the MCP tools.

All prices are rupees. The MCP server publishes these models as its tools' output schemas.
"""

from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints

from app.guardrails import ALLERGENS

OrderStatus = Literal["PLACED", "ACCEPTED", "PREPARING", "OUT_FOR_DELIVERY", "DELIVERED", "CANCELLED"]
Rupees = int | float
ShortText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
Email = Annotated[
    str,
    StringConstraints(strip_whitespace=True, to_lower=True, max_length=254, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$"),
]
Budget = Annotated[Rupees, Field(gt=0, le=100_000)]


# --- accounts ---


class ProfileIn(BaseModel):
    diet: ShortText
    city: ShortText
    allergens: list[ShortText] = Field(default_factory=list, max_length=20)
    budget: Budget | None = None
    address: Annotated[str, StringConstraints(strip_whitespace=True, max_length=300)] = ""
    lat: float | None = Field(default=None, ge=-90, le=90)
    lng: float | None = Field(default=None, ge=-180, le=180)
    use_order_history: bool = True


class AccountIn(BaseModel):
    email: Email
    password: Annotated[str, StringConstraints(min_length=8, max_length=128)]
    name: ShortText


class SignupIn(AccountIn, ProfileIn):
    pass


class LoginIn(BaseModel):
    email: Email
    password: Annotated[str, StringConstraints(max_length=128)]


class TokenOut(BaseModel):
    token: str


class ProfileOut(BaseModel):
    diet: str
    city: str
    allergens: list[str]
    budget: Rupees | None
    address: str
    lat: float
    lng: float
    use_order_history: bool


class MeOut(BaseModel):
    name: str
    email: str | None
    profile: ProfileOut
    usual_cuisines: list[str] = Field(description="Learned from past orders. Empty when history is off.")


# --- request-scoped limits ---


class Limits(BaseModel):
    """Limits the user stated for this order. They can only tighten the saved profile, never relax it."""

    max_total: Budget | None = Field(None, description="Hard cap in rupees for the whole order, inclusive.")
    max_eta_minutes: int | None = Field(None, ge=1, le=600, description="Latest acceptable delivery time, inclusive.")
    diet: str | None = Field(None, description="A stricter diet for this order: veg, jain, eggetarian or nonveg.")
    avoid_allergens: list[str] = Field(
        default_factory=list,
        max_length=20,
        description=f"Extra allergens to avoid, on top of the profile. Known: {', '.join(ALLERGENS)}.",
    )


# --- catalogue ---


class DishOut(BaseModel):
    id: str
    name: str
    veg_type: str
    jain_friendly: bool
    spice_level: int = Field(description="0 (mild) to 5 (very hot)")
    allergens: list[str] = Field(description="Allergens declared by the restaurant. Cross-contamination is unknown.")
    price: Rupees
    rating: float
    eta_minutes: int = Field(description="Preparation time plus estimated travel time to the user's address")
    allowed: bool = Field(description="False when the user's diet or allergens rule this dish out")
    blocked_reasons: list[str] = Field(default_factory=list)


class RestaurantOut(BaseModel):
    id: str
    name: str
    city: str
    cuisine: str
    rating: float
    price_band: int
    is_open: bool
    open_hours: str
    distance_km: float


class DishAt(DishOut):
    """A dish on its own, so it says where it comes from."""

    restaurant_id: str
    restaurant: str


class RestaurantHit(RestaurantOut):
    matching_dishes: list[DishOut] = Field(description="Best allowed dishes here that match the search")


class SearchOut(BaseModel):
    city: str
    total_restaurants: int
    total_dishes: int
    restaurants: list[RestaurantHit]
    excluded: dict[str, int] = Field(
        description="Why other dishes matching the words were left out: reason -> number of dishes"
    )
    usual_cuisines: list[str] = Field(
        default_factory=list, description="Cuisines ranked slightly higher because the user orders them often"
    )
    usual_dishes: list[DishAt] = Field(
        default_factory=list, description="What the user keeps ordering ('my usual'), most often first"
    )
    did_you_mean: list[str] = Field(
        default_factory=list, description="Similar restaurant names, given only when nothing matched the query"
    )
    dishes_here: list[str] = Field(
        default_factory=list,
        description="Every kind of dish the user can have in this city, given only when nothing matched the query. "
        "Search again with the closest one.",
    )


class CuisineOut(BaseModel):
    name: str
    restaurants: int = Field(description="How many are open now in the user's city")


class HomeOut(BaseModel):
    """What the app shows before the user has asked for anything."""

    city: str
    meal: str = Field(description="breakfast, lunch, snacks, dinner or late night, by the clock in India")
    for_now: list[DishAt] = Field(description="Allowed dishes that suit this time of day, best first")
    usual_dishes: list[DishAt]
    cuisines: list[CuisineOut]
    closed: list[RestaurantOut] = Field(description="Restaurants that cannot take orders at the moment")


class MenuOut(BaseModel):
    restaurant: RestaurantOut
    dishes: list[DishOut] = Field(description="Allowed dishes first. Dishes with allowed=false cannot be ordered.")


# --- cart and checkout ---


class LineOut(BaseModel):
    dish_id: str
    name: str
    veg_type: str | None = Field(None, description="Left out for past orders")
    quantity: int
    unit_price: Rupees
    line_total: Rupees


class CartOut(BaseModel):
    restaurant_id: str | None
    restaurant_name: str | None
    items: list[LineOut]
    total: Rupees = Field(description="Payable amount. The dataset defines no fees or taxes, so none are added.")
    eta_minutes: int | None
    warnings: list[str] = Field(default_factory=list)


class PreviewOut(CartOut):
    confirmation_id: str = Field(description="Pass to place_order after the user says yes")
    expires_at: datetime
    delivery_address: str
    needs_second_confirmation: bool
    second_confirmation_reasons: list[str]
    next_step: str


class EventOut(BaseModel):
    status: OrderStatus
    at: datetime


class OrderOut(BaseModel):
    order_id: str
    status: OrderStatus
    restaurant_id: str
    restaurant_name: str
    items: list[LineOut]
    total: Rupees
    eta_minutes: int
    delivery_address: str
    placed_at: datetime
    timeline: list[EventOut] = Field(description="Stages reached so far")
    can_cancel: bool


class PlaceOut(BaseModel):
    result: Literal["PLACED", "SECOND_CONFIRMATION_REQUIRED"]
    message: str
    order: OrderOut | None = Field(None, description="Set only when result is PLACED")
    confirmation_id: str | None = Field(
        None, description="New id for the second confirmation. Use it only after asking the user again."
    )
    reasons: list[str] = Field(default_factory=list)
