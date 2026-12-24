"""The cart: one per user, one restaurant at a time."""

import uuid
from typing import Literal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app import geo
from app.config import get_settings
from app.errors import DomainError
from app.models import Cart, CartItem, Dish, Profile, utcnow
from app.money import rupees, to_rupees
from app.schemas import CartOut, LineOut
from app.services.catalog import distance_to
from app.services.rules import Rules, accepting_orders

Mode = Literal["add", "set", "replace_cart"]


def lock_cart(db: Session, user_id: uuid.UUID) -> Cart:
    """Take the user's cart row for the rest of the transaction.

    Every cart change and every order placement starts here, so for one user they run one at a time.
    """
    return db.scalars(select(Cart).where(Cart.user_id == user_id).with_for_update()).one()


def clear(db: Session, cart: Cart) -> None:
    cart.items.clear()
    cart.restaurant_id = None
    cart.version += 1
    db.flush()


def change(db: Session, profile: Profile, dish_id: str, quantity: int, mode: Mode) -> CartOut:
    """add: put `quantity` more in. set: make it exactly `quantity` (0 removes). replace_cart: start over."""
    limit = get_settings().max_quantity_per_dish
    if quantity < (0 if mode == "set" else 1) or quantity > limit:
        raise DomainError("INVALID_QUANTITY", f"One order can have 1 to {limit} of a dish.", 422, maximum=limit)
    dish = db.get(Dish, dish_id.strip().upper())
    if dish is None:
        raise DomainError("DISH_NOT_FOUND", "There is no dish with that id.", 404)

    cart = lock_cart(db, profile.user_id)
    existing = next((item for item in cart.items if item.dish_id == dish.id), None)

    if quantity == 0:  # Removing is always allowed, whatever the safety rules say about the dish.
        if existing is None:
            raise DomainError("NOT_IN_CART", f"{dish.name} is not in the cart.", 404)
        cart.items.remove(existing)
        cart.restaurant_id = cart.restaurant_id if cart.items else None
        cart.version += 1
        db.flush()
        return cart_out(cart, profile)

    check_restaurant(dish, profile)
    if problems := Rules.build(profile).violations(dish):
        raise DomainError(problems[0].code, " ".join(p.message for p in problems), 422, dish_id=dish.id)

    if mode == "replace_cart":
        clear(db, cart)
        existing = None
    elif cart.restaurant_id not in (None, dish.restaurant_id):
        raise DomainError(
            "DIFFERENT_RESTAURANT",
            "The cart already has dishes from another restaurant, and one order goes to one restaurant. "
            "Use mode 'replace_cart' to start over with this dish.",
            cart_restaurant_id=cart.restaurant_id,
            dish_restaurant_id=dish.restaurant_id,
        )

    new_quantity = quantity + (existing.quantity if existing and mode == "add" else 0)
    if new_quantity > limit:
        raise DomainError("INVALID_QUANTITY", f"At most {limit} of one dish per order.", 422)
    if existing:
        existing.quantity = new_quantity
    else:
        cart.items.append(CartItem(dish_id=dish.id, dish=dish, quantity=new_quantity))
    cart.restaurant_id, cart.restaurant = dish.restaurant_id, dish.restaurant
    cart.version += 1
    db.flush()
    return cart_out(cart, profile)


def check_restaurant(dish: Dish, profile: Profile) -> None:
    place = dish.restaurant
    if not accepting_orders(place, utcnow()):
        raise DomainError("RESTAURANT_CLOSED", f"{place.name} is closed and not taking orders.")
    if place.city != profile.city and get_settings().block_cross_city_orders:
        raise DomainError("OUT_OF_CITY", f"{place.name} is in {place.city}; you are in {profile.city}.")


def total_paise(cart: Cart) -> int:
    return sum(item.dish.price_paise * item.quantity for item in cart.items)


def cart_eta(cart: Cart, profile: Profile) -> int | None:
    """Dishes are cooked in parallel, so the slowest one decides."""
    if not cart.items or cart.restaurant is None:
        return None
    slowest = max(item.dish.prep_minutes for item in cart.items)
    return geo.eta_minutes(slowest, distance_to(Rules.build(profile), cart.restaurant))


def second_confirmation_reasons(total: int, profile: Profile, stated_cap: int | None) -> list[str]:
    """When the user must be asked twice. A cap stated for this order replaces the usual budget."""
    reasons = []
    settings = get_settings()
    amount = rupees(to_rupees(total))
    if total > settings.second_confirmation_above_rupees * 100:
        reasons.append(f"The total {amount} is above {rupees(settings.second_confirmation_above_rupees)}.")
    if stated_cap is None and profile.budget_paise is not None and total > profile.budget_paise:
        reasons.append(f"The total {amount} is above the usual budget of {rupees(to_rupees(profile.budget_paise))}.")
    return reasons


def cart_out(cart: Cart, profile: Profile) -> CartOut:
    total = total_paise(cart)
    warnings = second_confirmation_reasons(total, profile, None)
    if cart.restaurant and cart.restaurant.city != profile.city:
        warnings.append(
            f"{cart.restaurant.name} is in {cart.restaurant.city} but the delivery address is in {profile.city}."
        )
    return CartOut(
        restaurant_id=cart.restaurant_id,
        restaurant_name=cart.restaurant.name if cart.restaurant else None,
        items=[
            LineOut(
                dish_id=item.dish_id,
                name=item.dish.name,
                veg_type=item.dish.veg_type,
                quantity=item.quantity,
                unit_price=to_rupees(item.dish.price_paise),
                line_total=to_rupees(item.dish.price_paise * item.quantity),
            )
            for item in cart.items
        ],
        total=to_rupees(total),
        eta_minutes=cart_eta(cart, profile),
        warnings=warnings,
    )


def empty(db: Session, profile: Profile) -> CartOut:
    cart = lock_cart(db, profile.user_id)
    clear(db, cart)
    return cart_out(cart, profile)


def view(db: Session, profile: Profile) -> CartOut:
    return cart_out(db.get_one(Cart, profile.user_id), profile)
