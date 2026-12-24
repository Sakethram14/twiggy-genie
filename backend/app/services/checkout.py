"""Preview and place: the only path to an order.

preview_order validates the cart and stores a Confirmation bound to that exact cart. place_order
spends the confirmation. Everything is checked again at that moment, inside one transaction, because
the menu, the restaurant, the profile or the cart may have changed since the user said yes.
"""

import secrets
from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.errors import DomainError
from app.models import Cart, Confirmation, Order, OrderItem, Profile, utcnow
from app.money import rupees, to_rupees
from app.schemas import Limits, PlaceOut, PreviewOut
from app.services import cart as carts
from app.services.orders import new_timeline, order_out
from app.services.rules import Rules


def validate(cart: Cart, profile: Profile, limits: Limits) -> int:
    """Check every rule against the current data. Returns the total in paise."""
    if not cart.items:
        raise DomainError("CART_EMPTY", "The cart is empty.")
    rules = Rules.build(profile, limits)
    for item in cart.items:
        carts.check_restaurant(item.dish, profile)
        if problems := rules.violations(item.dish):
            raise DomainError(problems[0].code, " ".join(p.message for p in problems), 422, dish_id=item.dish_id)
    total = carts.total_paise(cart)
    if rules.max_total_paise is not None and total > rules.max_total_paise:
        limit = rupees(to_rupees(rules.max_total_paise))
        raise DomainError(
            "OVER_BUDGET",
            f"The total {rupees(to_rupees(total))} is over the {limit} limit for this order.",
            total=to_rupees(total),
            max_total=to_rupees(rules.max_total_paise),
        )
    eta = carts.cart_eta(cart, profile)
    if rules.max_eta_minutes is not None and eta is not None and eta > rules.max_eta_minutes:
        raise DomainError(
            "TOO_SLOW",
            f"Delivery would take about {eta} minutes, over the {rules.max_eta_minutes} minute limit.",
            eta_minutes=eta,
        )
    return total


def _new_confirmation(db: Session, cart: Cart, profile: Profile, limits: Limits, total: int, step: int) -> Confirmation:
    confirmation = Confirmation(
        id="cnf_" + secrets.token_urlsafe(24),
        user_id=profile.user_id,
        cart_version=cart.version,
        total_paise=total,
        address=profile.address,
        limits=limits.model_dump(),
        step=step,
        expires_at=utcnow() + timedelta(minutes=get_settings().confirmation_ttl_minutes),
    )
    db.add(confirmation)
    db.flush()
    return confirmation


def preview(db: Session, profile: Profile, limits: Limits) -> PreviewOut:
    cart = carts.lock_cart(db, profile.user_id)
    total = validate(cart, profile, limits)
    reasons = carts.second_confirmation_reasons(total, profile, Rules.build(profile, limits).max_total_paise)
    confirmation = _new_confirmation(db, cart, profile, limits, total, step=1)
    return PreviewOut(
        **carts.cart_out(cart, profile).model_dump(),
        confirmation_id=confirmation.id,
        expires_at=confirmation.expires_at,
        delivery_address=profile.address,
        needs_second_confirmation=bool(reasons),
        second_confirmation_reasons=reasons,
        next_step=(
            "Nothing is ordered yet. Show the user the items, total, address and ETA, and wait for an explicit yes "
            "before calling place_order with this confirmation_id."
        ),
    )


def place(db: Session, profile: Profile, confirmation_id: str) -> PlaceOut:
    cart = carts.lock_cart(db, profile.user_id)  # serialises this user's orders and cart edits
    confirmation = db.scalar(
        select(Confirmation).where(Confirmation.id == confirmation_id, Confirmation.user_id == profile.user_id)
    )
    if confirmation is None:  # same answer for "never existed" and "belongs to someone else"
        raise DomainError("CONFIRMATION_INVALID", "Unknown confirmation_id. Call preview_order first.", 404)
    if confirmation.used_at is not None:
        order_id = db.scalar(select(Order.id).where(Order.confirmation_id == confirmation.id))
        raise DomainError(
            "CONFIRMATION_ALREADY_USED",
            "This confirmation was already used. No new order was placed.",
            order_id=order_id,
        )
    if confirmation.expires_at <= utcnow():
        raise DomainError("CONFIRMATION_EXPIRED", "This confirmation has expired. Preview the order again.")
    if confirmation.cart_version != cart.version:
        raise DomainError("CART_CHANGED", "The cart changed after the preview. Preview the order again.")
    if confirmation.address != profile.address:
        raise DomainError("ADDRESS_CHANGED", "The delivery address changed after the preview. Preview again.")

    limits = Limits.model_validate(confirmation.limits)
    total = validate(cart, profile, limits)
    if total != confirmation.total_paise:
        raise DomainError("PRICE_CHANGED", "Prices changed after the preview. Preview the order again.")

    reasons = carts.second_confirmation_reasons(total, profile, Rules.build(profile, limits).max_total_paise)
    if reasons and confirmation.step == 1:
        if confirmation.next_id is None:  # a retry of step 1 gets the same second id back
            confirmation.next_id = _new_confirmation(db, cart, profile, limits, total, step=2).id
        return PlaceOut(
            result="SECOND_CONFIRMATION_REQUIRED",
            message=(
                f"No order was placed. {' '.join(reasons)} Ask the user to confirm again, then call place_order "
                "with the new confirmation_id."
            ),
            confirmation_id=confirmation.next_id,
            reasons=reasons,
        )

    now = utcnow()
    confirmation.used_at = now
    order = Order(
        id="TWG-" + secrets.token_hex(5).upper(),
        user_id=profile.user_id,
        restaurant=cart.restaurant,
        confirmation_id=confirmation.id,
        total_paise=total,
        eta_minutes=carts.cart_eta(cart, profile),
        address=profile.address,
        placed_at=now,
        items=[
            OrderItem(
                dish_id=item.dish_id,
                name=item.dish.name,
                unit_price_paise=item.dish.price_paise,
                quantity=item.quantity,
            )
            for item in cart.items
        ],
        events=new_timeline(now),
    )
    db.add(order)
    db.flush()
    result = PlaceOut(result="PLACED", message=f"Order {order.id} is placed.", order=order_out(order, now))
    carts.clear(db, cart)
    return result
